"""Pipeline figure (fig:pipeline): the history a GPU SNN simulator keeps on its normal path, and how
verification locates the faulty neuron from it. Recovery itself is drawn in fig:mechanism.

Real S1 data (snapshots, zoom, rasters, verification counts) come from
paper/figures/data/snn_pipeline/data/, written by ../data/snn_pipeline/source/prepare_data.py.

    python3 paper/figures/TikZ_draw/fig_pipeline_svg.py
"""
import base64, json, subprocess
from pathlib import Path

import fig_mechanism_svg as fm
from fig_mechanism_svg import (SVG, edge, INK, MUTED, FRAME, BLUE_BG, BLUE_D, BLUE_E, ORANGE_BG, ORANGE_D,
                               RED, GREY_D)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / 'figures/data/snn_pipeline/data'
SVG_OUT = HERE / 'svg_output/fig_pipeline.svg'
PDF_OUT = ROOT / 'figures/data/snn_pipeline/exports/fig_pipeline.pdf'
PINK_BG, PINK = '#fdf0f0', '#e7a3a3'

J = json.load(open(DATA / 'pipeline.json'))


def image(svg, x, y, w, h, png):
    b = base64.b64encode(png.read_bytes()).decode()
    svg.add(f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" '
            f'xlink:href="data:image/png;base64,{b}" href="data:image/png;base64,{b}"/>')


def box(svg, x, y, w, h, rows, fill=BLUE_BG, stroke=BLUE_E, size=17, gap=20):
    svg.rect(x, y, w, h, fill=fill, stroke=stroke, sw=1.0, rx=5)
    y0 = y + h / 2 - (len(rows) - 1) * gap / 2 + size * 0.36
    for k, r in enumerate(rows):
        svg.text(x + w / 2, y0 + k * gap, r, size)


def module(svg, x, y, w, h, title, fill='#f7fafd', stroke=FRAME, dash=None):
    svg.rect(x, y, w, h, fill=fill, stroke=stroke, sw=1.2, rx=7, dash=dash)
    svg.text(x + w / 2, y + 26, title, 20, bold=True)


def arrow(svg, x1, y1, x2, y2, c=INK, mk='ar', sw=1.7):
    svg.line(x1, y1, x2, y2, c=c, sw=sw, end=mk)


def gray(v):
    g = int(round(255 * v))
    return f'#{g:02x}{g:02x}{g:02x}'


