from pathlib import Path

from lib import INK, LINE, MUTED, C, Svg, i_db, icon

W, H = 1600, 1000
s = Svg(W, H)


def tile(x, y, w, h, ic, title, sub=None, col=INK, border="#2b3550", fill="#111a2e", dash=False, tsize=14):
    d = ' stroke-dasharray="6 5"' if dash else ""
    s.add(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{border}" stroke-width="1.3"{d}/>'
    )
    if ic:
        icon(s, ic, x + 20, y + h / 2, 22, col)
        tx = x + 40
    else:
        tx = x + 12
    if sub:
        s.text(tx, y + h / 2 - 2, title, tsize, INK, 600)
        s.text(tx, y + h / 2 + 15, sub, 11, MUTED)
    else:
        s.text(tx, y + h / 2 + 5, title, tsize, INK, 600)


def node(x, y, ic, title, sub=None, col=INK, k=38, tsize=14.5):
    icon(s, ic, x, y, k, col)
    s.text(x, y + k * 0.5 + 22, title, tsize, INK, 600, "middle")
    if sub:
        s.text(x, y + k * 0.5 + 39, sub, 11.5, MUTED, 400, "middle")


def group(x, y, w, h, color, title, ic=None, dash=False, fill=0.05, glow=False):
    s.card(x, y, w, h, color, fill, glow=glow, dash=dash, r=12, sw=1.8)
    tx = x + 14
    if ic:
        s.add(f'<rect x="{x + 10}" y="{y + 10}" width="24" height="24" rx="5" fill="{color}" fill-opacity="0.18"/>')
        icon(s, ic, x + 22, y + 22, 16, color)
        tx = x + 42
    s.text(tx, y + 28, title, 14.5, color, 700)


# ---------------- title ----------------
s.text(40, 62, "ELEGANCE", 34, INK, 800, spacing=2)
s.text(40, 92, "AI-OPERATED", 16, "#9fb0c8", 700, spacing=3)
s.text(40, 114, "PLATFORM ON AWS", 16, "#9fb0c8", 700, spacing=3)

# ---------------- CI lane ----------------
group(300, 24, 920, 140, C["ci"], "Continuous Integration (GitHub Actions)", glow=True, fill=0.06)
ci = [
    (360, "branch", "GitHub", "push to main"),
    (500, "gear", "Test + lint", "~120 tests, kind e2e"),
    (640, "chart", "Detect changes", "paths filter"),
    (780, "box", "Build + Trivy", "fail on HIGH"),
    (930, "lock", "Push + sign", "OIDC · cosign · SBOM"),
    (1100, "sync", "Deploy PR", "image tags"),
]
for i, (x, ic, t, sub) in enumerate(ci):
    node(x, 90, ic, t, sub, "#93c5fd", 34, 13.5)
    if i:
        s.arrow([(ci[i - 1][0] + 34, 90), (x - 30, 90)])
group(1240, 24, 330, 140, C["cd"], "Continuous Delivery (GitOps)", glow=True, fill=0.06)
node(1405, 90, "sync", "Argo CD", "syncs main · self-heals", "#fdba74", 36, 14)
s.arrow([(1134, 90), (1364, 90)], color=C["cd"], dash=True)
s.label(1250, 84, "merge = deploy", "#fdba74", 11.5, 600)

# ---------------- left: people + operator ----------------
node(92, 255, "person", "Operator", "WSL2 · aws login", INK, 40)
node(92, 400, "cube", "Terraform", "make up / down", "#c4b5fd", 38)
s.arrow([(92, 300), (92, 372)])
node(92, 820, "people", "Shoppers", "Kenya · phones", INK, 42)
s.arrow([(130, 240), (276, 240), (276, 96), (300, 96)], color=LINE, dash=True)
s.label(276, 150, "git push", MUTED, 11.5, 600)

# ---------------- AWS account + region ----------------
group(190, 190, 1390, 800, C["aws"], "AWS account", "lock")
group(206, 236, 1360, 740, C["region"], "us-east-1 (N. Virginia)", "globe", dash=True, fill=0.02)

