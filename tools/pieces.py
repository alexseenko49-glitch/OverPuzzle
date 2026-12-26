"""OverPuzzle chess pieces: original flat Staunton-style icons drawn from curves."""
import numpy as np, math
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from tex3d import spline, hexc

PAL = {'w': dict(fill='f7f7f4', shade='d9d8d2', line='3b3a38', edge='ffffff', inner='8d8b85'),
       'b': dict(fill='4b4a48', shade='353432', line='1f1e1d', edge='85827d', inner='1f1e1d')}
C = 128
def sym(pts):
    """right-hand profile [(half width, y[,corner])] from top to bottom -> closed symmetric outline"""
    r = spline([(p[0], p[1], *p[2:]) for p in pts], False)
    return [(C+x, y) for x, y in r]+[(C-x, y) for x, y in reversed(r)]
def poly(pts): return lambda d, s, v=255: d.polygon([(x*s, y*s) for x, y in pts], fill=v)
def ell(cx, cy, rx, ry=None):
    ry = ry or rx; return lambda d, s, v=255: d.ellipse([(cx-rx)*s, (cy-ry)*s, (cx+rx)*s, (cy+ry)*s], fill=v)
def rr(hw, y0, y1, r): return lambda d, s, v=255: d.rounded_rectangle([(C-hw)*s, y0*s, (C+hw)*s, y1*s], r*s, fill=v)
def cut(a, *b):
    def f(d, s, v=255):
        a(d, s, v)
        for q in b: q(d, s, 0)
    return f

FOOT = [rr(65, 207, 232, 7), rr(53, 193, 210, 7)]
def body(top, w, foot=47, belly=0): return poly(sym([(w, top, 1), (w-1.5, top+16), (w+3+belly, 150), (w+13+belly, 176), (foot, 196, 1)]))

HEAD = [(82, 198, 1), (80, 181), (87, 161), (101, 143), (111, 128), (113, 117, 1), (101, 122), (88, 122), (77, 128), (69, 136), (59, 139), (50, 135), (43, 126), (41, 115), (47, 104), (56, 92),
        (64, 77), (73, 62), (85, 50), (92, 43, 1), (96, 21, 1), (109, 40, 1), (133, 45), (157, 60), (175, 84), (186, 116), (189, 152), (184, 198, 1)]
MANE = [(109, 40, 1), (133, 45), (157, 60), (175, 84), (186, 116), (189, 152), (184, 198, 1), (164, 198, 1), (168, 176), (164, 160, 1), (171, 146), (161, 128, 1), (164, 115), (150, 99, 1), (150, 88), (133, 77, 1), (129, 67), (112, 62, 1), (106, 52)]

def shapes(k):
    if k == 'p': return [ell(C, 77, 36), body(118, 19), rr(36, 110, 123, 6)]
    if k == 'b':
        m = poly(sym([(0, 40), (12, 47), (30, 72), (35, 93), (22, 117, 1), (0, 118)]))
        sl = poly([(139, 82), (145, 86), (164, 56), (158, 52)])
        return [ell(C, 35, 10.5), cut(m, sl), body(122, 18), rr(35, 113, 126, 6)]
    if k == 'r':
        t = poly([(C-49, 48), (C-27, 48), (C-27, 63), (C-11, 63), (C-11, 48), (C+11, 48), (C+11, 63), (C+27, 63), (C+27, 48), (C+49, 48), (C+49, 85), (C+36, 99), (C-36, 99), (C-49, 85)])
        return [body(104, 32, 50, -1), t, rr(38, 97, 110, 5)]
    if k == 'q':
        T = [(-58, 62), (-31, 46), (0, 39), (31, 46), (58, 62)]
        P = [(C-28, 118)]
        for i, (x, y) in enumerate(T):
            P.append((C+x, y))
            if i < 4: P.append((C+[-38, -13, 13, 38][i], [90, 82, 82, 90][i]))
        P.append((C+28, 118))
        return [poly(P)]+[ell(C+x, y-1, 8.2) for x, y in T]+[body(124, 20, 49), rr(38, 113, 126, 6)]
    if k == 'k':
        cr = poly([(C-4.5, 56), (C-5.5, 45), (C-17, 46.5), (C-17, 33.5), (C-5.5, 35), (C-7, 22), (C+7, 22), (C+5.5, 35), (C+17, 33.5), (C+17, 46.5), (C+5.5, 45), (C+4.5, 56)])
        return [cr, poly(sym([(0, 52), (22, 55), (43, 66), (47, 77), (40, 95), (28, 118, 1), (0, 118)])), body(124, 20, 49), rr(38, 113, 126, 6)]
    if k == 'n': return [poly(spline(HEAD)), poly(spline(MANE))]

def lines(k):
    """thin carved lines: (points, width, dark?)"""
    if k == 'n':
        S = lambda p: spline(p, False)
        return [(S([(114, 116), (124, 106), (127, 93), (121, 80)]), 2.6), (S([(44, 124), (54, 122), (63, 125)]), 2.6),
                (S([(178, 104), (166, 93), (156, 91)]), 2.), (S([(187, 137), (178, 125), (167, 121)]), 2.), (S([(188, 168), (180, 156), (170, 152)]), 2.), (S([(160, 64), (148, 66), (138, 72)]), 2.)]
    if k == 'k': return [(spline([(C-44, 83), (C, 91), (C+44, 83)], False), 2.4)]
    if k == 'q': return [(spline([(C-34, 103), (C, 109), (C+34, 103)], False), 2.4)]
    return []

