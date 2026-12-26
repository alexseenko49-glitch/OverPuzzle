"""3D-rendered props and inventory icons: indigo lacquer, gold, teal."""
from tex3d import *
from relief import text_mask, font, SANSB, blur, mask, screen, mix, star_pts
from pieces import HEAD, MANE

def scale(f, s, o=(0, 0, 0)):
    o = np.array(o, float); return lambda p: f((p-o)/s)*s
def off(f, d): return lambda p: f(p)-d
def slab(axis, lo, hi): return lambda p: np.maximum(lo-p[:, axis], p[:, axis]-hi)
def swap(f): return lambda p: f(p[:, [2, 1, 0]])     # field drawn in (z, y), extruded along x

def engrave(img, proj, at, txt, size, ss, dark='3a1c0c', hi='fff3b0'):
    x, y = proj(at); S = img.shape[0]; f = font(SANSB, int(size*ss))
    img = mix(img, hi, text_mask(S, S, (x+1.1*ss, y+1.2*ss), txt, f)*.7); return mix(img, dark, text_mask(S, S, (x, y), txt, f)*.95)

def aura(im, cx, cy, rx, ry, col, k):
    S = im.shape[0]; y, x = np.mgrid[0:S, 0:S]; m = np.clip(np.minimum(np.minimum(x, S-1-x), np.minimum(y, S-1-y))/(S*.08), 0, 1)
    return over(np.dstack([np.ones((S, S, 3))*hexc(col), np.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2)*k*m]), im)

def chest(opened=False):
    W, HH, D = 88, 74, 50
    body = box((0, HH/2, 0), (W, HH/2, D), 4); cav = box((0, HH/2+20, 0), (W-11, HH/2+6, D-11), 3)
    lid = swap(extrude(Field().ell(0, HH, D+1, 42).rect(-170, -60, 170, HH, 0, 0).bake(.6), W+1, 4))
    bands = lambda f: [(inter(off(f, 3.), slab(0, a, b)), 'gold') for a, b in ((-W-5, -W+11), (W-11, W+5))]+[(inter(off(f, 2.4), slab(0, a, b)), 'gold') for a, b in ((-47, -39), (39, 47))]
    b = sub(body, cav) if opened else body; parts = [(b, 'wood')]+[(sub(q, cav) if opened else q, m) for q, m in bands(body)]
    parts += [(inter(off(b, 3.2), slab(1, -4, 9)), 'gold'), (inter(off(b, 3.4), slab(1, HH-9, HH-1)), 'gold')]
    pl = Field().poly([(-27, 74), (27, 74), (27, 34), (0, 12), (-27, 34)]).bake(.6); parts.append((extrude(pl, 5, 2, z=D+4), 'gold'))
    lp = [(lid, 'wood')]+bands(lid)+[(inter(off(lid, 3.2), slab(1, HH+1, HH+9)), 'gold')]
    if opened:
        lc = swap(extrude(Field().ell(0, HH-9, D-9, 42).bake(.6), W-9, 3))       # hollow the lid
        parts += [(rot(sub(f, lc), 'x', -72, (0, HH, -D)), m) for f, m in lp]+[(ellips((0, HH-14, 0), (W-12, 13, D-12)), 'glow')]
    else: parts += lp+[(extrude(Field().rect(-12, 70, 12, 96, 2).bake(.5), 6, 3, z=D+6), 'steel')]
    def ov(img, mk, proj, ss):
        img = engrave(img, proj, (0, 47, D+9), '64', 27, ss)
        if opened:
            x, y = proj((0, HH+4, 0)); S = img.shape[0]; yy, xx = np.mgrid[0:S, 0:S]; img = screen(img, 'ffd45e', np.exp(-((xx-x)/(74*ss))**2-((yy-y)/(26*ss))**2)*.6)
        return img
    im = render(parts, 256, 4, 24, (128, 206 if not opened else 211), ov, zoom=.98 if not opened else .9, outline=3.4, inner=1.3)
    return aura(im, 128, 95, 74, 66, 'ffd666', .5) if opened else im

