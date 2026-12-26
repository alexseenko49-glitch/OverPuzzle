"""Inventory, buttons, panels, icons, particles."""
from relief import *
ss = 3
INDIGO = ['070814', '0f1230', '1a1f48', '2c3468', '5660a0', 'a9b6ea']

def rrect(W, H, x0, y0, x1, y1, r): return mask(H, lambda d: d.rounded_rectangle([x0*ss, y0*ss, x1*ss-1, y1*ss-1], r*ss, fill=255), W)
def frame(m, w): return m*(edt(m) <= w*ss)
def gems(img, W, H, pts, r, col=('0b3e55', '12908f', '26d9c7', 'd8fff6')):
    """gold lozenges with a teal stone"""
    a = mask(H, lambda d: [d.polygon([(x*ss, (y-r)*ss), ((x+r)*ss, y*ss), (x*ss, (y+r)*ss), ((x-r)*ss, y*ss)], fill=255) for x, y in pts], W)
    b = mask(H, lambda d: [d.polygon([(x*ss, (y-r*.55)*ss), ((x+r*.55)*ss, y*ss), (x*ss, (y+r*.55)*ss), ((x-r*.55)*ss, y*ss)], fill=255) for x, y in pts], W)
    img = lay(img, a, goldify(bevel(a, 4*ss)*3*ss, .9), 1.6*ss); d, _ = light(bevel(b, 5*ss)*4*ss, .9); return lay(img, b, grad(col, .5+(d-.5)*1.5), ss)

def inv_panel():
    W = H = 512*ss; m = rrect(W, H, 6, 6, 506, 506, 26); y, x = np.mgrid[0:H, 0:W]
    n = pnoise(W, 3, 5, 5, cy=30); d, _ = light(bevel(m, 10*ss)*8*ss+n*2, .8)
    img = grad(INDIGO, .27+n*.035+(d-.5)*.9-.08*(y/H-.5))
    fr = frame(m, 9); img = lay(img, fr, goldify(bevel(fr, 5*ss)*4.4*ss, .85), 1.5*ss); f2 = frame(rrect(W, H, 24, 24, 488, 488, 14), 1.8); img = mix(img, 'b98230', f2*.8)
    slots = np.zeros((H, W)); outer = slots.copy()
    for a in (48, 272):
        for b in (48, 272): slots = np.maximum(slots, rrect(W, H, a, b, a+192, b+192, 7)); outer = np.maximum(outer, rrect(W, H, a-7, b-7, a+199, b+199, 12))
    img = lay(img, outer, goldify(bevel(outer, 4*ss)*3.4*ss-blur(slots, ss)*4*ss, .85), 1.5*ss)
    q = edt(slots)/ss; sy, sx = ((y/ss-48) % 224)/192, ((x/ss-48) % 224)/192
    inn = grad(['05060f', '0a0c20', '11153a', '1c2454'], np.clip(.62-.55*np.hypot(sx-.5, sy-.56)+n*.03, 0, 1)); inn = inn*np.clip(.35+q/16, 0, 1)[..., None]
    sh = np.clip(1-sy*7, 0, 1)*.6+np.clip(1-sx*9, 0, 1)*.4; inn = inn*(1-np.clip(sh, 0, .75))[..., None]; inn = mix(inn, '3b4a86', np.clip((np.maximum(sy, sx)-.985)*60, 0, 1)*.4)
    st = mask(H, lambda d: [d.polygon(star_pts((a+96)*ss, (b+96)*ss, 40*ss, 8*ss), fill=255) for a in (48, 272) for b in (48, 272)], W); inn = mix(inn, '3a4788', blur(st, 1)*.22)
    img = np.where(slots[..., None] > .5, inn, img)
    img = gems(img, W, H, [(256, 256)], 17); img = gems(img, W, H, [(256, 25), (256, 487), (25, 256), (487, 256)], 10)
    return down(ink(img, m, 2.5*ss), ss)

def slot_sel():
    W = 224*ss; o = rrect(W, W, 7, 7, 217, 217, 13); h = rrect(W, W, 16, 16, 208, 208, 7); f = o*(1-h)
    H = tent = bevel(f, 4.5*ss)*4*ss; img = goldify(H, .8, .6)
    cr = mask(W, lambda d: [d.polygon([((112+sx*(112-6))*ss, (112+sy*(112-44))*ss), ((112+sx*(112-6))*ss, (112+sy*(112-6))*ss), ((112+sx*(112-44))*ss, (112+sy*(112-6))*ss)], fill=255) for sx in (-1, 1) for sy in (-1, 1)])*o*(1-h)
    img = mix(img, 'fffbe6', cr*.55); g = blur(f, 5*ss)*1.5; y, x = np.mgrid[0:W, 0:W]; e = np.minimum(np.minimum(x, W-1-x), np.minimum(y, W-1-y))/ss
    a = np.maximum(f, np.clip(g, 0, 1)*.8*np.clip(e/7, 0, 1)); hole = rrect(W, W, 18, 18, 206, 206, 6); a = a*(1-hole)+hole*0
    return down(np.dstack([np.where(f[..., None] > .5, img, hexc('ffd45e')), a]), ss)

