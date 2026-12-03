"""The live demo's README images, drawn in that deck's redstone control-room style.

build.py calls build() for any talk with style='redstone'. Same rules as the rest of the repo:
hand-written SVG, text turned into outlines, a light and a dark version, a desktop and a phone (-m)
layout, CSS animations that play once and stay still for people who prefer reduced motion.

Everything is taken straight out of the deck's index.html: the two fonts (Silkscreen for labels,
VT323 for the terminal text), the redstone lamp textures, the lever, the brick wall and the
redstone testing world behind the cover. The lamp letters use the deck's own 5x7 lamp grid.
So nothing new lives in the repo except this file.
"""
import json, os, re
from xml.sax.saxutils import escape

# ─── the deck's colours ─────────────────────────────────────────────────────
THEMES = {
 'dark':  dict(bg='#18181E', panel='#202028', ink='#F2EFE6', muted='#9C97AA', line='#0A0A0E', edge='#34343F',
               red='#FF3B2F', dred='#6E120C', lamp='#FFD27A', orange='#E8833A', teal='#46C2A0',
               purple='#9B7BEA', blue='#5B8DEF', chatbg='rgba(0,0,0,0.5)', chev='#FF3B2F'),
 'light': dict(bg='#EFEBE3', panel='#FFFFFF', ink='#1C1B22', muted='#6A6577', line='#CFC8BA', edge='#FFFFFF',
               red='#C4231B', dred='#E3B7B1', lamp='#A86F0C', orange='#B85A1A', teal='#1D8467',
               purple='#6A4DC2', blue='#2F63C9', chatbg='rgba(28,27,34,0.07)', chev='#C4231B'),
}
WHO = {'FRANCK': 'orange', 'DIAS': 'purple', 'BOTH': 'lamp', 'SERVER': 'teal'}

GLYPH = {'L': ["1....", "1....", "1....", "1....", "1....", "1....", "11111"],
         'I': ["11111", "..1..", "..1..", "..1..", "..1..", "..1..", "11111"],
         'V': ["1...1", "1...1", "1...1", "1...1", ".1.1.", ".1.1.", "..1.."],
         'E': ["11111", "1....", "1....", "1111.", "1....", "1....", "11111"]}

CSS = '''
@keyframes on{0%,49%{opacity:0}51%,100%{opacity:1}}
@keyframes rise{from{transform:translateY(12px);opacity:0}to{transform:none;opacity:1}}
@keyframes pop{0%{transform:scale(.6);opacity:0}70%{transform:scale(1.05);opacity:1}100%{transform:scale(1)}}
@keyframes wipe{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
@keyframes down{from{clip-path:inset(0 0 100% 0)}to{clip-path:inset(0 0 0 0)}}
@keyframes type{from{width:0}}
@keyframes blink{50%{opacity:0}}
@keyframes press{0%,86%,100%{transform:none}90%{transform:translateY(3px)}}
@keyframes flick{0%,100%{transform:none}50%{transform:rotate(-38deg)}}
.a{animation-fill-mode:both;animation-timing-function:cubic-bezier(.2,.8,.2,1);transform-box:fill-box;transform-origin:50% 50%}
.on{animation:on .1s linear both}   /* a hard cut, not steps(1): that can end a hair short of 1 and stay off */
.rise{animation-name:rise;animation-duration:.5s}.pop{animation-name:pop;animation-duration:.45s}
.wipe{animation-name:wipe;animation-duration:.7s}.down{animation-name:down;animation-duration:.9s;animation-timing-function:linear}
.blink{animation:blink 1s steps(1) infinite 2s}
.press{animation:press 4s ease-in-out 2s infinite}
.flick{transform-box:fill-box;transform-origin:50% 100%;animation:flick .5s ease-in-out .35s both}
@media (prefers-reduced-motion:reduce){*{animation:none!important;clip-path:none!important}}
'''

F = {}       # 'silk', 'vt', 'sans', 'sans6': Face objects from build.py
HOUSE = {}   # build.py's own light/dark themes, for the card on the main page
A = {}       # the deck's art, as data: URIs

def d(t): return f'style="animation-delay:{t:.2f}s"'

