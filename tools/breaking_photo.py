"""The picture for a Breaking cover: one real person from one real photograph, in front of its own background. Nothing is generated.

  python breaking_photo.py PHOTO OUT.jpg --head X0 Y0 X1 Y1 --whole [--matte CUTOUT.png] [--head-x 668] [--head-top 408] [--cap]

--head      the head in the photo's own pixels: top of the hair or cap to the chin, left edge to right edge (the skull, not a ponytail)
--matte     the same photo with its background removed (any tool: Canva, Photoshop, remove.bg), same pixel size, saved as PNG.
            Without it the script uses rembg's birefnet-portrait model, if that is installed.
--cap       use this when the person wears a cap, a helmet or a headset: hard edges keep the matte as it is (solving them like hair chews the edge)
--even N    one background from edge to edge: the photo's own, enlarged in one piece, the same blur (N, 8 light, 34 full) and grain everywhere; the people
            stay sharp. For a crowd, a building, or little room above the head. Use --grain 0.045. Needs a good --matte.
--whole     for a calm wall or sky above the head, with --soft 5 --grain 0.045: the photo kept whole. Only its own background behind the headline goes softer, and it is carried up where the frame needs room.
            Options: --soft 34, --light (exposure behind the headline), --sat, --ink (a light photo, dark text), --head-x
--real      when no whole photo works: the person sharp, the photo's own background behind, enlarged to fill the frame, out of focus, with grain. Options: --blur 16,
            --grain 0.019, --light 0.7 (background exposure), --bg-zoom 1.4, --bg-shift -100, --remove X0 Y0 X1 Y1 (a bystander, photo pixels)
--colour    instead of --real: a flat team colour behind the person, only when asked for
--as-shot   keep the photo whole, no cut-out: for a photo with calm, dark space above the head where the headline goes
--extend    keep the photo whole and carry its own plain sky or wall upwards to make that space (a place, a car, a building). --head is then the top of
            the main thing in the picture. The script refuses if the top of the photo is not plain.
--label     RIGHT TOP of the Breaking label, given by breaking.py; the person is moved down until the label has clear space
--head-top  given by breaking.py. (This script is run by breaking.py; you do not need to run it yourself.)
Needs numpy, Pillow, scipy. With pymatting installed, hair is solved strand by strand; without it the matte is used as it is.

What keeps it natural: hair is solved from the photograph; old backdrop colour is taken out of the edges; the ground is lit from one side like a studio
backdrop, with grain; a little of its light wraps onto the person's edges. Look at the hair, ears, cap and shoulders at full size before using it."""
import argparse, colorsys, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
p = argparse.ArgumentParser(); p.add_argument('photo'); p.add_argument('out'); p.add_argument('--head', nargs=4, type=float, required=True); p.add_argument('--colour'); p.add_argument('--label', nargs=2, type=float, metavar=('RIGHT', 'TOP'))
p.add_argument('--matte'); p.add_argument('--no-matte', action='store_true'); p.add_argument('--cap', action='store_true'); p.add_argument('--as-shot', action='store_true'); p.add_argument('--whole', action='store_true'); p.add_argument('--soft', type=float, default=34); p.add_argument('--even', type=float); p.add_argument('--zoom', type=float); p.add_argument('--bg-y', type=float, default=0); p.add_argument('--real', action='store_true'); p.add_argument('--blur', type=float, default=16); p.add_argument('--grain', type=float, default=.019); p.add_argument('--light', type=float); p.add_argument('--bg-zoom', type=float, default=1); p.add_argument('--bg-shift', type=float, default=0); p.add_argument('--ink', action='store_true'); p.add_argument('--tint'); p.add_argument('--sat', type=float, default=1); p.add_argument('--air', type=float, default=52); p.add_argument('--remove', nargs=4, type=float, action='append', default=[]); p.add_argument('--extend', action='store_true'); p.add_argument('--head-x', type=float, default=668); p.add_argument('--head-top', type=float, default=408); p.add_argument('--head-height', type=float, default=560); z = p.parse_args(); z.label_right, z.label_top = z.label or (460, z.head_top - 9)
W, H, K = 2160, 2700, 2
im = Image.open(z.photo).convert('RGB'); img = np.asarray(im, dtype=np.float64) / 255; h, w = img.shape[:2]; x0, y0, x1, y1 = z.head
def whole():
    "The photo as it is, scaled so the head (or the main thing) starts at --head-top, with the frame filled."
    s = max(1080 / w, (1350 - z.head_top) / (h - y0)) if z.extend else max(1080 / w, z.head_top / max(y0, 1), (1350 - z.head_top) / (h - y0))
    if z.extend and z.head_height != 560: s = max(s, z.head_height / (y1 - y0))
    S = s * K; sz = (round(w * S), round(h * S)); px = round(min(0, max(W - sz[0], z.head_x * K - (x0 + x1) / 2 * S))); py = round(z.head_top * K - y0 * S)
    if S > 2.1: print(f'WARNING: the photo is small (enlarged {S:.1f} times at export). Look for a larger original.')
    if x0 * S / K + px / K < z.label_right + 16 and py + y0 * S < (z.label_top + 88) * K and not z.extend: print(f'NOTE: the head reaches left of {z.label_right:.0f}, under the label. If hair touches the label, use --head-top {z.head_top + 85:.0f}.')
    if not z.extend and (y1 - y0) * s > 760: sys.exit('Not enough space above the head for the headline: use a cut-out (leave out --as-shot) or another photo.')
    P = np.asarray(im.resize(sz, Image.LANCZOS), dtype=np.float64)[max(0, -py):, -px:-px + W] / 255; py = max(0, py); P = P[:H - py]; out = np.zeros((H, W, 3)); out[py:] = P
    if py:
        band = P[:max(8, P.shape[0] // 60)]; low = ndi.gaussian_filter(band, (4, 24, 0)); rough = float(np.abs(np.diff(low.mean(0), axis=0)).max() * 24)
        if rough > .12: sys.exit(f'The top of this photo is not plain enough to carry upwards ({rough:.2f}, the limit is 0.12). Use a cut-out or another photo.')
        edge = ndi.gaussian_filter1d(band.mean(0), 70, axis=0, mode='nearest'); d = P.shape[0] // 8; slope = (P[:8].mean((0, 1)) - P[d:d + 8].mean((0, 1))) / d
        up = np.arange(py, 0, -1)[:, None, None]; out[:py] = np.clip(edge[None] + slope * np.minimum(up, 420) * .6, edge[None] * .62, edge[None] * 1.1)
        f = 160; t = np.linspace(0, 1, f)[:, None, None]; t = t * t * (3 - 2 * t); out[py:py + f] = edge[None] * (1 - t) + P[:f] * t
        hf = P[40:400] - ndi.gaussian_filter(P[40:400], (3, 3, 0)); g = np.random.default_rng(7).standard_normal((py + f, W)); g = ndi.gaussian_filter(g, .9); g /= g.std(); g *= min(.02, float(np.median(np.abs(hf))) * 1.48); g[py:] *= (1 - t[..., 0]); out[:py + f] += g[..., None]
    n = ndi.gaussian_filter(np.random.default_rng(8).standard_normal((H, W)), .9); out += (n / n.std())[..., None] * .008
    top = out[140:int(z.head_top * K) - 20]; lum = top @ np.array([.2126, .7152, .0722]); hi = float(np.percentile(ndi.uniform_filter(lum, 60), 97))
    if hi > .5: print(f'WARNING: bright areas behind the headline ({hi:.2f}, keep it under 0.50). White type will not read there: use a cut-out.')
    Image.fromarray((out * 255).clip(0, 255).astype('uint8')).save(z.out, quality=94, subsampling=0); c = out[int(z.head_top * K) - 20:int(z.head_top * K) + 120, 110:880].mean((0, 1)) * .8
    print(z.out, f'2160 x 2700 | photo at {s:.2f} | ground for the template: #' + ''.join(f'{round(v * 255):02X}' for v in c.clip(0, 1))); sys.exit()
if z.as_shot or z.extend: whole()
if not z.colour and not z.real and not z.whole and z.even is None: sys.exit('A cut-out needs --colour, the team colour.')
if z.matte:
    m = Image.open(z.matte); m = m.getchannel('A') if 'A' in m.getbands() else m.convert('L')
    if m.size != im.size: sys.exit(f'The matte is {m.size}, the photo is {im.size}: they must be the same size.')
else:
    try:
        if z.no_matte: raise ImportError
        from rembg import remove, new_session
    except ImportError:
        if z.whole: remove = None
        else: sys.exit('No --matte given and rembg is not installed. Remove the background in another tool and pass the PNG with --matte.')
    m = remove(im, session=new_session('birefnet-portrait'), only_mask=True).convert('L') if remove and not z.no_matte else Image.new('L', im.size)
a = np.asarray(m, dtype=np.float64) / 255; nomatte = a.max() < .5; occ = a.copy() if not nomatte else np.zeros_like(a)
if nomatte:                                                                 # no cut-out: the person is taken as a round head, and from the chin down the width of the head
    v, u = np.mgrid[0:h, 0:w]; occ[(((u - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2 + ((v - (y0 + y1) / 2) / ((y1 - y0) / 2)) ** 2 <= 1) | ((v > (y0 + y1) / 2) & (u > x0) & (u < x1))] = 1
def told(top, s, px, S):
    "Say it when the request could not be met exactly."
    x = (px + (x0 + x1) / 2 * S) / K; print(f'NOTE: zoom {s:.2f}, middle of the head at {x:.0f}, top of the head at {top:.0f}.')
    if abs(x - z.head_x) > 8: print(f'NOTE: head_x {z.head_x:.0f} is not possible at this zoom, because the photo would end inside the frame. Raise zoom a little to allow it.')
    if top - z.head_top > 8: print(f'NOTE: the person is {top - z.head_top:.0f}px lower than asked, to keep the space round the label clear. Moving head_x away from the label brings them back up.')
room = lambda top, s: max(s, top / max(y0, 1)) if z.whole and (y1 - y0) * top / max(y0, 1) <= 720 else s      # a photo with its own space above the head is used as it is
def pull(c, m):                                                             # the gap behind the person is filled smoothly from what is around it (push and pull)
    if min(m.shape) < 6: return np.broadcast_to((c * m[..., None]).sum((0, 1)) / max(m.sum(), 1e-6), c.shape).copy()
    H0, W0 = m.shape; mm = ndi.gaussian_filter(m, 1); cc = np.dstack([ndi.gaussian_filter(c[..., i] * m, 1) for i in range(3)]) / np.maximum(mm, 1e-6)[..., None]
    low = pull(cc[::2, ::2], np.clip(mm[::2, ::2] * 2, 0, 1)); up = np.dstack([ndi.gaussian_filter(np.asarray(Image.fromarray(low[..., i].astype('float32')).resize((W0, H0), Image.BICUBIC), dtype=float), 1.5) for i in range(3)])
    return c * m[..., None] + up * (1 - m[..., None])
def lens(G, r):
    "A round lens blur: lamps turn into discs, like a long lens."
    from scipy.signal import fftconvolve
    R = int(r) + 2; v, u = np.mgrid[-R:R + 1, -R:R + 1]; disc = np.clip(r + .5 - np.hypot(u, v), 0, 1); disc /= disc.sum()
    return np.dstack([fftconvolve(np.pad(G[..., i], R, mode='reflect'), disc, mode='valid') for i in range(3)]).clip(0)
def whole_photo():
    "The photograph as it was taken. Only its own background behind the headline goes softer, and it is carried up where the frame needs more room."
    top = z.head_top; lab = (42 - z.air, z.label_top - z.air, z.label_right + z.air, z.label_top + 78 + z.air)
    while True:                                                             # lower the person until the label has clear space on every side
        s = z.zoom or room(top, max(1080 / w, (1350 - top) / (h - y0))); S = s * K; sz = (round(w * S), round(h * S)); px = round(min(0, max(W - sz[0], z.head_x * K - (x0 + x1) / 2 * S))); py = round(top * K - y0 * S)
        u0, v0, u1, v1 = ((lab[0] * K - px) / S, (lab[1] * K - py) / S, (lab[2] * K - px) / S, (lab[3] * K - py) / S)
        if v1 <= 0 or occ[max(0, int(v0)):int(v1), max(0, int(u0)):int(u1)].max(initial=0) < .3: break
        top += 4
        if top > 760: sys.exit('No place for the label beside or above the head: try --head-x or another photo.')
    told(top, s, px, S)
    if S > 2.1: print(f'WARNING: the photo is small (enlarged {S:.1f} times at export). Look for a larger original.')
    if py <= 0: py = min(0, py)
    cut = lambda ch: np.asarray(Image.fromarray(ch.astype('float32')).resize(sz, Image.LANCZOS))[max(0, -py):, -px:-px + W]
    P = np.dstack([cut(img[..., i]) for i in range(3)]).clip(0, 1); A = cut(a).clip(0, 1); up = max(0, py); P, A = P[:H - up], A[:H - up]
    lin = P[::2, ::2] ** 2.2; hole = ndi.binary_dilation((A if not nomatte else cut(occ)[:H - up])[::2, ::2] > .03, iterations=10)
    for c0, d0, c1, d1 in z.remove: hole[max(0, int((d0 * S + py - up) / 2)):max(0, int((d1 * S + py - up) / 2)), max(0, int((c0 * S + px) / 2)):max(0, int((c1 * S + px) / 2))] = True
    bg = pull(lin, 1 - ndi.gaussian_filter(hole.astype(float), 2).clip(0, 1) if not hole.any() else 1 - np.maximum(hole, ndi.gaussian_filter(hole.astype(float), 2)))
    n0 = H // 2 - bg.shape[0]; reach = min(bg.shape[0] - 1, max(20, 90 * K // 2)); reach = max(3, min(reach, int(y0 * S / 2) - 24)) if nomatte else reach      # only the top 90px of the photo are carried up, slowly, so a lamp or a sign never repeats
    rows = np.arange(n0, 0, -1) / max(n0, 1) * reach; r0 = rows.astype(int); fr = (rows - r0)[:, None, None]; ext = bg[r0] * (1 - fr) + bg[np.minimum(r0 + 1, reach)] * fr; bg = np.concatenate([ext, bg]); soft = lens(bg, z.soft); soft = ndi.gaussian_filter(soft, (6, 6, 0))
    soft = np.dstack([np.asarray(Image.fromarray(soft[..., i].astype('float32')).resize((W, H), Image.BICUBIC)) for i in range(3)]).clip(0) ** (1 / 2.2)
    area = ndi.uniform_filter(soft[140:int((z.label_top + 78) * K)] @ np.array([.2126, .7152, .0722]), 60); hi, lo = float(np.percentile(area, 97)), float(np.percentile(area, 5))
    k = z.light or (float(np.clip(.66 / lo, 1, 1.4)) if z.ink else float(np.clip(.42 / hi, .6, 1)))
    base = np.zeros((H, W, 3)); base[up:] = P; AA = np.zeros((H, W)); AA[up:] = A; y = np.arange(H)[:, None]
    e0, e1 = max(up + 12, int((z.label_top + 40) * K)), int((top + .55 * (y1 - y0) * s) * K); e1 = max(e1, e0 + 260); e1, e0 = (int(top * K) - 8, int(top * K) - 260) if nomatte else (e1, e0); t = np.clip((e1 - y) / (e1 - e0), 0, 1); t = t * t * (3 - 2 * t)
    g = soft * k; y3 = g.mean(2, keepdims=True); g = y3 + (g - y3) * z.sat; b = (t * (1 - AA))[..., None]; out = base * (1 - b) + g.clip(0, 1) * b
    n = ndi.gaussian_filter(np.random.default_rng(7).standard_normal((H, W)), .9); n = (n / n.std())[..., None]; q = out.mean(2, keepdims=True).clip(0, 1); out += n * z.grain * (.55 + 1.5 * q * (1 - q)) * (.6 if nomatte else 1 - .8 * AA[..., None])      # the same grain from top to bottom, only a trace on the person
    print(f'whole photo: head top {top:.0f}, {up / K:.0f}px of background carried up, brightness behind the headline {hi:.2f} (darkest {lo:.2f}), exposure there x {k:.2f}')
    if z.ink and lo * k < .5: print('WARNING: too dark for ink type. Use white (leave out --ink).')
    if not z.ink and hi * k > .5: print('WARNING: too bright for white type. Choose a darker photo, or use --ink if the whole background is light.')
    c = out[int(z.label_top * K):int((z.label_top + 70) * K), 42 * K:int(z.label_right * K)].mean((0, 1)) * .8
    Image.fromarray((out * 255).clip(0, 255).astype('uint8')).save(z.out, quality=94, subsampling=0); print(z.out, f'2160 x 2700 | photo at {s:.2f} | ground for the template: #' + ''.join(f'{round(v * 255):02X}' for v in c.clip(0, 1))); sys.exit()
def beside(c, hole, seen):
    "Behind the person goes real background from the same photo, the same height, moved sideways in straight pieces (never bent round the outline), until every gap that shows is covered."
    H0, W0 = hole.shape; far = pull(c, 1 - np.maximum(hole, ndi.gaussian_filter(hole.astype(float), 2))); out = np.where(hole[..., None], far, c); left = hole & seen; x = np.arange(W0); q = 4
    for _ in range(8):
        if left.sum() < 40: break
        lo, ho = left[::q, ::q], hole[::q, ::q]; best = (0, None); n = lo.shape[1]; xs = np.arange(n)
        for flip in (0, 1):
            for d in range(-n + 8, n - 8, 4) if not flip else range(8, 2 * n - 8, 4):
                src = d - xs if flip else xs + d; ok = (src >= 2) & (src < n - 2); g = lo[:, ok] & ~ho[:, src[ok]]; v = g.sum()
                if v > best[0]: best = (v, (flip, d * q))
        if not best[1]: break
        flip, d = best[1]; src = d - x if flip else x + d; ok = (src >= 8) & (src < W0 - 8); src = np.clip(src, 0, W0 - 1); good = np.zeros_like(hole); good[:, ok] = ~hole[:, src[ok]]; use = good & hole & ndi.binary_dilation(left, iterations=12)
        m = np.clip(ndi.gaussian_filter(use.astype(float), 9) * 2 - .0, 0, 1) * good * hole; out = out * (1 - m[..., None]) + c[:, src] * m[..., None]; left &= ~use
    sm = np.maximum(hole, ndi.gaussian_filter(hole.astype(float), 3))[..., None]; return c * (1 - sm) + out * sm
def even_photo():
    "One background from edge to edge: the photo's own, enlarged until it fills the frame in one piece, with the same blur and the same grain everywhere. The people stay sharp and untouched."
    top = z.head_top; lab = (42 - z.air, z.label_top - z.air, z.label_right + z.air, z.label_top + 78 + z.air)
    while True:
        s = max(1080 / w, (1350 - top) / (h - y0)); S = s * K; sz = (round(w * S), round(h * S)); px = round(min(0, max(W - sz[0], z.head_x * K - (x0 + x1) / 2 * S))); py = round(top * K - y0 * S)
        u0, v0, u1, v1 = ((lab[0] * K - px) / S, (lab[1] * K - py) / S, (lab[2] * K - px) / S, (lab[3] * K - py) / S)
        if v1 <= 0 or a[max(0, int(v0)):int(v1), max(0, int(u0)):int(u1)].max(initial=0) < .3: break
        top += 4
        if top > 760: sys.exit('No place for the label beside or above the head: try --head-x or another photo.')
    told(top, s, px, S)
    try: from pymatting import estimate_foreground_ml as fg; F = fg(img, a)      # takes the old background out of the hair and the edges
    except ImportError: F = img; print('NOTE: pymatting is not installed. Check the edges closely.')
    def place(ch):
        q = np.asarray(Image.fromarray(ch.astype('float32')).resize(sz, Image.LANCZOS)); o = np.zeros((H, W)); Y = max(0, py); q = q[max(0, -py):, -px:-px + W][:H - Y]; o[Y:Y + q.shape[0]] = q; return o
    P = np.dstack([place(F[..., i]) for i in range(3)]).clip(0, 1); A = place(a).clip(0, 1)[..., None]
    Z = S * z.zoom if z.zoom else max(S, H / h, (H - min(0, py)) / h if py < 0 else 0); Z = max(Z, H / h, W / w); bw, bh = round(w * Z), round(h * Z); cx = (W / 2 - px) / S      # the same part of the crowd stays behind the people
    bx = int(np.clip(W / 2 - cx * Z, W - bw, 0)); by = int(np.clip(round(z.bg_y * K) if z.bg_y else min(0, round(top * K - y0 * Z)) if z.zoom else 0, H - bh, 0))
    q = 2; small = np.asarray(im.resize((bw // q, bh // q), Image.LANCZOS), dtype=np.float64) / 255; hole = np.asarray(Image.fromarray((a * 255).astype('uint8')).resize((bw // q, bh // q), Image.LANCZOS)) > 8; hole = ndi.binary_dilation(hole, iterations=8)
    for c0, d0, c1, d1 in z.remove: hole[int(d0 * Z / q):int(d1 * Z / q), int(c0 * Z / q):int(c1 * Z / q)] = True
    seen = np.zeros(hole.shape, bool); sv = A[::q, ::q, 0] < .98; ys, xs = -by // q, -bx // q; hh, ww = min(sv.shape[0], hole.shape[0] - ys), min(sv.shape[1], hole.shape[1] - xs); seen[ys:ys + hh, xs:xs + ww] = sv[:hh, :ww]
    G = beside(small ** 2.2, hole, seen); G = lens(G, z.even) if z.even >= 1 else G; G = G[-by // q:-by // q + H // q, -bx // q:-bx // q + W // q]
    G = np.dstack([np.asarray(Image.fromarray(G[..., i].astype('float32')).resize((W, H), Image.BICUBIC)) for i in range(3)]).clip(0) ** (1 / 2.2)
    area = ndi.uniform_filter(G[140:int((z.label_top + 78) * K)] @ np.array([.2126, .7152, .0722]), 60); hi, lo = float(np.percentile(area, 97)), float(np.percentile(area, 5)); k = z.light or (float(np.clip(.66 / lo, 1, 1.4)) if z.ink else float(np.clip(.42 / hi, .55, 1)))
    G = G * k; y3 = G.mean(2, keepdims=True); G = (y3 + (G - y3) * z.sat).clip(0, 1); n = ndi.gaussian_filter(np.random.default_rng(7).standard_normal((H, W)), 1.0); n = (n / n.std())[..., None]
    y = G.mean(2, keepdims=True); G = G + n * z.grain * (.55 + 1.5 * y * (1 - y)); out = P * A + G * (1 - A) + n * .006 * A      # the grain is on the background; the people only get a trace of it
    print(f'even background: head top {top:.0f}, background at {Z / S:.2f} of the people, blur {z.even:.0f}, brightness behind the headline {hi:.2f} (darkest {lo:.2f}), exposure x {k:.2f}')
    if z.ink and lo * k < .5: print('WARNING: too dark for ink type.')
    if not z.ink and hi * k > .5: print('WARNING: too bright for white type. Choose a darker photo, or use --light.')
    c = out[int(z.label_top * K):int((z.label_top + 70) * K), 42 * K:int(z.label_right * K)].mean((0, 1)) * .8
    Image.fromarray((out * 255).clip(0, 255).astype('uint8')).save(z.out, quality=94, subsampling=0); print(z.out, f'2160 x 2700 | photo at {s:.2f} | ground for the template: #' + ''.join(f'{round(v * 255):02X}' for v in c.clip(0, 1))); sys.exit()
if z.even is not None: even_photo()
if z.whole: whole_photo()
if a[0, int(x0):int(x1)].mean() > .12: sys.exit("The top of the head is cut off by the photo's own edge. It cannot be hidden: choose another photo.")
s = z.head_height / (y1 - y0); need = (1350 - z.head_top) / (h - y0)
if need > s * 1.12: print(f'WARNING: not enough body under the chin. The head would be {need / s:.2f} times the usual size. Choose a photo that shows more of the chest.')
s = max(s, need)
if s * K > 2.1: print(f'WARNING: the photo is small (enlarged {s * K:.1f} times at export). Look for a larger original.')
try:
    from pymatting import estimate_alpha_cf, estimate_foreground_ml
except ImportError: estimate_alpha_cf = estimate_foreground_ml = None; print('NOTE: pymatting is not installed, so the matte is used as it is. Check the hair closely.')
if estimate_alpha_cf and not z.cap:
    hh, hw = y1 - y0, x1 - x0; bx0, by0, bx1, by1 = (int(v) for v in (max(0, x0 - .35 * hw), max(0, y0 - .2 * hh), min(w, x1 + .35 * hw), min(h, y1 + .1 * hh)))
    q = min(1, 900 / (by1 - by0)); size = (round((bx1 - bx0) * q), round((by1 - by0) * q)); e = max(3, round(size[1] * .014))
    c = np.asarray(im.crop((bx0, by0, bx1, by1)).resize(size, Image.LANCZOS), dtype=np.float64) / 255
    hm = np.asarray(Image.fromarray((a[by0:by1, bx0:bx1] * 255).astype('uint8')).resize(size, Image.LANCZOS), dtype=np.float64) / 255
    tri = np.full(hm.shape, .5); tri[ndi.binary_erosion(hm > .95, iterations=e, border_value=1)] = 1; tri[~ndi.binary_dilation(hm > .08, iterations=2 * e)] = 0
    al = np.clip((estimate_alpha_cf(c, tri) - .04) / .92, 0, 1); al = np.asarray(Image.fromarray(al.astype('float32')).resize((bx1 - bx0, by1 - by0), Image.BICUBIC)).clip(0, 1)
    fade = np.clip((y1 - np.arange(by0, by1)) / (.12 * hh), 0, 1)[:, None]; a[by0:by1, bx0:bx1] = al * fade + a[by0:by1, bx0:bx1] * (1 - fade)   # the whole-body matte takes over at the chin
if z.cap:
    keep = ndi.binary_opening(a > .5, iterations=max(2, round(h * .0035))); a = a * np.clip(ndi.gaussian_filter(ndi.binary_dilation(keep, iterations=3).astype(float), 1), 0, 1)   # drops a stray radio cable or strap
    a = np.clip((a - .12) / .80, 0, 1)      # a firm edge, no haze of the old background
F = estimate_foreground_ml(img, a) if estimate_foreground_ml else img
S = s * K; sz = (round(w * S), round(h * S)); px, py = round(z.head_x * K - (x0 + x1) / 2 * S), round(z.head_top * K - y0 * S)
if z.real:                                                                    # a person cut by the photo's own side edge stands against the frame's edge, so the cut never shows
    if a[int(h * .8):, -4:].mean() > .15: px = W - sz[0]
    elif a[int(h * .8):, :4].mean() > .15: px = 0
def real():
    "The photo's own background behind the person: enlarged until it reaches the top of the frame, out of focus like a long lens, no flat colour and no shadow."
    q = 2; w2, h2 = w // q, h // q; lin = np.asarray(im.resize((w2, h2), Image.LANCZOS), dtype=np.float64) / 255; lin = lin ** 2.2
    hole = np.asarray(Image.fromarray((a * 255).astype('uint8')).resize((w2, h2), Image.LANCZOS)) > 8; hole = ndi.binary_dilation(hole, iterations=max(4, h2 // 110))
    for u0, v0, u1, v1 in z.remove: hole[int(v0 / q):int(v1 / q), int(u0 / q):int(u1 / q)] = True
    def pull(c, m):                                                         # the gap behind the person is filled smoothly from what is around it (push and pull)
        if min(m.shape) < 6: return np.broadcast_to((c * m[..., None]).sum((0, 1)) / max(m.sum(), 1e-6), c.shape).copy()
        H0, W0 = m.shape; mm = ndi.gaussian_filter(m, 1); cc = np.dstack([ndi.gaussian_filter(c[..., i] * m, 1) for i in range(3)]) / np.maximum(mm, 1e-6)[..., None]
        low = pull(cc[::2, ::2], np.clip(mm[::2, ::2] * 2, 0, 1)); up = np.dstack([ndi.gaussian_filter(np.asarray(Image.fromarray(low[..., i].astype('float32')).resize((W0, H0), Image.BICUBIC), dtype=float), 1.5) for i in range(3)])
        return c * m[..., None] + up * (1 - m[..., None])
    hd = ndi.gaussian_filter(ndi.binary_dilation(hole, iterations=3).astype(float), 2); fill = pull(lin, 1 - np.where(hole, 1, hd))
    Z = max(S * z.bg_zoom, W / w, H / h); bw, bh = round(w * Z), round(h * Z); bx = int(np.clip(round(px + sz[0] / 2 - bw / 2 + z.bg_shift * K), W - bw, 0)); by = min(0, max(H - bh, min(0, py)))
    G = np.dstack([np.asarray(Image.fromarray(fill[..., i].astype('float32')).resize((bw // 2, bh // 2), Image.BICUBIC)) for i in range(3)])
    from scipy.signal import fftconvolve
    r = z.blur; R = int(r) + 2; v, u = np.mgrid[-R:R + 1, -R:R + 1]; disc = np.clip(r + .5 - np.hypot(u, v), 0, 1); disc /= disc.sum()      # a round lens blur in linear light, so lamps turn into discs
    G = np.dstack([fftconvolve(np.pad(G[..., i], R, mode='reflect'), disc, mode='valid') for i in range(3)]).clip(0)[-by // 2:-by // 2 + H // 2, -bx // 2:-bx // 2 + W // 2]
    G = np.dstack([np.asarray(Image.fromarray(G[..., i].astype('float32')).resize((W, H), Image.BICUBIC)) for i in range(3)]).clip(0) ** (1 / 2.2)
    hi = float(np.percentile(ndi.uniform_filter(G[140:int(z.label_top * K)] @ np.array([.2126, .7152, .0722]), (60, 60)), 97)); lo = float(np.percentile(ndi.uniform_filter(G[140:int(z.label_top * K)] @ np.array([.2126, .7152, .0722]), (60, 60)), 5))
    if z.ink: k = z.light or float(np.clip(.66 / lo, 1, 1.5))
    else: k = z.light or float(np.clip(.46 / hi, .6, 1))
    if z.tint:                                                               # the team's colour laid into the real background: its lights and darks stay, its hue goes
        y = (G @ np.array([.2126, .7152, .0722]))[..., None]; c = np.array([int(z.tint.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]); m = float(np.median(y)); G = .5 * np.clip(c * (.35 + .65 * y / m), 0, 1) / k + .5 * G
    if z.sat != 1: y = G.mean(2, keepdims=True); G = (y + (G - y) * z.sat).clip(0, 1)
    print(f'background: zoom {Z / S:.2f}, brightness behind the headline {hi:.2f}, exposure x {k:.2f}')
    if z.ink and lo * k < .5: print('WARNING: too dark for ink type. Use white (leave out --ink).')
    if not z.ink and not z.tint and hi * k > .52: print('WARNING: still bright behind the headline. White type will not read there: try --light 0.6 or another photo.')
    return (G * k).clip(0, 1)
if not z.real: r, g, b = (int(z.colour.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)); 
if not z.real: hu, l, sa = colorsys.rgb_to_hls(r, g, b)
if not z.real: D, M, L = np.array(colorsys.hls_to_rgb(hu, l * .66, sa)), np.array((r, g, b)), np.array(colorsys.hls_to_rgb(hu, min(.6, l * 1.42), sa * .86))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float64); t = np.clip(1 - np.hypot((xx - W * .80) / W, (yy - H * .50) / H * 1.05) / .95, 0, 1); t = (t * t * (3 - 2 * t))[..., None]
if px > 0 and a[int(h * .9):, :3].mean() > .3 or px + sz[0] < W and a[int(h * .9):, -3:].mean() > .3: print('WARNING: the person is cut off by the edge of the photo inside the frame. Change --head-x or choose another photo.')
def place(ch):
    q = np.asarray(Image.fromarray(ch.astype('float32')).resize(sz, Image.LANCZOS)); o = np.zeros((H, W)); sx, sy = max(0, -px), max(0, -py); X, Y = max(px, 0), max(py, 0); n, k = min(W - X, sz[0] - sx), min(H - Y, sz[1] - sy)
    o[Y:Y + k, X:X + n] = q[sy:sy + k, sx:sx + n]; return o
qa = np.asarray(Image.fromarray(a.astype('float32')).resize((max(1, sz[0] // 8), max(1, sz[1] // 8)), Image.BILINEAR)) > .3; base_py = py      # keep clear air round the label: lower the person until nobody is nearer than --air
for d in range(0, 260, 4):
    u0, v0, u1, v1 = (v / 8 for v in ((42 - z.air) * K - px, (z.label_top - z.air) * K - py - d * K, (z.label_right + z.air) * K - px, (z.label_top + 78 + z.air) * K - py - d * K))
    if not qa[max(0, int(v0)):max(0, int(v1)), max(0, int(u0)):max(0, int(u1))].any(): break
py += d * K
if d: print(f'the person is {d}px lower than asked, so the label has {z.air:.0f}px of clear space round it')
G = real() if z.real else np.where(t < .5, D + (M - D) * t * 2, M + (L - M) * (t * 2 - 1))
A = np.clip(place(a), 0, 1)[..., None]; P = np.clip(np.dstack([place(F[..., i]) for i in range(3)]), 0, 1)
LB = (slice(int((z.label_top - 4) * K), int((z.label_top + 78) * K)), slice(40 * K, int((z.label_right + 16) * K)))
if A[LB].max() > .25: print(f'WARNING: the person touches the Breaking label. Move them right (--head-x {z.head_x + 60:.0f} or more) or down (--head-top {z.head_top + 85:.0f}).')
wrap = np.clip(ndi.gaussian_filter(1 - A[..., 0], 16), 0, 1)[..., None] * A; P = 1 - (1 - P) * (1 - G * wrap * (.2 if z.real else .38)); out = P * A + G * (1 - A)
n = ndi.gaussian_filter(np.random.default_rng(7).standard_normal((H, W)), .9); n = (n / n.std())[..., None]
if z.real: y = out.mean(2, keepdims=True).clip(0, 1); out += n * z.grain * (.45 + 2.2 * y * (1 - y))      # one grain over the person and the background, so they read as one photograph
else: out += n * .011 * (1 - A * .55)
Image.fromarray((out * 255).clip(0, 255).astype('uint8')).save(z.out, quality=94, subsampling=0)
c = out[LB].mean((0, 1)) * .8 if z.real else D * .5 + M * .5
print(z.out, f'2160 x 2700 | photo at {s:.2f} | ground for the template: #' + ''.join(f'{round(v * 255):02X}' for v in c.clip(0, 1)))