def btn(hover=False):
    W, H = 640*ss, 176*ss; y, x = np.mgrid[0:H, 0:W]
    m = rrect(W, H, 14, 18, 626, 158, 34); d, _ = light(bevel(m, 14*ss)*9*ss, .8); t = (y/ss-18)/140
    base = (.33 if hover else .24); img = grad(INDIGO, base+.10*(1-t)-.05*(t > .5)+(d-.5)*.75)
    fr = frame(m, 6); img = lay(img, fr, goldify(bevel(fr, 3.4*ss)*3*ss, .85, .58 if hover else .5), 1.4*ss)
    f2 = frame(rrect(W, H, 27, 31, 613, 145, 23), 1.6); img = mix(img, 'ffd978' if hover else 'b98230', f2*.9)
    if hover: img = screen(img, '26d9c7', np.exp(-((t-1.02)/.32)**2)*m*(1-fr)*.45)
    img = gems(img, W, H, [(27, 88), (613, 88)], 12); A = ink(img, m, 2.2*ss)
    sh = blur(np.roll(m, 5*ss, 0), 4*ss)*.45; g = blur(m, 5.5*ss)*(1.0 if hover else 0); a = np.maximum(sh, g); c = np.ones((H, W, 3))*hexc('35e0cf' if hover else '05060f')
    e = np.minimum(np.minimum(x, W-1-x), np.minimum(y, H-1-y))/ss; return down(over(np.dstack([c, a*np.clip(e/8, 0, 1)]), A), ss)

def btn_round():
    W = 176*ss; y, x = np.mgrid[0:W, 0:W]; c = 87*ss; E = lambda r: mask(W, lambda d: d.ellipse([(88-r)*ss, (86-r)*ss, (88+r)*ss, (86+r)*ss], fill=255)); m = E(74)
    d, _ = light(bevel(m, 16*ss)*10*ss, .8); img = grad(INDIGO, .31-.10*y/W+(d-.5)*.75); fr = m-E(66); img = lay(img, fr, goldify(bevel(fr, 4*ss)*3.4*ss, .85), 1.4*ss); img = mix(img, 'b98230', (E(60)-E(58.4))*.9)
    img = gems(img, W, W, [(88, 16), (88, 156), (18, 86), (158, 86)], 8); A = ink(img, m, 2.2*ss); sh = blur(np.roll(m, 5*ss, 0), 4*ss)*.45
    return down(over(np.dstack([np.ones((W, W, 3))*hexc('05060f'), sh]), A), ss)

def panel():
    ss_ = ss; W = 900*ss_; y, x = np.mgrid[0:W, 0:W]; m = rrect(W, W, 12, 12, 888, 888, 26); q = np.minimum(np.minimum(x, W-1-x), np.minimum(y, W-1-y))/ss_
    img = grad(INDIGO, .235-.10*np.exp(-np.clip(q-26, 0, None)/24)); fr = frame(m, 9); img = lay(img, fr, goldify(bevel(fr, 5*ss_)*4.4*ss_, .85), 1.5*ss_)
    f2 = frame(rrect(W, W, 34, 34, 866, 866, 8), 2); img = mix(img, 'b98230', f2*.85)
    # corner ornament: stepped fret with a pawn-square lozenge, mirrored to all corners; stays inside 118px
    def orn(d):
        L = lambda P, w: d.line([(a*ss_, b*ss_) for a, b in P], fill=255, width=int(w*ss_), joint='curve')
        L([(46, 114), (46, 46), (114, 46)], 3.5); L([(58, 100), (58, 58), (100, 58)], 2.5); L([(58, 100), (72, 86), (72, 72), (86, 72), (100, 58)], 2.5)
        d.polygon([(46*ss_, 118*ss_), (41*ss_, 108*ss_), (51*ss_, 108*ss_)], fill=255); d.polygon([(118*ss_, 46*ss_), (108*ss_, 41*ss_), (108*ss_, 51*ss_)], fill=255)
    o = mask(W, orn); o = np.maximum(o, o[:, ::-1]); o = np.maximum(o, o[::-1]); clear = mask(W, lambda d: d.rectangle([30*ss_, 30*ss_, 40*ss_, 40*ss_], fill=255)); img = lay(img, o, goldify(blur(o, 1.2*ss_)*4*ss_, .9), 1.2*ss_)
    img = gems(img, W, W, [(a, b) for a in (36, 864) for b in (36, 864)], 17); A = ink(img, m, 2.5*ss_)
    sh = blur(m, 5*ss_)*.5*np.clip(q/8, 0, 1); im = to_im(down(over(np.dstack([np.ones((W, W, 3))*hexc('05060f'), sh]), A), ss_)); return im

