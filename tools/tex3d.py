"""Tiny SDF renderer (numpy only) used to paint OverPuzzle pieces and props.
Units are output pixels of a 256px sprite; origin = base centre, y up, z to the viewer."""
import numpy as np, math
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

def hexc(h):
    h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], float) / 255

OUT = hexc('1d1a2b')

def spline(pts, closed=True, n=14):
    """Catmull-Rom through pts; a point given as (x, y, 1) is a sharp corner."""
    P = [(p[0], p[1]) for p in pts]; C = [len(p) > 2 and p[2] for p in pts]
    N = len(P); out = []
    for i in range(N if closed else N - 1):
        p1, p2 = np.array(P[i], float), np.array(P[(i+1) % N], float)
        p0 = p1 if (C[i] or (not closed and i == 0)) else np.array(P[i-1], float)
        p3 = p2 if (C[(i+1) % N] or (not closed and i == N-2)) else np.array(P[(i+2) % N], float)
        for k in range(n):
            t = k / n
            q = .5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3)
            out.append((q[0], q[1]))
    if not closed: out.append(P[-1])
    return out

class Field:
    """2D signed distance field rasterised from a drawing made of shapes."""
    G = 4; X0 = -170; Y0 = -100; W = 340; H = 370
    def __init__(s):
        s.im = Image.new('L', (s.W*s.G, s.H*s.G), 0); s.d = ImageDraw.Draw(s.im)
    def _t(s, pts): return [((p[0]-s.X0)*s.G, (p[1]-s.Y0)*s.G) for p in pts]
    def poly(s, pts, v=255): s.d.polygon(s._t(pts), fill=v); return s
    def curve(s, pts, v=255): return s.poly(spline(pts), v)
    def ell(s, cx, cy, rx, ry, v=255):
        a, b = s._t([(cx-rx, cy-ry), (cx+rx, cy+ry)]); s.d.ellipse([a[0], a[1], b[0], b[1]], fill=v); return s
    def rect(s, x0, y0, x1, y1, r=0, v=255):
        a, b = s._t([(x0, y0), (x1, y1)]); s.d.rounded_rectangle([a[0], a[1], b[0], b[1]], r*s.G, fill=v); return s
    def side(s, pts, v=255):
        """Symmetric body from a list of (radius, y) going up."""
        c = spline(pts, closed=False)
        return s.poly(c + [(-x, y) for x, y in reversed(c)], v)
    def bake(s, smooth=1.2):
        m = np.asarray(s.im) > 127
        d = ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)
        s.f = ndi.gaussian_filter(d / s.G, smooth*s.G).astype(np.float32); return s
    def __call__(s, x, y):
        gx = (x-s.X0)*s.G; gy = (y-s.Y0)*s.G
        cx = np.clip(gx, 0, s.W*s.G-1); cy = np.clip(gy, 0, s.H*s.G-1)
        return ndi.map_coordinates(s.f, [cy, cx], order=1) + np.hypot(gx-cx, gy-cy)/s.G*.7

# --- primitives -----------------------------------------------------------
def lathe(field, cx=0, cz=0):
    return lambda p: field(np.hypot(p[:, 0]-cx, p[:, 2]-cz), p[:, 1])
def extrude(field, T, R=None, z=0, bend=0):
    R = T if R is None else R
    def f(p):
        q0 = field(p[:, 0], p[:, 1]) + R; q1 = np.abs(p[:, 2]-z-bend*p[:, 0]) - T + R
        return np.hypot(np.maximum(q0, 0), np.maximum(q1, 0)) + np.minimum(np.maximum(q0, q1), 0) - R
    return f
def sphere(c, r): return lambda p: np.linalg.norm(p-np.array(c), axis=1) - r
def ellips(c, r):
    c = np.array(c, float); r = np.array(r, float)
    def f(p):
        q = (p-c)/r; k = np.linalg.norm(q, axis=1); g = np.linalg.norm(q/r, axis=1)
        return k*(k-1)/np.maximum(g, 1e-6)
    return f