def crown(y, R, h, cross=True, n=8):
    f = Field().poly([(-R-h*.28, y+h), (-R, y), (R, y), (R+h*.28, y+h)]).poly([(-R-h*.28+6, y+h+3), (-R+6, y-3), (R-6, y-3), (R+h*.28-6, y+h+3)], 0).bake(.4); k = R*2*math.pi/n*.6
    notch = lambda a: rot(lambda p: np.maximum((np.abs(p[:, 0])*h*.92-(p[:, 1]-(y+h*.34))*k*.9)/math.hypot(h*.92, k*.9), -p[:, 2]), 'y', a)
    st = 360/n; at = lambda a, r, yy: (r*math.sin(math.radians(a)), yy, r*math.cos(math.radians(a)))
    tips = uni(*[sphere(at(st*i, R+h*.25, y+h+3), h*.08+1) for i in range(n)]); gem = lambda A, r: uni(*[ellips(at(a, R+3, y+5), (r, r, r)) for a in A])
    P = [(sub(lathe(f), *[notch(st*(i+.5)) for i in range(n)]), 'gold'), (torus(y-3, R, 4.5, 4), 'gold'), (torus(y+13, R+3, 3, 2.6), 'gold'), (tips, 'gold'),
         (gem([0, -44, 44], h*.1), 'teal'), (ellips((0, y+h*.3, 0), (R*.93, h*.55, R*.93)), 'marble')]
    if cross:
        b = y+h; c = Field().poly([(-4, b-9), (4, b-9), (3, b+8), (12, b+5), (12, b+18), (3, b+15), (6, b+28), (-6, b+28), (-3, b+15), (-12, b+18), (-12, b+5), (-3, b+8)]).bake(.4)
        P += [(extrude(c, 5, 2.5), 'gold'), (sphere((0, b-7, 0), 7), 'gold')]
    return P

def trophy():
    f = Field().rect(-74, 0, 74, 20, 3).rect(-62, 20, 62, 34, 3).side([(50, 34), (36, 48), (30, 66), (40, 84), (54, 92)]).bake(.8)
    g = uni(torus(20, 70, 4, 3.4), torus(35, 56, 4, 3.4), torus(66, 30, 4, 4), torus(92, 53, 5, 4))
    im = render([(lathe(f), 'marble'), (g, 'gold'), (ellips((0, 100, 0), (56, 17, 56)), 'marble')]+crown(120, 45, 54), 256, 4, 15, (128, 212), lambda i, m, p, s: engrave(i, p, (0, 11, 74), '64', 15, s, 'ffe08a', '0b0a18'), zoom=.95, outline=3.4, inner=1.3)
    return aura(im, 128, 80, 80, 70, 'f2c14e', .4)

def item(parts, zoom=1, base=(96, 96), pitch=8, ov=None, glow=None):
    im = render(parts, 192, 4, pitch, base, ov, zoom=zoom, outline=3.2, inner=1.3); return aura(im, 96, 96, 52, 52, *glow) if glow else im

def it_knight():
    A = np.radians(np.linspace(-52, 232, 50)); pts = [(math.cos(t)*70, 6+math.sin(t)*76) for t in A]
    inn = [(math.cos(t)*(70-(14+4*math.sin(t))*1.3), 6+math.sin(t)*(76-(14+4*math.sin(t))*1.3)) for t in A]
    f = Field().poly(pts+inn[::-1])
    for s in (-1, 1): f.rect(min(s*22, s*56), -66, max(s*22, s*56), -52, 3)
    f.bake(.8); up = lambda P: [(x-119, 200-y, *r) for x, y, *r in P]; k = .66; o = (0, -76, 24)
    hd = Field().curve(up(HEAD)).bake(.8); mn = Field().curve(up(MANE)).bake(.5); bs = Field().rect(-48, -80, 48, -66, 3).bake(.6)
    P = [(extrude(f, 9, 5), 'gold'), (extrude(bs, 12, 4, z=22), 'ivory'), (scale(suni(8, extrude(hd, 20, 16), ellips((-19, 90, 12), (24, 24, 16))), k, o), 'ivory'), (scale(extrude(mn, 24, 6), k, o), 'ivory2')]
    def ov(img, mk, proj, ss):
        S = img.shape[0]; q = lambda x, y, z=22: proj((x*k+o[0], y*k+o[1], z*k+o[2]))
        for a in (166, 143, 118, 62, 37, 14):
            t = math.radians(a); x, y = proj((math.cos(t)*59, 6+math.sin(t)*64, 12)); lum = img[int(y), int(x)]
            if lum[0]-lum[2] > .25: img = paint(img, lambda d: d.rounded_rectangle([x-2.8*ss, y-2.8*ss, x+2.8*ss, y+2.8*ss], ss, fill=255), '4a2414', .9, .3*ss)
        cv = [q(x-119, 200-y) for x, y in spline([(76, 79, 1), (87, 71), (97, 75, 1), (87, 82)])]; img = paint(img, lambda d: d.polygon(cv, fill=255), '3b2a2c', .9, .3*ss)
        nv = [q(x-119, 200-y) for x, y in spline([(49, 114, 1), (55, 107), (60, 112), (54, 118)])]; img = paint(img, lambda d: d.polygon(nv, fill=255), '3b2a2c', .85, .3*ss)
        ml = [q(x-119, 200-y) for x, y in spline([(43, 125), (54, 123), (64, 126)], False)]; return paint(img, lambda d: d.line(ml, fill=255, width=int(1.6*ss)), '3b2a2c', .8, .3*ss)
    return item(P, .98, (96, 97), 6, ov)

