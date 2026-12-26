"""Board tiles, wall, gate and portal."""
from relief import *
S = 768; ss = 3

def crack(rng, d, x, y, a, L, w):
    pts = [(x, y)]
    for i in range(int(L/14)):
        a += rng.normal(0, .34); x += 14*math.cos(a); y += 14*math.sin(a); pts.append((x, y))
    for i in range(len(pts)-1): d.line([pts[i], pts[i+1]], fill=255, width=max(1, int(w*(1-i/len(pts))+1)))

def edge(img, k=1.):
    y, x = np.mgrid[0:S, 0:S]; q = 4.
    img = mix(img, 'ffffff', .10*k*np.exp(-np.minimum(x, y)/q)); return mix(img, '101a20', .13*k*np.exp(-np.minimum(S-1-x, S-1-y)/q))

def tile(kind, v):
    """classic cream / green square: 0,1 stone grain, 2 wood grain, 3 stone with a hairline crack"""
    seed = v*7+(3 if kind == 'l' else 50); c = hexc('ebecd0' if kind == 'l' else '739552'); rng = np.random.default_rng(seed)
    n1 = pnoise(S, 2, seed); fine = pnoise(S, 64, seed+2, 2)
    if v == 2: g = pnoise(S, 2, seed+5, 4, .6, cy=26); t = n1*.010+g*.022+fine*.006
    else:
        vein = np.exp(-np.abs(pnoise(S, 2, seed+3, 5))*22); t = n1*.016+pnoise(S, 8, seed+1)*.010+fine*.008-vein*(.022 if v else .012)
    img = np.ones((S, S, 3))*c*(1+t[..., None]*1.35)
    if v == 3:
        cm = mask(S, lambda dr: crack(rng, dr, 0, S*rng.uniform(.25, .7), rng.uniform(-.3, .3), 300, 4)); img = img*(1-.16*blur(cm, 1)[..., None]); img = img+(1-img)*.12*blur(np.roll(cm, (4, 3), (0, 1)), 1.2)[..., None]
    return down(edge(img), ss)

def tile_gold():
    n1 = pnoise(S, 3, 91); n2 = pnoise(S, 40, 92, 2); y, x = np.mgrid[0:S, 0:S]; r = np.hypot(x-S/2, y-S/2)/S; c = S/2
    fr = mask(S, lambda d: (d.rectangle([48, 48, S-49, S-49], outline=255, width=9), d.rectangle([72, 72, S-73, S-73], outline=255, width=4)))
    st = mask(S, lambda d: d.polygon(star_pts(c, c, 215, 40), fill=255)); s2 = mask(S, lambda d: d.polygon(star_pts(c, c, 120, 34, 4, -math.pi/4), fill=255))
    H = -blur(np.maximum(fr, 0), 2)*7+blur(np.maximum(st, s2), 3)*7+n1*2+n2*.6; d, sp = light(H, .9)
    img = grad(['8f5c1c', 'c48a2c', 'e6b344', 'f6d06a', 'fff0b8'], .56-r*.34+n1*.07+(d-.5)*1.2); img = screen(img, 'ffe9a0', np.exp(-(r/.26)**2)*.4)
    return down(edge(img, 1.2), ss)

def tile_check():
    n1 = pnoise(S, 2, 71); n2 = pnoise(S, 64, 72, 2); c = S/2
    g = mask(S, lambda d: (d.ellipse([c-262, c-262, c+262, c+262], outline=255, width=9), d.ellipse([c-236, c-236, c+236, c+236], outline=255, width=4)))
    s1 = mask(S, lambda d: d.polygon(star_pts(c, c, 215, 58), fill=255)); s2 = mask(S, lambda d: d.polygon(star_pts(c, c, 140, 48, 4, -math.pi/4), fill=255)); st = np.maximum(s1, s2)
    carve = np.maximum(g, np.clip(st-(edt(st) > 7), 0, 1)); d, _ = light(-blur(carve, 2)*6, .9)
    img = np.ones((S, S, 3))*hexc('a9bd92')*(1+.02*n1+.01*n2)[..., None]; img = img*(1+(d-.5)*.7)[..., None]
    img = mix(img, 'c9d2ae', st*.35); img = mix(img, 'a67c2a', blur(carve, 1.)*.5); return down(edge(img), ss)

