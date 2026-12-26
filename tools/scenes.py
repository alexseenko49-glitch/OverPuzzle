"""Title lettering, "Chess 64" emblem, menu backgrounds and app icon."""
import os
from relief import *
import pieces, tex3d as T
_h = os.path.dirname(os.path.abspath(__file__))
RUS = next((p for p in (os.environ.get('RUSLAN_TTF', ''), os.path.join(_h, 'fonts/RuslanDisplay.ttf')) if p and os.path.exists(p)), SANSB)

OLDS = os.path.join(_h, 'fonts/OldStandard-Bold.ttf')

def silhouette(k, s, W, H, ox=0, oy=0):
    """solid piece silhouette, s px per 256-unit, drawn at offset"""
    m = np.zeros((H, W), bool)
    for f in pieces.FOOT+pieces.shapes(k):
        im = Image.new('L', (int(256*s)+1,)*2, 0); f(ImageDraw.Draw(im), s); a = np.asarray(im) > 127
        x0, y0 = int(ox), int(oy); sy, sx = max(0, -y0), max(0, -x0); b = a[sy:sy+max(0, H-max(0, y0)), sx:sx+max(0, W-max(0, x0))]
        if b.size: m[max(0, y0):max(0, y0)+b.shape[0], max(0, x0):max(0, x0)+b.shape[1]] |= b
    return m.astype(float)

def jigsaw(S, x0, y0, q, n=2):
    """n x n interlocking chess squares; returns (light mask, dark mask)"""
    lt = np.zeros((S, S)); dk = lt.copy(); r = q*.135
    for i in range(n):
        for j in range(n):
            t = lt if (i+j) % 2 == 0 else dk; t[int(y0+i*q):int(y0+(i+1)*q), int(x0+j*q):int(x0+(j+1)*q)] = 1
    def tab(cx, cy, dx, dy, to_light):
        c = mask(S, lambda d: (d.ellipse([cx+dx*r*.95-r, cy+dy*r*.95-r, cx+dx*r*.95+r, cy+dy*r*.95+r], fill=255), d.rectangle([cx-r*.6-abs(dx)*r*.1, cy-r*.6-abs(dy)*r*.1, cx+r*.6, cy+r*.6], fill=255)))
        a, b = (lt, dk) if to_light else (dk, lt); np.maximum(a, c, out=a); b *= 1-c
    for i in range(n):
        for j in range(n):
            L = (i+j) % 2 == 0
            if j < n-1: s = 1 if (i+j) % 3 else -1; tab(x0+(j+1)*q, y0+(i+.5)*q, s, 0, L if s > 0 else not L)
            if i < n-1: s = 1 if (i+2*j) % 3 else -1; tab(x0+(j+.5)*q, y0+(i+1)*q, 0, s, L if s > 0 else not L)
    return lt, dk