def tx(s, font, size, x, y, fill, anchor='start', ls=0, shadow=None, cls='', extra=''):
    path, w = F[font].path(s, size, x, y, ls, anchor)
    out = ''
    if shadow:
        out += f'<path d="{path}" fill="{shadow}" transform="translate({max(1, size*0.06):.1f} {max(1, size*0.06):.1f})"/>'
    out += f'<path d="{path}" fill="{fill}"/>'
    return f'<g class="{cls}" {extra}>{out}</g>' if (cls or extra) else out

def wid(s, font, size, ls=0): return F[font].width(s, size, ls)

def wrap(s, font, size, width):
    lines, cur = [], ''
    for word in s.split():
        t = (cur + ' ' + word).strip()
        if wid(t, font, size) > width and cur: lines.append(cur); cur = word
        else: cur = t
    return lines + ([cur] if cur else [])

def svg(w, h, theme, body, label, bg=None, defs=''):
    T = THEMES[theme]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h:.0f}" '
            f'width="{w}" height="{h:.0f}" role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
            f'<style>{CSS}</style><defs>{defs}</defs><rect width="{w}" height="{h:.0f}" fill="{bg or T["bg"]}"/>{body}</svg>\n')

def lamp_defs():
    """The deck's lamp textures, defined once per image and placed with <use>."""
    return ''.join(f'<symbol id="{k}" viewBox="0 0 40 40"><image href="{A[src]}" width="40" height="40" '
                   f'style="image-rendering:pixelated"/></symbol>' for k, src in (('lo', 'lamp-off-40'), ('ln', 'lamp-on-40')))

def lamp(x, y, s, t=None, glow=True):
    """A redstone lamp at (x, y), size s. With a time t it switches on at t, otherwise it stays off."""
    out = f'<use href="#lo" x="{x:.1f}" y="{y:.1f}" width="{s:.1f}" height="{s:.1f}"/>'
    if t is not None:
        g = (f'<rect x="{x - s*0.18:.1f}" y="{y - s*0.18:.1f}" width="{s*1.36:.1f}" height="{s*1.36:.1f}" fill="#FFC85A" '
             f'opacity=".34" filter="url(#gl)"/>') if glow else ''
        out += f'<g class="on" {d(t)}>{g}<use href="#ln" x="{x:.1f}" y="{y:.1f}" width="{s:.1f}" height="{s:.1f}"/></g>'
    return out

GLOW = '<filter id="gl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>'

def chevron(x, y, size, col):
    """The deck's command prompt chevron, drawn in pixels."""
    k = size / 7
    return ''.join(f'<rect x="{x + c*k:.1f}" y="{y + r*k:.1f}" width="{k:.1f}" height="{k:.1f}" fill="{col}"/>'
                   for r, c in ((0, 0), (1, 1), (2, 2), (3, 3), (4, 2), (5, 1), (6, 0), (0, 1), (1, 2), (2, 3), (3, 4), (4, 3), (5, 2), (6, 1)))

def prompt(x, y, cmd, T, size=24, delay=0.1, uid='p', bar=True):
    """A command line like the deck's top bar: a red chevron, then the command typing itself out."""
    w = wid(cmd, 'vt', size) + size * 1.6 + 16
    n = len(cmd)
    out = f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{size + 12}" fill="{T["chatbg"]}"/>' if bar else ''
    out += chevron(x + 10, y + 6 + size * 0.18, size * 0.62, T['chev'])
    tx0 = x + 10 + size * 0.9
    out += (f'<clipPath id="{uid}"><rect x="{tx0:.0f}" y="{y}" width="{w - (tx0 - x):.0f}" height="{size + 12}" '
            f'style="animation:type {n*0.045:.2f}s steps({n}) {delay}s both"/></clipPath>'
            f'<g clip-path="url(#{uid})">' + tx(cmd, 'vt', size, tx0, y + size * 0.86 + 2, T['ink']) + '</g>'
            f'<rect class="blink" x="{x + w - 9:.0f}" y="{y + 5}" width="{size*0.4:.0f}" height="{size + 2}" fill="{T["ink"]}" opacity=".8"/>')
    return out

