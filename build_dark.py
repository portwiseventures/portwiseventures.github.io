#!/usr/bin/env python3
"""Generates dark.css (and dashboard dark rules) from the site's light stylesheets. Stdlib only.
Run from the repository root after editing any CSS:  python3 tools/build_dark.py
Light styles stay the source of truth; dark mode is DERIVED, never edited by hand."""
import re, os, sys, glob, colorsys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
P = 'html[data-theme="dark"] '
NAMED = {'white': (255, 255, 255, 1), 'black': (0, 0, 0, 1)}
def parse(tok):
    t = tok.strip().lower()
    if t in NAMED: return NAMED[t]
    m = re.fullmatch(r'#([0-9a-f]{3,8})', t)
    if m:
        h = m.group(1)
        if len(h) in (3, 4): h = ''.join(c * 2 for c in h)
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16); a = int(h[6:8], 16) / 255 if len(h) == 8 else 1
        return (r, g, b, a)
    m = re.fullmatch(r'rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)(?:\s*[,/]\s*([\d.%]+))?\s*\)', t)
    if m:
        a = m.group(4); a = 1 if a is None else (float(a[:-1]) / 100 if a.endswith('%') else float(a)); return (float(m.group(1)), float(m.group(2)), float(m.group(3)), a)
    return None
def hls(c): r, g, b, a = c; return colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
def out(h, l, s, a=1):
    r, g, b = colorsys.hls_to_rgb(h, max(0, min(1, l)), max(0, min(1, s)))
    return '#%02x%02x%02x' % (round(r * 255), round(g * 255), round(b * 255)) if a >= 0.999 else 'rgba(%d,%d,%d,%.2f)' % (round(r * 255), round(g * 255), round(b * 255), a)
NAVY_H = 215 / 360
def bg(c):
    h, l, s = hls(c); a = c[3]
    if a < 0.05: return None
    if l >= 0.5:                                    # light surface -> dark navy-tinted surface
        if s < 0.15: h, s = NAVY_H, 0.30
        else: s = min(s, 0.32)
        if a < 0.999: return None                   # translucent overlays are designed for dark surfaces already
        return out(h, 0.095 + (1 - l) * 0.30, s)
    return None                                      # already dark or an accent: keep
def text(c):
    h, l, s = hls(c); a = c[3]
    if l > 0.62 and s < 0.5: return None            # already light
    if s > 0.45 and l > 0.22: return out(h, max(l, 0.68), s)   # saturated accent text -> lighter
    if l <= 0.62: return out(h if s > 0.1 else NAVY_H, 0.93 - l * 0.55, min(s, 0.35), a)
    return None
def border(c):
    h, l, s = hls(c); a = c[3]
    if a < 0.999 or l > 0.985: return None
    if l >= 0.6: return out(h if s > 0.12 else NAVY_H, 0.22 + (1 - l) * 0.25, min(s, 0.25))
    return None
VARB = {'--soft': '#152238', '--silver': '#2a3a52'}                         # var() as BACKGROUND
VART = {'--navy': '#e6eef8', '--ink': '#d3deea', '--port': '#a8bbd1', '--gold': '#e0b25a'}  # var() as TEXT
VARBORDER = {'--soft': '#2a3a52', '--silver': '#344560'}
COLTOK = re.compile(r'(#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|\bwhite\b|\bblack\b)')
def tok_map(val, fn, varmap):
    def repl(m):
        c = parse(m.group(0)); n = fn(c) if c else None; return n or m.group(0)
    v = COLTOK.sub(repl, val)
    return re.sub(r'var\((--[a-z-]+)\)', lambda m: varmap.get(m.group(1), m.group(0)), v)
def split_decls(body):
    parts, cur, depth, q = [], '', 0, None
    for ch in body:
        if q: cur += ch; q = None if ch == q else q; continue
        if ch in '"\'': q = ch; cur += ch; continue
        if ch == '(': depth += 1
        elif ch == ')': depth -= 1
        if ch == ';' and depth == 0: parts.append(cur); cur = ''
        else: cur += ch
    if cur.strip(): parts.append(cur)
    return parts