def it_bishop():
    o = [(-50, -30, 1), (-58, 8), (-41, 46), (0, 82, 1), (41, 46), (58, 8), (50, -30, 1)]
    f = Field().curve(o).bake(.6); inn = Field().curve([(x*.8, (y-10)*.78+6, *r) for x, y, *r in o]).bake(.6)
    band = Field().poly([(-55, -38), (-58, -14), (58, -14), (55, -38)]).bake(.5); cr = Field().poly([(-4, 0), (4, 0), (3.4, 26), (17, 23), (17, 35), (3.4, 32), (6, 52), (-6, 52), (-3.4, 32), (-17, 35), (-17, 23), (-3.4, 26)]).bake(.4)
    P = [(extrude(f, 13, 10, z=14), 'ivory'), (sub(extrude(f, 14.5, 9, z=14), extrude(inn, 60, 1, z=14)), 'gold'), (extrude(cr, 5, 3, z=26), 'gold'), (extrude(band, 18, 4, z=14), 'gold'), (extrude(f, 8, 6, z=-24), 'marble')]
    for s in (-1, 1):
        l = extrude(Field().poly([(s*18, -30), (s*38, -30), (s*46, -78), (s*24, -80)]).bake(.4), 4, 2, z=-6); P += [(l, 'marble'), (inter(off(l, 1.4), slab(1, -90, -71)), 'gold')]
    P += [(ellips((x, -26, 32), (6, 6, 4)), 'teal') for x in (0, -28, 28)]; return item(P, 1., (96, 98), 6)

def it_rook():
    f = Field().rect(-54, -80, 54, -64, 3).side([(48, -64), (42, -42), (38, 0), (40, 28)]).bake(.8); g = Field().rect(-50, 30, 50, 76, 3).rect(-35, 58, 35, 130, 0, 0).bake(.6)
    cuts = [rot(box((0, 76, 46), (8.5, 15, 30), 1), 'y', a) for a in range(30, 390, 60)]; door = Field().rect(-12, -66, 12, -34).ell(0, -34, 12, 15).bake(.4); win = Field().rect(-5, -4, 5, 10).ell(0, 10, 5, 8).bake(.3)
    P = [(lathe(f), 'stone'), (sub(lathe(g), *cuts), 'stone'), (torus(29, 44, 5, 4), 'gold'), (torus(-63, 49, 4, 3.4), 'gold'), (extrude(door, 50, 1), 'marble'), (extrude(win, 45, 1), 'teal')]
    def ov(img, mk, proj, ss):
        for r, yy in enumerate((16, -10, -30, -50, 54)):
            R = 49.5 if yy > 40 else 41+max(0, -yy-20)*.12
            for a in np.arange(-70, 80, 28)+(r % 2)*14:
                if abs(math.sin(math.radians(a))*R) < 17 and yy != 54: continue
                p = [proj((R*math.sin(math.radians(b)), yy, R*math.cos(math.radians(b)))) for b in np.linspace(a, a+20, 6)]
                img = paint(img, lambda d: d.line(p, fill=255, width=int(1.1*ss)), '1d2140', .5, .3*ss, mk)
        return img
    return item(P, .98, (96, 97), 12, ov)

def it_queen(): return item(crown(-48, 53, 82, False), 1, (96, 97), 17)

