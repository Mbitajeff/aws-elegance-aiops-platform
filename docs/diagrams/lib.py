"""Tiny SVG toolkit for the Elegance diagrams (dark, glowing cards)."""

from html import escape
from typing import ClassVar

BG = "#0a0f1e"
INK = "#e8edf5"
MUTED = "#8b96ab"
LINE = "#cfd6e4"

C = {
    "edge": "#f5a524",
    "web": "#3b82f6",
    "catalog": "#22d3ee",
    "cart": "#ec4899",
    "orders": "#22c55e",
    "worker": "#2dd4bf",
    "users": "#a855f7",
    "notify": "#fb923c",
    "db": "#5b6cf0",
    "gold": "#e0b84a",
    "ci": "#3b82f6",
    "cd": "#fb923c",
    "aws": "#ec4899",
    "region": "#2dd4bf",
    "vpc": "#8b5cf6",
    "pub": "#a3c94a",
    "priv": "#2dd4bf",
    "eks": "#3b82f6",
    "grey": "#64748b",
}


class Svg:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.parts = []

    def add(self, s):
        self.parts.append(s)

    # ---------- primitives ----------
    def text(self, x, y, s, size=15, color=INK, weight=400, anchor="start", mono=False, italic=False, spacing=0):
        fam = "DejaVu Sans Mono, monospace" if mono else "Inter, sans-serif"
        st = f"font-family:{fam};font-size:{size}px;fill:{color};font-weight:{weight};"
        if italic:
            st += "font-style:italic;"
        if spacing:
            st += f"letter-spacing:{spacing}px;"
        self.add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" style="{st}">{escape(s)}</text>')

    def card(self, x, y, w, h, color, fill_alpha=0.10, glow=True, dash=False, r=14, sw=2.2):
        d = ' stroke-dasharray="7 6"' if dash else ""
        if glow:
            self.add(
                f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="none" '
                f'stroke="{color}" stroke-width="{sw + 3}" opacity="0.55" filter="url(#glow)"/>'
            )
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}" '
            f'fill-opacity="{fill_alpha}" stroke="{color}" stroke-width="{sw}"{d}/>'
        )

    def chip(self, x, y, label, color, icon=None):
        w = 24 + len(label) * 10.4 + (22 if icon else 0)
        self.add(
            f'<rect x="{x}" y="{y}" width="{w:.0f}" height="28" rx="7" fill="{BG}" '
            f'stroke="{color}" stroke-opacity="0.6" stroke-width="1.2"/>'
        )
        tx = x + 11
        if icon:
            ICONS[icon](self, x + 18, y + 14, 15, color)
            tx += 22
        self.text(tx, y + 19, label, 13.5, color, 700, spacing=1.6)

    def arrow(self, pts, color=LINE, dash=False, width=2.2, head=True, gap=False):
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        da = ' stroke-dasharray="7 6"' if dash else ""
        mk = f' marker-end="url(#ah-{color.strip("#")})"' if head else ""
        self.markers.add(color)
        if gap:  # dark halo so crossing lines read as "over"
            self.add(f'<path d="{d}" fill="none" stroke="{BG}" stroke-width="{width + 7}" stroke-linejoin="round"/>')
        self.add(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linejoin="round" stroke-linecap="round"{da}{mk}/>'
        )

    def label(self, x, y, s, color=INK, size=14, weight=600, bg=True, anchor="middle"):
        if bg:
            w = len(s) * size * 0.58 + 14
            bx = x - w / 2 if anchor == "middle" else x - 7
            self.add(f'<rect x="{bx:.0f}" y="{y - size - 3}" width="{w:.0f}" height="{size + 10}" rx="5" fill="{BG}"/>')
        self.text(x, y, s, size, color, weight, anchor)

    def badge(self, x, y, n, color):
        self.add(f'<circle cx="{x}" cy="{y}" r="12" fill="{color}"/>')
        self.text(x, y + 5, str(n), 14, BG, 800, "middle")

    markers: ClassVar[set] = set()

    def render(self):
        defs = [
            '<filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="7"/></filter>'
        ]
        for c in self.markers:
            cid = c.strip("#")
            defs.append(
                f'<marker id="ah-{cid}" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="9" '
                f'markerHeight="9" orient="auto-start-reverse"><path d="M1,1 L11,6 L1,11" '
                f'fill="none" stroke="{c}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></marker>'
            )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}"><defs>{"".join(defs)}</defs>'
            f'<rect width="100%" height="100%" fill="{BG}"/>{"".join(self.parts)}</svg>'
        )