def dust(x0, y0, x1, y1, T, t0, dur, w=6, vertical=False):
    """A redstone line: dark dust underneath, the powered red running along it once."""
    if vertical:
        base = f'<rect x="{x0 - w/2:.1f}" y="{y0:.1f}" width="{w}" height="{y1 - y0:.1f}" fill="{T["dred"]}"/>'
        hot = f'<rect class="a down" style="animation-delay:{t0:.2f}s;animation-duration:{dur:.2f}s" x="{x0 - w/2:.1f}" y="{y0:.1f}" width="{w}" height="{y1 - y0:.1f}" fill="{T["red"]}"/>'
    else:
        base = f'<rect x="{x0:.1f}" y="{y0 - w/2:.1f}" width="{x1 - x0:.1f}" height="{w}" fill="{T["dred"]}"/>'
        hot = (f'<rect class="a wipe" style="animation-delay:{t0:.2f}s;animation-duration:{dur:.2f}s;animation-timing-function:linear" '
               f'x="{x0:.1f}" y="{y0 - w/2:.1f}" width="{x1 - x0:.1f}" height="{w}" fill="{T["red"]}"/>')
    return base + hot

def panel(x, y, w, h, T, col=None, sw=3):
    """A control-room panel: dark face, one-pixel bevel, an optional coloured rim like the deck's cards."""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{T["line"]}"/>'
            f'<rect x="{x+3}" y="{y+3}" width="{w-6}" height="{h-6}" fill="{T["panel"]}"/>'
            f'<rect x="{x+3}" y="{y+3}" width="{w-6}" height="2" fill="{T["edge"]}"/>'
            + (f'<rect x="{x + sw/2 + 3}" y="{y + sw/2 + 3}" width="{w - sw - 6}" height="{h - sw - 6}" fill="none" stroke="{col}" stroke-width="{sw}"/>' if col else ''))

def tag(x, y, label, col, size=13, cls='', extra=''):
    w = wid(label, 'silk', size, 1) + size * 1.4
    h = size * 1.9
    return (f'<g class="{cls}" {extra}><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="none" stroke="{col}" stroke-width="2"/>'
            + tx(label, 'silk', size, x + w / 2, y + h * 0.7, col, 'middle', ls=1) + '</g>'), w

# ─── pieces ─────────────────────────────────────────────────────────────────
def lamp_sign(word, x, y, pitch, t0, step=0.045):
    """A word spelled in redstone lamps on the deck's 5x7 grid; the lamps switch on column by column."""
    out, col = '', 0
    for li, ch in enumerate(word):
        g = GLYPH[ch]
        for c in range(5):
            for r in range(7):
                if g[r][c] == '1':
                    out += lamp(x + (li * 6 + c) * pitch, y + r * pitch, pitch - 3, t0 + (li * 5 + c) * step)
    return out, (len(word) * 6 - 1) * pitch - 3