def box(c, h, r=0):
    c = np.array(c, float); h = np.array(h, float) - r
    def f(p):
        q = np.abs(p-c)-h
        return np.linalg.norm(np.maximum(q, 0), axis=1)+np.minimum(q.max(1), 0)-r
    return f
def torus(y, R, rx, ry):
    def f(p):
        q0 = (np.hypot(p[:, 0], p[:, 2])-R)/rx; q1 = (p[:, 1]-y)/ry
        return (np.hypot(q0, q1)-1)*min(rx, ry)
    return f
def capsule(a, b, r):
    a = np.array(a, float); b = np.array(b, float); ab = b-a
    def f(p):
        t = np.clip(((p-a)@ab)/(ab@ab), 0, 1)
        return np.linalg.norm(p-a-t[:, None]*ab, axis=1)-r
    return f
def rot(f, axis, deg, piv=(0, 0, 0)):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); piv = np.array(piv, float)
    i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]
    def g(p):
        q = p-piv; o = q.copy()
        o[:, i] = c*q[:, i]+s*q[:, j]; o[:, j] = -s*q[:, i]+c*q[:, j]
        return f(o+piv)
    return g
def sub(f, *gs):
    def h(p):
        d = f(p)
        for g in gs: d = np.maximum(d, -g(p))
        return d
    return h
def uni(*fs): return lambda p: np.min([f(p) for f in fs], axis=0)
def suni(k, *fs):
    def h(p):
        d = fs[0](p)
        for f in fs[1:]:
            e = f(p); t = np.clip(.5+.5*(e-d)/k, 0, 1); d = e*(1-t)+d*t-k*t*(1-t)
        return d
    return h
def inter(f, g): return lambda p: np.maximum(f(p), g(p))

# --- materials: 4 stop ramp, rim colour, rim strength, specular, metalness ---
def M(a, b, c, d, rim='ffe9b0', rs=.5, spec=.35, metal=0, emit=0, gl=50):
    return dict(r=np.array([hexc(x) for x in (a, b, c, d)]), rim=hexc(rim), rs=rs, spec=spec, metal=metal, emit=emit, gl=gl)
MAT = dict(
    ivory=M('7b6480', 'cfae96', 'f4e3bf', 'fffaea', 'fff0c0', .45, .35),
    ivory2=M('6f5474', 'b98f7c', 'e3c594', 'fbe9bf', 'fff0c0', .4, .3),
    char=M('1f1a36', '39325a', '5b5282', '9a93c6', '86a6ff', .75, .45),
    char2=M('1a1530', '2e274b', '473f6c', '7d78ac', '86a6ff', .7, .4),
    steel=M('2f3358', '5b6596', '94a4d6', 'e2ecff', '9fc0ff', .6, .8, .5),
    gold=M('7c3b1c', 'cf8425', 'f6c648', 'fff3b0', 'fff0b0', .5, .9, .8),
    scarf=M('8a4312', 'd98e22', 'f7c648', 'ffe996', 'fff3c0', .5, .15),
    scarf2=M('7a3510', 'b96f16', 'dca02e', 'f3cb62', 'fff3c0', .4, .1),
    red=M('5a1032', 'b0283f', 'e2434b', 'ff9a8a', 'ffc0a0', .5, .7),
    teal=M('0b3e55', '12908f', '26d9c7', 'c8fff2', 'c0fff4', .6, .9),
    cap=M('16204c', '28468a', '3a72b8', '7fc4ea', 'a0c8ff', .6, .15),
    white=M('8a86b0', 'c9c8e6', 'f2f1ff', 'ffffff', 'ffffff', .4, .15),
    wood=M('12132c', '20244c', '343b72', '6a78b8', '9fc0ff', .45, .4),
    wood2=M('28101d', '542619', '864822', 'bb7a3b', 'ffd08a', .4, .2),
    stone=M('2f3352', '5c6484', '8f98ac', 'd3dad6', 'e8f0d8', .4, .1),
    velvet=M('32103f', '5f1f63', '93357f', 'd673a8', 'ffb0d0', .7, .1),
    marble=M('14172e', '262c52', '41497c', '8890c4', '9fc0ff', .6, .7),
    glow=M('f2a93a', 'ffd666', 'fff0a8', 'ffffff', 'ffffff', .3, .3, 0, .8),
    trim=M('5d5488', '9a8fc4', 'd4c9f0', 'f6f0ff', 'ffffff', .4, .15),
    dark=M('0b0a18', '15132a', '221e3e', '3a3560', '86a6ff', .2, .2),
)
def ramp(m, t):
    t = np.clip(t, 0, 1)*3; i = np.minimum(t.astype(int), 2); f = (t-i)[:, None]
    f = f*f*(3-2*f); return m['r'][i]*(1-f)+m['r'][i+1]*f

