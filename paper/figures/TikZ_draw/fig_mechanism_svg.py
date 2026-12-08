"""Mechanism figure (fig:mechanism): delay-quantized fault cone, recovery by alarm time,
and the history each recovery reads. Writes an editable SVG and a PDF export.

Measured values are read from paper/figures/data/snn_cone/data/window_latency.csv
(4M neurons, d = 15, W = 8d; median over 32 faults).

    python3 paper/figures/TikZ_draw/fig_mechanism_svg.py
"""
import csv, html, re, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / 'figures/data/snn_cone/data/window_latency.csv'
SVG_OUT = HERE / 'svg_output/fig_mechanism.svg'
PDF_OUT = ROOT / 'figures/data/snn_cone/exports/fig_mechanism_v2.pdf'

SANS = 'Arial, Liberation Sans, Helvetica, sans-serif'
SERIF = 'Times New Roman, Liberation Serif, Times, serif'
INK = '#1b2633'
MUTED = '#4f5d6b'
FRAME = '#8fb3d6'
BLUE_BG, BLUE, BLUE_D, BLUE_E = '#eef5fc', '#d6e7f8', '#2f6db3', '#7aa6d6'
ORANGE_BG, ORANGE, ORANGE_D = '#fdf1e3', '#f8d2a6', '#e07b1f'
RED, RED_L = '#d9453a', '#f4b4ad'
GREEN, GREEN_L = '#3f9a52', '#cfe8d3'
GREY_BG, GREY, GREY_D = '#f3f4f6', '#d5d9de', '#6b7480'

W_CANVAS, H_CANVAS = 1320, 600

# ---------------------------------------------------------------- text markup
def _math(s, size, out, sub=False):
    i = 0
    while i < len(s):
        ch = s[i]
        if ch in '_^':
            if s[i + 1] == '{':
                j = s.index('}', i)
                grp, i = s[i + 2:j], j + 1
            else:
                grp, i = s[i + 1], i + 2
            sh = 0.30 if ch == '_' else -0.38
            seg = []
            _math(grp, size * 0.72, seg, sub=True)
            seg[0]['dy'] = sh * size
            out.extend(seg)
            out.append({'t': '', 'size': size, 'dy': -sh * size, 'family': SERIF, 'reset': True})
            continue
        m = re.match(r'[A-Za-z]+', s[i:])
        if m:
            w = m.group(0)
            upright = (sub and len(w) > 1) or w in ('min', 'max')
            out.append({'t': w, 'size': size, 'family': SERIF, 'italic': not upright})
            i += len(w)
            continue
        if ch in 'τ':
            out.append({'t': ch, 'size': size, 'family': SERIF, 'italic': True})
        else:
            out.append({'t': ch.replace('-', '−'), 'size': size, 'family': SERIF})
        i += 1


def parse(s, size, bold=False):
    out = []
    for k, part in enumerate(s.split('$')):
        if not part:
            continue
        if k % 2:
            _math(part, size * 1.08, out)
        else:
            out.append({'t': part, 'size': size, 'family': SANS, 'bold': bold})
    return out


def merge(segs):
    out, pend = [], 0.0
    for seg in segs:
        if seg.get('reset'):
            pend += seg['dy']
            continue
        if pend:
            seg = dict(seg, dy=seg.get('dy', 0) + pend)
            pend = 0.0
        out.append(seg)
    return out


def width(s, size):
    """Rough rendered width; used only for box fitting checks."""
    return sum(len(seg['t']) * seg['size'] * 0.52 for seg in parse(s, size))


