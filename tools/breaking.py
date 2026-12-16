"""Makes a GrandPrix Breaking cover from one small file. One command, no browser, no settings to guess.

  python tools/breaking.py post.json [OUT_FOLDER]      makes the cover
  python tools/breaking.py --sheet OUT.jpg PHOTO...    puts candidate photos side by side, with their sizes
  python tools/breaking.py --ruler PHOTO OUT.jpg       draws numbered lines on the photo, to read off the head box

post.json:
  headline   the whole story in one sentence. ~ keeps two words together: "Red~Bull extend Hadjar's contract for 2027"
  photo      the photograph, full size (3,000px wide or more if there is one)
  look       calm    a plain dark wall, sky or flag above the head. The photo stays whole. Needs no cut-out.
             crowd   people, a building or a busy scene behind. One even, lightly blurred background. Needs a cut-out.
             studio  a deep team colour behind the person, lit from the right like a photo studio. Needs a cut-out.
  head       [left, top, right, bottom] of the head in the photo's own pixels: top of the hair, cap or helmet to the chin. Two people: one box round both.
  cutout     the same photo with its background removed, same pixel size, PNG. Left out: calm uses none;
             crowd and studio make one if rembg is installed. "auto" makes one for calm too
  colour     studio only: the team's deep colour, "#036E5B"
Only when the picture needs it:
  lines      ["Wheatley confirmed", "as Aston Martin team", "principal"] breaks the headline by hand
  head_x     where the middle of the head goes, 0 to 1080. 660 to 750 for one person, 540 for two
  drop       moves the headline and label down together. 24 on a plain background with empty space under the label
  head_down  lowers the person further. head_height (studio) sets the head's size, 560
  zoom       calm: how big the photo is, 1 = one photo pixel to one cover pixel. Left out: the tool decides
  hard_edge  true for a cap, helmet or headset in studio
  source     where the story comes from; photo_source where the photo comes from. Kept in the record, never printed on the cover

It writes NAME-2160x2700.png (the post), NAME-1080x1350.jpg (a preview), NAME.html (the same cover with live text) and prints a check list.
A cover with a FAIL is not finished. Needs numpy, Pillow and scipy; pymatting makes better hair."""
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); FONTS = os.path.join(HERE, '..', 'assets', 'fonts')
K, SS = 2, 2                                                                # export scale, and extra sharpness while drawing
M, MAX, LW, LH, AMBER, INK, AIR = 42, 130, 393, 70, '#FFB627', '#101214', 52  # margin, largest type, label size, colours, clear space round the label
LOOK = {'calm': ['--whole', '--soft', '5', '--grain', '.045'], 'crowd': ['--even', '8', '--grain', '.045'], 'studio': []}
GP = "M412 511H152C60 511 0 440 0 357V120C15 50 70 0 142 0H745C840 0 900 70 900 153C900 235 840 299 757 299H610V511H496V191H750C770 191 782 172 782 151C782 128 768 110 747 110H168C130 110 105 135 105 165V335C105 362 125 385 150 385H295V299H196V191H412Z"
WORD = "M85 0V-688H650Q706 -688 751 -666Q796 -645 822 -607Q849 -569 849 -518Q849 -473 833 -441Q817 -409 790 -389Q762 -369 729 -359V-355Q768 -347 799 -326Q830 -306 848 -271Q866 -236 866 -186Q866 -127 838 -86Q809 -44 761 -22Q713 0 653 0ZM288 -145H585Q617 -145 637 -162Q657 -180 657 -216Q657 -235 648 -250Q640 -265 623 -274Q606 -282 582 -282H288ZM288 -416H568Q591 -416 607 -424Q623 -433 632 -448Q641 -463 641 -484Q641 -513 621 -530Q601 -548 571 -548H288ZM999 0V-688H1571Q1646 -688 1695 -657Q1744 -626 1769 -576Q1794 -525 1794 -465Q1794 -400 1763 -346Q1732 -293 1670 -262L1810 0H1580L1466 -229H1202V0ZM1202 -379H1504Q1541 -379 1563 -401Q1585 -423 1585 -460Q1585 -484 1575 -502Q1565 -519 1547 -528Q1529 -537 1504 -537H1202ZM1931 0V-688H2647V-537H2135V-421H2583V-275H2135V-151H2655V0ZM2724 0 3062 -688H3289L3627 0H3406L3354 -110H2986L2934 0ZM3054 -259H3286L3224 -399Q3220 -408 3213 -426Q3206 -443 3198 -462Q3190 -482 3184 -498Q3178 -515 3174 -523H3167Q3160 -505 3150 -481Q3140 -457 3132 -435Q3123 -413 3116 -399ZM3727 0V-688H3930V-354L4304 -688H4561L4247 -404L4568 0H4316L4097 -282L3930 -147V0ZM4678 0V-688H4881V0ZM5051 0V-688H5233L5589 -367Q5598 -359 5612 -345Q5627 -331 5642 -316Q5658 -301 5669 -288H5678Q5678 -306 5678 -333Q5677 -360 5677 -381V-688H5869V0H5690L5342 -314Q5318 -335 5292 -361Q5266 -387 5250 -402H5242Q5242 -389 5242 -360Q5243 -331 5243 -298V0ZM6427 12Q6218 12 6114 -76Q6009 -164 6009 -344Q6009 -461 6064 -540Q6118 -620 6221 -660Q6324 -700 6468 -700Q6557 -700 6634 -684Q6710 -667 6768 -635Q6825 -603 6856 -554Q6888 -506 6888 -441H6690Q6690 -469 6672 -490Q6655 -510 6625 -523Q6595 -536 6557 -542Q6519 -549 6477 -549Q6417 -549 6369 -537Q6321 -525 6287 -500Q6253 -476 6236 -440Q6218 -404 6218 -356V-332Q6218 -264 6246 -222Q6274 -179 6328 -159Q6382 -139 6460 -139Q6531 -139 6582 -152Q6634 -164 6662 -189Q6689 -214 6689 -247V-253H6449V-384H6889V0H6770L6751 -82Q6712 -50 6662 -29Q6613 -8 6554 2Q6495 12 6427 12Z"
SP = json.load(open(os.path.join(FONTS, 'bricolage-800-spacing.json'))); FONT = os.path.join(FONTS, 'bricolage-800.ttf'); F1000 = ImageFont.truetype(FONT, 1000, layout_engine=ImageFont.Layout.BASIC); ASC, DESC = F1000.getmetrics()