# ---------- line icons (drawn, original) ----------
def _g(s, inner, color, sw=1.8):
    s.add(
        f'<g fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{inner}</g>'
    )


def i_person(s, x, y, k, c):
    _g(
        s,
        f'<circle cx="{x}" cy="{y - k * 0.35}" r="{k * 0.28}"/><path d="M{x - k * 0.55},{y + k * 0.55} '
        f'Q{x - k * 0.55},{y + k * 0.02} {x},{y + k * 0.02} Q{x + k * 0.55},{y + k * 0.02} {x + k * 0.55},{y + k * 0.55} Z"/>',
        c,
    )


def i_people(s, x, y, k, c):
    i_person(s, x - k * 0.28, y, k * 0.8, c)
    i_person(s, x + k * 0.38, y - k * 0.05, k * 0.65, c)


def i_globe(s, x, y, k, c):
    r = k * 0.5
    _g(
        s,
        f'<circle cx="{x}" cy="{y}" r="{r}"/><ellipse cx="{x}" cy="{y}" rx="{r * 0.45}" ry="{r}"/>'
        f'<path d="M{x - r},{y} H{x + r} M{x - r * 0.85},{y - r * 0.5} H{x + r * 0.85} M{x - r * 0.85},{y + r * 0.5} H{x + r * 0.85}"/>',
        c,
    )


def i_shield(s, x, y, k, c):
    _g(
        s,
        f'<path d="M{x},{y - k * 0.55} L{x + k * 0.45},{y - k * 0.35} V{y + k * 0.05} Q{x + k * 0.45},{y + k * 0.45} {x},{y + k * 0.6} '
        f'Q{x - k * 0.45},{y + k * 0.45} {x - k * 0.45},{y + k * 0.05} V{y - k * 0.35} Z"/>'
        f'<path d="M{x - k * 0.18},{y + k * 0.02} L{x - k * 0.03},{y + k * 0.17} L{x + k * 0.2},{y - k * 0.12}"/>',
        c,
    )


def i_lb(s, x, y, k, c):
    _g(
        s,
        f'<rect x="{x - k * 0.5}" y="{y - k * 0.4}" width="{k}" height="{k * 0.8}" rx="{k * 0.12}"/>'
        f'<circle cx="{x - k * 0.25}" cy="{y}" r="{k * 0.08}"/><path d="M{x - k * 0.17},{y} L{x + k * 0.3},{y - k * 0.22} '
        f'M{x - k * 0.17},{y} H{x + k * 0.3} M{x - k * 0.17},{y} L{x + k * 0.3},{y + k * 0.22}"/>',
        c,
    )


def i_monitor(s, x, y, k, c):
    _g(
        s,
        f'<rect x="{x - k * 0.55}" y="{y - k * 0.45}" width="{k * 1.1}" height="{k * 0.7}" rx="{k * 0.06}"/>'
        f'<path d="M{x},{y + k * 0.25} V{y + k * 0.45} M{x - k * 0.28},{y + k * 0.48} H{x + k * 0.28}"/>',
        c,
    )


def i_cube(s, x, y, k, c):
    r = k * 0.5
    _g(
        s,
        f'<path d="M{x},{y - r} L{x + r * 0.9},{y - r * 0.5} V{y + r * 0.5} L{x},{y + r} L{x - r * 0.9},{y + r * 0.5} V{y - r * 0.5} Z '
        f'M{x - r * 0.9},{y - r * 0.5} L{x},{y} L{x + r * 0.9},{y - r * 0.5} M{x},{y} V{y + r}"/>',
        c,
    )


def i_bag(s, x, y, k, c):
    _g(
        s,
        f'<path d="M{x - k * 0.45},{y - k * 0.2} H{x + k * 0.45} L{x + k * 0.38},{y + k * 0.55} H{x - k * 0.38} Z"/>'
        f'<path d="M{x - k * 0.2},{y - k * 0.2} V{y - k * 0.35} Q{x - k * 0.2},{y - k * 0.6} {x},{y - k * 0.6} Q{x + k * 0.2},{y - k * 0.6} {x + k * 0.2},{y - k * 0.35} V{y - k * 0.2}"/>',
        c,
    )


