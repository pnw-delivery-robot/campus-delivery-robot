"""The frozen exam's two tipped trips (seeds 7123 and 7128) with the old cart and the new one, in the exam's own body model.

    python replay_tips.py <folder of the exam> <params/cart.yaml of the old cart> <params/cart.yaml of the new one>
Reads the exam, changes nothing in it."""
import sys, math, pathlib, yaml
EXAM,OLDCART,NEWCART=(pathlib.Path(p) for p in sys.argv[1:4]); sys.path.insert(0,str(EXAM))
import trip, body
trip.CART=OLDCART
OLD=yaml.safe_load(open(OLDCART)); NEW=yaml.safe_load(open(NEWCART))
Q=trip.guesses()
def run(params, tr, sh, v0=0.55, cargo=None, wall=12.0, patch=None):
    t=body.Traits(**tr); 
    if cargo is not None: t.cargo=cargo
    b=body.Body(params,t,[],0,0,0)
    if patch: patch(b._build)
    T=0.0
    while T<1.5: b.step(T,(v0,0)); T+=body.DT
    b.shove(body.Shove(T,sh['force_n'],sh['seconds'],sh['height_m'],math.radians(sh['direction_deg'])))
    end=T+sh['seconds']+2
    vmax=0
    while T<end and not b.tipped: b.step(T,(v0,0)); T+=body.DT; vmax=max(vmax,abs(b.v))
    return b
if __name__=='__main__':
    for seed in (7123,7128):
        d=trip.draw(seed); s=d['shoves'][0]; print(seed,d['cart'],s)
        for n,p in (('old',OLD),('new',NEW)):
            for v in (0.55,0.0):
                b=run(p,d['cart'],s,v); print('  ',n,v,'tipped' if b.tipped else 'stood',b.events)