# ---------- the headline ----------
BOX = {}
def box(c):
    "The ink of one letter at 1000px. (Pillow's own getbbox counts the space after the letter as well.)"
    if c not in BOX: im = Image.new('L', (2400, 2400)); ImageDraw.Draw(im).text((500, 1500), c, font=F1000, fill=255, anchor='ls'); b = im.getbbox() or (500, 1500, 500, 1500); BOX[c] = (b[0] - 500, b[1] - 1500, b[2] - 500, b[3] - 1500)
    return BOX[c]
def adv(c): return SP['advance'].get(c) or F1000.getlength(c)
def ink(t, s):
    "Right edge, height above and depth below the baseline of a line at size s."
    x = r = a = d = 0
    for i, c in enumerate(t):
        if i: x += SP['kern'].get(t[i - 1] + c, 0)
        b = box(c)
        if c != ' ': r, a, d = x + b[2], max(a, -b[1]), max(d, b[3])
        x += adv(c) - 10                                                    # letter-spacing -0.01em
    return r * s / 1000, a * s / 1000, d * s / 1000
def size(L):
    s = MAX
    while s > 60 and max(ink(t, s)[0] for t in L) > 1080 - 2 * M: s -= .5
    return s
JOIN = set('as at for from in into on through to until with after before by'.split()); HANG = set('a an the is are as at for from in into on of to until with and by'.split())
def score(L, k):
    for i, t in enumerate(L):
        w = t.lower().split(' ')
        if i and w[0] in JOIN: k *= 1.2 if len(L) > 2 else 1.08             # a line that starts with "for", "until", "at" reads well
        elif i and w[0] == 'and': k *= .75
        if i < len(L) - 1 and w[-1] in HANG: k *= .75                       # one that ends on "the" or "to" does not
    return k * (.6 if any(ink(t, size(L))[0] < 300 for t in L) else 1)