def it_shield():
    o = [(-62, 60, 1), (-30, 66), (0, 78, 1), (30, 66), (62, 60, 1), (63, 14), (44, -40), (0, -80, 1), (-44, -40), (-63, 14)]
    f = Field().curve(o).bake(.8); i = Field().curve([(x*.82, y*.82, *r) for x, y, *r in o]).bake(.8)
    c = Field().poly([(-5, 44), (5, 44), (5, 14), (30, 14), (30, 20), (40, 20), (40, 2), (30, 2), (30, 7), (5, 7), (5, -42), (10, -42), (0, -54), (-10, -42), (-5, -42), (-5, 7), (-30, 7), (-30, 2), (-40, 2), (-40, 20), (-30, 20), (-30, 14), (-5, 14)]).poly([(-13, 52), (13, 52), (5, 34), (-5, 34)]).bake(.6)
    dome = lambda F, T: (lambda p: extrude(F, T, 5)(p-np.stack([p[:, 0]*0, p[:, 1]*0, 16-(p[:, 0]**2+p[:, 1]**2)/330], 1))*.8)
    P = [(dome(f, 10), 'gold'), (dome(i, 12), 'wood'), (inter(dome(i, 12.6), slab(0, 0, 90)), 'marble'), (dome(c, 15), 'gold'), (ellips((0, 10, 32), (9, 9, 6)), 'teal')]
    return item(P+[(sphere((x, y, 24-(x*x+y*y)/330), 3.6), 'gold') for x, y in ((-55, 53), (55, 53), (0, 69), (0, -70), (-51, -10), (51, -10))], 1.02, (96, 97), 6)

def it_hint():
    a = Field().rect(-40, -80, 40, -68, 3).side([(36, -68), (28, -58), (32, -48)]).bake(.6); b = Field().side([(40, 40), (30, 50), (12, 62), (7, 70), (0, 72)]).bake(.6); gl = Field().rect(-36, -48, 36, 42, 2).bake(.5)
    rg = Field().ell(0, 78, 16, 16).ell(0, 78, 11, 11, 0).bake(.4); bars = uni(*[capsule((37*math.sin(t), -48, 37*math.cos(t)), (37*math.sin(t), 42, 37*math.cos(t)), 2.8) for t in np.radians([-90, -45, 45, 90])])
    def ov(img, mk, proj, ss):
        x, y = proj((0, -6, 37)); S = img.shape[0]; yy, xx = np.mgrid[0:S, 0:S]; img = screen(img, 'ffffff', np.exp(-((xx-x)/(15*ss))**2-((yy-y)/(24*ss))**2)*.9)
        for w, h, col in ((13, 27, 'f2a93a'), (9.5, 21, 'ffe58f'), (5, 13, '26d9c7')):
            F = [(x+u*w*ss, y+8*ss-v*h*ss) for u, v in spline([(0, 1.35, 1), (.55, .55), (1, -.1), (.55, -.8), (0, -1), (-.55, -.8), (-1, -.1), (-.45, .55)])]; img = paint(img, lambda d: d.polygon(F, fill=255), col, .95, .9*ss)
        return img
    return item([(lathe(a), 'gold'), (lathe(b), 'gold'), (lathe(gl), 'glow'), (torus(-48, 36, 4, 4), 'gold'), (torus(41, 38, 4, 4), 'gold'), (extrude(rg, 3.6, 2.6), 'gold'), (bars, 'gold')], .96, (96, 98), 9, ov, glow=('ffcf5a', .65))

def it_key():
    T = np.radians([90, 210, 330]); bow = Field().ell(0, 46, 36, 36)
    for t in T: bow.ell(math.cos(t)*36, 46+math.sin(t)*36, 12, 12)
    for t in T: bow.ell(math.cos(t)*38, 46+math.sin(t)*38, 5, 5, 0)
    bow.bake(.7); ring = Field().ell(0, 46, 31, 31).ell(0, 46, 26.5, 26.5, 0).bake(.4); face = Field().ell(0, 46, 27, 27).bake(.4)
    teeth = Field().rect(4, -84, 34, -73, 1).rect(4, -63, 26, -52, 1).rect(25, -84, 34, -66, 1).bake(.5)
    P = [(extrude(bow, 9, 4), 'gold'), (extrude(ring, 13, 3), 'gold'), (extrude(face, 10.5, 1), 'marble'), (capsule((0, 4, 0), (0, -84, 0), 7), 'gold'), (extrude(teeth, 5.5, 2), 'gold')]+[(torus(y, 7, 4, 3.4), 'gold') for y in (2, -8, -42)]
    a = math.radians(38); return item([(rot(f, 'z', -38), m) for f, m in P], 1., (91, 101), 5, lambda i, m, p, s: engrave(i, p, (46*math.sin(a), 46*math.cos(a), 11), '64', 27, s, 'ffe08a', '0b0a18'))
