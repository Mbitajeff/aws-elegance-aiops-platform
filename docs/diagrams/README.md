# Diagrams

The architecture images in [docs/images](../images/) are drawn as code, so they change with the platform in a pull request like everything else.

| Source | Image |
|--------|-------|
| [platform.py](platform.py) | [architecture-platform.png](../images/architecture-platform.png) |
| [services.py](services.py) | [architecture-services.png](../images/architecture-services.png) |

[lib.py](lib.py) holds the colours, cards, arrows and the line icons (drawn for this project, no third-party logos).

## Rebuild an image

Needs Python 3 and Node with Playwright (`npm i playwright && npx playwright install chromium`).

```bash
cd docs/diagrams
python3 platform.py                       # writes platform.svg
node render.js "$PWD/platform.svg" platform.png 1600 1000
python3 services.py
node render.js "$PWD/services.svg" services.png 1600 900
```

`render.js` screenshots at 2x, so the PNGs are 3200 px wide. Copy them into `docs/images/` with the `architecture-` prefix.
