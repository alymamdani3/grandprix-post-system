#!/usr/bin/env python3
"""GrandPrix session results post (top 10), v0.8.

Renders the approved FP1 Abu Dhabi 2026 layout from one JSON file:
full-bleed photo (never darkened), fine film grain, Display word top left,
"Top 10" label, ten rows on white tag bars with amber number tiles,
race name at the foot, optional Kalshi line ("Verstappen 34% to win on" + white logo).

    python3 tools/results_post.py posts/2026-12-04-abu-dhabi-fp1.json

Needs Pillow and numpy (cairosvg only for the Kalshi logo). Fonts are in assets/fonts.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, 'assets', 'fonts')
DISPLAY = os.path.join(FONTS, 'archivo-italic-900-wdth125.ttf')
LABEL = os.path.join(FONTS, 'intertight-400.ttf')
LABEL_M = os.path.join(FONTS, 'intertight-500.ttf')
LABEL_B = os.path.join(FONTS, 'intertight-700.ttf')
SENT = os.path.join(FONTS, 'bricolage-500.ttf')
KALSHI_WHITE = os.path.join(ROOT, 'assets', 'kalshi', 'logo', 'Kalshi-Logo_White.svg')

W, H, M = 1080, 1350, 56
WHITE, INK, AMBER = (255, 255, 255), (10, 10, 11), (255, 182, 39)
# Tag-bar colourways shown to the admin; "white" is the approved one.
TAGS = {
    'white':    dict(bar=WHITE, tile=AMBER, num=INK, text=INK),
    'amber':    dict(bar=AMBER, tile=INK, num=AMBER, text=INK),
    'grey':     dict(bar=(214, 214, 217), tile=AMBER, num=INK, text=INK),
    'whiteink': dict(bar=WHITE, tile=INK, num=AMBER, text=INK),
}


def tracked(d, x, y, s, font, fill, em, anchor='la'):
    """Letter-spaced text. x is the left edge (right edge for anchor 'r.'), y the line top."""
    track = em * font.size
    widths = [d.textlength(c, font=font) for c in s]
    total = sum(widths) + track * (len(s) - 1)
    if anchor[0] == 'r':
        x -= total
    for c, w in zip(s, widths):
        d.text((x, y), c, font=font, fill=fill, anchor='l' + anchor[1])
        x += w + track
    return total


def fit_display(d, word, maxw, start):
    size = start
    while size > 40:
        f = ImageFont.truetype(DISPLAY, size)
        if sum(d.textlength(c, font=f) for c in word) - 0.02 * size * (len(word) - 1) <= maxw:
            return f
        size -= 2
    return ImageFont.truetype(DISPLAY, size)


def photo_layer(path, photo_height, crop_x, crop_y, grain):
    """Full bleed. Scale the photo to `photo_height`, crop 1080x1350 at (crop_x, crop_y).
    No fade, no gradient, no blur, no tone change: brightness must match the source."""
    p = Image.open(path).convert('RGB')
    s = photo_height / p.height
    p = p.resize((round(p.width * s), photo_height), Image.LANCZOS)
    p = p.crop((crop_x, crop_y, crop_x + W, crop_y + H))
    A = np.asarray(p).astype(np.float32) / 255
    # Grain like THE BEEF opening slide: fine, dense, monochrome, mean zero, strongest in mid-tones.
    from PIL import ImageFilter
    n = np.random.default_rng(7).normal(0, 1, (H, W)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 40 + 128).clip(0, 255).astype('uint8'))
                   .filter(ImageFilter.GaussianBlur(0.55))).astype(np.float32) / 255 - 0.5
    n /= n.std() + 1e-6
    lum = A.mean(2, keepdims=True)
    A = A + n[:, :, None] * grain * (0.55 + 0.45 * (1 - np.abs(lum - 0.5) * 2))
    return Image.fromarray((A * 255).clip(0, 255).astype('uint8')).convert('RGBA'), np.asarray(p)


def rows_block(img, rows, colours, top=1017, size=30):
    """Two columns of five. Each row: tag bar (square corners), number tile, surname, time."""
    d = ImageDraw.Draw(img)
    fn = ImageFont.truetype(LABEL_B, size - 4)
    ft = ImageFont.truetype(LABEL_B, size)
    gap, h = round(size * 1.42), round(size * 1.18)
    colw = (W - 2 * M - M) / 2
    tw = h * 1.15
    for i, (pos, name, t) in enumerate(rows):
        c, r = divmod(i, 5)
        x0 = M + c * (colw + M)
        cy = top + r * gap + size / 2
        d.rectangle((x0, cy - h / 2, x0 + colw, cy + h / 2), fill=colours['bar'])
        d.rectangle((x0, cy - h / 2, x0 + tw, cy + h / 2), fill=colours['tile'])
        d.text((x0 + tw / 2, cy), str(pos), font=fn, fill=colours['num'], anchor='mm')
        tracked(d, x0 + tw + 14, cy - size * 0.62, name, ft, colours['text'], -0.03, 'la')
        tracked(d, x0 + colw - 12, cy - size * 0.62, t, ft, colours['text'], -0.02, 'ra')


def kalshi_lockup(img, lead, odds, rest, race_base):
    """'<lead> <odds bold><rest>' + white Kalshi logo (106x31).
    Text baseline = logo baseline = race name baseline; logo right edge on the 56px margin;
    gap before the logo = 1.4 word spaces; only the odds are bold."""
    import cairosvg, io
    png = cairosvg.svg2png(url=KALSHI_WHITE, output_width=424)
    logo = Image.open(io.BytesIO(png)).convert('RGBA').resize((106, 31), Image.LANCZOS)
    lx, ly = W - M - 106, race_base - 31
    img.alpha_composite(logo, (lx, ly))
    d = ImageDraw.Draw(img)
    fm, fb = ImageFont.truetype(LABEL_M, 26), ImageFont.truetype(LABEL_M, 26),
    fb = ImageFont.truetype(LABEL_B, 26)
    bbox = logo.getchannel('A').getbbox()
    base = ly + bbox[3]
    gap = round(d.textlength(' ', font=fm) * 1.4)
    wl, wn, wr = d.textlength(lead, font=fm), d.textlength(odds, font=fb), d.textlength(rest, font=fm)
    x = lx + bbox[0] - gap - wr - wn - wl
    d.text((x, base), lead, font=fm, fill=WHITE, anchor='ls')
    d.text((x + wl, base), odds, font=fb, fill=WHITE, anchor='ls')
    d.text((x + wl + wn, base), rest, font=fm, fill=WHITE, anchor='ls')


def render(cfg, kalshi, out):
    ph = cfg['photo']
    img, src = photo_layer(os.path.join(os.path.dirname(cfg['_path']), ph['file']),
                           ph['height'], ph['crop_x'], ph.get('crop_y', 0), cfg.get('grain', 0.06))
    d = ImageDraw.Draw(img)
    if ph.get('credit'):
        d.text((W - 28, 16), ph['credit'], font=ImageFont.truetype(SENT, 14), fill=(255, 255, 255, 184), anchor='ra')
    word = cfg['word']
    fw = fit_display(d, word, W - 2 * M, cfg.get('word_size', 330))
    base_photo = img.copy()
    wt = cfg.get('word_top', 18)
    tracked(d, M, wt, word, fw, WHITE, -0.02, 'la')
    if ph.get('mask'):
        # Word behind the car: lay the car (cut out of the same grained photo) back over the word.
        m = Image.open(os.path.join(os.path.dirname(cfg['_path']), ph['mask'])).convert('L')
        s = ph['height'] / m.height
        m = m.resize((round(m.width * s), ph['height']), Image.LANCZOS)
        m = m.crop((ph['crop_x'], ph.get('crop_y', 0), ph['crop_x'] + W, ph.get('crop_y', 0) + H))
        m = m.point(lambda v: 0 if v < 40 else (255 if v > 215 else int((v - 40) * 255 / 175)))
        img.paste(base_photo, (0, 0), m)
        d = ImageDraw.Draw(img)
    fl = ImageFont.truetype(LABEL, 42)
    word_base = d.textbbox((M, wt), word, font=fw, anchor='la')[3]
    # "Top 10" sits to the right of the word, on the right margin, on the word's baseline
    tracked(d, W - M, word_base, cfg.get('label', 'Top 10'), fl, WHITE, -0.03, 'rs')
    rows_block(img, cfg['rows'], TAGS[cfg.get('tags', 'white')])
    d = ImageDraw.Draw(img)
    tracked(d, M, 1256, cfg['race'], fl, WHITE, -0.03, 'la')
    if kalshi:
        k = cfg['kalshi']
        kalshi_lockup(img, k['lead'] + ' ', k['odds'], ' ' + k.get('rest', 'to win on'), 1256 + fl.getmetrics()[0])
    img.convert('RGB').save(out)
    # Check: the photo must not have been darkened anywhere.
    lay = np.asarray(photo_layer(os.path.join(os.path.dirname(cfg['_path']), ph['file']), ph['height'],
                                 ph['crop_x'], ph.get('crop_y', 0), cfg.get('grain', 0.06))[0].convert('RGB')).astype(float)
    q = H // 4
    for name, sl in (('top', slice(0, q)), ('bottom', slice(H - q, H))):
        a, b = src[sl].astype(float).mean(), lay[sl].mean()
        flag = '' if abs(a - b) < 2 else '  <-- photo brightness changed, fix before sending'
        print(f'{os.path.basename(out)} {name} 25%: source {a:.1f} / post {b:.1f}{flag}')


if __name__ == '__main__':
    path = sys.argv[1]
    cfg = json.load(open(path))
    cfg['_path'] = os.path.abspath(path)
    outdir = cfg.get('out', os.path.dirname(cfg['_path']))
    base = os.path.join(outdir, cfg['name'])
    render(cfg, False, base + '.png')
    if cfg.get('kalshi'):
        render(cfg, True, base + '_Kalshi.png')
