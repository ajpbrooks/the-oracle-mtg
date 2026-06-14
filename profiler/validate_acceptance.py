"""
profiler/validate_acceptance.py — Deterministic acceptance-artifact checker.

For each criterion in an acceptance manifest JSON, this script:
  1. Verifies the artifact exists in the COMMITTED git tree (not just working dir)
  2. Parses the committed blob and checks required fields
  3. Verifies source artifact unmutation (source must not contain screen-added fields)
  4. Gitignore guard: if the artifact lives in a gitignored path and must be committed,
     reports an explicit "git add -f" message

This is the structural fix for the Phase 10a A6 false-PASS + F1 gitignore trap.
The oracle-validator subagent invokes this script as its primary evidence source.
Nothing forces the check to be remembered by a human; it runs as a function of merging.

Design (per Phase 10b-A brief §2 / D-1):
  - Deterministic script is the load-bearing fix (no LLM in the loop)
  - Exits non-zero on any FAIL
  - Prints a per-criterion table the oracle-validator can read verbatim
  - --committed mode checks actual committed blobs via `git show`; this is what matters
  - Working-tree mode checks the filesystem (development-time guard)

Usage:
    # Check committed artifacts (the enforcement check — use before --no-ff merge)
    python -m profiler.validate_acceptance --committed HEAD
    python -m profiler.validate_acceptance --committed 5d2a3e7

    # Check working tree (development-time guard)
    python -m profiler.validate_acceptance

    # Use a specific manifest
    python -m profiler.validate_acceptance --committed HEAD --manifest profiler/acceptance_manifest.json
"""

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

from profiler.structural_flags import (
    structural_extreme_flags,
    structural_extreme_flags_from_metrics,
    tripped_flag_names,
)

MANIFEST_DEFAULT = Path("profiler") / "acceptance_manifest.json"

PASS = "PASS"
FAIL = "FAIL"
SKIP = "SKIP"


# ---------------------------------------------------------------------------
# Git helpers
# ---------------------------------------------------------------------------