def raster(fn, S, s):
    im = Image.new('L', (S, S), 0); fn(ImageDraw.Draw(im), s); return np.asarray(im) > 127
def edt(m): return ndi.distance_transform_edt(m)

def draw(name, s=6, size=256):
    """high-resolution RGBA float image (size*s)"""
    p = PAL[name[0]]; k = name[1]; S = size*s; comps = [raster(f, S, s) for f in FOOT+shapes(k)]
    if k == 'n': comps[2] = comps[2] | comps[3]
    U = np.any(comps, 0); w = 5.2*s     # outline lies half outside, half inside
    img = np.ones((S, S, 3))*hexc(p['fill']); ln = np.zeros((S, S)); order = list(range(len(comps)))
    if k != 'n': order = [1, 0]+order[2:]
    else: order = [1, 0, 2]
    yy, xx = np.mgrid[0:S, 0:S]
    for i in order:
        m = comps[i]; ys, xs = np.where(m); wd = np.ptp(xs)/2
        ln = np.where(m, 0, ln)                       # nearer part hides older lines
        sh = max(6*s, wd*.42); d = edt(np.roll(m, -int(sh), 1) & m)     # one soft shade zone on the right
        sm = m & ~(np.roll(m, -int(sh), 1)); a = ndi.gaussian_filter(sm.astype(float), 2.6*s)
        a = np.clip((a-.3)/.4, 0, 1) if wd > 9*s else 0*a
        base = np.ones((S, S, 3))*hexc(p['fill']); base = base*(1-a[..., None])+hexc(p['shade'])*a[..., None]
        q = edt(m); lx = np.roll(m, int(2.2*s), 1); le = np.clip(1-np.abs(q-3.7*s)/(1.2*s), 0, 1)*ndi.gaussian_filter((m & ~np.roll(m, int(6*s), 1)).astype(float), .6*s)
        if name[0] == 'b': le = np.maximum(le, .32*np.clip(1-np.abs(q-3.5*s)/(1.*s), 0, 1))
        base = base*(1-le[..., None])+hexc(p['edge'])*le[..., None]
        img = np.where(m[..., None], base, img); e = np.clip((2.0*s-q)+.5, 0, 1)*m; ln = np.maximum(ln, e)
    im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im)
    for pts, lw in lines(k):
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(math.dist(a, b)*s/2))
            for j in range(n+1):
                x = (a[0]+(b[0]-a[0])*j/n)*s; y = (a[1]+(b[1]-a[1])*j/n)*s; r = lw*s/2; d.ellipse([x-r, y-r, x+r, y+r], fill=255)
    if k == 'n':
        M = raster(shapes('n')[1], S, s); q = edt(M); me = M & (q < 2.4*s); Image.Image.paste(im, 255, (0, 0), Image.fromarray((me & U).astype(np.uint8)*255))
        d.polygon([(x*s, y*s) for x, y in spline([(78, 78, 1), (87, 71), (96, 74, 1), (87, 80)])], fill=255)       # carved eye notch
        d.polygon([(x*s, y*s) for x, y in spline([(50, 113, 1), (55, 108), (59, 112), (54, 116)])], fill=255)       # nostril
    ln = np.maximum(ln, np.asarray(im)/255*U)
    if name[0] == 'b' and k == 'n':       # carved lines get a faint lit lip on black
        lip = np.clip(ndi.gaussian_filter(np.asarray(im)/255., .5*s), 0, 1); lip = np.roll(lip, (int(1.4*s), int(1.4*s)), (0, 1))*U*(1-ln); img = img*(1-.35*lip[..., None])+hexc(p['edge'])*.35*lip[..., None]
    img = img*(1-ln[..., None])+hexc(p['line'])*ln[..., None]
    q = edt(~U); A = np.clip(3.2*s-q+.5, 0, 1); img = np.where(U[..., None], img, hexc(p['line']))
    q2 = edt(U); o = np.clip(1.8*s-q2+.5, 0, 1)*U; img = img*(1-o[..., None])+hexc(p['line'])*o[..., None]
    return np.dstack([img, A])

def down(a, n):
    h, w = a.shape[:2]; p = (a[..., :3]*a[..., 3:]).reshape(h//n, n, w//n, n, 3).mean((1, 3)); A = a[..., 3].reshape(h//n, n, w//n, n).mean((1, 3))
    return np.dstack([p/np.maximum(A, 1e-6)[..., None], A])

def make(name, s=6):
    a = draw(name[:2], s)
    if name.endswith('sleep'):
        pm = np.dstack([a[..., :3]*a[..., 3:], a[..., 3]]); im = np.dstack([np.asarray(Image.fromarray(pm[..., i].astype(np.float32)).rotate(-78, Image.BICUBIC, center=(128*s, 150*s))) for i in range(4)])
        ys, xs = np.where(im[..., 3] > .5); im = np.roll(im, (int(232*s-ys.max()), int(128*s-(xs.min()+xs.max())/2)), (0, 1))
        A = np.clip(im[..., 3], 0, 1); c = im[..., :3]/np.maximum(A, 1e-6)[..., None]; g = c.mean(2, keepdims=True)
        c = (c*.55+g*.45)*.86+hexc('5a5f70')*.13; a = np.dstack([c, A])
    return down(a, s)

NAMES = ['wp', 'wn', 'wb', 'wr', 'wq', 'wk', 'bp', 'bn', 'bb', 'br', 'bq', 'bk', 'bp_sleep']