def tile_void():
    n1 = pnoise(S, 2, 31, 5); n2 = pnoise(S, 3, 35, 5)
    img = grad(['06070f', '0b0d1c', '101430', '18204a'], .3+n1*.3); img = mix(img, '0f434c', np.clip(n2-.15, 0, 1)*.3)
    rng = np.random.default_rng(8); yy, xx = np.mgrid[0:S, 0:S]
    for i in range(34):
        px, py = rng.uniform(0, S, 2); q = rng.choice([1.6, 2.2, 3.], p=[.6, .28, .12]); dx = (xx-px+S/2) % S-S/2; dy = (yy-py+S/2) % S-S/2
        r2 = dx*dx+dy*dy; img = screen(img, ['ffffff', 'bfe8ff', 'ffe7a8'][i % 3], (np.exp(-r2/(2*q*q))+.15*np.exp(-r2/(2*(q*4)**2)))*rng.uniform(.35, .85))
    return down(img, ss)

ROOK = [(-70, 90), (70, 90), (70, 62), (50, 46), (38, 20), (36, -30), (52, -44), (62, -52), (62, -96), (36, -96), (36, -74), (15, -74), (15, -96), (-15, -96), (-15, -74), (-36, -74), (-36, -96), (-62, -96), (-62, -52), (-52, -44), (-36, -30), (-38, 20), (-50, 46), (-70, 62)]

def wall():
    n1 = pnoise(S, 4, 11); n2 = pnoise(S, 24, 12, 2); T = 300; y, x = np.mgrid[0:S, 0:S]
    body = mask(S, lambda d: d.rounded_rectangle([10, 10, S-11, S-11], 26, fill=255))
    top = mask(S, lambda d: d.rounded_rectangle([10, 10, S-11, T], 26, fill=255)); front = np.clip(body-top, 0, 1); front[:T-30] = 0
    cx, cy = S/2, (T+S)/2-2
    pan = mask(S, lambda d: d.rectangle([cx-250, T+42, cx+250, S-54], fill=255))
    rk = mask(S, lambda d: d.polygon([(cx+px*1.62, cy+4+py*1.62) for px, py in ROOK], fill=255))
    tl = mask(S, lambda d: (d.rectangle([58, 54, S-59, T-46], outline=255, width=7), d.rectangle([78, 74, S-79, T-66], outline=255, width=3)))
    rng = np.random.default_rng(5); ck = mask(S, lambda d: (crack(rng, d, 14, 90, .4, 190, 5), crack(rng, d, S-40, T+10, 1.7, 170, 5)))
    H = bevel(top, 18)*15*top+bevel(front, 16)*12*front-blur(pan, 4)*14+blur(rk, 3)*15-blur(tl, 2)*6-blur(ck, 1.5)*5+n1*3+n2*1.1
    d, _ = light(H, .75); img = grad(['101226', '1f2238', '363b54', '596079', '8f97a9', 'cfd5db'], np.where(top > .5, .58, .36)+n1*.05+n2*.035+(d-.5)*1.15)
    img = img*(1-.4*pan*(1-rk)*np.exp(-edt(pan)/40))[..., None]; img = img*(1-.35*front*np.exp(-np.clip(y-T, 0, None)/22))[..., None]
    rc = goldify(blur(rk, 3)*12+n2*1.2, .8, .36); img = mix(img, rc, rk*.75); img = mix(img, 'c98a28', blur(tl, 1)*.45)
    return down(ink(img, body, 10), ss)

def rune(d, k, x, y, s, w):
    R = [[(0, 0, 0, 2), (0, 0, 1, .7), (0, 1.1, 1, 1.8)], [(0, 0, 1, 1), (1, 1, 0, 2), (1, 0, 1, 2)], [(.5, 0, .5, 2), (0, .6, 1, 1.4), (1, .6, 0, 1.4)], [(0, 2, .5, 0), (.5, 0, 1, 2), (.2, 1.3, .8, 1.3)], [(0, 0, 0, 2), (1, 0, 1, 2), (0, .5, 1, 1.4)], [(.5, 0, 0, .8), (.5, 0, 1, .8), (.5, 0, .5, 2)]][k % 6]
    for a, b, c, e in R: d.line([(x+a*s, y+b*s), (x+c*s, y+e*s)], fill=255, width=w)