def split(words, n):
    best = None
    def go(i, L):
        nonlocal best
        if len(L) == n - 1:
            q = [t.replace('~', ' ') for t in L + [' '.join(words[i:])]]; k = size(q); v = score(q, k)
            if not best or v > best[0]: best = (v, k, q)
            return
        for j in range(i + 1, len(words) - (n - 1 - len(L)) + 1): go(j, L + [' '.join(words[i:j])])
    if len(words) >= n: go(0, [])
    return best
def layout(p):
    "Line breaks, type size and the place of everything. The sizes are Aly's own."
    fix = lambda t: t.replace("'", '’')
    if p.get('lines'): L = [fix(t) for t in p['lines']]
    else:
        w = fix(p['headline']).split(' '); two, three, four = (split(w, n) for n in (2, 3, 4))
        if two and (not three or two[1] >= .9 * three[1]): L = two[2]       # a third line only when it makes the type clearly bigger
        elif three and (not four or three[1] >= 80): L = three[2]
        else: L = four[2] if four else [fix(p['headline']).replace('~', ' ')]
    s = size(L); big = len(L) > 2; base = (76 if big else 106) + p.get('drop', 0) + ink(L[0], s)[1]; rows = []
    for i, t in enumerate(L):
        if i: base += (.9 if big else 1) * s
        rows.append((t, base))
    r, _, d = ink(L[-1], s); lw = r if 360 <= r <= 480 else LW; ly = round(base + max(.56 * s, d + 46, 64))
    return dict(size=s, rows=rows, label=(M, ly, lw, LH * lw / LW))

# ---------- drawing ----------
def outline(d):
    "An SVG path as polygons."
    out, P, cur = [], [], (0, 0)
    for c, n in re.findall(r'([MLHVQCZ])([^MLHVQCZ]*)', d):
        v = [float(x) for x in re.findall(r'-?[\d.]+', n)]
        if c == 'Z': out.append(P); P = []; continue
        if c == 'M':
            if P: out.append(P)
            P = [(v[0], v[1])]; cur = P[0]; v = v[2:]; c = 'L'
        step = {'L': 2, 'H': 1, 'V': 1, 'Q': 4, 'C': 6}[c]
        for i in range(0, len(v), step):
            q = v[i:i + step]
            if c == 'H': pts = [(q[0], cur[1])]
            elif c == 'V': pts = [(cur[0], q[0])]
            elif c == 'L': pts = [tuple(q)]
            else:
                b = [cur] + [tuple(q[j:j + 2]) for j in range(0, step, 2)]; pts = []
                for t in np.linspace(0, 1, 17)[1:]:
                    z = [np.array(e) for e in b]
                    while len(z) > 1: z = [z[j] * (1 - t) + z[j + 1] * t for j in range(len(z) - 1)]
                    pts.append(tuple(z[0]))
            P += pts; cur = pts[-1]
    return out + ([P] if P else [])
def fill(size_, polys, x, y, k):
    "Even-odd fill, so the counters of B, R, A and the open parts of the GP mark stay open."
    m = Image.new('1', size_)
    for P in polys:
        o = Image.new('1', size_); ImageDraw.Draw(o).polygon([(x + a * k, y + b * k) for a, b in P], fill=1); m = ImageChops.logical_xor(m, o)
    return m.convert('L')
def cells(h=LH, w=LW):
    sw, gap, pad = 5, h * .2, h * .26; gh = (w - sw - 2 * gap - 2 * pad) / (900 / 511 + 6804 / 688); gw = gh * 900 / 511
    return sw, gap, pad, gh, gw, gw + 2 * gap                               # the GP mark and the capitals are exactly the same height
