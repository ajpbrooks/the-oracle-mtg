"""Demo-appropriate end-to-end smoke gate (spec §5 / kickoff §5).

Proves, with no calibration claim:
  1. All 6 SOS preset pools build: errors == [] and a 23-card deck.
  2. A pasted custom list resolves + builds; a deliberate typo surfaces as unresolved.
  3. Manabase stub + 23 spells sum to 40.
  4. The server binds 127.0.0.1, GET / serves the page, POST /build returns the §4 contract.

Run (no pytest needed):
    python -m demo.test_smoke          # from the worktree root
    python demo/test_smoke.py
Exit 0 = all PASS. Also pytest-discoverable (test_* functions).
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import orchestrator  # noqa: E402  (read-only pipeline import)
from demo.pool_adapter import names_to_pool  # noqa: E402
from demo.view_model import build_view_model  # noqa: E402
from demo.data_paths import find_data_file  # noqa: E402

CONTRACT_KEYS = {
    "pool_size", "resolved", "unresolved", "recommendation",
    "alternatives", "stage_status", "caveats", "errors",
}
REC_KEYS = {
    "colors", "splash", "archetype", "viability", "why",
    "deck", "splash_flags", "manabase_stub", "confidence",
}


def _load_presets() -> dict:
    data = json.loads(find_data_file("stage2_anchor_pools.json").read_text(encoding="utf-8"))
    return {p["pool_id"]: p for p in data["pools"]}


def _deck_count(rec: dict) -> int:
    return sum(c["qty"] for c in rec["deck"])


def _land_count(rec: dict) -> int:
    return sum(l["qty"] for l in rec["manabase_stub"])


def _assert_contract(vm: dict, *, expect_build: bool = True) -> None:
    missing = CONTRACT_KEYS - set(vm)
    assert not missing, f"view-model missing contract keys: {missing}"
    assert isinstance(vm["unresolved"], list)
    assert isinstance(vm["caveats"], list) and vm["caveats"], "caveats must be present + non-empty"
    assert set(vm["stage_status"]) == {"stage1", "stage2", "stage3"}
    if expect_build:
        rec = vm["recommendation"]
        assert rec is not None, "expected a recommendation"
        assert REC_KEYS - set(rec) == set(), f"recommendation missing keys: {REC_KEYS - set(rec)}"
        assert set(rec["confidence"]) >= {"level", "note"}


# ---------------------------------------------------------------------------
# 1 + 3 — six presets build, 23 spells, manabase sums to 40
# ---------------------------------------------------------------------------

def test_six_presets_build():
    presets = _load_presets()
    ids = sorted(presets)
    assert len(ids) == 6, f"expected 6 SOS presets, got {len(ids)}: {ids}"
    for pid in ids:
        pool_raw = presets[pid]["cards"]
        result = orchestrator.run_spine(pool_raw, build="top")
        assert result["errors"] == [], f"{pid}: run_spine errors {result['errors']}"
        vm = build_view_model(result, pool_raw, set_label="SOS")
        _assert_contract(vm, expect_build=True)
        rec = vm["recommendation"]
        spells = _deck_count(rec)
        lands = _land_count(rec)
        assert spells == 23, f"{pid}: expected 23 spells, got {spells}"
        assert lands == 17, f"{pid}: manabase stub must be 17, got {lands}"
        assert spells + lands == 40, f"{pid}: spells+lands must be 40, got {spells + lands}"
        assert vm["errors"] == [], f"{pid}: view-model surfaced errors {vm['errors']}"


# ---------------------------------------------------------------------------
# 2 — paste resolves + builds; typo surfaces as unresolved
# ---------------------------------------------------------------------------

def test_paste_resolves_builds_and_typo_surfaces():
    # Reconstruct a real pasteable list from Pool_1 (round-trips the pool through the
    # adapter), then inject one deliberate typo line.
    presets = _load_presets()
    names = [c["name"] for c in presets["Pool_1"]["cards"]]
    counts = Counter(names)
    lines = [f"{n}x {nm}" if n > 1 else nm for nm, n in counts.items()]
    typo = "Lightnig Bolttt (Nota) 999"  # deliberately unresolvable, Arena-style tail
    paste = "\n".join(lines + [typo])

    pool_raw, unresolved = names_to_pool(paste)
    assert pool_raw, "paste resolved to an empty pool"
    assert any("Lightnig Bolttt" in u for u in unresolved), f"typo not surfaced: {unresolved}"
    # the real names all resolved -> pool size matches the original card count
    assert len(pool_raw) == len(names), f"resolved {len(pool_raw)} != original {len(names)}"

    result = orchestrator.run_spine(pool_raw, build="top")
    assert result["errors"] == [], f"paste build run_spine errors {result['errors']}"
    vm = build_view_model(result, pool_raw, unresolved=unresolved, set_label="pasted")
    _assert_contract(vm, expect_build=True)
    assert vm["unresolved"] == unresolved
    rec = vm["recommendation"]
    assert _deck_count(rec) == 23
    assert _deck_count(rec) + _land_count(rec) == 40


# ---------------------------------------------------------------------------
# 4a — server contract via TestClient (no socket)
# ---------------------------------------------------------------------------

def test_server_contract_testclient():
    from fastapi.testclient import TestClient
    from demo.server import app

    with TestClient(app) as client:
        # GET / serves the page
        r = client.get("/")
        assert r.status_code == 200 and "Mode A" in r.text, "GET / did not serve the page"
        # GET /presets -> 6 items
        r = client.get("/presets")
        assert r.status_code == 200 and len(r.json()) == 6, "GET /presets not 6 items"
        # POST /build {preset} -> §4 contract
        r = client.post("/build", json={"preset": "Pool_1"})
        assert r.status_code == 200, f"POST /build preset status {r.status_code}"
        vm = r.json()
        _assert_contract(vm, expect_build=True)
        assert vm["errors"] == []
        rec = vm["recommendation"]
        assert _deck_count(rec) == 23
        assert _deck_count(rec) + _land_count(rec) == 40
        # POST /build {text} with a typo -> unresolved surfaces
        r = client.post("/build", json={"text": "Massacre Girl\nGlorious Decay\nNotarealcard Zzz"})
        assert r.status_code == 200
        vm2 = r.json()
        assert any("Notarealcard" in u for u in vm2["unresolved"]), f"typo not surfaced: {vm2['unresolved']}"


# ---------------------------------------------------------------------------
# 4b — real server binds 127.0.0.1 (subprocess + socket)
# ---------------------------------------------------------------------------

def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _wait_ready(url: str, proc: subprocess.Popen, timeout: float = 120.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            out = proc.stdout.read() if proc.stdout else ""
            raise RuntimeError(f"server exited early (code {proc.returncode}):\n{out}")
        try:
            with urllib.request.urlopen(url, timeout=3) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(1.0)
    raise TimeoutError(f"server not ready within {timeout}s at {url}")


def test_live_server_binds_127_0_0_1():
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "demo.server", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(REPO_ROOT),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        env={**os.environ, "PYTHONUNBUFFERED": "1"},
    )
    base = f"http://127.0.0.1:{port}"
    try:
        _wait_ready(base + "/", proc, timeout=180)  # generous: startup warms the ~176MB index
        # GET / serves the page
        with urllib.request.urlopen(base + "/", timeout=10) as r:
            assert r.status == 200 and "Mode A" in r.read().decode("utf-8")
        # POST /build returns the §4 contract over the real socket
        req = urllib.request.Request(
            base + "/build",
            data=json.dumps({"preset": "Pool_1"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=120) as r:
            vm = json.loads(r.read())
        _assert_contract(vm, expect_build=True)
        assert vm["errors"] == []
        assert _deck_count(vm["recommendation"]) == 23
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except Exception:
            proc.kill()


# ---------------------------------------------------------------------------
# runner
# ---------------------------------------------------------------------------

def _run_all() -> int:
    tests = [
        test_six_presets_build,
        test_paste_resolves_builds_and_typo_surfaces,
        test_server_contract_testclient,
        test_live_server_binds_127_0_0_1,
    ]
    rows = []
    rc = 0
    for fn in tests:
        t0 = time.time()
        try:
            fn()
            rows.append((fn.__name__, "PASS", f"{time.time() - t0:.1f}s", ""))
        except Exception as e:  # noqa: BLE001 — surface, don't swallow
            rc = 1
            rows.append((fn.__name__, "FAIL", f"{time.time() - t0:.1f}s", repr(e)))
    print("\n=== demo smoke gate ===")
    for name, status, dt, msg in rows:
        print(f"  [{status}] {name} ({dt}) {msg}")
    n_pass = sum(1 for _, s, _, _ in rows if s == "PASS")
    print(f"\n{n_pass}/{len(rows)} passed.  Overall: {'PASS' if rc == 0 else 'FAIL'}")
    return rc


if __name__ == "__main__":
    raise SystemExit(_run_all())