NOTEXT = re.compile(r'(^|[\s,>+~])(a\.btn(?![\w-])|\.btn(?![\w-])|\.sb\b|\.play\b|\.navtoggle\b|\.mq\b|\.cta-btn\b)')
def convert_rule(sel, body, accent_texts):
    decls = {}
    keep_text = bool(NOTEXT.search(sel)) and 'ix-alt' not in sel or any(re.match(r'\s*background(-color)?\s*:', d) and tok_after(d) for d in split_decls(body))
    for d in split_decls(body):
        if ':' not in d: continue
        prop, val = d.split(':', 1); prop = prop.strip().lower(); imp = ' !important' if '!important' in val else ''; v = val.replace('!important', '').strip()
        if prop in ('background', 'background-color'):
            if 'gradient' in v and not re.search(r'#(f|e|d)[0-9a-f]{2,5}\b|#fff|white', v, re.I): continue
            n = tok_map(v, bg, VARB)
            if n != v: decls[prop] = n + imp
        elif prop == 'color' and not keep_text:
            n = tok_map(v, text, VART)
            if n != v: decls[prop] = n + imp
        elif prop in ('border', 'border-top', 'border-bottom', 'border-left', 'border-right', 'border-color', 'outline'):
            n = tok_map(v, border, VARBORDER)
            if n != v: decls[prop] = n + imp
        elif prop == 'box-shadow' and re.search(r'rgba?\(', v):
            n = re.sub(r'rgba?\([^)]*\)', 'rgba(0,0,0,.40)', v)
            if n != v: decls[prop] = n + imp
        elif prop in ('fill', 'stroke') and not keep_text:
            n = tok_map(v, text, VART)
            if n != v: decls[prop] = n + imp
    return decls
def tok_after(d):  # true when the background is an accent that must keep dark/colored text decisions (gold, green, teal...)
    v = d.split(':', 1)[1]
    for m in COLTOK.finditer(v):
        c = parse(m.group(0))
        if c and c[3] > 0.5:
            h, l, s = hls(c)
            if 0.25 < l < 0.8 and s > 0.4: return True
    return bool(re.search(r'var\(--(gold|green|teal)\)', v))
def walk(css, wrap=''):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S); i = 0; res = []
    while i < len(css):
        j = css.find('{', i)
        if j < 0: break
        head = css[i:j].strip(); depth = 1; k = j + 1
        while k < len(css) and depth:
            depth += (css[k] == '{') - (css[k] == '}'); k += 1
        block = css[j + 1:k - 1]; i = k
        if head.startswith('@media') or head.startswith('@supports'): res += walk(block, head)
        elif head.startswith('@'): continue
        else: res.append((wrap, head, block))
    return res
def build(files, extra_inline=''):
    rules = []; seen = set()
    for f in files: rules += walk(open(f, encoding='utf-8').read())
    if extra_inline: rules += walk(extra_inline)
    by = {}
    for wrap, sel, body in rules:
        if re.search(r'\[data-theme', sel): continue
        d = convert_rule(sel, body, None)
        if not d: continue
        sels = ','.join(P + s.strip() for s in sel.split(',') if s.strip() and not s.strip().startswith(('@', 'from', 'to', '0%', '100%')))
        txt = '%s{%s}' % (sels, ';'.join('%s:%s' % kv for kv in d.items()))
        key = (wrap, txt)
        if key in seen: continue
        seen.add(key); by.setdefault(wrap, []).append(txt)
    out_css = ''
    for wrap, items in by.items(): out_css += ('%s{%s}\n' % (wrap, '\n'.join(items))) if wrap else '\n'.join(items) + '\n'
    return out_css