def label_mask(lw, lh, solid):
    q = 4; k = lw / LW * K * q; sz = (round(lw * K * q), round(lh * K * q)); sw, gap, pad, gh, gw, cell = cells()
    box = Image.new('L', sz); d = ImageDraw.Draw(box); d.rounded_rectangle((0, 0, sz[0] - 1, sz[1] - 1), 15 * k, fill=255)
    if not solid: hole = Image.new('L', sz); ImageDraw.Draw(hole).rounded_rectangle((sw * k, sw * k, sz[0] - 1 - sw * k, sz[1] - 1 - sw * k), 10 * k, fill=255); ImageDraw.Draw(hole).rectangle((0, 0, cell * k, sz[1]), fill=0); box = ImageChops.subtract(box, hole)
    mark = fill(sz, outline(GP), ((cell - gw) / 2 + 1) * k, (LH - gh) / 2 * k, gh / 511 * k); word = fill(sz, outline(WORD), (cell + pad - 85 * gh / 688) * k, (LH + gh) / 2 * k, gh / 688 * k)
    if solid: amber, dark = box, ImageChops.lighter(mark, word); ImageDraw.Draw(dark).rectangle(((cell - 1.5) * k, LH * .2 * k, (cell + 1.5) * k, LH * .8 * k), fill=255)
    else: amber, dark = ImageChops.lighter(ImageChops.subtract(box, mark), word), None      # the GP mark is a real hole: the photo shows through it
    f = lambda m: m and m.resize((round(lw * K), round(lh * K)), Image.LANCZOS); return f(amber), f(dark)
def text_mask(W, H, G):
    k = K * SS; s = G['size']; f = ImageFont.truetype(FONT, s * k, layout_engine=ImageFont.Layout.BASIC); m = Image.new('L', (W * SS, H * SS)); d = ImageDraw.Draw(m)
    for t, base in G['rows']:
        x = 0
        for i, c in enumerate(t):
            if i: x += SP['kern'].get(t[i - 1] + c, 0)
            d.text((M * k + x * s * k / 1000, base * k), c, font=f, fill=255, anchor='ls'); x += adv(c) - 10
    return m.resize((W, H), Image.LANCZOS)
def svg(lw, lh, solid):
    sw, gap, pad, gh, gw, cell = cells(); s = gh / 511; gx, gy = (cell - gw) / 2 + 1, (LH - gh) / 2
    def at(d):
        def one(m):
            n = [float(v) for v in re.findall(r'-?[\d.]+', m[2])]; c = m[1]; return c + ' '.join(f'{(gx if c == "H" or c != "V" and i % 2 == 0 else gy) + v * s:.2f}' for i, v in enumerate(n))
        return re.sub(r'([MLHVC])([^A-Z]*)', one, d)
    block = f'M{cell:.2f} 0H15A15 15 0 0 0 0 15V55A15 15 0 0 0 15 70H{cell:.2f}Z'
    gp = f'<path d="{block}" fill="{AMBER}"/><path d="{at(GP)}" fill="{INK}"/><path d="M{cell:.2f} 14V56" stroke="{INK}" stroke-width="3"/>' if solid else f'<path d="{block}{at(GP)}" fill-rule="evenodd" fill="{AMBER}"/>'
    return f'<svg viewBox="0 0 {LW} {LH}" width="{lw:.2f}" height="{lh:.2f}" style="display: block; overflow: visible; filter: drop-shadow(0 2px 8px #00000033)"><rect x="2.5" y="2.5" width="388" height="65" rx="12.5" fill="{AMBER if solid else "none"}" stroke="{AMBER}" stroke-width="5"/>{gp}<path d="{WORD}" transform="translate({cell + pad - 85 * gh / 688:.3f} {(LH + gh) / 2:.3f}) scale({gh / 688:.5f})" fill="{INK if solid else AMBER}"/></svg>'