def tri(f, *m):  # evaluate with horizontal wrap-around so neighbouring segments match
    return f(*[np.hstack([a, a, a]) for a in m])[:, S:2*S]

def gate(opened=False):
    y, x = np.mgrid[0:S, 0:S]; n1 = pnoise(S, 4, 21); n2 = pnoise(S, 40, 22, 3); c = S/2; rng = np.random.default_rng(2)
    caps = mask(S, lambda d: [(d.rectangle([-5, a, 82, b], fill=255), d.rectangle([S-83, a, S+5, b], fill=255)) for a, b in ((0, 74), (S-84, S))])
    P = np.maximum(caps, mask(S, lambda d: (d.rectangle([-5, 0, 66, S], fill=255), d.rectangle([S-67, 0, S+5, S], fill=255))))
    hp = tri(lambda m: bevel(m, 22), P)*15+tri(lambda m: bevel(m, 14), caps)*7
    pr = mask(S, lambda d: [rune(d, i+1, x0, 122+i*92, 28, 8) for i in range(6) for x0 in (-14, S-14)])
    dl = tri(lambda h: light(h, .8)[0], hp+n1*2+n2)
    pcol = grad(['0e1026', '1d2146', '363c6a', '6670a4', 'b4c0e4'], .42+(dl-.5)*1.3+n1*.04)
    pcol = np.where(caps[..., None] > .5, tri(lambda h: goldify(h, .9, .46), hp), pcol)
    pcol = mix(pcol, '26d9c7', pr*.95); pcol = screen(pcol, '26d9c7', tri(lambda m: blur(m, 9), pr)*.8)
    q = tri(lambda m: grow(m, 8), P)
    if opened:
        ed = np.minimum(x, S-1-x); veil = (np.exp(-np.clip(ed-60, 0, None)/55)*.5+.07)*(.8+.3*pnoise(S, 5, 77))+np.exp(-((y-(S-40))/14.)**2)*.35
        st = np.zeros((S, S))
        for _ in range(22): st = np.maximum(st, blur(mask(S, (lambda px, py, r: lambda d: d.ellipse([px-r, py-r, px+r, py+r], fill=255))(rng.uniform(110, S-110), rng.uniform(40, S-60), rng.uniform(3, 7))), 1.5))
        va = np.clip(veil+st*.8, 0, 1); vc = mix(np.ones((S, S, 3))*hexc('4ce0d0'), 'ffffff', st)
        rgb = np.where(P[..., None] > .5, pcol, vc*(1-q[..., None])+OUT*q[..., None]); return down(np.dstack([rgb, np.maximum(P, np.maximum(va, q))]), ss)
    bx = np.linspace(66, S-66, 7)
    rails = mask(S, lambda d: [d.rectangle([-5, a, S+5, b], fill=255) for a, b in ((22, 74), (S-94, S-36))])
    bars = mask(S, lambda d: [d.rectangle([b-14, 0, b+14, S-20], fill=255) for b in bx[1:-1]])
    R = 178; e = lambda r: (lambda d: d.ellipse([c-r, c-r-6, c+r, c+r-6], fill=255)); disc = mask(S, e(R)); inn = mask(S, e(R-32)); r2 = mask(S, e(82))-mask(S, e(76))
    key = mask(S, lambda d: (d.ellipse([c-31, c-66, c+31, c-4], fill=255), d.polygon([(c-13, c-24), (c+13, c-24), (c+29, c+58), (c-29, c+58)], fill=255)))
    ring = mask(S, lambda d: [rune(d, i, c-11+math.cos(i*math.pi/4+.39)*113, c-6-22+math.sin(i*math.pi/4+.39)*113, 22, 6) for i in range(8)])
    ar = mask(S, lambda d: [rune(d, i+k, (bx[i]+bx[i+1])/2-12, yy, 24, 6) for k, yy in enumerate((122, 212, S-262, S-172)) for i in range(6)])*(1-grow(disc, 26))
    img = grad(['080a1c', '0f1330', '182048', '22305e'], .4+n1*.18)
    sh = blur(np.maximum(np.maximum(rails, bars), disc), 10); img = img*(1-.55*np.roll(sh, (10, 6), (0, 1)))[..., None]
    img = mix(img, '26d9c7', ar*.85); img = screen(img, '26d9c7', blur(ar, 9)*.7)
    d1, _ = light(bevel(bars, 13)*12+n2, .9); img = lay(img, bars, grad(['12142e', '262b56', '444c82', '7e8cc4', 'd0dcfa'], .42+(d1-.5)*1.3))
    img = lay(img, rails, goldify(bevel(rails, 14)*11, .9, .46))
    rv = mask(S, lambda d: [d.ellipse([b-10, yy-10, b+10, yy+10], fill=255) for b in bx[1:-1] for yy in (48, S-65)]); img = lay(img, rv, goldify(bevel(rv, 10)*9, 1., .6), 3)
    img = lay(img, disc, goldify(bevel(disc, 14)*13-blur(inn, 3)*12, .85, .48), 8)
    img = np.where(inn[..., None] > .5, grad(['090d22', '0f1f40', '134258', '1c6c78'], .35+.45*np.exp(-((x-c)**2+(y-c+6)**2)/(2*64**2))+n1*.06), img)
    img = mix(img, 'd9a63e', r2*.9); img = mix(img, '26d9c7', ring); img = screen(img, '26d9c7', blur(ring, 7)*.8+blur(key, 18)*.9)
    kr = grow(key, 10); img = mix(img, goldify(blur(kr, 4)*12, .9), kr); img = mix(img, 'eafff8', key); img = mix(img, '5ff0df', key*np.clip((y-c)/70, 0, 1))
    img = mix(img, OUT, q); img = np.where(P[..., None] > .5, pcol, img); img = mix(img, OUT, np.clip(8-np.minimum(y, S-1-y), 0, 1))
    return np.dstack([down(img, ss), np.ones((256, 256))])