if __name__ == '__main__':
    site = [f for f in ['style.css', 'hubs.css', 'network.css', 'intel.css'] if os.path.exists(f)]
    inline = ''
    for h in sorted(glob.glob('*.html')):
        t = open(h, encoding='utf-8').read()
        for m in re.finditer(r'<style[^>]*>(.*?)</style>', t, re.S): inline += m.group(1) + '\n'
    BASE = '''html[data-theme="dark"]{color-scheme:dark}
html[data-theme="dark"] body{background:#0d1626;color:#d3deea}
html[data-theme="dark"] a{color:#9cc2f0}
html[data-theme="dark"] ::placeholder{color:#7f93ab}
html[data-theme="dark"] input,html[data-theme="dark"] select,html[data-theme="dark"] textarea{background:#101c30;color:#e6eef8;border-color:#2e4160}
html[data-theme="dark"] img{filter:brightness(.92)}
html[data-theme="dark"] .brand img,html[data-theme="dark"] .hero img{filter:none}
html[data-theme="dark"] header.nb .brand img{filter:invert(.92) hue-rotate(180deg)}
html[data-theme="dark"] a.btn,html[data-theme="dark"] button.btn,html[data-theme="dark"] a.btn.sm{color:#1b1405}
html[data-theme="dark"] a.btn.o,html[data-theme="dark"] button.btn.o,html[data-theme="dark"] .btn.o{color:#fff}
html[data-theme="dark"] .btn2{background:transparent}
html[data-theme="dark"] .btn.ix-alt{background:#152238!important;color:#e6eef8!important;border-color:#8fa6c2!important}
html[data-theme="dark"] .btn.o,html[data-theme="dark"] a.btn.o{color:#fff}
'''
    # inline style attributes (exact-match selectors, !important so they beat the inline value)
    inl = {}
    for h in sorted(glob.glob('*.html')):
        if h == 'business-dashboard.html': continue
        for m in re.finditer(r'style="([^"]*)"', open(h, encoding='utf-8').read()):
            v = m.group(1)
            if re.search(r'color|background', v) and '\\' not in v: inl[v] = 1
    ia = ''
    for v in sorted(inl):
        d = convert_rule('[style]', v.replace('!important', ''), None)
        d.update({k: dv for k, dv in convert_rule('[style]', v, None).items()})
        if d: ia += 'html[data-theme="dark"] [style="%s"]{%s}\n' % (v, ';'.join('%s:%s !important' % (k, x.replace(' !important', '')) for k, x in d.items()))
    open('dark.css', 'w', encoding='utf-8').write('/* GENERATED by tools/build_dark.py: do not edit by hand */\n' + BASE + build(site, inline) + '/* inline style attributes */\n' + ia)
    print('dark.css bytes:', os.path.getsize('dark.css'))
    # ---- staff dashboard: dark rules live inside dashboard.css (between markers)
    if os.path.exists('dashboard.css'):
        dc = re.sub(r'/\*DARK:START\*/.*?/\*DARK:END\*/', '', open('dashboard.css', encoding='utf-8').read(), flags=re.S).rstrip() + '\n'
        open('dashboard.css', 'w', encoding='utf-8').write(dc)
        DB = '''html[data-theme="dark"]{color-scheme:dark}
html[data-theme="dark"] body{background:#0b1322;color:#d3deea}
html[data-theme="dark"] input,html[data-theme="dark"] select,html[data-theme="dark"] textarea{background:#101c30;color:#e6eef8;border-color:#2e4160}
html[data-theme="dark"] ::placeholder{color:#7f93ab}
html[data-theme="dark"] .btn.sec{background:#152238;color:#e6eef8;border-color:#344560}
html[data-theme="dark"] .btn.gold{color:#1b1405}
html[data-theme="dark"] .item,html[data-theme="dark"] td,html[data-theme="dark"] th{border-color:#243350}
'''
        open('dashboard.css', 'a', encoding='utf-8').write('/*DARK:START*/\n' + DB + build(['dashboard.css']) + '/*DARK:END*/\n')
        print('dashboard.css dark block added')