# ---------- the cover ----------
def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def lum(c): c = np.asarray(c, float) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722])
def contrast(a, b): a, b = max(a, b), min(a, b); return (a + .05) / (b + .05)
def make(path, out):
    p = json.load(open(path)); here = os.path.dirname(os.path.abspath(path)); find = lambda f: f if os.path.isabs(f) else os.path.normpath(os.path.join(here, f)); name = os.path.join(out, os.path.splitext(os.path.basename(path))[0]); os.makedirs(out, exist_ok=True)
    look = p.get('look')
    if look not in LOOK: sys.exit('look must be calm, crowd or studio.')
    if look == 'studio' and not p.get('colour'): sys.exit('The studio look needs "colour", the deep team colour.')
    G = layout(p); lx, ly, lw, lh = G['label']; bad = []; notes = []; pic = name + '-photo.jpg'
    a = [sys.executable, os.path.join(HERE, 'breaking_photo.py'), find(p['photo']), pic, '--head', *map(str, p['head']), *LOOK[look], '--head-top', str(ly + 9 + p.get('head_down', 0)), '--label', f'{lx + lw:.0f}', str(ly)]
    a += ['--head-x', str(p.get('head_x', 540 if (p['head'][2] - p['head'][0]) > 1.35 * (p['head'][3] - p['head'][1]) else 700))]
    if p.get('zoom'): a += ['--zoom', str(p['zoom'])]
    if p.get('cutout', 'auto') not in ('auto', 'none'): a += ['--matte', find(p['cutout'])]
    elif look == 'calm' and p.get('cutout') != 'auto': a += ['--no-matte']
    if look == 'studio': a += ['--colour', p['colour'], '--head-height', str(p.get('head_height', 560))] + (['--cap'] if p.get('hard_edge') else [])
    if p.get('text') == 'ink': a += ['--ink', '--light', '1.8', '--sat', '.6']
    r = subprocess.run(a, capture_output=True, text=True); said = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]
    if r.returncode: sys.exit('The photo step stopped: ' + ' '.join(said[-3:]))
    notes += [l for l in said if l.startswith(('WARNING', 'NOTE'))]
    im = Image.open(pic).convert('RGB'); W, H = im.size; solid = p.get('text') == 'ink'; col = INK if solid else '#FFFFFF'; tm = text_mask(W, H, G); am, dk = label_mask(lw, lh, solid)
    # what is behind the words, measured before they go on
    L = ndi.uniform_filter(lum(np.asarray(im)[::4, ::4]), 5); near = ndi.binary_dilation(np.asarray(tm)[::4, ::4] > 128, iterations=4); box = (slice(ly * K // 4, int((ly + lh) * K) // 4), slice(lx * K // 4, int((lx + lw) * K) // 4))
    c1 = contrast(float(lum(rgb(col))), float(np.percentile(L[near], 3 if solid else 97))); c2 = contrast(float(lum(rgb(INK if solid else AMBER))), float(lum(rgb(AMBER)) if solid else np.percentile(L[box], 95)))
    amber = Image.new('L', (W, H)); amber.paste(am, (round(lx * K), round(ly * K))); sh = np.roll(ndi.gaussian_filter(np.asarray(amber, float), 4 * K), 2 * K, axis=0) / 255 * .2; arr = np.asarray(im, float) * (1 - sh[..., None]); im = Image.fromarray(arr.round().clip(0, 255).astype('uint8'))
    im.paste(AMBER, (0, 0), amber); im.paste(col, (0, 0), tm)
    if dk: im.paste(INK, (round(lx * K), round(ly * K)), dk)
    im.save(name + '-2160x2700.png'); im.resize((1080, 1350), Image.LANCZOS).save(name + '-1080x1350.jpg', quality=95)
    s = G['size']; top = lambda b: b - (s - (ASC + DESC) * s / 1000) / 2 - ASC * s / 1000
    rows = ''.join(f'<div style="position: absolute; white-space: nowrap; color: {col}; font-family: \'Bricolage Grotesque\', sans-serif; font-variation-settings: \'opsz\' 96; font-weight: 800; letter-spacing: -0.01em; line-height: 1; left: {M}px; font-size: {s}px; top: {top(b):.2f}px">{t}</div>\n' for t, b in G['rows'])
    open(name + '.html', 'w', encoding='utf-8').write(f'<!doctype html>\n<meta charset="utf-8">\n<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,800&display=swap">\n<style>body{{margin:0}}</style>\n<div style="width: 1080px; height: 1350px; position: relative; overflow: hidden; background: #111; color: {col}">\n<img src="{os.path.basename(pic)}" alt="" style="position: absolute; left: 0px; top: 0px; width: 1080px; height: 1350px; max-width: none">\n{rows}<div style="position: absolute; left: {lx}px; top: {ly}px">{svg(lw, lh, solid)}</div>\n</div>\n')
    def check(ok, what): print(('PASS  ' if ok else 'FAIL  ') + what); ok or bad.append(what)
    print('cut-out: ' + ('none, the photo is used whole' if '--no-matte' in a else 'made by the tool' if '--matte' not in a else p['cutout'])); print(f'{name}: {look}, {len(G["rows"])} lines at {s:g}px: ' + ' / '.join(t for t, _ in G['rows'])); print(f'label {lw:.0f} x {lh:.0f} at {lx}, {ly}')
    check(abs(F1000.getlength('Wheatley') - sum(SP['advance'][c] for c in 'Wheatley')) < 8, 'the right font is in use')
    check(s >= 80, f'type is {s:g}px (80 or more; shorten the sentence if not)'); check(len(G['rows']) < 4, 'three lines at most')
    check(c1 >= 3, f'headline reads against the photo: {c1:.1f} to 1 (3 or more)'); check(c2 >= 2.8, f'label reads against the photo: {c2:.1f} to 1 (2.8 or more)')
    check(not any('touches the Breaking label' in n or 'under the label' in n for n in notes), f'nobody is inside the {AIR}px round the label')
    check(not any('not enough body' in n for n in notes), 'enough of the body is in the photo')
    for n in notes: print('  ' + n)
    print('NOW LOOK at it full size: hair, ears, cap, hands, anything held, and the background beside the head. Then confirm the story with the team or two named outlets.')
    return not bad
def ruler(photo, out):
    im = Image.open(photo).convert('RGB'); w, h = im.size; k = min(1, 1600 / max(w, h)); v = im.resize((round(w * k), round(h * k))); d = ImageDraw.Draw(v); f = ImageFont.truetype(FONT, 20); step = next(s for s in (50, 100, 200, 400) if max(w, h) / s <= 40)
    for n in range(step, max(w, h), step):
        c = AMBER if n % (5 * step) == 0 else '#FFFFFF'
        if n < w: d.line((n * k, 0, n * k, h * k), fill=c); d.text((n * k + 3, 2), str(n), font=f, fill=c, stroke_width=2, stroke_fill='#000')
        if n < h: d.line((0, n * k, w * k, n * k), fill=c); d.text((3, n * k + 2), str(n), font=f, fill=c, stroke_width=2, stroke_fill='#000')
    v.save(out, quality=90); print(f'{out}: the photo is {w} x {h}; the numbers are its own pixels')
def sheet(out, photos):
    n = 4; tw, th = 480, 360; s = Image.new('RGB', (n * tw, -(-len(photos) // n) * (th + 34)), '#181818'); d = ImageDraw.Draw(s); f = ImageFont.truetype(FONT, 18)
    for i, q in enumerate(photos):
        im = Image.open(q).convert('RGB'); size_ = im.size; im.thumbnail((tw - 10, th - 6)); x, y = i % n * tw, i // n * (th + 34); s.paste(im, (x + 5, y + 5)); d.text((x + 6, y + th + 4), f'{os.path.basename(q)[:34]}  {size_[0]} x {size_[1]}', font=f, fill='#FFB627' if max(size_) >= 3000 else '#FFFFFF')
    s.save(out, quality=90); print(f'{out}: {len(photos)} photos. Amber names are 3,000px or more.')
if __name__ == '__main__':
    if sys.argv[1:2] == ['--sheet'] and len(sys.argv) > 3: sheet(sys.argv[2], sys.argv[3:]); sys.exit(0)
    if sys.argv[1:2] == ['--ruler'] and len(sys.argv) == 4: ruler(*sys.argv[2:]); sys.exit(0)
    if len(sys.argv) < 2: sys.exit(__doc__)
    sys.exit(0 if make(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '.') else 1)