# ---------------------------------------------------------------- panel (a)
def panel_a(svg):
    svg.g('panel_a')
    svg.text(8, 28, '(a) Normal path: the simulator keeps its recent history', 26, anchor='start', bold=True)
    svg.rect(6, 42, 1308, 310, fill='#ffffff', stroke=FRAME, sw=1.3, rx=8, dash='6,4')

    # time steps and delay queue
    svg.g('gpu_simulation')
    x0, w0 = 16, 470
    module(svg, x0, 52, w0, 290, 'One tile of $T = d$ steps on the GPU', dash='5,3')
    cw = 128
    xs = [x0 + 14, x0 + 158, None, x0 + w0 - 14 - cw]
    labs = ['$t$', '$t+1$', None, '$t+T-1$']
    for k, x in enumerate(xs):
        if x is None:
            svg.text(x0 + 315, 164, '…', 22, c=MUTED)
            continue
        l = labs[k][1:-1]
        box(svg, x, 96, cw, 40, [f'read $A_j({l})$'])
        box(svg, x, 144, cw, 40, ['update $x_j$, $s_j$'], fill='#fbdcb8' if k == 0 else ORANGE_BG, stroke=ORANGE_D)
        box(svg, x, 192, cw, 40, ['deliver $w_e$'], fill=PINK_BG, stroke=PINK)
        arrow(svg, x + cw / 2, 136, x + cw / 2, 143, sw=1.2)
        arrow(svg, x + cw / 2, 184, x + cw / 2, 191, sw=1.2)
        svg.path(f'M{x + cw / 2},232 L{x + cw / 2},276', c=PINK, sw=1.1, dash='3,2', end='ar_m')
    svg.text(xs[0] + cw / 2 + 8, 256, '+ snapshot at $c$', 16, c=ORANGE_D, anchor='start')
    qx, qy, cwq, nret, nfl = x0 + 14, 280, 13.2, 26, 7
    for k in range(nret + nfl):
        if k < nret:
            fill, st = ['#e3eefa', '#d2e4f6', '#c0d8f1', '#a9c9eb'][min(3, k * 4 // nret)], BLUE_E
        elif k == nret:
            fill, st = '#5f93cf', BLUE_D
        else:
            fill, st = '#f8d2a6', ORANGE_D
        svg.rect(qx + k * cwq, qy, cwq, 24, fill=fill, stroke=st, sw=0.7, rx=0)
    svg.text(qx, qy + 46, 'queue: retained, last $W$ steps', 17, anchor='start', c=BLUE_D)
    svg.text(qx + (nret + nfl) * cwq, qy + 46, 'in flight', 17, anchor='end', c=ORANGE_D)
    svg.end()
    arrow(svg, 488, 200, 506, 200)

    # tile snapshots with zoom
    svg.g('tile_snapshots')
    sx, sw = 508, 500
    module(svg, sx, 52, sw, 290, 'Tile snapshots (state of every neuron)')
    S = 136
    for k, lab in enumerate(['$c$', '$c+d$']):
        x = sx + 16 + k * (S + 16)
        svg.rect(x - 1.5, 98.5, S + 3, S + 3, fill='#ffffff', stroke=BLUE_E, sw=1.0, rx=1)
        image(svg, x, 100, S, S, DATA / f'snapshot_{k}.png')
        svg.text(x + S / 2, 260, lab, 18)
    z = J['zoom_c+d']
    px = S / 64
    zx0 = sx + 16 + S + 16 + z['col0'] * px
    zy0 = 100 + z['row0'] * px
    svg.rect(zx0, zy0, 9 * px, 7 * px, fill='none', stroke=RED, sw=1.6, rx=0)
    cell = 13
    gxz = sx + 374
    gyz = [92, 200]
    for gi, (key, lab) in enumerate([('faulty', 'live'), ('fault_free', 'fault-free')]):
        x, y = gxz, gyz[gi]
        for r, row in enumerate(z[key]):
            for c, v in enumerate(row):
                svg.rect(x + c * cell, y + r * cell, cell, cell, fill=gray(v), stroke='#ffffff', sw=0.5, rx=0)
        fr, fc = z['fault_cell']
        svg.rect(x + fc * cell - 1, y + fr * cell - 1, cell + 2, cell + 2, fill='none', stroke=RED, sw=2.2, rx=0)
        svg.text(x - 8, y + 3.5 * cell, lab, 16, c=MUTED, rot=-90)
    svg.line(zx0 + 9 * px, zy0, gxz, gyz[0], c=RED, sw=0.8, dash='3,2')
    svg.line(zx0 + 9 * px, zy0 + 7 * px, gxz, gyz[1] + 7 * cell, c=RED, sw=0.8, dash='3,2')
    svg.text(sx + 16 + S + 16 + S / 2, 292, 'zoom: only $i_f$ differs', 17, c=RED)
    svg.text(sx + 16 + S + 16 + S / 2, 313, 'after the fault’s tile', 17, c=RED)
    svg.end()
    arrow(svg, 1010, 200, 1028, 200)

    # spike outputs
    svg.g('spike_outputs')
    ox, ow = 1030, 274
    module(svg, ox, 52, ow, 290, 'Output bits $s_j(t)$')
    gx, gy, gw, gh = ox + 40, 98, ow - 58, 204
    svg.line(gx, gy + gh, gx + gw, gy + gh, c=INK, sw=1.0)
    svg.line(gx, gy, gx, gy + gh, c=INK, sw=1.0)
    span = J['raster_span']
    for t, rr in J['output_raster']:
        x = gx + 3 + t * (gw - 6) / span
        y = gy + 4 + rr * (gh - 8) / 4096
        svg.add(f'<rect x="{x - 0.75:.1f}" y="{y - 0.7:.1f}" width="1.5" height="1.5" fill="{BLUE_D}"/>')
    svg.text(gx - 10, gy + gh / 2, 'neuron', 16, rot=-90, c=MUTED)
    svg.text(gx, gy + gh + 22, '$c$', 17, anchor='start')
    svg.text(gx + gw, gy + gh + 22, f'$c+{span // J["d"]}d$', 17, anchor='end')
    svg.text(gx + gw / 2, gy + gh + 22, 'time', 16, c=MUTED)
    svg.end()
    svg.end()


# ---------------------------------------------------------------- panel (b)
def panel_b(svg):
    svg.g('panel_b')
    y0 = 392
    svg.text(8, y0 - 8, '(b) Detection: re-execute every neuron, flag only the roots', 26, anchor='start', bold=True)
    svg.rect(6, y0 + 4, 1308, 252, fill='#fffafa', stroke='#e9b4b4', sw=1.3, rx=8, dash='6,4')

    svg.g('verification')
    module(svg, 16, y0 + 14, 286, 232, 'Verification', fill='#ffffff')
    box(svg, 28, y0 + 52, 262, 84, ['re-run each neuron over $[c, a)$', 'from its snapshot and', 'its retained arrivals'],
        fill=ORANGE_BG, stroke=ORANGE_D, gap=21)
    arrow(svg, 159, y0 + 138, 159, y0 + 156)
    box(svg, 28, y0 + 160, 262, 62, ['flag it if its spikes or', 'its state at $a$ differ'], gap=21)
    svg.end()
    arrow(svg, 304, y0 + 130, 322, y0 + 130)

    svg.g('root_localization')
    lx, lw = 324, 690
    module(svg, lx, y0 + 14, lw, 232, 'S1 example: fault in neuron 5831, alarm at $a = c+4d$', fill='#ffffff')
    names = ['$i_f$', '$j$', '$k$', '$l$']
    ncx, ncy = lx + 96, y0 + 136
    pos = {1: (64, -50), 2: (72, 14), 3: (36, 64), 'u1': (-62, -40), 'u2': (-68, 30), 'o1': (-6, -70)}
    for u in ('u1', 'u2', 'o1'):
        edge(svg, ncx + pos[u][0], ncy + pos[u][1], ncx, ncy, r=9)
        svg.circle(ncx + pos[u][0], ncy + pos[u][1], 8, '#e5e8ec', GREY_D)
    for k in (1, 2, 3):
        edge(svg, ncx, ncy, ncx + pos[k][0], ncy + pos[k][1], r=9)
        svg.circle(ncx + pos[k][0], ncy + pos[k][1], 9, '#d6e7f8', BLUE_D)
        svg.text(ncx + pos[k][0] + 15, ncy + pos[k][1] + 6, names[k], 18, anchor='start', c=BLUE_D)
    svg.circle(ncx, ncy, 11, RED, '#8f1d16', 1.4)
    svg.text(ncx - 8, ncy + 30, '$i_f$', 19, c='#8f1d16')

    rx0, rw = lx + 262, 300
    span = 4 * J['d']
    def X(t):
        return rx0 + t * rw / span
    ry = [y0 + 66, y0 + 106, y0 + 146, y0 + 186]
    for k in range(1, 4):
        svg.line(X(k * J['d']), y0 + 48, X(k * J['d']), y0 + 206, c='#c9d3dd', sw=0.7, dash='3,3')
    tf = J['t_f'] - J['c']
    svg.line(X(tf), y0 + 48, X(tf), y0 + 206, c=RED, sw=1.1, dash='5,3')
    for k, row in enumerate(J['localization_c4d']):
        y = ry[k]
        svg.rect(rx0, y - 15, rw, 30, fill='#f6f8fa', stroke='none', sw=0, rx=2)
        svg.text(rx0 - 10, y + 6, names[k], 19, anchor='end', c='#8f1d16' if k == 0 else BLUE_D)
        for t, sf, so in row['events']:
            if so and not sf:
                svg.rect(X(t) - 1.4, y - 11, 2.8, 22, fill='#9aa3ad', stroke='none', sw=0, rx=0)
            if sf:
                svg.rect(X(t) - 1.8, y - 12, 3.6, 24, fill=RED if k == 0 else BLUE_D, stroke='none', sw=0, rx=0)
        svg.text(rx0 + rw + 8, y + 6, 'flagged' if row['flagged'] else 'not flagged', 17, anchor='start',
                 c=RED if row['flagged'] else MUTED, bold=row['flagged'])
    svg.line(rx0, y0 + 208, rx0 + rw, y0 + 208, c=INK, sw=1.0)
    for k, lab in enumerate(['$c$', '$c+d$', '$c+2d$', '$c+3d$', '$a$']):
        svg.text(X(k * J['d']), y0 + 228, lab, 17)
    svg.rect(lx + 22, y0 + 224, 2.8, 14, fill='#9aa3ad', stroke='none', sw=0, rx=0)
    svg.text(lx + 32, y0 + 236, 'fault-free spike', 15.5, anchor='start', c=MUTED)
    svg.end()
    arrow(svg, 1016, y0 + 130, 1034, y0 + 130)

    svg.g('alarm_latency_table')
    tx, tw = 1036, 268
    module(svg, tx, y0 + 14, tw, 232, 'Later alarms (same fault)', fill='#ffffff')
    v = J['verification']
    heads = ['alarm', 'spikes', 'states', 'flag']
    cx = [tx + 44, tx + 112, tx + 180, tx + 238]
    for k, h in enumerate(heads):
        svg.text(cx[k], y0 + 64, h, 16, c=MUTED)
    svg.text((cx[1] + cx[2]) / 2, y0 + 82, 'changed', 14.5, c=MUTED)
    svg.line(tx + 14, y0 + 90, tx + tw - 14, y0 + 90, c='#c9d3dd', sw=0.8)
    for r, L in enumerate(['1', '2', '4', '8']):
        y = y0 + 114 + r * 28
        svg.text(cx[0], y, '$c+d$' if L == '1' else f'$c+{L}d$', 17)
        svg.text(cx[1], y, f'{v[L]["changed_spikes"]:,}', 17)
        svg.text(cx[2], y, f'{v[L]["state_diverged"]:,}', 17)
        svg.text(cx[3], y, f'{len(v[L]["flagged"])}', 17, bold=True, c=RED)
    svg.text(tx + tw / 2, y0 + 234, 'roots go to repair (Fig. 1)', 16, c=MUTED)
    svg.end()
    svg.end()


def main():
    fm.W_CANVAS, fm.H_CANVAS = 1320, 654
    svg = SVG()
    panel_a(svg)
    panel_b(svg)
    svg.save(SVG_OUT)
    s = SVG_OUT.read_text(encoding='utf-8').replace('version="1.1"', 'xmlns:xlink="http://www.w3.org/1999/xlink" version="1.1"', 1)
    SVG_OUT.write_text(s, encoding='utf-8')
    PDF_OUT.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['rsvg-convert', '-f', 'pdf', '-o', str(PDF_OUT), str(SVG_OUT)], check=True)
    print(SVG_OUT, PDF_OUT)


if __name__ == '__main__':
    main()