# regional services column
col_x = 222
tile(col_x, 286, 196, 52, "box", "Amazon ECR", "signed · SBOM · S3 endpoint", "#fb923c")
tile(col_x, 348, 196, 52, "db", "S3 tfstate + KMS", "versioned · lockfile", "#86efac")
tile(col_x, 410, 196, 52, "key", "Secrets Manager", "elegance/* · data key", "#f472b6")
tile(col_x, 472, 196, 52, "list", "SQS + EventBridge", "Spot interruptions", "#f472b6")
tile(col_x, 534, 196, 52, "shield", "IAM · GitHub OIDC", "immutable subject", "#f87171")
tile(col_x, 596, 196, 52, "bell", "Budget + SNS", "25 USD · 21:00 EAT email", "#fde68a")
s.arrow([(128, 388), (col_x - 4, 374)], color="#c4b5fd")
s.label(168, 372, "state", "#c4b5fd", 11, 600, bg=False)
s.arrow([(128, 430), (186, 430)], color="#c4b5fd", dash=True)
s.label(160, 420, "provisions", "#c4b5fd", 11, 600, bg=False)

# edge (global) column inside account, left of VPC
tile(col_x, 760, 196, 60, "cloud", "CloudFront", "Nairobi edge · HTTP/3", "#93c5fd")
tile(col_x, 830, 196, 52, "shield", "AWS WAF", "managed rules · rate limit", "#f87171")
s.arrow([(140, 830), (col_x - 4, 790)])
s.label(166, 798, "HTTPS", INK, 11.5, 700, bg=False)

# ---------------- VPC ----------------
vx, vy, vw, vh = 444, 286, 830, 676
group(vx, vy, vw, vh, C["vpc"], "VPC 10.40.0.0/16 · 3 Availability Zones", "lock", fill=0.04)

# public subnets
group(462, 330, 150, 610, C["pub"], "Public subnets x3", None, fill=0.04)
node(537, 420, "lb", "ALB", "CloudFront only", INK, 36, 14)
node(537, 560, "relay", "NAT gateway", "one, to save cost", INK, 34, 14)
node(537, 700, "globe", "Internet gw", None, INK, 34, 14)
s.arrow([(col_x + 196, 790), (476, 790), (476, 420), (512, 420)], color=LINE, gap=True)
s.label(482, 770, "origin", MUTED, 11, 600, bg=False, anchor="start")

# private subnets + EKS
group(628, 330, 630, 470, C["priv"], "Private subnets x3", None, fill=0.03)
group(642, 366, 602, 420, C["eks"], "Amazon EKS 1.36", "gear", glow=True, fill=0.05)
tile(656, 408, 190, 40, "box", "Managed node group", None, INK, tsize=12.5)
tile(856, 408, 190, 40, "cube", "Karpenter NodePool", None, INK, tsize=12.5)
tile(1056, 408, 174, 40, "shield", "Pod Security", None, INK, tsize=12.5)