def title():
    k = 2; W, H = 1400*k, 520*k; f = font(OLDS, 300*k); y, x = np.mgrid[0:H, 0:W]; base = 316*k; sw = 4*k
    d0 = ImageDraw.Draw(Image.new('L', (10, 10))); bb = d0.textbbox((0, 0), 'verPuzzle', font=f, anchor='ls'); tw = bb[2]-bb[0]
    R = 118*k; tot = 2*R+16*k+tw; sc = min(1, 1270*k/tot); f = font(OLDS, int(300*k*sc)); R = int(R*sc); bb = d0.textbbox((0, 0), 'verPuzzle', font=f, anchor='ls'); tw = bb[2]-bb[0]
    x0 = (W-(2*R+14*k+tw))//2; cy = base-R+6*k; cx = x0+R
    _i = Image.new('L', (W, H), 0); ImageDraw.Draw(_i).text((x0+2*R+10*k-bb[0], base), 'verPuzzle', 255, font=f, anchor='ls', stroke_width=sw); L = np.asarray(_i, float)/255
    E = lambda r, rx=None: mask(H, lambda d: d.ellipse([cx-(rx or r), cy-r, cx+(rx or r), cy+r], fill=255), W)
    ring = E(R)*(1-E(R-30*k*sc)); m = np.maximum(L, ring); disc = E(R-26*k*sc)
    hgt = bevel(m, 9*k)*8*k; t = (y-(base-2*R))/(2*R); d, sp = light(hgt, .85)
    img = grad(['5a2a14', 'a8661f', 'e0a336', 'f7cd62', 'ffeeb0', 'fffdf0'], .60-.26*np.clip(t, 0, 1)+.16*(np.abs(t-.5) < .02)*0+(d-.5)*1.35); img = img+(1-img)*(np.clip((sp-.95)/.05, 0, 1)**3*.5)[..., None]
    # inside of the O: night square with an ivory pawn
    ins = grad(['0a0c20', '10264a', '15606e', '26b9ac'], .15+.62*np.exp(-(((x-cx)/(R*.62))**2+((y-cy-R*.1)/(R*.7))**2)))
    ps = 2*R*.70/200; pw = silhouette('p', ps, W, H, cx-128*ps, cy-136*ps); hp = bevel(pw, 7*k)*5*k; dp, _ = light(hp, .8); pc = grad(['6c6a72', 'b9b7b4', 'e9e8e2', 'ffffff'], .72+(dp-.5)*1.4-.2*np.clip((x-cx)/(R*.5), 0, 1)); ins = lay(ins, pw, pc, 3.5*k)
    col = np.where(m[..., None] > .5, img, ins); A = np.maximum(m, disc)
    # keep an even dark contour between ring and inside
    col = np.where(((m < .5) & (disc > .5))[..., None], mix(col, OUT, grow(m, 4*k)), col); lay1 = ink(col, A, 5*k)
    # base line with a jigsaw piece made of chess squares
    ly = 432*k; deco = np.zeros((H, W)); wd = np.clip(1-np.abs(x-W/2)/(560*k), 0, 1); th = 3.6*k*wd**.5; deco = ((np.abs(y-ly) < th) & (np.abs(x-W/2) > 78*k) & (wd > 0)).astype(float)
    deco = np.maximum(deco, mask(H, lambda q: [q.polygon([(cx2-w*k, ly), (cx2, ly-w*k), (cx2+w*k, ly), (cx2, ly+w*k)], fill=255) for cx2, w in ((W/2-96*k, 10), (W/2+96*k, 10), (W/2-330*k, 7), (W/2+330*k, 7))], W))
    J = 220*k; q = 50*k; a, b = 85, 135; g = np.arange(0); jl, jd = jigsaw(J, 60*k, 60*k, q); ou = np.maximum(jl, jd); r = 9*k
    dot = lambda q, cx2, cy2: q.ellipse([cx2*k-r*1.1, cy2*k-r*1.1, cx2*k+r*1.1, cy2*k+r*1.1], fill=255); bar = lambda q, x2, y2, x3, y3: q.rectangle([x2*k, y2*k, x3*k, y3*k], fill=255)
    knob = mask(J, lambda d: (dot(d, b, 48), bar(d, b-6, 48, b+6, 62), dot(d, 172, b), bar(d, 158, b-6, 172, b+6)))
    hole = mask(J, lambda d: (dot(d, a, 148), bar(d, a-6, 150, a+6, 162), dot(d, 72, a), bar(d, 58, a-6, 70, a+6)))
    kn_l = knob*(1-ou); sh = np.clip(np.maximum(ou, knob)*(1-hole), 0, 1); gold = np.clip(grow(sh, 5*k)-sh, 0, 1)
    jy, jx = np.mgrid[0:J, 0:J]; yc, xc = jy-110*k, jx-110*k
    cc = np.where((np.maximum(jl, kn_l*(xc > 50*k)) > .5)[..., None], hexc('ebecd0'), hexc('739552'))
    seam = ((ndi.maximum_filter(jl, 3*k)-ndi.minimum_filter(jl, 3*k)) > 0)*(ou > 0); dj, _ = light(bevel(sh, 5*k)*4*k, .8); cc = mix(cc*(1+(dj-.5)*1.1)[..., None], '20301f', seam*.8)
    ja = np.dstack([np.where(sh[..., None] > .5, cc, goldify(bevel(np.maximum(sh, gold), 3*k)*3*k, .9, .55)), np.maximum(sh, gold)]); 
    pm = np.dstack([ja[..., :3]*ja[..., 3:], ja[..., 3]]); pm = np.dstack([np.asarray(Image.fromarray(pm[..., i].astype(np.float32)).rotate(45, Image.BICUBIC)) for i in range(4)]); aj = np.clip(pm[..., 3], 0, 1); jr = pm[..., :3]/np.maximum(aj, 1e-6)[..., None]
    full = np.zeros((H, W, 4)); ox, oy = W//2-J//2, ly-J//2; h2 = min(J, H-oy); full[oy:oy+h2, ox:ox+J] = ink(jr, aj, 3*k)[:h2]
    lay2 = ink(goldify(bevel(deco, 4*k)*3*k, .8, .62), deco, 2.5*k); out = over(lay2, full); allA = np.maximum(np.maximum(lay1[..., 3], lay2[..., 3]), full[..., 3])
    e = np.minimum(np.minimum(x, W-1-x), np.minimum(y, H-1-y))/k; g = np.clip(blur(lay1[..., 3], 16*k)*.75+blur(allA, 5*k)*.45, 0, .85)*np.clip(e/36, 0, 1)
    glow = np.dstack([np.ones((H, W, 3))*hexc('22cdbf'), g]); return quant(down(over(over(glow, out), lay1), k))

