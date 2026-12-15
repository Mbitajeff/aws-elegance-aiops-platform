"""web: the storefront. Server-rendered HTML, small and fast on a phone over 3G.

Phase 0 renders the collection from catalog. If catalog is down the page
still loads and says so, instead of failing the whole storefront.
"""

from __future__ import annotations

import html
import logging
import os

import httpx
from fastapi.responses import HTMLResponse

from elegance_common import create_app

app = create_app("web")
log = logging.getLogger("web")
CATALOG_URL = os.environ.get("CATALOG_URL", "http://catalog")
_client = httpx.Client(timeout=httpx.Timeout(1.5, connect=0.5))

CSS = "".join(
    [
        ":root{color-scheme:light dark;--ink:light-dark(#151316,#efeaec);--bg:light-dark(#fff,#121013);",
        "--mute:light-dark(#625a5f,#a89ea3);--acc:light-dark(#7d1d3f,#e06a92);--line:light-dark(#ebe3e6,#2c2629)}",
        "*{box-sizing:border-box}",
        "body{margin:0;font:16px/1.5 system-ui,sans-serif;color:var(--ink);background:var(--bg)}",
        "header{padding:20px max(5vw,16px);border-bottom:1px solid var(--line)}",
        "h1{margin:0;font:400 32px Georgia,serif;letter-spacing:.04em}",
        "main{padding:24px max(5vw,16px);display:grid;gap:16px;",
        "grid-template-columns:repeat(auto-fill,minmax(210px,1fr))}",
        ".p{border:1px solid var(--line);border-radius:8px;padding:14px}.p h2{font-size:17px;margin:0 0 4px}",
        ".price{color:var(--acc);font-weight:700}.mute{color:var(--mute);font-size:14px}.out{color:var(--mute)}",
    ]
)

PAGE = (
    '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width, initial-scale=1"><title>Elegance</title>'
    "<style>" + CSS + "</style></head><body>"
    '<header><h1>ELEGANCE</h1><div class="mute">Nairobi. Prices in Kenya shillings.</div></header>'
    "<main>{body}</main></body></html>"
)


def _fetch_products() -> list[dict] | None:
    try:
        r = _client.get(f"{CATALOG_URL}/api/catalog/products")
        r.raise_for_status()
        return r.json()
    except (httpx.HTTPError, ValueError) as exc:
        log.warning("catalog unavailable", extra={"reason": str(exc)})
        return None


def render(products: list[dict] | None) -> str:
    if products is None:
        return PAGE.replace("{body}", '<p class="mute">The collection is taking a moment to load. Please refresh.</p>')
    cards = []
    for p in products:
        e = {k: html.escape(str(v)) for k, v in p.items()}
        stock = "" if p.get("in_stock") else '<div class="out">Sold out</div>'
        cards.append(
            f'<article class="p"><h2>{e["name"]}</h2><div class="mute">{e["colour"]}</div>'
            f'<div class="price">{e["price_display"]}</div>{stock}</article>'
        )
    return PAGE.replace("{body}", "".join(cards))


@app.get("/", response_class=HTMLResponse)
def storefront() -> HTMLResponse:
    return HTMLResponse(render(_fetch_products()))