def portal():
    y, x = np.mgrid[0:S, 0:S]; c = (S-1)/2; dx, dy = x-c, y-c; r = np.hypot(dx, dy)/(S/2); a = np.arctan2(dy, dx); tw = a+3.*np.log(np.maximum(r, .02))
    s = lambda f, p, w: .5+.5*np.sin(f*tw+p+w*np.sin(6*a+9*r))
    v = .5*s(6, 0, .5)+.3*s(12, 1.3-8*r, .8)+.2*s(18, 5*r, 1.1)
    col = grad(['070d26', '0c3350', '12858c', '45dccb', 'dffff4'], v*.95+.35*np.exp(-(r/.22)**2)-.12)
    g = np.clip(s(6, 2.4, .5)-.7, 0, 1)*2.6*np.clip((r-.2)*2.4, 0, 1); col = mix(col, 'f2c14e', g*.9)
    col = screen(col, 'fffbe0', np.exp(-(r/.13)**2)*1.1); col = mix(col, '070a20', np.exp(-((r-.75)/.05)**2)*.7)
    ring = np.clip(1-np.abs(r-.83)/.045, 0, 1); rh = np.sqrt(ring)*14; col = np.where(ring[..., None] > 0, goldify(rh, .8), col)
    ticks = mask(S, lambda d: [d.polygon([(c+math.cos(t+u)*q*S/2, c+math.sin(t+u)*q*S/2) for u, q in ((0, .93), (.035, .83), (0, .73), (-.035, .83))], fill=255) for t in np.arange(12)*math.pi/6])
    col = lay(col, ticks, goldify(bevel(ticks, 10)*8, 1, .62), 2.5)
    al = np.where(r < .875, 1, np.exp(-((r-.875)/.05)**2)*.7); al = np.maximum(al, ticks)*np.clip((1-r)/.04, 0, 1)
    col = np.where(((r > .875) & (grow(ticks, 2.5) < .5))[..., None], hexc('26d9c7'), col); return down(np.dstack([col, al]), ss)

def shadow():
    y, x = np.mgrid[0:256, 0:256]+.5; r = np.hypot((x-128)/85, (y-226)/25); a = np.clip(1-r, 0, 1); a = a*a*(3-2*a)
    return np.dstack([np.zeros((256, 256, 3)), np.clip(a*1.25, 0, 1)*110/255])