def i_list(s, x, y, k, c):
    inner = ""
    for dy in (-0.32, 0, 0.32):
        inner += f'<path d="M{x - k * 0.5},{y + dy * k} h{k * 0.08} M{x - k * 0.28},{y + dy * k} H{x + k * 0.5}"/>'
    _g(s, inner, c)


def i_relay(s, x, y, k, c):
    _g(
        s,
        f'<circle cx="{x - k * 0.38}" cy="{y}" r="{k * 0.13}"/><circle cx="{x + k * 0.38}" cy="{y - k * 0.32}" r="{k * 0.13}"/>'
        f'<circle cx="{x + k * 0.38}" cy="{y + k * 0.32}" r="{k * 0.13}"/><circle cx="{x + k * 0.38}" cy="{y}" r="{k * 0.13}"/>'
        f'<path d="M{x - k * 0.25},{y} H{x + k * 0.25} M{x - k * 0.27},{y - k * 0.06} L{x + k * 0.27},{y - k * 0.27} M{x - k * 0.27},{y + k * 0.06} L{x + k * 0.27},{y + k * 0.27}"/>',
        c,
    )


def i_bell(s, x, y, k, c):
    _g(
        s,
        f'<path d="M{x - k * 0.38},{y + k * 0.3} Q{x - k * 0.3},{y + k * 0.15} {x - k * 0.3},{y - k * 0.05} Q{x - k * 0.3},{y - k * 0.45} {x},{y - k * 0.45} '
        f'Q{x + k * 0.3},{y - k * 0.45} {x + k * 0.3},{y - k * 0.05} Q{x + k * 0.3},{y + k * 0.15} {x + k * 0.38},{y + k * 0.3} Z"/>'
        f'<path d="M{x - k * 0.1},{y + k * 0.42} Q{x},{y + k * 0.55} {x + k * 0.1},{y + k * 0.42}"/>',
        c,
    )


def i_db(s, x, y, k, c, filled=True):
    w, h = k * 0.9, k * 1.05
    if filled:
        s.add(
            f'<rect x="{x - k * 0.75}" y="{y - k * 0.75}" width="{k * 1.5}" height="{k * 1.5}" rx="{k * 0.28}" fill="{c}" '
            f'fill-opacity="0.9" stroke="{c}" stroke-width="1.5"/>'
        )
        c2 = "#ffffff"
    else:
        c2 = c
    rx, ry = w / 2, h * 0.16
    _g(
        s,
        f'<ellipse cx="{x}" cy="{y - h / 2 + ry}" rx="{rx}" ry="{ry}"/>'
        f'<path d="M{x - rx},{y - h / 2 + ry} V{y + h / 2 - ry} Q{x - rx},{y + h / 2} {x},{y + h / 2} Q{x + rx},{y + h / 2} {x + rx},{y + h / 2 - ry} V{y - h / 2 + ry}"/>'
        f'<path d="M{x - rx},{y - h / 2 + ry * 3.2} Q{x},{y - h / 2 + ry * 4.6} {x + rx},{y - h / 2 + ry * 3.2} M{x - rx},{y + ry * 0.6} Q{x},{y + ry * 2} {x + rx},{y + ry * 0.6}"/>',
        c2,
        1.7,
    )


def i_gear(s, x, y, k, c):
    inner = f'<circle cx="{x}" cy="{y}" r="{k * 0.18}"/><circle cx="{x}" cy="{y}" r="{k * 0.36}"/>'
    import math

    for a in range(0, 360, 45):
        r1, r2 = k * 0.36, k * 0.52
        ax, ay = math.cos(math.radians(a)), math.sin(math.radians(a))
        inner += f'<path d="M{x + ax * r1:.1f},{y + ay * r1:.1f} L{x + ax * r2:.1f},{y + ay * r2:.1f}"/>'
    _g(s, inner, c)


def i_key(s, x, y, k, c):
    _g(
        s,
        f'<circle cx="{x - k * 0.25}" cy="{y}" r="{k * 0.2}"/><path d="M{x - k * 0.05},{y} H{x + k * 0.5} M{x + k * 0.35},{y} V{y + k * 0.15} M{x + k * 0.5},{y} V{y + k * 0.18}"/>',
        c,
    )


def i_lock(s, x, y, k, c):
    _g(
        s,
        f'<rect x="{x - k * 0.35}" y="{y - k * 0.05}" width="{k * 0.7}" height="{k * 0.55}" rx="{k * 0.08}"/>'
        f'<path d="M{x - k * 0.2},{y - k * 0.05} V{y - k * 0.25} Q{x - k * 0.2},{y - k * 0.5} {x},{y - k * 0.5} Q{x + k * 0.2},{y - k * 0.5} {x + k * 0.2},{y - k * 0.25} V{y - k * 0.05}"/>',
        c,
    )


