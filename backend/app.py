"""FastAPI backend for rare Chinese character lookup."""

from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import os

from .parser import parse_description
from .lookup import LookupEngine

app = FastAPI(title="生僻字查询", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = LookupEngine()


@app.on_event("startup")
def startup():
    engine.load()


@app.get("/api/search")
def search(q: str = Query(..., description="文字描述，如：乃下面一个鼎")):
    """Search for a rare character by description."""
    from .parser import extract_chinese, _normalize
    from .radical_map import RADICAL_NAME_MAP

    ids_patterns = parse_description(q)
    seen: set[str] = set()
    results: list[dict] = []

    # Search by IDS patterns — track which pattern matched (earlier = more specific)
    for pi, pattern in enumerate(ids_patterns):
        chars = engine.search_by_ids(pattern)
        for ch in chars:
            if ch not in seen:
                seen.add(ch)
                info = engine.get_info(ch)
                info["match_type"] = "结构匹配"
                info["_sort"] = (0, pi, info.get("strokes", 99))
                results.append(info)

    # Always also run component search for broader coverage
    norm = _normalize(q)
    for name, char in sorted(
        [(k, v) for k, v in RADICAL_NAME_MAP.items() if len(k) > 1],
        key=lambda x: -len(x[0]),
    ):
        if name in norm:
            norm = norm.replace(name, char)

    stop_chars = set("一个的左右上下东西南北里面外边中间头旁底是加")
    components = [c for c in extract_chinese(norm) if c not in stop_chars]
    if components:
        for ch in engine.search_by_components(components):
            if ch not in seen:
                seen.add(ch)
                info = engine.get_info(ch)
                info["match_type"] = "部件匹配"
                info["_sort"] = (1, 0, info.get("strokes", 99))
                results.append(info)

    # Sort: IDS matches first (by pattern priority then strokes), then component matches
    results.sort(key=lambda r: r.pop("_sort", (9, 9, 99)))

    return {"query": q, "patterns": ids_patterns, "results": results}


FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")


@app.get("/")
def index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