def _git_text(*args):
    """Run git command, return (returncode, stdout_stripped)."""
    r = subprocess.run(["git"] + list(args), capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def _git_bytes(*args):
    """Run git command returning raw bytes, return (returncode, stdout_bytes)."""
    r = subprocess.run(["git"] + list(args), capture_output=True)
    return r.returncode, r.stdout


def committed_paths_matching(glob_pattern, ref):
    """Return list of paths at git ref `ref` that match the glob pattern."""
    rc, out = _git_text("ls-tree", "-r", "--name-only", ref)
    if rc != 0 or not out:
        return []
    return [p for p in out.splitlines() if fnmatch.fnmatch(p, glob_pattern)]


def get_committed_blob(path, ref):
    """Return raw bytes of `path` at git ref `ref`. Returns None if not found."""
    rc, blob = _git_bytes("show", f"{ref}:{path}")
    return blob if rc == 0 else None


def path_is_gitignored(path):
    """Return True if `path` is matched by .gitignore rules."""
    rc, _ = _git_text("check-ignore", "-q", str(path))
    return rc == 0


def path_is_tracked(path):
    """Return True if `path` is currently tracked in the git index."""
    rc, out = _git_text("ls-files", str(path))
    return bool(out.strip())


# ---------------------------------------------------------------------------
# Field checking
# ---------------------------------------------------------------------------

def _parse_json(blob, label):
    """Parse blob as JSON. Returns (obj, error_msg)."""
    try:
        return json.loads(blob), None
    except (json.JSONDecodeError, ValueError) as e:
        return None, f"JSON parse error in '{label}': {e}"


def _nav_dotted_path(obj, dotted_path):
    """
    Navigate a dotted path through nested dict/list.
    Supports array[N] notation (e.g., archetypes[0].name).
    Returns (value, None) on success, (None, error_msg) on failure.
    """
    current = obj
    for part in dotted_path.split("."):
        # array[N] notation
        m = re.match(r'^(\w+)\[(\d+)\]$', part)
        if m:
            key, idx = m.group(1), int(m.group(2))
            if not isinstance(current, dict) or key not in current:
                return None, f"missing key '{key}'"
            arr = current[key]
            if not isinstance(arr, list):
                return None, f"'{key}' is not an array"
            if idx >= len(arr):
                return None, f"'{key}' has fewer than {idx + 1} element(s)"
            current = arr[idx]
        else:
            if not isinstance(current, dict):
                return None, f"cannot navigate into {type(current).__name__} with key '{part}'"
            if part not in current:
                return None, f"missing field '{part}'"
            current = current[part]
    return current, None


def _check_all_quantifier(obj, arr_key, field_name):
    """Check that all elements of obj[arr_key] have field_name. Returns (passed, msg)."""
    arr = obj.get(arr_key) if isinstance(obj, dict) else None
    if not isinstance(arr, list):
        return False, f"'{arr_key}' is not an array or does not exist"
    if not arr:
        return False, f"'{arr_key}' is empty — nothing to check"

    missing = [i for i, e in enumerate(arr)
               if isinstance(e, dict) and field_name not in e]
    if missing:
        pct = len(missing) / len(arr) * 100
        return False, (f"{len(missing)}/{len(arr)} ({pct:.0f}%) entries missing '{field_name}' "
                       f"(first missing: index {missing[0]})")
    return True, f"all {len(arr)} entries have '{field_name}'"


def check_field_spec(blob, label, spec):
    """
    Check a single field spec against blob content.

    Spec forms:
      "contains:TEXT"          — TEXT appears anywhere in the file (works on any format)
      "all(arr[*].field)"      — all elements of 'arr' array have 'field' key present
      "field.path"             — field exists at dotted path (any value, including null)
      "key[N].subfield"        — navigate array index + subfield

    Returns (passed: bool, message: str).
    """
    # Text search — works on any file type
    if spec.startswith("contains:"):
        needle = spec[len("contains:"):]
        text = blob.decode("utf-8", errors="replace")
        if needle in text:
            return True, f"found text '{needle}'"
        return False, f"text '{needle}' not found in file"

    # Parse as JSON for all remaining spec forms
    obj, err = _parse_json(blob, label)
    if obj is None:
        return False, err

    # all(arr[*].field) quantifier
    m = re.match(r'^all\((\w+)\[\*\]\.(.+)\)$', spec)
    if m:
        arr_key, field_name = m.group(1), m.group(2)
        return _check_all_quantifier(obj, arr_key, field_name)

    # Dotted path with optional array[N] indexing
    _, err = _nav_dotted_path(obj, spec)
    if err:
        return False, err
    return True, "present"


def check_fields(blob, label, field_specs):
    """Check all field specs. Returns list of (spec, passed, message)."""
    return [(spec,) + check_field_spec(blob, label, spec) for spec in field_specs]


# ---------------------------------------------------------------------------
# Unmutation check
# ---------------------------------------------------------------------------

def check_unmutation(screened_blob, source_label, source_blob):
    """
    Verify the source profiler output was not mutated by the screen.
    screen.py does a deep copy and writes a parallel file — the source must be unchanged.

    Checks:
      - Source JSON does not contain '_screen_meta'
      - Source card_assignments entries do not have 'passes_base_quality_screen'

    Returns (passed: bool, message: str).
    """
    src_obj, err = _parse_json(source_blob, source_label)
    if src_obj is None:
        return False, f"source not parseable: {err}"

    if "_screen_meta" in src_obj:
        return False, (f"source '{source_label}' contains '_screen_meta' "
                       "— source was mutated (screen should write parallel file only)")

    first_ca = (src_obj.get("card_assignments") or [None])[0]
    if isinstance(first_ca, dict) and "passes_base_quality_screen" in first_ca:
        return False, (f"source '{source_label}' card_assignments contain "
                       "'passes_base_quality_screen' — source was mutated")

    return True, f"source '{source_label}' is unmutated"


# ---------------------------------------------------------------------------
# Computed check: extreme-flags on a built-deck artifact (Phase 10b-B A3 reframe)
# ---------------------------------------------------------------------------

def _extract_deck_data(obj, deck_key):
    """
    Navigate to the deck data inside a parsed artifact.
    Returns (kind, data, error) where kind is "cards" (a list of card dicts) or
    "metrics" (a precomputed-axes dict with removal_eq/creature_count/curve).
    """
    node = obj
    if deck_key:
        node, err = _nav_dotted_path(obj, deck_key)
        if err:
            return None, None, err
    if isinstance(node, list):
        return "cards", node, None
    if isinstance(node, dict) and any(
        k in node for k in ("removal_eq", "creature_count", "curve")
    ):
        return "metrics", node, None
    where = f"'{deck_key}'" if deck_key else "top level"
    return None, None, f"deck data at {where} is neither a card list nor a metrics object"


def check_deck_flags(blob, label, deck_key):
    """
    Run the five structural extreme-flags on a committed/working deck artifact.
    PASS iff NO flag trips (the A3 reframe's falsifiable backstop). Single source of
    truth is profiler/structural_flags.py — thresholds are never duplicated here.

    Returns (passed: bool, lines: list[str]).
    """
    obj, err = _parse_json(blob, label)
    if obj is None:
        return False, [f"deck_flag_check: {err}"]
    kind, data, err = _extract_deck_data(obj, deck_key)
    if err:
        return False, [f"deck_flag_check: {err}"]

    result = (structural_extreme_flags(data) if kind == "cards"
              else structural_extreme_flags_from_metrics(data))
    tripped = tripped_flag_names(result)
    m = result["measured"]
    measured = (f"[removal_eq={m['removal_eq']} creatures={m['creature_count']} "
                f"max_bucket={m['max_single_bucket']} mid_sum={m['mid_band_sum']} "
                f"adj_ratio={m['max_adjacent_ratio_smoothed']}]")
    if tripped:
        return False, [f"deck_flag_check: EXTREME-FLAG(S) tripped {tripped} {measured} "
                       f"-> structurally fragile build, surfaced as FAIL/attention"]
    return True, [f"deck_flag_check: no extreme-flag tripped {measured}"]


# ---------------------------------------------------------------------------
# Computed check: run-audit freshness (Phase 10c §5.3 — D10c-6 residual)
# ---------------------------------------------------------------------------

def _normalize_generated_at(generated_at):
    """
    Normalize a profiler _meta.generated_at stamp to second-precision ISO.
    '20260612T172620Z' -> '2026-06-12T17:26:20'. Returns None if unparseable.
    """
    m = re.match(r'^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})', str(generated_at))
    if not m:
        return None
    y, mo, d, h, mi, s = m.groups()
    return f"{y}-{mo}-{d}T{h}:{mi}:{s}"


def _truncate_ts_seconds(ts):
    """
    Truncate a run_audit.log ISO `ts` to second precision, dropping the
    fractional/offset tail: '2026-06-12T17:26:20.414615+00:00' -> '2026-06-12T17:26:20'.
    Returns None if the leading second-precision prefix is absent.
    """
    m = re.match(r'^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})', str(ts))
    return m.group(1) if m else None


def check_run_audit_freshness(audit_blob, output_blob, output_label):
    """
    Freshness check (vs mere presence): verify the run_audit.log actually records the
    run that produced the gated output, by deriving the expected entry FROM the output
    — no hardcoded timestamp (Phase 10c §5.3, D10c-6 residual).

    Correlation key (both written by the same profiler run):
      - output._meta.generated_at, normalized to second precision, matches a log
        entry's `ts` (also truncated to seconds).
      - output._meta._usage {input_tokens, output_tokens} equals that entry's usage.
        Usage is the stronger key: a swapped/old log fails on usage even if a ts
        coincidentally collides.

    PASS iff at least one log entry satisfies BOTH. A stale log (right ts, wrong usage)
    or one missing the run entirely FAILs, printing the expected triple and what the
    log actually contained.

    Returns (passed: bool, lines: list[str]).
    """
    # 1. Parse the gated output; read the correlation key from _meta.
    out_obj, err = _parse_json(output_blob, output_label)
    if out_obj is None:
        return False, [f"run_audit_freshness: {err}"]
    meta = out_obj.get("_meta")
    if not isinstance(meta, dict):
        return False, [f"run_audit_freshness: output '{output_label}' has no '_meta' object"]
    generated_at = meta.get("generated_at")
    usage = meta.get("_usage")
    if not generated_at:
        return False, [f"run_audit_freshness: output '{output_label}' missing _meta.generated_at"]
    if not isinstance(usage, dict) or "input_tokens" not in usage or "output_tokens" not in usage:
        return False, [f"run_audit_freshness: output '{output_label}' missing "
                       "_meta._usage.input_tokens/output_tokens"]
    expected_ts = _normalize_generated_at(generated_at)
    if expected_ts is None:
        return False, [f"run_audit_freshness: cannot normalize _meta.generated_at "
                       f"'{generated_at}' (expected YYYYMMDDThhmmssZ)"]
    expected_in = usage["input_tokens"]
    expected_out = usage["output_tokens"]

    # 2. Parse the audit log line-by-line (skip blanks; a non-JSON line is a FAIL).
    text = audit_blob.decode("utf-8", errors="replace")
    entries = []  # (lineno, ts_sec, input_tokens, output_tokens) — for legible reporting
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except (json.JSONDecodeError, ValueError) as e:
            return False, [f"run_audit_freshness: run_audit.log line {lineno} is not valid JSON: {e}"]
        entry_usage = entry.get("usage") or {}
        entries.append((
            lineno,
            _truncate_ts_seconds(entry.get("ts")),
            entry_usage.get("input_tokens"),
            entry_usage.get("output_tokens"),
        ))

    # 3. PASS iff one entry matches ts (second precision) AND usage (in + out).
    for lineno, ts_sec, in_tok, out_tok in entries:
        if ts_sec == expected_ts and in_tok == expected_in and out_tok == expected_out:
            return True, [f"run_audit_freshness: log records the gated run "
                          f"(ts={expected_ts} in={expected_in} out={expected_out}) at line {lineno} "
                          f"[derived from {output_label}]"]

    # 4. No match -> FAIL with the expected triple and what the log actually held.
    expected = f"(ts={expected_ts}, in={expected_in}, out={expected_out})"
    found = "; ".join(f"L{ln}:(ts={t}, in={i}, out={o})" for ln, t, i, o in entries) or "<no entries>"
    return False, [f"run_audit_freshness: no log entry records the gated run derived from "
                   f"'{output_label}'. expected {expected}; log contained {found}"]


# ---------------------------------------------------------------------------
# Gitignore guard: produce the right diagnostic message
# ---------------------------------------------------------------------------

def _gitignore_fail_message(artifact_glob):
    """Build the gitignore guard failure message."""
    prefix = artifact_glob.split("*")[0].rstrip("/")
    gitignored = path_is_gitignored(prefix) or path_is_gitignored(prefix + "/")
    if gitignored:
        return (f"no artifact matching '{artifact_glob}' in commit; "
                f"the path is gitignored — if the artifact was generated locally, "
                f"use: git add -f <artifact-path>")
    return f"no artifact matching '{artifact_glob}' in commit"


# ---------------------------------------------------------------------------
# Per-criterion check — committed mode
# ---------------------------------------------------------------------------

def _is_skipped(criterion):
    glob = criterion.get("artifact_glob", "NONE")
    if glob in ("NONE", "DEFER"):
        return True
    return criterion.get("mechanically_checkable") is False


def check_criterion_committed(criterion, ref):
    """
    Check a single criterion against committed artifacts at git ref `ref`.
    Returns (result: str, lines: list[str]).
    """
    if _is_skipped(criterion):
        note = criterion.get("notes", "deferred or not mechanically checkable")
        return SKIP, [f"skipped — {note[:120]}"]

    artifact_glob = criterion["artifact_glob"]
    exclude_pattern = criterion.get("exclude_pattern")
    req_fields = criterion.get("required_fields", [])
    unmutated_pattern = criterion.get("unmutated_source_pattern")
    deck_flag_cfg = criterion.get("deck_flag_check")
    freshness_cfg = criterion.get("run_audit_freshness")

    lines = []
    fails = []

    # Find committed artifacts matching the glob
    matched = committed_paths_matching(artifact_glob, ref)
    if exclude_pattern:
        matched = [p for p in matched if exclude_pattern not in p]

    if not matched:
        fails.append(_gitignore_fail_message(artifact_glob))
        return FAIL, fails

    for artifact_path in matched:
        lines.append(f"committed: {artifact_path}")
        blob = get_committed_blob(artifact_path, ref)
        if blob is None:
            fails.append(f"  [FAIL] could not read blob '{artifact_path}' at ref '{ref}'")
            continue

        # Field checks
        for spec, passed, msg in check_fields(blob, artifact_path, req_fields):
            marker = "[OK]  " if passed else "[FAIL]"
            (lines if passed else fails).append(f"  {marker} {spec}: {msg}")

        # Unmutation check
        if unmutated_pattern == "strip_screened":
            source_path = artifact_path.replace("_screened.json", ".json")
            if source_path == artifact_path:
                fails.append(f"  [FAIL] unmutation: cannot derive source path from '{artifact_path}'")
            else:
                source_blob = get_committed_blob(source_path, ref)
                if source_blob is None:
                    fails.append(
                        f"  [FAIL] source '{source_path}' not found in commit '{ref}' "
                        "(source must be committed alongside screened file)"
                    )
                else:
                    passed, msg = check_unmutation(blob, source_path, source_blob)
                    marker = "[OK]  " if passed else "[FAIL]"
                    (lines if passed else fails).append(f"  {marker} unmutation: {msg}")

        # Extreme-flag check (Phase 10b-B A3 reframe): no flag may trip on the built deck.
        if deck_flag_cfg:
            passed, dlines = check_deck_flags(blob, artifact_path, deck_flag_cfg.get("deck_key"))
            for ln in dlines:
                (lines if passed else fails).append(f"  {'[OK]  ' if passed else '[FAIL]'} {ln}")

        # Run-audit freshness (Phase 10c §5.3): the matched artifact (run_audit.log)
        # must record the run that produced the gated output at run_audit_freshness.output_glob.
        if freshness_cfg:
            output_glob = freshness_cfg.get("output_glob")
            out_paths = [p for p in committed_paths_matching(output_glob, ref)
                         if "_screened" not in p] if output_glob else []
            if not output_glob:
                fails.append("  [FAIL] run_audit_freshness: manifest entry missing 'output_glob'")
            elif not out_paths:
                fails.append(f"  [FAIL] run_audit_freshness: no committed output matching "
                             f"'{output_glob}' to correlate against")
            else:
                for out_path in out_paths:
                    out_blob = get_committed_blob(out_path, ref)
                    if out_blob is None:
                        fails.append(f"  [FAIL] run_audit_freshness: could not read output blob "
                                     f"'{out_path}' at ref '{ref}'")
                        continue
                    passed, flines = check_run_audit_freshness(blob, out_blob, out_path)
                    for ln in flines:
                        (lines if passed else fails).append(
                            f"  {'[OK]  ' if passed else '[FAIL]'} {ln}")

    if fails:
        return FAIL, lines + fails
    return PASS, lines


# ---------------------------------------------------------------------------
# Per-criterion check — working tree mode
# ---------------------------------------------------------------------------

def check_criterion_working_tree(criterion):
    """
    Check a single criterion against the working tree (no --committed flag).
    Returns (result: str, lines: list[str]).

    This mode enforces the gitignore guard: if a required artifact exists in the
    working tree but is gitignored-and-untracked, FAIL with "git add -f" message.
    """
    if _is_skipped(criterion):
        note = criterion.get("notes", "deferred or not mechanically checkable")
        return SKIP, [f"skipped — {note[:120]}"]

    artifact_glob = criterion["artifact_glob"]
    exclude_pattern = criterion.get("exclude_pattern")
    must_commit = criterion.get("must_be_committed", False)
    req_fields = criterion.get("required_fields", [])
    unmutated_pattern = criterion.get("unmutated_source_pattern")
    deck_flag_cfg = criterion.get("deck_flag_check")
    freshness_cfg = criterion.get("run_audit_freshness")

    lines = []
    fails = []

    # Find files in working tree
    matched = list(Path(".").glob(artifact_glob))
    if exclude_pattern:
        matched = [p for p in matched if exclude_pattern not in str(p)]

    if not matched:
        # Check gitignore using a concrete representative path (not the directory),
        # because the gitignore rule matches paths under the dir, not the dir itself.
        representative = artifact_glob.replace("*", "_check_")
        if path_is_gitignored(representative):
            fails.append(
                f"no file matching '{artifact_glob}' in working tree; "
                f"the path is gitignored — if artifact was generated locally, "
                f"use: git add -f <artifact-path>"
            )
        else:
            fails.append(f"no file matching '{artifact_glob}' in working tree")
        return FAIL, fails

    for artifact_path in matched:
        lines.append(f"working tree: {artifact_path}")

        # Gitignore guard: file exists locally but is ignored-and-untracked
        if must_commit and not path_is_tracked(artifact_path):
            if path_is_gitignored(str(artifact_path)):
                fails.append(
                    f"  [FAIL] gitignore guard: '{artifact_path}' exists in working tree "
                    f"but is gitignored and NOT committed — "
                    f"use: git add -f {artifact_path}"
                )
            else:
                fails.append(
                    f"  [FAIL] '{artifact_path}' exists in working tree but is not committed"
                )
            continue  # Skip field checks — the commit state is the primary issue

        with open(artifact_path, "rb") as fh:
            blob = fh.read()

        for spec, passed, msg in check_fields(blob, str(artifact_path), req_fields):
            marker = "[OK]  " if passed else "[FAIL]"
            (lines if passed else fails).append(f"  {marker} {spec}: {msg}")

        if unmutated_pattern == "strip_screened":
            source_path_str = str(artifact_path).replace("_screened.json", ".json")
            if source_path_str == str(artifact_path):
                fails.append(f"  [FAIL] unmutation: cannot derive source from '{artifact_path}'")
            else:
                source_path = Path(source_path_str)
                if not source_path.exists():
                    fails.append(f"  [FAIL] source '{source_path_str}' not in working tree")
                else:
                    with open(source_path, "rb") as fh:
                        source_blob = fh.read()
                    passed, msg = check_unmutation(blob, source_path_str, source_blob)
                    marker = "[OK]  " if passed else "[FAIL]"
                    (lines if passed else fails).append(f"  {marker} unmutation: {msg}")

        # Extreme-flag check (Phase 10b-B A3 reframe): no flag may trip on the built deck.
        if deck_flag_cfg:
            passed, dlines = check_deck_flags(blob, str(artifact_path), deck_flag_cfg.get("deck_key"))
            for ln in dlines:
                (lines if passed else fails).append(f"  {'[OK]  ' if passed else '[FAIL]'} {ln}")

        # Run-audit freshness (Phase 10c §5.3): the matched artifact (run_audit.log)
        # must record the run that produced the gated output at run_audit_freshness.output_glob.
        if freshness_cfg:
            output_glob = freshness_cfg.get("output_glob")
            out_matched = [p for p in Path(".").glob(output_glob)
                           if "_screened" not in str(p)] if output_glob else []
            if not output_glob:
                fails.append("  [FAIL] run_audit_freshness: manifest entry missing 'output_glob'")
            elif not out_matched:
                fails.append(f"  [FAIL] run_audit_freshness: no working-tree output matching "
                             f"'{output_glob}' to correlate against")
            else:
                for out_path in out_matched:
                    with open(out_path, "rb") as fh:
                        out_blob = fh.read()
                    passed, flines = check_run_audit_freshness(blob, out_blob, str(out_path))
                    for ln in flines:
                        (lines if passed else fails).append(
                            f"  {'[OK]  ' if passed else '[FAIL]'} {ln}")

    if fails:
        return FAIL, lines + fails
    return PASS, lines


# ---------------------------------------------------------------------------
# Report printer
# ---------------------------------------------------------------------------

def run_and_report(manifest_path, ref=None):
    """
    Load the manifest, run all criteria checks, print the per-criterion table.
    Returns True (overall PASS) or False (any FAIL).
    """
    with open(manifest_path, encoding="utf-8") as fh:
        manifest = json.load(fh)

    mode_label = f"committed ref '{ref}'" if ref else "working tree"

    print(f"\n{'=' * 72}")
    print(f"ACCEPTANCE CHECK — {manifest.get('phase', '?')}")
    print(f"  manifest : {manifest_path}")
    print(f"  mode     : {mode_label}")
    print(f"{'=' * 72}")

    overall_pass = True
    rows = []

    for criterion in manifest["criteria"]:
        cid = criterion["criterion_id"]
        if ref:
            result, lines = check_criterion_committed(criterion, ref)
        else:
            result, lines = check_criterion_working_tree(criterion)
        rows.append((cid, result, lines))
        if result == FAIL:
            overall_pass = False

    # Per-criterion table
    print(f"\n{'Criterion':<12} Result")
    print(f"{'-' * 60}")
    for cid, result, lines in rows:
        print(f"[{cid:<9}] {result}")
        for line in lines:
            print(f"             {line}")
    print()

    overall_label = PASS if overall_pass else FAIL
    print(f"{'=' * 72}")
    print(f"OVERALL: {overall_label}")
    print(f"{'=' * 72}\n")

    return overall_pass


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Deterministic acceptance-artifact checker for Oracle phase gates. "
            "Exits 0 on PASS, 1 on any FAIL, 2 on usage/setup error."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--manifest", "-m", type=Path, default=MANIFEST_DEFAULT,
        help="Path to acceptance manifest JSON",
    )
    parser.add_argument(
        "--committed", metavar="REF",
        help=(
            "Check artifacts committed at this git ref (branch, tag, or SHA). "
            "Omit to check the working tree instead. "
            "Run as 'python -m profiler.validate_acceptance --committed HEAD' "
            "as the standard pre-merge gate."
        ),
    )
    args = parser.parse_args()

    if not args.manifest.exists():
        print(f"ERROR: manifest not found: {args.manifest}", file=sys.stderr)
        sys.exit(2)

    passed = run_and_report(args.manifest, ref=args.committed)
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
