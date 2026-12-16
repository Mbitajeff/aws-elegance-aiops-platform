from pathlib import Path

from lib import INK, LINE, MUTED, C, Svg, i_db, icon

s = Svg(1600, 900)

# title
s.text(800, 46, "ELEGANCE", 34, INK, 800, "middle", spacing=3)
s.text(
    800,
    76,
    "service architecture · namespace elegance on EKS · HTTP inside the cluster · events through an outbox",
    15,
    MUTED,
    400,
    "middle",
)
for x, t in [
    (40, "CLIENT"),
    (205, "EDGE · NAIROBI"),
    (530, "STOREFRONT"),
    (960, "SERVICES"),
    (1360, "DATA · RDS POSTGRESQL"),
]:
    s.text(x, 118, t, 12.5, MUTED, 600, spacing=3)
s.add('<path d="M30,130 H1570" stroke="#1e2638" stroke-width="1"/>')

# client
icon(s, "person", 70, 395, 44, INK)
s.text(70, 450, "Shopper", 16, INK, 700, "middle")
s.text(70, 470, "phone browser", 13, MUTED, 400, "middle")

# edge card
ex, ey, ew, eh = 170, 300, 250, 330
s.card(ex, ey, ew, eh, C["edge"], 0.07)
s.chip(ex + 16, ey + 16, "EDGE", C["edge"], "globe")
icon(s, "cloud", ex + 125, ey + 95, 46, INK)
s.text(ex + 125, ey + 140, "CloudFront + WAF", 16, INK, 700, "middle")
s.text(ex + 125, ey + 160, "Nairobi edge · PriceClass_200", 12.5, MUTED, 400, "middle")
icon(s, "lb", ex + 125, ey + 240, 40, INK)
s.text(ex + 125, ey + 284, "ALB · Ingress web", 16, INK, 700, "middle")
s.text(ex + 125, ey + 304, "accepts CloudFront only", 12.5, MUTED, 400, "middle")
s.arrow([(ex + 125, ey + 170), (ex + 125, ey + 212)])
s.label(ex + 150, ey + 196, "HTTP", MUTED, 11.5, 600, bg=False, anchor="start")

s.arrow([(100, 395), (ex + 92, ey + 95)])
s.badge(112, 368, 1, "#60a5fa")
s.label(130, 373, "HTTPS :443", INK, 13, 700, bg=False, anchor="start")

# storefront card
wx, wy, ww, wh = 470, 250, 300, 300
s.card(wx, wy, ww, wh, C["web"], 0.08)
s.chip(wx + 16, wy + 16, "STOREFRONT", C["web"], "monitor")
icon(s, "monitor", wx + 150, wy + 135, 58, INK)
s.text(wx + 150, wy + 200, "web", 22, INK, 700, "middle")
s.text(wx + 150, wy + 224, ":8080 · Next.js · server-rendered · no DB", 13, MUTED, 400, "middle")
s.text(
    wx + 150, wy + 258, "home · shop · product · bag · checkout · account", 12, "#93c5fd", 500, "middle", italic=True
)
s.arrow([(ex + ew, ey + 240), (446, ey + 240), (446, wy + 135), (wx + 106, wy + 135)])
s.label(446, wy + 108, "path /", INK, 13.5)

# note
nx, ny = 470, 580
s.add(
    f'<rect x="{nx}" y="{ny}" width="300" height="196" rx="12" fill="#0f1627" stroke="#2a3550" stroke-dasharray="5 5"/>'
)
s.add(f'<rect x="{nx}" y="{ny}" width="4" height="196" fill="{C["worker"]}"/>')
s.text(nx + 22, ny + 32, "The browser never calls the APIs.", 15, INK, 700)
for i, line in enumerate(
    [
        "Pages and server actions run in the web",
        "pod, which calls the services over the",
        "cluster network. Bag and session live in",
        "httpOnly cookies, so no token reaches",
        "page scripts. Only / is public.",
    ]
):
    s.text(nx + 22, ny + 62 + i * 23, line, 13.5, "#c3cbdb")

# services
sx, sw_, sh = 960, 335, 88
svc = [
    (
        "catalog",
        "CATALOG",
        "cube",
        "catalog",
        ":8080 · products, sizes, stock in KSh",
        "GET /api/catalog/*",
        "catalog_db",
    ),
    ("cart", "CART", "bag", "cart", ":8080 · bag, free delivery from KSh 10,000", "/api/cart/*", "cart_db"),
    ("orders", "ORDERS", "list", "orders", ":8080 · checkout, mock payment", "POST /api/orders", "orders_db"),
    ("worker", "ORDERS-WORKER", "relay", "orders-worker", "outbox relay · sends order.placed", None, None),
    ("users", "USERS", "people", "users", ":8080 · accounts, scrypt, signed tokens", "/api/users/*", "users_db"),
    ("notify", "NOTIFICATIONS", "bell", "notifications", ":8080 · confirmations · no DB", None, None),
]
ys = [150, 262, 374, 486, 598, 710]
bus_x = 805
s.badge(bus_x - 22, wy + 112, 2, "#2dd4bf")
for (key, chipname, ic, name, sub, _path, _db), y in zip(svc, ys, strict=True):
    col = C[key]
    s.card(sx, y, sw_, sh, col, 0.08, sw=2)
    s.chip(sx + 14, y + 12, chipname, col, None)
    icon(s, ic, sx + 46, y + 60, 30, INK)
    s.text(sx + 80, y + 60, name, 17, INK, 700)
    s.text(sx + 80, y + 79, sub, 12.5, MUTED)