def i_branch(s, x, y, k, c):
    _g(
        s,
        f'<circle cx="{x - k * 0.25}" cy="{y - k * 0.38}" r="{k * 0.12}"/><circle cx="{x - k * 0.25}" cy="{y + k * 0.38}" r="{k * 0.12}"/>'
        f'<circle cx="{x + k * 0.28}" cy="{y - k * 0.15}" r="{k * 0.12}"/><path d="M{x - k * 0.25},{y - k * 0.26} V{y + k * 0.26} '
        f'M{x + k * 0.28},{y - k * 0.03} Q{x + k * 0.28},{y + k * 0.2} {x - k * 0.2},{y + k * 0.28}"/>',
        c,
    )


def i_sync(s, x, y, k, c):
    r = k * 0.4
    _g(
        s,
        f'<path d="M{x + r},{y - r * 0.2} A{r},{r} 0 1 0 {x + r * 0.55},{y + r * 0.7}"/><path d="M{x + r * 0.95},{y - r * 0.75} L{x + r},{y - r * 0.15} L{x + r * 0.4},{y - r * 0.2}"/>',
        c,
    )


def i_box(s, x, y, k, c):
    _g(
        s,
        f'<rect x="{x - k * 0.45}" y="{y - k * 0.4}" width="{k * 0.9}" height="{k * 0.8}" rx="{k * 0.1}"/>'
        f'<path d="M{x - k * 0.45},{y - k * 0.1} H{x + k * 0.45} M{x - k * 0.12},{y + k * 0.08} H{x + k * 0.12}"/>',
        c,
    )


def i_cloud(s, x, y, k, c):
    _g(
        s,
        f'<path d="M{x - k * 0.4},{y + k * 0.3} Q{x - k * 0.62},{y + k * 0.3} {x - k * 0.6},{y + k * 0.06} Q{x - k * 0.58},{y - k * 0.16} {x - k * 0.36},{y - k * 0.14} '
        f"Q{x - k * 0.3},{y - k * 0.45} {x},{y - k * 0.42} Q{x + k * 0.3},{y - k * 0.4} {x + k * 0.33},{y - k * 0.12} Q{x + k * 0.6},{y - k * 0.12} {x + k * 0.6},{y + k * 0.1} "
        f'Q{x + k * 0.6},{y + k * 0.3} {x + k * 0.38},{y + k * 0.3} Z"/>',
        c,
    )


def i_chip(s, x, y, k, c):
    inner = f'<rect x="{x - k * 0.32}" y="{y - k * 0.32}" width="{k * 0.64}" height="{k * 0.64}" rx="{k * 0.08}"/>'
    for t in (-0.15, 0.15):
        inner += (
            f'<path d="M{x + t * k},{y - k * 0.32} V{y - k * 0.48} M{x + t * k},{y + k * 0.32} V{y + k * 0.48} '
            f'M{x - k * 0.32},{y + t * k} H{x - k * 0.48} M{x + k * 0.32},{y + t * k} H{x + k * 0.48}"/>'
        )
    _g(s, inner, c)


def i_chart(s, x, y, k, c):
    _g(
        s,
        f'<path d="M{x - k * 0.45},{y - k * 0.45} V{y + k * 0.45} H{x + k * 0.45}"/><path d="M{x - k * 0.3},{y + k * 0.15} L{x - k * 0.05},{y - k * 0.1} L{x + k * 0.12},{y + k * 0.05} L{x + k * 0.4},{y - k * 0.3}"/>',
        c,
    )


ICONS = {
    "person": i_person,
    "people": i_people,
    "globe": i_globe,
    "shield": i_shield,
    "lb": i_lb,
    "monitor": i_monitor,
    "cube": i_cube,
    "bag": i_bag,
    "list": i_list,
    "relay": i_relay,
    "bell": i_bell,
    "gear": i_gear,
    "key": i_key,
    "lock": i_lock,
    "branch": i_branch,
    "sync": i_sync,
    "box": i_box,
    "cloud": i_cloud,
    "chip": i_chip,
    "chart": i_chart,
    "db": i_db,
}


def icon(s, name, x, y, k, c):
    ICONS[name](s, x, y, k, c)