class SVG:
    def __init__(self):
        self.el = []

    def add(self, s):
        self.el.append(s)

    def g(self, gid):
        self.add(f'<g id="{gid}">')

    def end(self):
        self.add('</g>')

    def rect(self, x, y, w, h, fill='#ffffff', stroke=FRAME, sw=1.2, rx=6, dash=None, op=1):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        o = f' fill-opacity="{op}"' if op != 1 else ''
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                 f'fill="{fill}"{o} stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def line(self, x1, y1, x2, y2, c=INK, sw=1.4, dash=None, end=None, start=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        me = f' marker-end="url(#{end})"' if end else ''
        ms = f' marker-start="url(#{start})"' if start else ''
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" '
                 f'stroke-width="{sw}"{d}{me}{ms}/>')

    def path(self, d, c=INK, sw=1.4, fill='none', dash=None, end=None, op=1):
        da = f' stroke-dasharray="{dash}"' if dash else ''
        me = f' marker-end="url(#{end})"' if end else ''
        o = f' fill-opacity="{op}"' if op != 1 else ''
        self.add(f'<path d="{d}" stroke="{c}" stroke-width="{sw}" fill="{fill}"{o}{da}{me}/>')

    def circle(self, x, y, r, fill, stroke=BLUE_D, sw=1.1):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def ellipse(self, x, y, rx, ry, fill, stroke, sw=1.0, dash=None, op=1):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" fill-opacity="{op}" '
                 f'stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def text(self, x, y, s, size=17, anchor='middle', c=INK, bold=False, rot=None):
        spans = []
        for seg in merge(parse(s, size, bold)):
            a = f'font-family="{seg["family"]}" font-size="{seg["size"]:.1f}"'
            if seg.get('italic'):
                a += ' font-style="italic"'
            if seg.get('bold'):
                a += ' font-weight="bold"'
            if seg.get('dy'):
                a += f' dy="{seg["dy"]:.1f}"'
            spans.append(f'<tspan {a}>{html.escape(seg["t"])}</tspan>')
        tr = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot else ''
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" fill="{c}" xml:space="preserve"{tr}>'
                 f'{"".join(spans)}</text>')

    def lines(self, x, y, rows, size=17, gap=None, **kw):
        gap = gap or size * 1.22
        for k, r in enumerate(rows):
            self.text(x, y + k * gap, r, size, **kw)

    def save(self, path):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" viewBox="0 0 {W_CANVAS} {H_CANVAS}" '
                f'width="{W_CANVAS}" height="{H_CANVAS}">\n<defs>\n')
        for mid, col in [('ar', INK), ('ar_o', ORANGE_D), ('ar_b', BLUE_D), ('ar_g', GREY_D), ('ar_m', MUTED)]:
            head += (f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" '
                     f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{col}"/></marker>\n')
        head += '</defs>\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(head + '\n'.join(self.el) + '\n</svg>\n', encoding='utf-8')


# ---------------------------------------------------------------- data
def measured():
    rows = {int(r['L_tiles']): r for r in csv.DictReader(open(DATA))
            if r['net'] == '4194304' and r['dmin'] == '15'}
    def k(n):
        n = float(n)
        return f'{n / 1e6:.1f}M' if n >= 1e6 else (f'{n / 1e3:.1f}k' if n >= 1e4 / 2 and n < 1e4 else
                                                    (f'{n / 1e3:.0f}k' if n >= 1e3 else f'{n:.0f}'))
    def x(r):
        v = float(r)
        return f'{v:.0f}×' if v >= 10 else f'{v:.1f}×'
    return {L: (k(r['active_median']), x(r['ratio']), float(r['ratio'])) for L, r in rows.items()}


# ---------------------------------------------------------------- small networks
NET = {  # node: (dx, dy) around the faulty neuron at (0, 0)
    'f': (0, 0), 'a': (-38, -34), 'b': (40, -30), 'c': (36, 32), 'd': (-40, 30),
    'e': (-82, -6), 'g': (82, 2), 'h': (2, -64), 'k': (-6, 62), 'm': (70, -56), 'n': (-74, 50),
}
NET_E = [('f', 'a'), ('f', 'b'), ('f', 'c'), ('a', 'e'), ('b', 'm'), ('c', 'g'), ('d', 'f'),
         ('d', 'n'), ('a', 'h'), ('c', 'k'), ('h', 'b')]


def edge(svg, x1, y1, x2, y2, r=7.5, c=INK, sw=1.0, dash=None):
    dx, dy = x2 - x1, y2 - y1
    L = (dx * dx + dy * dy) ** .5
    ux, uy = dx / L, dy / L
    svg.line(x1 + ux * r, y1 + uy * r, x2 - ux * (r + 1.5), y2 - uy * (r + 1.5), c=c, sw=sw, dash=dash, end='ar')


def mini_net(svg, cx, cy, mode, gid, sc=0.86):
    svg.g(gid)
    svg.add(f'<g transform="translate({cx:.1f} {cy:.1f}) scale({sc})">')
    cx = cy = 0
    cone = {'f', 'a', 'b', 'c', 'h', 'm', 'g', 'e', 'k'} if mode == 'cone' else {'f'}
    if mode == 'cone':
        svg.path(f'M{cx - 92},{cy - 8} C{cx - 96},{cy - 76} {cx + 70},{cy - 92} {cx + 92},{cy - 40} '
                 f'C{cx + 108},{cy + 2} {cx + 54},{cy + 74} {cx + 4},{cy + 74} '
                 f'C{cx - 40},{cy + 74} {cx - 30},{cy + 20} {cx - 92},{cy - 8} Z',
                 c=ORANGE_D, sw=1.2, fill=ORANGE, dash='4,3', op=0.45)
    if mode == 'replay':
        svg.rect(cx - 100, cy - 80, 200, 156, fill=GREY, stroke=GREY_D, sw=1.0, rx=10, dash='4,3', op=0.6)
    for u, v in NET_E:
        (x1, y1), (x2, y2) = NET[u], NET[v]
        edge(svg, cx + x1, cy + y1, cx + x2, cy + y2)
    for n, (dx, dy) in NET.items():
        if n == 'f':
            fill, st = RED, '#8f1d16'
        elif mode == 'replay':
            fill, st = '#b9c2cc', GREY_D
        elif n in cone:
            fill, st = '#fbe0bf', ORANGE_D
        else:
            fill, st = '#ffffff', GREY_D
        svg.circle(cx + dx, cy + dy, 9 if n == 'f' else 7.5, fill, st)
    svg.text(cx - 2, cy + 26, '$i_f$', 17, c='#8f1d16')
    svg.text(cx - 100, cy + 4, '…', 17, c=MUTED)
    svg.text(cx + 102, cy + 8, '…', 17, c=MUTED)
    svg.end()
    svg.end()


# ---------------------------------------------------------------- panel (a)
def panel_a(svg, M):
    svg.g('panel_a')
    svg.text(8, 28, '(a) Delay-quantized fault cone', 26, anchor='start', bold=True)
    svg.rect(6, 42, 746, 552, fill='#ffffff', stroke=FRAME, sw=1.3, rx=8, dash='6,4')

    X0, TW = 150, 64            # x(c), pixels per tile (T = d)
    def X(k):
        return X0 + TW * k
    tf = 0.42                   # fault offset inside its tile, in tiles
    XF = X(tf)
    rows = [('source $i_f$', 192, RED_L, RED, 0), ('1 hop', 238, '#f9d3a8', ORANGE_D, 1),
            ('2 hops', 284, '#cfe1f6', BLUE_E, 2), ('≥ 3 hops', 330, GREEN_L, GREEN, 3)]
    XEND = X(8.7)

    svg.g('fault_tile')
    svg.rect(X(0), 170, TW, 182, fill=ORANGE_BG, stroke='none', sw=0, rx=0)
    svg.text(X(1) - 6, 165, 'fault’s tile', 16, anchor='end', c=ORANGE_D)
    svg.end()

    svg.g('retention_window')
    svg.text(X(4), 70, 'Retention window $W = 8d$ (queue + snapshots)', 19, c=BLUE_D, bold=True)
    svg.line(X(0), 82, X(8), 82, c=BLUE_D, sw=1.5, end='ar_b', start='ar_b')
    for k in (0, 8):
        svg.line(X(k), 76, X(k), 352, c=BLUE_D, sw=0.9, dash='5,4')
    svg.end()

    svg.g('rows')
    for k in range(1, 9):
        svg.line(X(k), 176, X(k), 352, c='#c9d3dd', sw=0.7, dash='3,3')
    for label, y, fill, stroke, h in rows:
        svg.rect(X0 - 4, y - 17, XEND - X0 + 4, 34, fill='#f6f8fa', stroke='none', sw=0, rx=2)
        svg.text(X0 - 12, y + 6, label, 19, anchor='end')
        x1 = X(tf + h)
        svg.rect(x1, y - 14, XEND - x1, 28, fill=fill, stroke=stroke, sw=1.1, rx=2)
        xx = x1 + TW / 3
        while xx < XEND - 2:
            svg.line(xx, y - 14, xx, y + 14, c=stroke, sw=0.45)
            xx += TW / 3
        svg.text(XEND + 14, y + 6, '…', 19, c=MUTED)
        if h:
            svg.line(XF, y + 2, x1 - 1, y + 2, c=MUTED, sw=0.9, end='ar_m', start='ar_m')
            svg.text((XF + x1) / 2, y - 4, f'${h if h > 1 else ""}d_{{min}}$', 16, c=MUTED)
    svg.end()

    svg.g('alarms')
    for k, name, cond, col, mk, bg in [(1, 'Alarm A', 'in tile', ORANGE_D, 'ar_o', ORANGE_BG),
                                       (4, 'Alarm B', 'within $W$', BLUE_D, 'ar_b', BLUE_BG)]:
        svg.rect(X(k) - 48, 98, 96, 46, fill=bg, stroke=col, sw=1.3, rx=5)
        svg.text(X(k), 118, name, 18, c=col, bold=True)
        svg.text(X(k), 137, f'({cond})', 16, c=col)
        svg.line(X(k), 144, X(k), 356, c=col, sw=1.8, dash='6,3', end=mk)
    svg.end()

    svg.g('time_axis')
    svg.line(X0 - 8, 360, XEND + 26, 360, c=INK, sw=1.3, end='ar')
    labels = ['$c$', '$c+d$'] + [f'$c+{k}d$' for k in range(2, 9)]
    for k, lab in enumerate(labels):
        svg.line(X(k), 356, X(k), 364, c=INK, sw=1.1)
        svg.text(X(k), 383, lab, 17)
    svg.add(f'<path d="M{XF - 6},370 L{XF + 6},370 L{XF},361 Z" fill="{RED}"/>')
    svg.text(XF + 2, 402, '$t_f$', 18, c=RED)
    svg.text(XEND + 26, 383, 'time', 17, c=MUTED, anchor='end')
    svg.end()

    svg.g('measured_4M')
    svg.rect(16, 414, 726, 82, fill='#fbfcfd', stroke='#d7dee6', sw=0.8, rx=5)
    svg.text(26, 434, 'Measured at 4M neurons, $d$ = 15: alarm at the end of each tile (median, 32 faults)',
             16, anchor='start', c=MUTED)
    svg.text(X0 - 12, 460, 'recomputed', 17, anchor='end', c=MUTED)
    svg.text(X0 - 12, 486, 'vs. replay', 17, anchor='end', c=MUTED)
    for L, (n, r, v) in sorted(M.items()):
        if L > 8:
            continue
        svg.text(X(L), 460, n, 17)
        fill, st = (ORANGE_BG, ORANGE_D) if L == 1 else ((BLUE_BG, BLUE_E) if v >= 1 else (GREY_BG, GREY_D))
        pw = width(r, 16) + 12
        svg.rect(X(L) - pw / 2, 470, pw, 22, fill=fill, stroke=st, sw=0.8, rx=11)
        svg.text(X(L), 486, r, 16, bold=True)
    svg.end()

    # path delay, not hop count
    svg.g('path_delay')
    y = 548
    pts = [(46, RED, '#8f1d16', '$i_f$'), (176, '#fbe0bf', ORANGE_D, ''), (306, '#d6e7f8', BLUE_D, '$j$')]
    for k, (x, f, st, lab) in enumerate(pts):
        svg.circle(x, y, 11 if k == 0 else 9, f, st, 1.3)
        if lab:
            svg.text(x, y + 32, lab, 18, c=st)
    for (xa, _, _, _), (xb, _, _, _), lab in [(pts[0], pts[1], '$d_1$'), (pts[1], pts[2], '$d_2$')]:
        edge(svg, xa, y, xb, y, r=11, sw=1.3)
        svg.text((xa + xb) / 2, y - 10, lab, 17)
    svg.rect(372, 516, 370, 66, fill=BLUE_BG, stroke=BLUE_E, sw=1.0, rx=6)
    svg.lines(557, 542, ['$j$ cannot diverge before $t_f + d_1 + d_2$:', 'path delay, not hop count (Prop. 1)'],
              17, gap=22)
    svg.end()
    svg.end()


# ---------------------------------------------------------------- panel (b)
def case_card(svg, y, h, title, cond, col, bg, steps, work, mode, gid):
    x, w = 806, 508
    svg.g(gid)
    svg.rect(x, y, w, h, fill=bg, stroke=col, sw=1.4, rx=8, dash='6,3')
    svg.text(x + 14, y + 28, title, 20, anchor='start', bold=True)
    svg.text(x + w - 14, y + 28, cond, 18, anchor='end', c=MUTED)
    mini_net(svg, x + 100, y + 104, mode, gid + '_net', sc=0.72)
    sx, sw_ = x + 198, w - 210
    for k, rows in enumerate(steps):
        yy = y + 44 + k * 52
        svg.rect(sx, yy, sw_, 44, fill='#ffffff', stroke=BLUE_E, sw=0.9, rx=5)
        svg.lines(sx + sw_ / 2, yy + (17 if len(rows) > 1 else 28), rows, 17, gap=20)
    svg.text(sx + sw_ / 2, y + h - 18, work, 17, bold=True)
    svg.end()


def panel_b(svg, M):
    svg.g('panel_b')
    svg.text(806, 28, '(b) Recovery by alarm time', 26, anchor='start', bold=True)
    case_card(svg, 42, 178, 'In-tile repair', '$a ≤ c+d$', ORANGE_D, ORANGE_BG,
              [['Re-run $i_f$ from its snapshot', 'over its retained arrivals'], ['Patch in-flight slots by $±w_e$']],
              'one neuron · 0.016–0.021 ms', 'tile', 'case1_in_tile')
    case_card(svg, 230, 178, 'Cone repair', '$c+d < a ≤ c+W$', BLUE_D, BLUE_BG,
              [['Recompute the neurons', 'that corrections reach'], ['Write corrected history back']],
              'the reached cone', 'cone', 'case2_cone')
    case_card(svg, 418, 176, 'Replay', 'any $a ≤ c+W$', GREY_D, GREY_BG,
              [['Restore snapshot $x(c)$'], ['Re-run all $N$ neurons to $a$']],
              'whole network · wins for large cones', 'replay', 'case3_replay')
    svg.end()
    svg.g('routing')
    svg.path('M752,130 L800,130', c=ORANGE_D, sw=2.0, end='ar_o')
    svg.path('M752,318 L800,318', c=BLUE_D, sw=2.0, end='ar_b')
    svg.path('M776,318 L776,506 L800,506', c=GREY_D, sw=1.6, dash='5,3', end='ar_g')
    svg.end()


def main():
    M = measured()
    svg = SVG()
    panel_a(svg, M)
    panel_b(svg, M)
    svg.save(SVG_OUT)
    subprocess.run(['rsvg-convert', '-f', 'pdf', '-o', str(PDF_OUT), str(SVG_OUT)], check=True)
    print(SVG_OUT, PDF_OUT)


if __name__ == '__main__':
    main()