def quant(a, n=256):
    """PNG-8 with alpha when it is visually lossless enough"""
    im = to_im(a); return im

# --- emblem ----------------------------------------------------------------
def emblem(k=3):
    W, H = 800*k, 500*k; y, x = np.mgrid[0:H, 0:W]
    def art(kind, z, rot, amp):
        s = z*k/256; S = int(256*s); g = lambda f: pieces.raster(f, S, s)
        cs = [g(f) for f in pieces.FOOT+pieces.shapes(kind)]
        if kind == 'n': cs[2] |= cs[3]; mane = cs[3]; cs = cs[:3]
        order = [1, 0]+list(range(2, len(cs))); ln = np.zeros((S, S)); lw = 3.3*k; U = np.any(cs, 0)
        for i in order: q = ndi.distance_transform_edt(cs[i]); ln = np.where(cs[i], np.clip(lw-q+.5, 0, 1), ln)
        if kind == 'n': ln = np.maximum(ln, mane*np.clip(lw*.8-ndi.distance_transform_edt(mane)+.5, 0, 1))
        im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im)
        for P, w in pieces.lines(kind): d.line([(a*s, b*s) for a, b in P], fill=255, width=int(2.9*k), joint='curve')
        if kind == 'n':
            for P in ([(78, 78, 1), (87, 71), (96, 74, 1), (87, 80)], [(50, 113, 1), (55, 108), (59, 112), (54, 116)]): d.polygon([(a*s, b*s) for a, b in spline(P)], fill=255)
        ln = np.maximum(ln, np.asarray(im)/255); yy, xx = np.mgrid[0:S, 0:S]/s
        top = 140 if kind == 'n' else 128; ph = yy/(8.2 if kind == 'n' else 7.4)*math.pi+(.9*np.sin(xx/13)+.45*np.sin(xx/6.1+1))*amp
        taper = np.clip((yy-top)/70, 0, 1); st = np.clip((np.sin(ph)-(.78-.62*taper))*5, 0, 1)*(yy > top)*(ndi.distance_transform_edt(U) > 4.6*k)
        ln = np.maximum(ln, st); r = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).rotate(rot, Image.BICUBIC, expand=True)); return np.clip(r(ln), 0, 1), r(U.astype(float))
    cv = np.zeros((H, W))
    def put(a, u, ox, oy, gap=0):
        ox, oy = int(ox), int(oy); h, w = a.shape; y0, x0 = max(0, oy), max(0, ox); y1, x1 = min(H, oy+h), min(W, ox+w)
        U = np.zeros((H, W)); A = U.copy(); U[y0:y1, x0:x1] = u[y0-oy:y1-oy, x0-ox:x1-ox]; A[y0:y1, x0:x1] = a[y0-oy:y1-oy, x0-ox:x1-ox]
        cl = grow(U, gap) if gap else (U > .5); cv[:] = np.where(np.maximum(cl, U) > .5, A, cv); cv[:] = np.maximum(cv, A)
    a, u = art('n', 496, 24, 1.); ys, xs = np.where(u > .5); ox = 12*k-xs.min(); oy = 14*k-ys.min(); put(a, u, ox, oy); put(a[:, ::-1], u[:, ::-1], W-ox-a.shape[1], oy)
    a, u = art('k', 500, 0, 1.); ys, xs = np.where(u > .5); put(a, u, W/2-a.shape[1]/2, H-12*k-ys.max(), 9*k)
    return cv

