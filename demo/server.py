"""Minimal FastAPI server for the Mode-A thin-slice demo. Binds 127.0.0.1 only.

Routes:
    GET  /         -> the single static page (demo/static/index.html)
    GET  /presets  -> [{id, label}] for the 6 SOS preset pools
    POST /build    -> {names:[str] | text:str | preset:str} -> spec §4 view-model

The pipeline is imported READ-ONLY (orchestrator.run_spine). No pipeline file is
modified. The oracle index + presets are warmed at startup so the first /build
is not cold (the index is a one-time ~176 MB parse).

Run:
    python -m demo.server                       # 127.0.0.1:8000
    python -m demo.server --port 8001
    uvicorn demo.server:app --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import json
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, Body
from fastapi.responses import HTMLResponse, JSONResponse

import orchestrator  # READ-ONLY pipeline import

from .data_paths import find_data_file
from .pool_adapter import names_to_pool, warm_index
from .view_model import build_view_model

STATIC_DIR = Path(__file__).resolve().parent / "static"
ANCHOR_POOLS = "stage2_anchor_pools.json"

_PRESETS: dict | None = None  # {pool_id: pool_dict}, lazily loaded


def _load_presets() -> dict:
    path = find_data_file(ANCHOR_POOLS)
    data = json.loads(path.read_text(encoding="utf-8"))
    return {p["pool_id"]: p for p in data["pools"]}


def _presets() -> dict:
    global _PRESETS
    if _PRESETS is None:
        _PRESETS = _load_presets()
    return _PRESETS


def _preset_label(p: dict) -> str:
    colors = "".join(p.get("expected_main_colors") or [])
    arch = (p.get("expected_archetype") or "").replace("SOS ", "")
    return f"{p['pool_id']} — {colors} {arch} ({len(p.get('cards', []))} cards)"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Warm presets (tracked, always present) + the oracle index (gitignored bulk;
    # may be absent in a bare worktree — warn, don't crash; /build with a preset
    # still works, paste then reports the missing-data error honestly).
    try:
        _presets()
    except FileNotFoundError as e:
        print(f"[demo] WARN presets unavailable: {e}")
    try:
        n = warm_index()
        print(f"[demo] oracle index warmed: {n} names")
    except FileNotFoundError as e:
        print(f"[demo] WARN oracle_cards.json not found (paste disabled until present): {e}")
    yield


app = FastAPI(title="The Oracle — Mode A demo (v1)", lifespan=lifespan)


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse((STATIC_DIR / "index.html").read_text(encoding="utf-8"))


@app.get("/presets")
def presets() -> JSONResponse:
    try:
        items = [{"id": pid, "label": _preset_label(p)} for pid, p in _presets().items()]
    except FileNotFoundError as e:
        return JSONResponse({"error": str(e)}, status_code=503)
    return JSONResponse(items)


@app.post("/build")
def build(payload: dict = Body(...)) -> JSONResponse:
    preset = payload.get("preset")
    names = payload.get("names")
    text = payload.get("text")
    randomize = payload.get("randomize")

    if randomize:
        from .sealed_randomizer import random_pool
        sc = randomize if isinstance(randomize, str) and randomize else "sos"
        try:
            pool_raw = random_pool(set_code=sc)
        except (FileNotFoundError, ValueError) as e:
            return JSONResponse({"error": str(e)}, status_code=503)
        unresolved, set_label = [], "SOS"
    elif preset:
        try:
            p = _presets().get(preset)
        except FileNotFoundError as e:
            return JSONResponse({"error": str(e)}, status_code=503)
        if not p:
            return JSONResponse({"error": f"unknown preset '{preset}'"}, status_code=400)
        pool_raw, unresolved, set_label = p["cards"], [], "SOS"
    else:
        raw_text = text if text is not None else "\n".join(names or [])
        if not raw_text.strip():
            return JSONResponse({"error": "no input (provide preset, names, or text)"}, status_code=400)
        try:
            pool_raw, unresolved = names_to_pool(raw_text)
        except FileNotFoundError as e:
            return JSONResponse({"error": str(e)}, status_code=503)
        set_label = "pasted"
        if not pool_raw:
            # nothing resolved — return a contract-shaped body with the unresolved list
            return JSONResponse(build_view_model(
                {"pool_size": 0, "stage2_configs": [], "builds": [],
                 "errors": ["no cards resolved from input"]},
                pool_raw, unresolved=unresolved, set_label=set_label,
            ))

    result = orchestrator.run_spine(pool_raw, build="top")
    vm = build_view_model(result, pool_raw, unresolved=unresolved, set_label=set_label)
    return JSONResponse(vm)


def main(argv=None) -> int:
    import argparse
    import uvicorn

    ap = argparse.ArgumentParser(description="The Oracle — Mode A demo server (local-only)")
    ap.add_argument("--host", default="127.0.0.1", help="bind host (default 127.0.0.1, local-only)")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args(argv)
    print(f"[demo] serving on http://{args.host}:{args.port}  (Ctrl-C to stop)")
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