def hero(talk, theme, mobile):
    T = THEMES['dark']                      # the hero is the cover itself, so it looks the same in both themes
    W, H = (640, 470) if mobile else (1280, 540)
    b = (f'<image href="{A["world1"]}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" style="image-rendering:pixelated"/>'
         f'<rect width="{W}" height="{H}" fill="rgba(12,10,20,0.18)"/>')
    pw = 580 if mobile else 820
    ph = pw * 0.58
    px, py = (W - pw) / 2, (96 if mobile else 64)
    # the wall the sign hangs on: the deck's own brick wall, with a powered ring of lamps around its edge
    b += f'<image href="{A["wall1"]}" x="{px:.0f}" y="{py - 14:.0f}" width="{pw:.0f}" height="{ph + 14:.0f}" preserveAspectRatio="none" style="image-rendering:pixelated"/>'
    pitch = 21 if mobile else 30
    sign, sw = lamp_sign('LIVE', 0, 0, pitch, 0.9)
    sx, sy = W / 2 - sw / 2, py + (78 if mobile else 100)
    b += f'<g transform="translate({sx:.1f} {sy:.1f})">{sign}</g>'
    ring, rs = '', (14 if mobile else 18)
    xs = [px + 14 + i * (rs + 12) for i in range(int((pw - 28) // (rs + 12)))]
    k = 0
    for xx in xs:                                    # along the top, then down and back along the bottom
        ring += lamp(xx, py + 12, rs, 2.0 + k * 0.025, glow=False); k += 1
    for xx in reversed(xs):
        ring += lamp(xx, py + ph - rs - 12, rs, 2.0 + k * 0.025, glow=False); k += 1
    b += ring
    kick = 'DS NETWORK'
    b += tx(kick, 'silk', 18 if mobile else 22, W / 2, py + (58 if mobile else 72), '#F2EFE6', 'middle', ls=6, cls='a rise', extra=d(0.6))
    sub_y = sy + 7 * pitch + (26 if mobile else 34)
    b += tx('A LIVE DEMO OF THE MINECRAFT SERVER', 'silk', 13 if mobile else 17, W / 2, sub_y, '#FFD27A', 'middle', ls=2, cls='a rise', extra=d(1.9))
    b += tx(f'with {talk["by"]} · {talk["slides"]} slides · {talk["date"]}', 'vt', 22 if mobile else 28, W / 2, sub_y + (28 if mobile else 36),
            '#F2EFE6', 'middle', cls='a rise', extra=d(2.1))
    # the lever that powers it all, with its dust running in under the wall
    lx, ly = px - 104, py + ph - 110                 # (no room for it beside the wall on a phone)
    if not mobile: b += (f'<rect x="{lx - 10:.0f}" y="{ly + 44:.0f}" width="{px - lx + 14:.0f}" height="16" fill="#6E6E78"/>'
          f'<rect x="{lx - 10:.0f}" y="{ly + 44:.0f}" width="{px - lx + 14:.0f}" height="4" fill="#9A9AA6"/>'
          f'<rect x="{lx - 10:.0f}" y="{ly + 56:.0f}" width="{px - lx + 14:.0f}" height="4" fill="#4A4A52"/>')
    if not mobile:
        b += dust(lx + 34, ly + 41, px + 4, ly + 41, T, 0.6, 0.3, w=5)
        b += (f'<g transform="translate({lx:.0f} {ly:.0f})"><image href="{A["lever3d"]}" width="48" height="48" '
              f'style="image-rendering:pixelated" class="flick"/></g>')
    b += prompt(24 if mobile else 40, 22 if mobile else 24, '/demo start', T | {'chatbg': 'rgba(0,0,0,0.55)'}, 22 if mobile else 26,
                0.1, uid=f'h{theme}{int(mobile)}')
    return svg(W, H, theme, b, f'› cat README.md — {talk["title"]}. {talk["desc"]}', defs=lamp_defs() + GLOW)

def gallery(talk, theme, mobile, thumb_uri):
    T = THEMES[theme]
    cols = 2 if mobile else 3
    W = 640 if mobile else 1280
    pad, gap = (20, 20) if mobile else (40, 30)
    tw = (W - 2 * pad - (cols - 1) * gap) / cols
    th = tw * 9 / 16
    rowh = th + 16 + (64 if mobile else 60)
    H = pad + 52 + rowh * ((len(talk['gallery']) + cols - 1) // cols)
    b = prompt(pad, pad, '/demo replay --all', T, 22, 0.1, uid=f'g{theme}{int(mobile)}')
    for i, (name, page, cap, who) in enumerate(talk['gallery']):
        r, c = divmod(i, cols)
        x, y = pad + c * (tw + gap), pad + 56 + r * rowh
        t = 0.35 + i * 0.12
        col = T[who]
        b += (f'<g class="a pop" {d(t)}>' + panel(x, y, tw, th + 16, T, col) +
              f'<image href="{thumb_uri(name + "-s.jpg")}" x="{x + 8}" y="{y + 8}" width="{tw - 16:.1f}" height="{th:.1f}" preserveAspectRatio="xMidYMid slice"/></g>')
        ty = y + th + 16 + (26 if mobile else 28)
        num = f'{page:02d}'
        b += tx(num, 'silk', 16, x, ty, col, cls='a rise', extra=d(t + 0.2))
        cs = 21 if mobile else 24
        for li, line in enumerate(wrap(cap, 'vt', cs, tw - 40)[:2]):
            b += tx(line, 'vt', cs, x + 34, ty + 1 + li * cs * 0.95, T['ink'], cls='a rise', extra=d(t + 0.25))
    return svg(W, H, theme, b, 'Slides: ' + '; '.join(f'{p} {ti}' for _, p, ti, _ in talk['gallery']))

def plan(talk, theme, mobile):
    """The running order, as the deck shows it: one lamp per part, powered one after another."""
    T = THEMES[theme]
    W = 640 if mobile else 1280
    pad = 20 if mobile else 40
    rh = 84 if mobile else 70
    rows = talk['rs_chapters']
    H = pad + 64 + len(rows) * (rh + 12) + 6
    b = prompt(pad, pad, '/demo list tests', T, 22, 0.1, uid=f'c{theme}{int(mobile)}')
    y0 = pad + 60
    ls = rh - 30
    lx = pad + 12
    # the redstone line down the lamps, powered top to bottom as each part lights up
    b += dust(lx + ls / 2, y0 + rh / 2, 0, y0 + (len(rows) - 1) * (rh + 12) + rh / 2, T, 0.5, 0.3 + len(rows) * 0.25, w=6, vertical=True)
    for i, (num, head, desc, pages, who, ckey) in enumerate(rows):
        y = y0 + i * (rh + 12)
        t = 0.5 + i * 0.25
        col, wcol = T[ckey], T[WHO[who]]
        x = lx + ls + 22
        w = W - pad - x
        row = panel(x, y, w, rh, T)
        row += f'<rect x="{x + 3}" y="{y + 3}" width="5" height="{rh - 6}" fill="{col}"/>'
        row += tx(num, 'silk', 13, x + 22, y + (26 if mobile else 30), col, ls=1)
        row += tx(head.upper(), 'silk', 17 if mobile else 20, x + 22, y + (50 if mobile else 56), T['ink'], ls=1)
        if mobile:
            row += tx(desc, 'vt', 19, x + 22, y + 74, T['muted'])
            row += tx(f'p.{pages}', 'silk', 12, x + w - 14, y + 26, T['muted'], 'end')
        else:
            row += tx(desc, 'vt', 24, x + 310, y + 44, T['muted'])
            tg, tw_ = tag(0, 0, who, wcol, 13)
            row += f'<g transform="translate({W - pad - 18 - tw_:.1f} {y + rh / 2 - 12:.1f})">{tg}</g>'
            row += tx(f'p.{pages}', 'silk', 13, W - pad - 18 - 112, y + 42, T['muted'], 'end')
        b += f'<g class="a wipe" {d(t - 0.15)}>{row}</g>'
        b += lamp(lx, y + 15, ls, t + 0.18)
    label = 'Running order: ' + '; '.join(f'{n} {h}, p.{p}, {w.title()}' for n, h, _, p, w, _ in rows)
    return svg(W, H, theme, b, label, defs=lamp_defs() + GLOW)

def controls(talk, theme, mobile):
    T = THEMES[theme]
    W = 640 if mobile else 1280
    pad = 20 if mobile else 40
    items = [('LEFT CLICK', 'Next', 'orange'), ('RIGHT CLICK', 'Previous', 'teal'), ('SIDE »', 'Next', 'purple'), ('SIDE «', 'Previous', 'blue')]
    cols = 2 if mobile else 4
    gap = 16
    bw = (W - 2 * pad - (cols - 1) * gap) / cols
    H = pad + 60 + ((len(items) + cols - 1) // cols) * 104 + 34
    b = prompt(pad, pad, '/demo controls --mouse', T, 22, 0.1, uid=f'm{theme}{int(mobile)}')
    for i, (k, v, c) in enumerate(items):
        r, cc = divmod(i, cols)
        x, y = pad + cc * (bw + gap), pad + 58 + r * 104
        btn = panel(x, y, bw, 56, T, T[c]) + tx(k, 'silk', 16, x + bw / 2, y + 35, T['ink'], 'middle', ls=1)
        b += f'<g class="a pop" {d(0.3 + i * 0.1)}><g class="{"press" if i == 0 else ""}">{btn}</g></g>'
        b += tx('= ' + v, 'vt', 26, x + bw / 2, y + 86, T['ink'], 'middle', cls='a rise', extra=d(0.5 + i * 0.1))
    b += tx(talk['mouse_note'], 'vt', 22, pad, H - 16, T['muted'], cls='a rise', extra=d(1.0))
    return svg(W, H, theme, b, 'Mouse: Left click = Next; Right click = Previous; Side → = Next; Side ← = Previous. ' + talk['mouse_note'])

def palette(talk, theme, mobile):
    T = THEMES[theme]
    W = 640 if mobile else 1280
    pad, gap = (20 if mobile else 40), 14
    cols = 4 if mobile else 8
    bw = (W - 2 * pad - (cols - 1) * gap) / cols
    H = pad + 58 + ((len(talk['palette']) + cols - 1) // cols) * (bw + 64) + 4
    b = prompt(pad, pad, '/demo palette', T, 22, 0.1, uid=f'p{theme}{int(mobile)}')
    for i, (hexc, name) in enumerate(talk['palette']):
        r, c = divmod(i, cols)
        x, y = pad + c * (bw + gap), pad + 58 + r * (bw + 64)
        cell = bw / 8
        R_, G_, B_ = (int(hexc[j:j+2], 16) for j in (1, 3, 5))
        tex = ''
        for yy in range(8):
            for xx in range(8):
                f = (0.88, 1.0, 1.0, 1.1)[(xx * 5 + yy * 11 + i * 3) % 4]
                if yy == 0 or xx == 0: f = 1.18
                if yy == 7 or xx == 7: f = 0.78
                cc = '#%02X%02X%02X' % tuple(min(255, int(v * f)) for v in (R_, G_, B_))
                tex += f'<rect x="{x + xx*cell:.1f}" y="{y + yy*cell:.1f}" width="{cell+0.5:.1f}" height="{cell+0.5:.1f}" fill="{cc}"/>'
        b += f'<g class="a on" {d(0.3 + i * 0.12)}>{tex}<rect x="{x}" y="{y}" width="{bw:.1f}" height="{bw:.1f}" fill="none" stroke="#000" stroke-width="3"/></g>'
        b += tx(name.upper(), 'silk', 12 if mobile else 13, x, y + bw + 26, T['ink'], ls=1, cls='a rise', extra=d(0.4 + i * 0.12))
        b += tx(hexc, 'vt', 22, x, y + bw + 48, T['muted'], cls='a rise', extra=d(0.45 + i * 0.12))
    return svg(W, H, theme, b, 'Palette: ' + ', '.join(f'{n} {c}' for c, n in talk['palette']))

def footer(talk, theme, mobile):
    T = THEMES[theme]
    W = 640 if mobile else 1280
    H = 180 if mobile else 130
    pad = 20 if mobile else 40
    b = prompt(pad, 26, '/questions', T, 24, 0.2, uid=f'f{theme}{int(mobile)}')
    b += tx(f'— {talk["slides"]} slides, {talk["date"]}', 'vt', 28, pad + wid('/questions', 'vt', 24) + 64, 52, T['muted'], cls='a rise', extra=d(0.8))
    # the deck's hotbar of test lamps: all four lit at the end of the talk
    ls, gap = 34, 30
    total = 4 * ls + 3 * gap
    x0, y = (W / 2 - total / 2, 96) if mobile else (W - pad - total - 110, 40)
    b += dust(x0 + ls / 2, y + ls / 2, x0 + total - ls / 2, y + ls / 2, T, 0.7, 1.2, w=6)
    for k in range(4):
        b += lamp(x0 + k * (ls + gap), y, ls, 0.8 + k * 0.32)
    b += tx('4 / 4 LIT', 'silk', 14, x0 + total + 18, y + ls * 0.68, T['lamp'], ls=1, cls='a pop', extra=d(2.1)) if not mobile else \
         tx('4 / 4 LIT', 'silk', 14, W / 2, y + ls + 30, T['lamp'], 'middle', ls=1, cls='a pop', extra=d(2.1))
    return svg(W, H, theme, b, f'› /questions — {talk["slides"]} slides, {talk["date"]}', defs=lamp_defs() + GLOW)

def talk_card(n, talk, theme, mobile, thumb_uri):
    """Its card on the main page: the real cover in a redstone frame, title, chips, palette.
    Laid out on the same grid as the other cards (margins, cover box, text column, baselines),
    so the cards line up on the main page; only the look is the deck's."""
    T = THEMES[theme]
    W = 640 if mobile else 1280
    M = 40 if mobile else 80
    FR = 14 if mobile else 16
    if mobile:
        ow = W - 2 * M; cx0, cy0 = M, 64
    else:
        ow = 590; cx0, cy0 = M, 62
    cw = ow - 2 * FR; ch = cw * 9 / 16; oh = ch + 2 * FR
    b = (f'<g class="a wipe" {d(0.2)}>' + panel(cx0, cy0, ow, oh, T) +
         f'<rect x="{cx0 + FR - 4}" y="{cy0 + FR - 4}" width="{cw + 8}" height="{ch + 8:.1f}" fill="#000"/>'
         f'<image href="{thumb_uri(talk["cover"])}" x="{cx0 + FR}" y="{cy0 + FR}" width="{cw}" height="{ch:.1f}" preserveAspectRatio="xMidYMid slice"/></g>')
    # four test lamps on the frame's bottom edge, powered one after another
    ls = 18 if mobile else 20
    lgap = (ow - 2 * FR - 4 * ls) / 3 if mobile else 26
    lx0 = cx0 + ow - FR - (4 * ls + 3 * lgap) if not mobile else cx0 + FR
    ly = cy0 + oh - ls / 2 - 1
    b += dust(lx0 + ls / 2, ly + ls / 2, lx0 + 3 * (ls + lgap) + ls / 2, ly + ls / 2, T, 0.9, 0.9, w=5)
    for k in range(4):
        b += lamp(lx0 + k * (ls + lgap), ly, ls, 1.0 + k * 0.25)
    if mobile:
        x, tw = M, W - 2 * M
        ky = cy0 + oh + 84; ty = ky + 80; ksz, tsz, dsz, dlh, csz, sq, sqg, lsz = 22, 50, 28, 42, 17, 38, 50, 24
    else:
        x = M + ow + 64; tw = W - M - x
        ky = 92; ty = 156; ksz, tsz, dsz, dlh, csz, sq, sqg, lsz = 17, 44, 21, 32, 12, 30, 40, 20
    b += tx(f'{n:02d} · LIVE DEMO', 'silk', ksz, x, ky, T['muted'], ls=3, cls='a rise', extra=d(0.45))
    title = wrap(talk['title'].upper(), 'silk', tsz, tw)
    lh = tsz * 1.15
    for i, line in enumerate(title):
        b += f'<g class="a wipe" {d(0.55 + i * 0.12)}>' + tx(line, 'silk', tsz, x, ty + i * lh, T['ink'], shadow=T['dred'] if theme == 'dark' else T['line']) + '</g>'
    y = ty + (len(title) - 1) * lh + (64 if mobile else 48)
    lines = wrap(talk['desc'], 'sans', dsz, tw)
    for i, line in enumerate(lines):
        b += tx(line, 'sans', dsz, x, y + i * dlh, T['muted'], cls='a rise', extra=d(0.8 + i * 0.05))
    cy = y + (len(lines) - 1) * dlh + (34 if mobile else 28)
    cx, chh = x, csz * 2.1
    for i, c in enumerate(talk['chips']):
        w = wid(c.upper(), 'silk', csz, 0.5) + csz * 1.4
        if cx + w > x + tw and cx > x: cx, cy = x, cy + chh + 10
        b += (f'<g class="a pop" {d(1.05 + i*0.08)}><rect x="{cx:.0f}" y="{cy:.0f}" width="{w:.0f}" height="{chh:.0f}" fill="none" stroke="{T["red"]}" stroke-width="2"/>'
              + tx(c.upper(), 'silk', csz, cx + w / 2, cy + chh * 0.68, T['red'], 'middle', ls=0.5) + '</g>')
        cx += w + 10
    py = cy + chh + (34 if mobile else 28)
    for i, (hexc, _) in enumerate(talk['palette']):
        b += f'<rect class="a pop" {d(1.3 + i*0.05)} x="{x + i*sqg}" y="{py:.0f}" width="{sq}" height="{sq}" fill="{hexc}" stroke="#000" stroke-width="2"/>'
    note = '# its own palette'
    note_x = x + len(talk['palette']) * sqg + 10
    if not mobile and note_x + wid(note, 'vt', 24) <= x + tw:
        b += tx(note, 'vt', 24, note_x, py + 22, T['muted'], cls='a rise', extra=d(1.6))
    ly2 = py + sq + (62 if mobile else 48)
    b += chevron(x, ly2 - 17, 15, T['chev'])
    b += tx(f'{talk["slug"]}/', 'vt', lsz + 8, x + 26, ly2, T['ink'], cls='a rise', extra=d(1.7))
    b += tx('index.html', 'vt', lsz + 8, x + 34 + wid(f'{talk["slug"]}/', 'vt', lsz + 8), ly2, T['muted'], cls='a rise', extra=d(1.7))
    H = int(ly2 + 56) if mobile else max(470, int(ly2 + 58))
    rule = HOUSE[theme]['rule']
    b = (f'<rect class="a wipe" {d(0.05)} x="0" y="0" width="{W}" height="2" fill="{rule}"/>' + b
         + f'<rect x="0" y="{H - 2:.0f}" width="{W}" height="2" fill="{rule}"/>')
    return svg(W, H, theme, b, f'{n:02d} — {talk["title"]}: {talk["desc"]} ' + ' · '.join(talk['chips']),
               bg=HOUSE[theme]['bg'], defs=lamp_defs() + GLOW)

# ─── the talk's own README ──────────────────────────────────────────────────
def readme(n, talk, pic):
    b, s = '../assets/', talk['slug']
    ch = talk['rs_chapters']
    checklist = '\n'.join(f'- {line}' for line in talk['before'])
    return f"""<p><a href="../"><code>❮ presentations</code></a></p>

<p align="center">
  {pic(f"{s}-hero", f"› cat README.md — {talk['title']}. {talk['desc']}", base=b)}
</p>

<p align="center"><a href="index.html"><code>▶ index.html</code></a> &nbsp;·&nbsp; <code>{talk['slides']} slides</code> &nbsp;·&nbsp; <code>4 live tests</code> &nbsp;·&nbsp; <code>{escape(talk['by'])}</code></p>

{talk['intro']}

<p align="center">
  {pic(f"{s}-gallery", "Slides: " + "; ".join(f"{p} {ti}" for _, p, ti, _ in talk['gallery']), base=b)}
</p>

<p align="center">
  {pic(f"{s}-chapters", "Running order: " + "; ".join(f"{nn} {h}, p.{p}, {who.title()}" for nn, h, _, p, who, _ in ch), base=b)}
</p>

<p align="center">
  {pic(f"{s}-mouse", "Mouse: Left click = Next; Right click = Previous; Side → = Next; Side ← = Previous. " + talk['mouse_note'], base=b)}
</p>

> [!TIP]
> This deck also takes every key from the [main README](../README.md): arrows, `Space`, `S` for speaker view,
> `B` for a black screen, `L` for the laser pointer. The speaker view shows who talks next and what to do if a live test fails.

<p align="center">
  {pic(f"{s}-palette", "Palette: " + ", ".join(f"{nm} {c}" for c, nm in talk['palette']), base=b)}
</p>

<details>
<summary><code>[ BEFORE THE DEMO ]</code></summary>

<br>

{checklist}

</details>

<p align="center">
  {pic(f"{s}-footer", f"› /questions — {talk['slides']} slides, {talk['date']}", base=b)}
</p>

<p align="center"><sub>Minecraft is a trademark of Mojang Studios. This talk is a fan-made demo, not affiliated with Mojang or Microsoft.</sub></p>
"""

# ─── entry point used by build.py ───────────────────────────────────────────
def deck_assets(html_path):
    """The assets (data: URIs) out of a Bento deck's document block."""
    html = open(html_path, encoding='utf-8').read()
    m = re.search(r'<script type="application/bento\+json" id="bento-doc">(.*?)</script>', html, re.S)
    return json.loads(m.group(1).replace('\\u003c', '<'))['assets']

def build(n, talk, fonts, write, thumb_uri, house):
    F.update(fonts)
    HOUSE.update(house)
    assets = deck_assets(os.path.join(talk['_root'], talk['slug'], 'index.html'))
    for k in ('lamp-on-40', 'lamp-off-40', 'world1', 'wall1', 'lever3d'):
        if k not in assets: raise SystemExit(f'{k} not found in {talk["slug"]}/index.html')
        A[k] = assets[k]
    s = talk['slug']
    for theme in ('light', 'dark'):
        for mobile in (False, True):
            sfx = ('-m' if mobile else '') + '-' + theme
            write(f'talk-{s}{sfx}.svg', talk_card(n, talk, theme, mobile, thumb_uri))
            write(f'{s}-hero{sfx}.svg', hero(talk, theme, mobile))
            write(f'{s}-gallery{sfx}.svg', gallery(talk, theme, mobile, thumb_uri))
            write(f'{s}-chapters{sfx}.svg', plan(talk, theme, mobile))
            write(f'{s}-mouse{sfx}.svg', controls(talk, theme, mobile))
            write(f'{s}-palette{sfx}.svg', palette(talk, theme, mobile))
            write(f'{s}-footer{sfx}.svg', footer(talk, theme, mobile))