def emblem64(label=False):
    k = 3; e = emblem(k)
    if label:
        W, H = 800*k, 640*k; c = np.zeros((H, W)); c[:500*k] = e; f = font(RUS, 104*k); w = ImageDraw.Draw(Image.new('L', (9, 9))).textlength('ШАХМАТЫ 64', font=f); f = font(RUS, int(104*k*min(1, 730*k/w)))
        c = np.maximum(c, text_mask(W, H, (W/2, 566*k), 'ШАХМАТЫ 64', f)); e = c
    H, W = e.shape; return np.dstack([np.ones((H//k, W//k, 3)), e.reshape(H//k, k, W//k, k).mean((1, 3))])

# --- menu scenes -----------------------------------------------------------
def fnoise(W, H, cells, seed, o=5):
    """smooth isotropic cloud noise (spectral), no lattice artefacts"""
    S = max(W, H); fy = np.fft.fftfreq(S)[:, None]*S; fx = np.fft.rfftfreq(S)[None]*S; r = np.hypot(fx, fy); c = cells*.8
    amp = np.where(r > 0, 1/np.maximum(r, c)**1.9, 0)*np.exp(-(r/(cells*2.**o))**2); w = np.fft.rfft2(np.random.default_rng(seed).normal(size=(S, S)))
    n = np.fft.irfft2(w*amp, s=(S, S)); return (n/n.std()*.36)[:H, :W]
def pawn3d(size, ss=3):
    size = size//4*4
    T.MAT['stone_w'] = T.M('2c3650', '8f959e', 'eeede6', 'ffffff', 'ffffff', .6, .35); T.MAT['stone_w']['rs'] = .7
    f = T.Field()
    f.rect(-65, 0, 65, 25, 6).rect(-53, 22, 53, 39, 6).side([(47, 36), (32, 56), (22, 82), (18, 98), (19, 114)]).rect(-36, 109, 36, 122, 6); f.bake(.8)
    return T.render([(T.lathe(f), 'stone_w'), (T.sphere((0, 155, 0), 36), 'stone_w')], size, ss, 14, (size/2, size*.86), None, outline=1.6*size/256, inner=0, zoom=size/256)

def menu(W, H, tall=False):
    k = 1; y, x = np.mgrid[0:H, 0:W].astype(float); hz = int(H*(.60 if not tall else .63)); cx = W/2; u = min(W, H)/1080
    t = y/hz; img = grad(['04050f', '080b1f', '0f1638', '17305a', '1f5a72', '4aa9a4'], np.clip(t, 0, 1)**1.5*.98)
    n = fnoise(W, H, 3, 41); n2 = fnoise(W, H, 5, 43); n3 = fnoise(W, H, 2, 44)
    img = screen(img, '2b2f7e', np.clip(n*.8+.15, 0, 1)*.40*np.clip(1.3-t, 0, 1)); img = screen(img, '14707a', np.clip(n2*.9+n3*.4-.1, 0, 1)*.34)
    band = np.exp(-((y-H*.20-(x-cx)*(-.25 if not tall else -.45)+n*110*u)/(120*u))**2); img = screen(img, '4c4a96', band*np.clip(.5+n2*.8, 0, 1)*.45)
    rng = np.random.default_rng(6); sky = np.zeros((H, W)); N = 900
    px = rng.uniform(0, W, N).astype(int); py = (rng.uniform(0, 1, N)**1.2*hz*.96).astype(int); np.maximum.at(sky, (py, px), rng.uniform(.15, .85, N)**1.5)
    st = np.clip(sky+blur(sky, .8)*3, 0, 1); big = np.zeros((H, W))
    for _ in range(30): bx, by = int(rng.uniform(10, W-10)), int(rng.uniform(10, hz*.8)); big[by, bx] = 1
    st = np.clip(st+blur(big, 1.5*u)*14*u+blur(big, 6*u)*40*u, 0, 1); img = screen(img, 'eaf4ff', st*np.clip(1.25-t, 0, 1))
    # moon behind the gate
    mr = (215 if not tall else 270)*u; my = hz-mr*.98; r = np.hypot(x-cx, y-my)/mr; img = screen(img, '7fd6d8', np.exp(-(np.clip(r-1, 0, None)/.55))*.42*(r > .9)); img = screen(img, 'bfeee6', np.exp(-(np.clip(r-1, 0, None)/.09))*.35)
    mn = fnoise(W, H, 9, 47, 5)+.5*fnoise(W, H, 5, 48); md, _ = light(blur(mn, 1.5)*7*u, 1.); mc = grad(['3d6c80', '6fa3aa', 'a9cfc6', 'e2efd9'], .80+np.clip(mn-.05, -1, .12)*.75+(md-.5)*.75-.30*np.clip((y-my)/mr*.6+.2, 0, 1)); mc = mix(mc, '2c6f86', np.clip((y-my)/mr-.1, 0, 1)*.6)
    img = mix(img, mc, np.clip((1-r)*mr/1.5, 0, 1)*.93)
    cl = np.clip(fnoise(W, H, 2, 51)*.9+.25*n2, 0, 1)*np.exp(-((y-hz*.86)/(80*u))**2); img = mix(img, '2f7d8c', cl*.55)
    # mountains shaped like chess pieces
    dn1, dn2 = fnoise(W, H, 10, 60, 5)*13*u, fnoise(W, H, 10, 61, 5)*13*u
    def range_(items, dark, mid, haze, rimc, amp, hs):
        nonlocal img; m = np.zeros((H, W))
        for kd, px, h, flip in items:
            s = h*u/210; a = silhouette(kd, s, W, H, px*W-128*s, hz+14*u-232*s)
            if flip: a = silhouette(kd, s, W, H, 0, hz+14*u-232*s); a = np.roll(a[:, ::-1], int(px*W+128*s-W), 1)
            b = s*66; ped = (y > hz-60*u*hs+np.abs(x-px*W)/b*36*u); a = np.maximum(a, ped*(np.abs(x-px*W) < b*1.9)); m = np.maximum(m, a)
        rid = hz-(34+18*np.sin(x/W*17+hs*3)+14*np.sin(x/W*41+hs))*u*hs*np.clip(np.abs(x-cx)/(W*.16)-.5, 0, 1); m = np.maximum(m, y > rid)
        m = ndi.map_coordinates(m, [np.clip(y+dn1*amp, 0, H-1), np.clip(x+dn2*amp, 0, W-1)], order=1); m = np.clip((blur(m, .8)-.5)*3+.5, 0, 1)
        rk = fnoise(W, H, 9, 70+int(hs*10), 6); sgn = np.sign(cx-x); hh = blur(bevel(m, 60*u), 7*u)*44*u+rk*24*u; dl = light(hh, .55, (-.6, -.35, .5))[0]; dr = light(hh, .55, (.6, -.35, .5))[0]; w = np.clip((x-cx)/(W*.1)*.5+.5, 0, 1); dd = dl*w+dr*(1-w)
        tt = np.clip((y-(hz-300*u))/(300*u), 0, 1); c = grad([dark, mid, haze], tt**2.2*.95); c = c*(1+(dd-.5)[..., None]*1.5); c = screen(c, rimc, np.clip((dd-.56)*2.4, 0, 1)*.42)
        sh = int(5*u); er = np.where(x < cx, np.clip(m-np.roll(m, -sh, 1), 0, 1), np.clip(m-np.roll(m, sh, 1), 0, 1)); er = np.maximum(er, np.clip(m-np.roll(m, sh, 0), 0, 1)*.5)
        c = screen(c, rimc, blur(er, 1.6*u)*.85+blur(er, 7*u)*.45); img = mix(img, c, m*(y < hz+3))
    if tall: far = [('q', .10, 330, 0), ('b', .30, 235, 0), ('r', .725, 225, 0), ('k', .92, 350, 0)]; near = [('r', -.02, 190, 0), ('p', .175, 130, 0), ('p', .85, 125, 0), ('n', 1.0, 210, 1)]
    else: far = [('n', .055, 330, 1), ('q', .195, 390, 0), ('b', .325, 250, 0), ('r', .68, 255, 0), ('k', .805, 400, 0), ('n', .945, 320, 0)]; near = [('r', -.005, 190, 0), ('p', .125, 150, 0), ('p', .262, 118, 0), ('p', .742, 120, 0), ('b', .885, 185, 0), ('r', 1.01, 200, 0)]
    range_(far, '101a3c', '1c3f63', '3f97a0', '9ff5e8', .75, 1.); img = mix(img, '3fa6a6', np.exp(-((y-hz)/(46*u))**2)*.40*(y < hz+2)); range_(near, '080c22', '0f2342', '236a7c', '6fe0d6', .55, .6)
    # chessboard plain
    yy = np.maximum(y-hz, .5); foc = (470 if not tall else 640)*u; z = foc/yy; wx = (x-cx)/(yy)*(foc/(H*.0+470*u))*.62+.5 if False else (x-cx)/yy*(1.75 if not tall else 1.25)+.5; wz = z*(1.75 if not tall else 1.55)*2.1
    aa = np.clip(yy/(26*u), 0, 1)
    def sm(v, dv): return np.clip(np.sin(math.pi*v)/(math.pi*np.maximum(dv, 1e-4))*1., -1, 1)
    dvx = 1.75/yy; dvz = wz/yy; ck = .5+.5*sm(wx, dvx)*sm(wz, dvz)*np.clip(1.4-dvz*1.4, 0, 1)
    gn = fnoise(W, H, 6, 80); lite = hexc('b9c4a6'); drk = hexc('2f5a45'); g = drk*(1-ck[..., None])+lite*ck[..., None]; g = g*(1+.10*gn)[..., None]
    dep = np.clip(yy/(H-hz), 0, 1); g = g*(.62+.12*(1-dep))[..., None]*np.array([.62, .80, .98])
    # light spilling from gate and moon
    spill = np.exp(-(np.abs(x-cx)/((70+dep*330)*u))**2)*(1-dep*.55); g = screen(g, '49e6d2', spill*.50*(.55+.45*ck)); g = screen(g, 'ffe9a8', np.exp(-(np.abs(x-cx)/((26+dep*120)*u))**2)*(1-dep)**1.2*.55)
    edgeln = np.minimum(np.abs((wx+.5) % 1-.5)/np.maximum(dvx, 1e-4), np.abs((wz+.5) % 1-.5)/np.maximum(dvz, 1e-4)); g = g*(1-.28*np.clip(1.3*u-edgeln, 0, 1)*aa)[..., None]
    fog = np.exp(-yy/(48*u)); g = mix(g, '4fb3ae', fog*.85); g = g*(1-.55*np.clip(np.abs(x-cx)/(W*.62), 0, 1)**2)[..., None]
    img = np.where((y >= hz)[..., None], g, img)
    # luminous gate
    gh = (150 if not tall else 175)*u; gw = gh*.62; gb = hz+16*u; gt = gb-gh; q = 4
    X0, X1 = int(cx-gw*1.6), int(cx+gw*1.6); Y0, Y1 = int(gt-gh*.5), int(gb+20*u); S0, S1 = (Y1-Y0)*q, (X1-X0)*q; P = lambda px, py: ((px-X0)*q, (py-Y0)*q)
    rad = np.hypot((x-cx)/1., (y-(gb-gh*.5))); img = screen(img, '58f0de', np.exp(-(rad/(gh*.95))**2)*.62); img = screen(img, 'fff2c0', np.exp(-(rad/(gh*.6))**2)*.6)
    ang = np.arctan2(y-(gb-gh*.55), x-cx); ray = np.clip(np.sin(ang*14)*.5+np.sin(ang*23+1)*.5, 0, 1)*np.exp(-(rad/(gh*2.1)))*(y < hz); img = screen(img, 'bffff2', ray*.15)
    def arch(e):      # gothic arch: two arcs meeting in a point
        hw = gw/2-e; sp = gt+gw*.86; R_ = gw/2*1.75; th = np.linspace(0, math.acos((R_-gw/2)/R_), 30); rr_ = R_-e
        rgt = [(cx+gw/2-R_+rr_*math.cos(t), sp-rr_*math.sin(t)) for t in th]; rgt = [p for p in rgt if p[0] >= cx]
        pts = [(cx+hw, gb)]+rgt+[(2*cx-a, b) for a, b in reversed(rgt)]+[(cx-hw, gb)]; return lambda d: d.polygon([P(*p) for p in pts], fill=255)
    M = lambda fn: mask(S0, fn, S1).reshape(Y1-Y0, q, X1-X0, q).mean((1, 3)); fs = lambda a: np.pad(a, ((Y0, H-Y1), (X0, W-X1)))
    o, i = fs(M(arch(0))), fs(M(arch(gh*.075))); col = goldify(blur(bevel(o*(1-i), gh*.04), 1)*gh*.03, 1., .5); base = fs(M(lambda d: (d.rectangle([*P(cx-gw*.68, gb-gh*.045), *P(cx+gw*.68, gb+gh*.02)], fill=255), d.rectangle([*P(cx-gw*.6, gb-gh*.085), *P(cx+gw*.6, gb-gh*.045)], fill=255), [d.rectangle([*P(cx+s_*gw*.56-gw*.035, gt+gw*.8), *P(cx+s_*gw*.56+gw*.035, gb)], fill=255) for s_ in (-1, 1)], [d.rectangle([*P(cx+s_*gw*.56-gw*.07, gt+gw*.74), *P(cx+s_*gw*.56+gw*.07, gt+gw*.81)], fill=255) for s_ in (-1, 1)], [d.polygon([P(cx+s_*gw*.56-gw*.05, gt+gw*.74), P(cx+s_*gw*.56, gt+gw*.46), P(cx+s_*gw*.56+gw*.05, gt+gw*.74)], fill=255) for s_ in (-1, 1)])))
    cr = fs(M(lambda d: d.polygon([P(cx+a*gh*.0055, gt+4+b*gh*.0055) for a, b in ((-4, 0), (4, 0), (3, -9), (10, -8), (10, -16), (3, -15), (4, -24), (-4, -24), (-3, -15), (-10, -16), (-10, -8), (-3, -9))], fill=255)))
    fr = np.clip(np.maximum(np.maximum(o*(1-i), base), cr), 0, 1); img = mix(img, OUT, blur(np.clip(grow(fr, 2*u), 0, 1), .6)*.6); img = mix(img, col, np.maximum(o*(1-i), 0)); img = mix(img, goldify(blur(np.maximum(base, cr), 1)*2.5, 1., .44), np.maximum(base, cr))
    lt = grad(['fffef2', 'eafff6', '9df7e6'], np.clip(np.hypot((x-cx)/(gw*.5), (y-(gb-gh*.42))/(gh*.6)), 0, 1)); img = mix(img, lt, i*(1-base)); img = screen(img, 'd8fff4', blur(i, 9*u)*.5)
    # low mist
    ms = np.exp(-((y-hz-10*u)/(20*u))**2)*np.clip(.45+fnoise(W, H, 4, 90)*.7, 0, 1); img = screen(img, '7fdcd4', ms*.35)
    # pawn in the foreground
    pz = int((400 if not tall else 470)*u)//4*4; by = H*(.955 if not tall else .93); p = pawn3d(pz); py0 = int(by-pz*.915); px0 = int(cx-pz/2)
    sx = (x-cx)/(pz*.25); sy = (y-(by-pz*.035))/(pz*.075); img = img*(1-.62*np.exp(-(sx*sx+sy*sy)**1.3))[..., None]
    sl = np.clip((y-by+pz*.05)/(H*.2), 0, 1); img = img*(1-.42*(y > by-pz*.05)*np.exp(-((x-cx)/(pz*(.22+.2*sl)))**4)*(1-sl))[..., None]
    a = np.zeros((H, W, 4)); h1 = min(pz, H-py0); a[py0:py0+h1, px0:px0+pz] = p[:h1]; al = a[..., 3]
    halo = blur(al, 14*u)*(1-al); img = screen(img, '49e6d2', halo*.42); c = a[..., :3]
    e = np.clip(1-ndi.distance_transform_edt(al > .5)/(9*u), 0, 1)*al; up = np.clip((by-y)/pz, 0, 1); c = c*(.78+.24*up)[..., None]*np.array([.93, .98, 1.02]); c = screen(c, '7ff5e6', e**1.5*.55*(.3+up)); img = mix(img, c, al)
    img = img*(1-.38*np.clip(np.hypot((x-cx)/(W*.72), (y-H*.55)/(H*.75)), 0, 1)**3)[..., None]
    img += np.random.default_rng(0).normal(0, .0032, (H, W, 1)); im = to_im(np.clip(img, 0, 1)); return im

def icon():
    S = 512*3; y, x = np.mgrid[0:S, 0:S]; c = S/2; r = np.hypot(x-c, y-c)/S; k = 3
    img = grad(['0a0c1e', '121838', '1c2c5a', '1d5a6c'], .75-r*1.05); lt, dk = jigsaw(S, 52*k, 52*k, 204*k); U = mask(S, lambda d: d.rounded_rectangle([52*k, 52*k, 460*k, 460*k], 34*k, fill=255)); lt *= U; dk *= U
    b = mask(S, lambda d: d.rounded_rectangle([34*k, 34*k, 478*k, 478*k], 50*k, fill=255)); img = lay(img, b, goldify(bevel(b, 14*k)*11*k-blur(U, 2*k)*5*k, .85), 4*k)
    hgt = np.maximum(bevel(lt*(lt > .5), 9*k), bevel(dk*(dk > .5), 9*k))*7*k; d, _ = light(hgt, .7); n = pnoise(S, 4, 3); cc = np.where((lt > .5)[..., None], hexc('e9e8c8'), hexc('5f8f56')); cc = cc*(1+(d-.5)*1.25+n*.03)[..., None]; cc = cc*(1.12-r*.75)[..., None]
    seam = ((ndi.maximum_filter(lt, 2*k+1)-ndi.minimum_filter(lt, 2*k+1)) > 0)*U; cc = mix(cc, '1d2a24', seam*.85); img = np.where(U[..., None] > .5, cc, img); img = screen(img, 'ffe9a0', np.exp(-(r/.24)**2)*.35)
    p = pieces.draw('wp', 6)     # 1536 px
    M = .97; z = Image.fromarray; pm = np.dstack([p[..., :3]*p[..., 3:], p[..., 3]]); N = S/M
    pm = np.dstack([np.asarray(z(pm[..., i].astype(np.float32)).transform((S, S), Image.AFFINE, (1/M, 0, c-(c)/M, 0, 1/M, S*.533-c/M), Image.BICUBIC)) for i in range(4)]); al = np.clip(pm[..., 3], 0, 1); col = np.clip(pm[..., :3]/np.maximum(al, 1e-6)[..., None], 0, 1)
    sh = blur(np.roll(al, (12*k, 10*k), (0, 1)), 9*k); img = img*(1-.5*sh*(1-al))[..., None]; img = screen(img, '26d9c7', blur(al, 12*k)*(1-al)*.5); img = mix(img, col, al); return to_im(down(np.clip(img, 0, 1), 3))

def jobs():
    return {'title': {'title': (title,), 'emblem64': (emblem64,), 'emblem64_label': (emblem64, True), 'icon512': (icon,)}, 'menu': {'menu_bg': (menu, 1920, 1080), 'menu_bg_tall': (menu, 1080, 1920, True)}}
