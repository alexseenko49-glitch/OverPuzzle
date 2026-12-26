#!/usr/bin/env python3
"""Rebuild OverPuzzle textures:  python3 tools/make_textures.py [group-or-file ...]
Groups: tiles pieces objects items ui fx title menu"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
from tex3d import to_im
OUTD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'OverPuzzle.Web', 'wwwroot', 'assets', 'tex')

def jobs():
    import pieces, tiles, props
    J = {}
    J['tiles'] = {**{f'tile_{k}{v}': (tiles.tile, k, v) for k in 'ld' for v in range(4)}, 'tile_gold': (tiles.tile_gold,), 'tile_check': (tiles.tile_check,), 'tile_void': (tiles.tile_void,)}
    J['pieces'] = {n: (pieces.make, n) for n in pieces.NAMES}
    J['objects'] = {'wall': (tiles.wall,), 'gate': (tiles.gate,), 'gate_open': (tiles.gate, True), 'portal': (tiles.portal,), 'chest': (props.chest,), 'chest_open': (props.chest, True), 'trophy': (props.trophy,), 'shadow': (tiles.shadow,)}
    J['items'] = {n: (getattr(props, n),) for n in ('it_knight', 'it_bishop', 'it_rook', 'it_queen', 'it_shield', 'it_hint', 'it_key')}
    for m in ('ui', 'scenes'):
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m+'.py')): J.update(__import__(m).jobs())
    return J

def run(a):
    name, (f, *args) = a; im = f(*args)
    if not hasattr(im, 'save'): im = to_im(im)
    tmp = os.path.join(OUTD, '.'+name+'.tmp'); im.save(tmp, 'PNG', optimize=True); os.replace(tmp, os.path.join(OUTD, name+'.png')); print(name, im.size, flush=True)

if __name__ == '__main__':
    os.makedirs(OUTD, exist_ok=True); want = sys.argv[1:]; todo = []
    for g, d in jobs().items(): todo += [(n, j) for n, j in d.items() if not want or g in want or n in want]
    with Pool(4) as p: p.map(run, todo, 1)