def glyph(fn, k=8):
    """96px glyph: ivory to gold fill, thin dark outline"""
    S = 96*k; s = lambda *a: [v*k for v in a]; im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im)
    class G:
        def line(_, P, w=9, v=255):
            P = [(a*k, b*k) for a, b in P]; d.line(P, fill=v, width=int(w*k), joint='curve')
            for a, b in (P[0], P[-1]): d.ellipse([a-w*k/2, b-w*k/2, a+w*k/2, b+w*k/2], fill=v)
        def poly(_, P, v=255): d.polygon([(a*k, b*k) for a, b in P], fill=v)
        def ell(_, x, y, r, v=255, ry=None): ry = ry or r; d.ellipse(s(x-r, y-ry, x+r, y+ry), fill=v)
        def rect(_, a, b, c, e, r=2, v=255): d.rounded_rectangle(s(a, b, c, e), r*k, fill=v)
        def arc(_, x, y, r, a, b, w=8): 
            _.line([(x+r*math.cos(math.radians(t)), y+r*math.sin(math.radians(t))) for t in np.linspace(a, b, 40)], w)
    fn(G()); m = np.asarray(im, float)/255; y = np.mgrid[0:S, 0:S][0]/S; dd, _ = light(bevel(m, 3*k)*2.2*k, .8)
    return down(ink(grad(['fffdf0', 'fdf0c4', 'f2c14e', 'd99a2b'], np.clip((y-.12)/.8, 0, 1)-(dd-.5)*.5), m, 2.4*k), k)
def g_menu(g): [g.rect(18, y, 78, y+10, 5) for y in (24, 43, 62)]
def g_wait(g):
    g.rect(22, 13, 74, 23, 3); g.rect(22, 73, 74, 83, 3); g.poly(spline([(29, 23, 1), (67, 23, 1), (64, 36), (51, 48), (64, 60), (67, 73, 1), (29, 73, 1), (32, 60), (45, 48), (32, 36)]))
    g.poly([(36, 27), (60, 27), (58, 33), (38, 33)], 0); g.poly(spline([(35, 69, 1), (37, 61), (48, 52), (59, 61), (61, 69, 1), (48, 60, 1)]), 0)
def spk(g): g.rect(12, 37, 30, 59, 2); g.poly([(24, 42), (47, 19), (47, 77), (24, 54)])
def g_sound(g): spk(g); g.arc(46, 48, 17, -45, 45, 7); g.arc(46, 48, 32, -48, 48, 7)
def g_mute(g): spk(g); g.line([(60, 36), (83, 60)], 8); g.line([(83, 36), (60, 60)], 8)
def g_back(g): g.poly([(12, 38), (38, 14), (38, 62)]); g.line([(34, 38), (58, 38)], 11); g.arc(58, 56, 18, -90, 90, 11); g.line([(58, 74), (32, 74)], 11)
def g_help(g): g.arc(48, 34, 17, -180, 55, 11); g.line([(57.7, 48), (48, 57), (48, 60)], 11); g.ell(48, 78, 7)
def g_eye(g):
    P = spline([(8, 48, 1), (26, 29), (48, 22), (70, 29), (88, 48, 1), (70, 67), (48, 74), (26, 67)]); g.poly(P); g.poly([(48+(x-48)*.78, 48+(y-48)*.70) for x, y in P], 0); g.ell(48, 48, 13.5); g.ell(52.5, 43.5, 4, 0)
def g_full(g):
    for sx in (-1, 1):
        for sy in (-1, 1): g.line([(48+sx*32, 48+sy*14), (48+sx*32, 48+sy*32), (48+sx*14, 48+sy*32)], 9)

def particle(kind):
    S = 512; y, x = np.mgrid[0:S, 0:S]; c = 255.5; r = np.hypot(x-c, y-c)/256
    if kind == 'dot': a = np.clip(1-r, 0, 1)**1.6
    elif kind == 'spark': a = np.maximum(blur(mask(S, lambda d: d.polygon(star_pts(c, c, 240, 34), fill=255)), 4), np.exp(-(r/.16)**2)); a = np.maximum(a, np.exp(-(r/.3)**2)*.35)
    elif kind == 'shard': P = [(70, 420), (250, 60), (440, 360)]; a = mask(S, lambda d: d.polygon(P, fill=255)); g = mask(S, lambda d: d.polygon([P[0], P[1], (270, 300)], fill=255)); a = a*(.62+.38*g)
    else: P = spline([(70, 440, 1), (90, 250), (230, 100), (440, 70, 1), (410, 270), (270, 410)]); a = mask(S, lambda d: d.polygon(P, fill=255))*(1-.45*blur(mask(S, lambda d: d.line([(80, 430), (240, 270), (400, 110)], fill=255, width=12)), 3))
    return np.dstack([np.ones((64, 64, 3)), np.clip(a, 0, 1).reshape(64, 8, 64, 8).mean((1, 3))])

def jobs():
    return {'ui': {'inv_panel': (inv_panel,), 'slot_sel': (slot_sel,), 'btn': (btn,), 'btn_hover': (btn, True), 'btn_round': (btn_round,), 'panel': (panel,),
                   **{'ic_'+n: (glyph, globals()['g_'+n]) for n in ('menu', 'wait', 'sound', 'mute', 'back', 'help', 'eye', 'full')}},
            'fx': {'p_'+n: (particle, n) for n in ('spark', 'dot', 'shard', 'leaf')}}