def nrm(v): return v/np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)

def render(parts, size=256, ss=4, pitch=14, base=(128, 216), overlay=None, outline=4.2, inner=1.7,
           zoom=1., halo=None, shadows=True, under=None, rimline=None):
    """parts: list of (sdf, material name). Returns float RGBA (straight alpha) size x size."""
    S = size*ss; a = math.radians(pitch); ca, sa = math.cos(a), math.sin(a)
    yy, xx = np.mgrid[0:S, 0:S]; px = ((xx+.5)/ss-base[0])/zoom; py = (base[1]-(yy+.5)/ss)/zoom
    F = np.array([0, -sa, -ca]); U = np.array([0, ca, -sa]); RR = np.array([1., 0, 0])
    O = px.ravel()[:, None]*RR+py.ravel()[:, None]*U-F*320
    N = S*S; t = np.zeros(N); act = np.arange(N); hit = np.zeros(N, bool)
    for it in range(110):
        p = O[act]+t[act][:, None]*F
        d = np.min([f(p) for f, _ in parts], axis=0)
        h = d < .12; hit[act[h]] = True; t[act] += d*.85
        act = act[(~h) & (t[act] < 640)]
        if not len(act): break
    idx = np.where(hit)[0]; P = O[idx]+t[idx][:, None]*F
    D = np.array([f(P) for f, _ in parts]); ids = D.argmin(0)
    sc = lambda q: np.min([f(q) for f, _ in parts], axis=0)
    n = np.zeros_like(P); e = .9
    for k in range(3):
        v = np.zeros(3); v[k] = e; n[:, k] = sc(P+v)-sc(P-v)
    n = nrm(n)
    ao = np.zeros(len(P))
    for k, h in enumerate((3, 8, 16, 28)): ao += np.clip(h-sc(P+n*h), 0, h)/h*(.42, .3, .2, .14)[k]
    ao = np.clip(1-ao*.95, 0, 1)
    L = np.array([-.52, .68, .52]); L /= np.linalg.norm(L); V = -F
    sh = np.ones(len(P))
    if shadows:
        s = 5.
        for k in range(16):
            dd = sc(P+n*1.5+L*s); sh = np.minimum(sh, np.clip(.5+dd/(s*.16+2), 0, 1)); s += max(4., s*.22)
    ndl = n@L; dif = np.clip(ndl*.62+.38, 0, 1)
    fres = np.clip(1-n@V, 0, 1); H = L+V; H /= np.linalg.norm(H)
    lit = dif*(.45+.55*sh); base_t = (.02+.98*np.clip(lit*1.12-.1, 0, 1))*(.36+.64*ao)
    col = np.zeros((len(P), 3))
    for i, (_, mn) in enumerate(parts):
        k = ids == i
        if not k.any(): continue
        m = MAT[mn]; tt = base_t[k].copy()
        if m['metal']:
            nk = n[k]; r = 2*(nk@V)[:, None]*nk-V
            env = .5+.5*np.sin(r[:, 1]*5.2+r[:, 0]*1.7+.6); tt = tt*(1-.45*m['metal'])+env*.45*m['metal']*(.35+.65*tt)+.08
        c = ramp(m, tt)
        left = np.clip(n[k]@nrm(np.array([[-.8, .55, .1]]))[0], 0, 1); right = np.clip(n[k]@np.array([.8, -.15, .1]), 0, 1)
        c = c+(m['rim']-c)*(m['rs']*np.clip(fres[k]**2.2*left*1.7, 0, 1)*(.4+.6*sh[k]))[:, None]
        c = c+(hexc('5fd8e0')-c)*(.42*fres[k]**2.5*right*ao[k])[:, None]
        sp = np.clip(n[k]@H, 0, 1)**m['gl']; sp = np.clip((sp-.35)/.35, 0, 1)*sh[k]
        c = c+(1-c)*(sp*m['spec'])[:, None]
        if m['emit']: c = c*(1-m['emit'])+ramp(m, .25+.75*np.clip(1-fres[k]*1.1, 0, 1))*m['emit']
        col[k] = c
    img = np.zeros((N, 3)); img[idx] = col; img = img.reshape(S, S, 3)
    mask = hit.reshape(S, S); idm = np.full(N, -1); idm[idx] = ids; idm = idm.reshape(S, S)
    dep = np.where(hit, t, 1e4).reshape(S, S)
    # painterly mottling
    rng = np.random.default_rng(3); mot = ndi.gaussian_filter(rng.normal(size=(S//4, S//4)), 5); mot /= mot.std()
    mot = ndi.zoom(mot, 4, order=1)[:S, :S]; img *= (1+.018*mot)[..., None]
    # inner lines
    ed = np.zeros((S, S), bool)
    for ax in (0, 1):
        a1, b1 = (np.s_[1:, :], np.s_[:-1, :]) if ax == 0 else (np.s_[:, 1:], np.s_[:, :-1])
        diff = (((idm[a1] != idm[b1])) | (np.abs(dep[a1]-dep[b1]) > 9)) & mask[a1] & mask[b1]
        ed[b1] |= diff
    if inner:
        q = ndi.distance_transform_edt(~ed); al = np.clip((inner*ss/2-q)/ss*2+.5, 0, 1)*.72
        img = img*(1-al[..., None])+OUT*al[..., None]
    if overlay:
        def proj(p):
            p = np.array(p, float); return ((p@RR)*zoom+base[0])*ss, (base[1]-(p@U)*zoom)*ss
        img = overlay(img, mask, proj, ss)
    q = ndi.distance_transform_edt(~mask); oa = np.clip(outline*ss-q+.5, 0, 1)
    rgb = np.where(mask[..., None], img, OUT); al = np.where(mask, 1., oa)
    # soften border between fill and outline
    if rimline is not None:
        r2 = np.clip((outline+1.5)*ss-q+.5, 0, 1)*.55; out = al < r2
        rgb = np.where(out[..., None], hexc(rimline), rgb); al = np.maximum(al, r2)
    pm = np.clip(rgb, 0, 1)*al[..., None]
    pm = pm.reshape(size, ss, size, ss, 3).mean((1, 3)); A = al.reshape(size, ss, size, ss).mean((1, 3))
    return np.dstack([pm/np.maximum(A, 1e-6)[..., None], A])

def over(b, t):
    ta, ba = t[..., 3:], b[..., 3:]; a = ta+ba*(1-ta)
    return np.dstack([(t[..., :3]*ta+b[..., :3]*ba*(1-ta))/np.maximum(a, 1e-6), a[..., 0]])
def to_im(a): return Image.fromarray((np.clip(a, 0, 1)*255+.5).astype(np.uint8), 'RGBA' if a.shape[2] == 4 else 'RGB')

# 2D paint helper on float image
def paint(img, fn, col, alpha=1., blur=0, clip=None):
    S = img.shape[0]; im = Image.new('L', (img.shape[1], S), 0); fn(ImageDraw.Draw(im))
    m = np.asarray(im, float)/255
    if blur: m = ndi.gaussian_filter(m, blur)
    if clip is not None: m = m*clip
    m = np.clip(m*alpha, 0, 1)[..., None]
    return img*(1-m)+hexc(col)*m
