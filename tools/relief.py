"""2D helpers: seamless noise, height-map lighting ("relief") and small drawing utilities."""
import numpy as np, math
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from tex3d import hexc, spline, to_im, over, OUT, paint

def pnoise(S, cells, seed, octaves=4, gain=.5, cy=None):
    """periodic value noise, about -1..1 (cells across x, cy down y)"""
    cy = cy or cells; out = np.zeros((S, S)); amp = 1; tot = 0
    for o in range(octaves):
        cx, c2 = cells*2**o, cy*2**o; r = np.random.default_rng(seed*101+o).uniform(-1, 1, (c2, cx))
        def ax(c):
            g = np.arange(S)*c/S; i = g.astype(int); f = g-i; return i % c, (i+1) % c, f*f*f*(f*(f*6-15)+10)
        i0, i1, fx = ax(cx); j0, j1, fy = ax(c2); fx = fx[None]; fy = fy[:, None]
        out += amp*((r[j0][:, i0]*(1-fx)+r[j0][:, i1]*fx)*(1-fy)+(r[j1][:, i0]*(1-fx)+r[j1][:, i1]*fx)*fy); tot += amp; amp *= gain
    return out/tot*1.6

def mask(S, fn, W=None):
    im = Image.new('L', (W or S, S), 0); fn(ImageDraw.Draw(im)); return np.asarray(im, float)/255
def blur(a, s): return ndi.gaussian_filter(a, s, mode='nearest')
def edt(m): return ndi.distance_transform_edt(m > .5)
def bevel(m, w):
    """rounded bevel height 0..1 rising over w pixels inside the mask"""
    d = np.clip(edt(m)/w, 0, 1); return blur(np.sqrt(1-(1-d)**2), max(w*.1, .6))*(m > .5)
def light(H, k=1., L=(-.5, -.62, .6)):
    """returns (diffuse 0..1 with flat = .5, specular)"""
    gy, gx = np.gradient(H); n = np.dstack([-gx*k, -gy*k, np.ones_like(H)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    l = np.array(L); l = l/np.linalg.norm(l); d = n@l; h = l+np.array([0, 0, 1.]); h /= np.linalg.norm(h)
    return np.clip(.5+(d-l[2])*.62, 0, 1), np.clip(n@h, 0, 1)
def grad(stops, t):
    c = np.array([hexc(s) for s in stops]); t = np.clip(t, 0, 1)*(len(c)-1); i = np.minimum(t.astype(int), len(c)-2); f = (t-i)[..., None]
    return c[i]*(1-f)+c[i+1]*f
def mix(a, b, m):
    b = hexc(b) if isinstance(b, str) else b; m = np.clip(m, 0, 1)[..., None]; return a*(1-m)+b*m
def screen(a, col, m): return 1-(1-a)*(1-hexc(col)*np.clip(m, 0, 1)[..., None])
def down(a, ss):
    h, w, c = a.shape
    if c == 4:
        p = a[..., :3]*a[..., 3:]; p = p.reshape(h//ss, ss, w//ss, ss, 3).mean((1, 3)); A = a[..., 3].reshape(h//ss, ss, w//ss, ss).mean((1, 3))
        return np.dstack([p/np.maximum(A, 1e-6)[..., None], A])
    return a.reshape(h//ss, ss, w//ss, ss, c).mean((1, 3))
GOLD = ['4a2414', '8a4f1a', 'c98a28', 'f2c14e', 'ffe08a', 'fff6d0']
def goldify(H, k, base=.5):
    """gold colour from a height map"""
    d, s = light(H, k); c = grad(GOLD, base+(d-.5)*1.25)
    return c+(1-c)*(np.clip((s-.95)/.05, 0, 1)**3*.45)[..., None]
def grow(m, w): return np.clip(w-ndi.distance_transform_edt(m < .5)+.5, 0, 1)
def lay(img, m, col, w=6):
    """put colour layer over img where mask is set, with a dark outline of w px"""
    return np.where(m[..., None] > .5, col, mix(img, OUT, grow(m, w)))
def ink(rgb, a, w, col=OUT):
    """add an outline of w px around alpha mask a"""
    A = np.maximum(a, grow(a, w)); return np.dstack([rgb*a[..., None]+col*(1-a[..., None]), A])
def font(path, size): return ImageFont.truetype(path, size)
SANSB = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
def text_mask(W, H, xy, s, fnt, anchor='mm'):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).text(xy, s, 255, font=fnt, anchor=anchor); return np.asarray(im, float)/255
def star_pts(cx, cy, R, r, n=4, a0=-math.pi/2):
    return [(cx+(R if i % 2 == 0 else r)*math.cos(a0+i*math.pi/n), cy+(R if i % 2 == 0 else r)*math.sin(a0+i*math.pi/n)) for i in range(2*n)]