# namespace elegance
s.add('<rect x="656" y="460" width="330" height="190" rx="9" fill="#0d1526" stroke="#3a4a6c"/>')
s.text(668, 482, "elegance", 13.5, INK, 700)
svcs = [
    ("web", C["web"]),
    ("catalog", C["catalog"]),
    ("cart", C["cart"]),
    ("orders", C["orders"]),
    ("orders-worker", C["worker"]),
    ("users", C["users"]),
    ("notifications", C["notify"]),
]
for i, (n, c) in enumerate(svcs):
    cx = 668 + (i % 2) * 156
    cy = 494 + (i // 2) * 38
    s.add(f'<rect x="{cx}" y="{cy}" width="148" height="30" rx="6" fill="#111a2e" stroke="{c}" stroke-opacity="0.7"/>')
    s.add(f'<circle cx="{cx + 14}" cy="{cy + 15}" r="5" fill="{c}"/>')
    s.text(cx + 26, cy + 20, n, 12.5, INK, 500)

# argocd + kyverno
s.add('<rect x="998" y="460" width="232" height="86" rx="9" fill="#1d1410" stroke="#fb923c" stroke-opacity="0.7"/>')
icon(s, "sync", 1030, 503, 30, "#fdba74")
s.text(1056, 498, "argocd", 13.5, INK, 700)
s.text(1056, 516, "Application elegance", 11.5, MUTED)
s.add('<rect x="998" y="556" width="232" height="94" rx="9" fill="#14102a" stroke="#a855f7" stroke-opacity="0.7"/>')
icon(s, "shield", 1030, 603, 30, "#d8b4fe")
s.text(1056, 598, "kyverno", 13.5, INK, 700)
s.text(1056, 616, "signed images only", 11.5, MUTED)

# platform controllers
s.add('<rect x="656" y="662" width="574" height="112" rx="9" fill="#0d1526" stroke="#3a4a6c"/>')
s.text(668, 684, "platform controllers · Pod Identity", 13, INK, 700)
for i, (ic, n) in enumerate(
    [
        ("key", "External Secrets ← Secrets Manager"),
        ("lb", "AWS Load Balancer Controller"),
        ("cube", "Karpenter ← SQS interruptions"),
        ("chart", "metrics-server"),
    ]
):
    cx = 668 + (i % 2) * 300
    cy = 712 + (i // 2) * 30
    icon(s, ic, cx + 9, cy - 4, 15, "#93c5fd")
    s.text(cx + 24, cy + 1, n, 12.5, "#d5dceb")

# database subnets + RDS
group(628, 812, 630, 128, "#5b6cf0", "Database subnets x3 (no internet route)", None, fill=0.04)
i_db(s, 700, 888, 40, C["db"])
s.text(740, 882, "RDS PostgreSQL 17", 15, INK, 700)
s.text(740, 902, "catalog_db · cart_db · orders_db · users_db", 12, MUTED)
s.text(1240, 902, "KMS · backups 03:00 EAT", 12, MUTED, anchor="end")
s.arrow([(944, 650), (944, 862)], color=LINE, gap=True)
s.label(952, 870, "SQL · TLS", INK, 11, 700, anchor="start", bg=False)

# ingress / flows into cluster
s.arrow([(562, 420), (596, 420), (596, 509), (664, 509)], color=LINE, gap=True)
s.label(596, 494, "Ingress", INK, 11, 700)
s.arrow([(1405, 153), (1405, 178), (1237, 178), (1237, 503), (1234, 503)], color=C["cd"], dash=True, gap=True)
s.label(1320, 172, "runs in EKS", "#fdba74", 11.5, 600)
s.arrow([(930, 152), (930, 178), (432, 178), (432, 300), (422, 300)], color="#93c5fd", dash=True, gap=True)
s.label(680, 172, "docker push", "#93c5fd", 11.5, 600)
s.arrow([(col_x + 196, 326), (442, 326)], color="#fb923c", dash=True)
s.arrow([(col_x + 196, 436), (442, 436)], color="#f472b6", dash=True)
s.arrow([(col_x + 196, 498), (442, 498)], color="#f472b6", dash=True)

# ---------------- right column: observability, Vazi ----------------
rx = 1290
group(rx, 286, 262, 214, "#64748b", "Observability · Phase 4", "chart", dash=True, fill=0.03)
for i, (n, sub) in enumerate(
    [
        ("Prometheus", "metrics · SLOs"),
        ("Grafana", "dashboards"),
        ("Jaeger", "traces (OTLP)"),
        ("CloudWatch Logs", "Fluent Bit"),
    ]
):
    s.text(rx + 20, 340 + i * 40, n, 13.5, INK, 600)
    s.text(rx + 20, 356 + i * 40, sub, 11, MUTED)
s.arrow([(1244, 520), (rx - 4, 420)], color="#64748b", dash=True)
s.label(1266, 492, "scrape", MUTED, 11, 600, bg=False)

group(rx, 520, 262, 300, "#2dd4bf", "Vazi AIOps · Phase 5", "chip", dash=True, fill=0.03)
for i, (n, sub) in enumerate(
    [
        ("Vazi UI", "engineer asks in chat"),
        ("AgentCore harness", "reasons with the model"),
        ("Bedrock model", "same Region"),
        ("AgentCore gateway", "MCP tools"),
        ("Tool Lambdas", "logs · metrics · health"),
        ("propose_fix", "opens a pull request"),
    ]
):
    s.text(rx + 20, 574 + i * 40, n, 13.5, INK, 600)
    s.text(rx + 20, 590 + i * 40, sub, 11, MUTED)
s.arrow([(rx - 4, 680), (1244, 640)], color="#2dd4bf", dash=True)
s.label(1266, 690, "read-only", "#5eead4", 11, 600, bg=False)

group(rx, 840, 262, 100, "#e0b84a", "Guardrails", "bell", fill=0.06)
s.text(rx + 20, 892, "budget alerts 50 / 80 / 100%", 12.5, INK)
s.text(rx + 20, 914, "21:00 EAT 'still running' email", 12.5, INK)

Path(__file__).with_name("platform.svg").write_text(s.render())