# bus from web to services (server-side calls)
s.arrow([(wx + ww, wy + 135), (bus_x, wy + 135)], head=False)
s.add(f'<path d="M{bus_x},{ys[0] + 44} V{ys[4] + 44}" stroke="{LINE}" stroke-width="2.2" fill="none"/>')
for (key, _, _, _, _, path, _), y in zip(svc, ys, strict=True):
    if key in ("worker", "notify"):
        continue
    s.arrow([(bus_x, y + 44), (sx - 4, y + 44)])
    if path:
        s.label(bus_x + (sx - bus_x) / 2, y + 36, path, INK, 11.5, 600)

# databases
dbx = 1402
dbs = {"catalog": ys[0], "cart": ys[1], "orders": ys[2], "users": ys[4]}
names = {"catalog": "catalog_db", "cart": "cart_db", "orders": "orders_db", "users": "users_db"}

# event bus (drawn first so SQL arrows can cross over it)
evx = 1325
wy0 = ys[3] + 44
s.arrow([(sx + sw_, wy0), (evx, wy0), (evx, ys[0] + 66), (sx + sw_ + 4, ys[0] + 66)], color=C["worker"], dash=True)
s.arrow([(evx, ys[1] + 66), (sx + sw_ + 4, ys[1] + 66)], color=C["worker"], dash=True)
s.arrow([(evx, wy0), (evx, ys[5] + 44), (sx + sw_ + 4, ys[5] + 44)], color=C["worker"], dash=True)
s.text(evx + 16, ys[5] + 30, "order.placed", 14, C["worker"], 700)
s.text(evx + 16, ys[5] + 50, "catalog: stock down", 12, MUTED)
s.text(evx + 16, ys[5] + 66, "cart: bag closed", 12, MUTED)
s.text(evx + 16, ys[5] + 82, "notifications: confirmation", 12, MUTED)

for k, y in dbs.items():
    s.arrow([(sx + sw_, y + 30), (dbx - 34, y + 30)], color=C[k] if k != "orders" else C["orders"], gap=True)
    s.label(dbx - 70, y + 22, "SQL", INK, 11, 700)
    i_db(s, dbx, y + 30, 40, C["db"])
    s.text(dbx + 36, y + 28, names[k], 17, INK, 700)
    s.text(dbx + 36, y + 47, "own login, own database", 12, MUTED)
# worker reads orders_db outbox
s.arrow([(sx + sw_ - 30, ys[3]), (sx + sw_ - 30, ys[2] + sh + 2)], color=C["worker"], dash=True)
s.label(sx + sw_ - 42, ys[3] - 6, "reads outbox", C["worker"], 11, 600, bg=False, anchor="end")

# internal calls
s.arrow([(sx + 300, ys[1]), (sx + 300, ys[0] + sh + 2)], color=MUTED, dash=True)
s.label(sx + 288, ys[1] - 6, "quote price + stock", MUTED, 11, 600, bg=False, anchor="end")
s.arrow([(sx + 240, ys[2]), (sx + 240, ys[1] + sh + 2)], color=MUTED, dash=True)
s.label(sx + 228, ys[2] - 6, "read bag · re-quote", MUTED, 11, 600, bg=False, anchor="end")

# footer
s.add('<path d="M30,818 H1570" stroke="#1e2638" stroke-width="1"/>')
foot = [
    "catalog_db · cart_db · orders_db · users_db: separate PostgreSQL databases on one RDS instance; the db-init job creates one login each",
    "Settings: Secrets Manager elegance/<service> → External Secrets → <service>-secrets · order and event delivery is idempotent (inbox table)",
]
for i, f in enumerate(foot):
    s.text(40, 846 + i * 24, "•  " + f, 13, "#aab4c6")
s.badge(1196, 841, 1, "#60a5fa")
s.text(1214, 846, "shopper → CloudFront → ALB → web", 12.5, "#aab4c6")
s.badge(1196, 865, 2, "#2dd4bf")
s.text(1214, 870, "web → services (server-side)", 12.5, "#aab4c6")
s.add(f'<path d="M1440,841 h36" stroke="{LINE}" stroke-width="2"/>')
s.text(1482, 846, "request", 12.5, "#aab4c6")
s.add(f'<path d="M1440,865 h36" stroke="{C["worker"]}" stroke-width="2" stroke-dasharray="6 5"/>')
s.text(1482, 870, "event / internal", 12.5, "#aab4c6")

Path(__file__).with_name("services.svg").write_text(s.render())
