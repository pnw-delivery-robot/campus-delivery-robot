"""Braking relay: which resistor. All random carts, pointing straight down a 1:12 slope (and on the flat), power cut at 0.5 s from service speed."""
import csv; from imp import *
N=500; P0=draw(N,21); rows=[]
def case(P,slope,v0,rb,var="fixed",fail=False,cargo=None):
    P={k:v.copy() for k,v in P.items()}; P["slope"][:]=slope; P["sdir"][:]=0.; P["rb"][:]=rb
    if fail: P["rb"][:,0]=np.inf
    if cargo=="front rim": P["cm"][:]=5.; P["cpos"][:]=(-.10,0.,.60)
    return P,run(P,var,T=7.,mission="estop",v0=v0,hold=6.)
print("rb ohm | slope | v0 | stop dist median / 95th (m) | never stops %% | tips %% | casters unload %% | creep speed median/95th (cm/s) | travel in 6 s median/95th | peak A | peak W in resistor (95th) | J in resistor per side (95th)")
for slope in(1/12,0.,.12):
    for v0,var in((.55,"fixed"),(.60,"fixed")):
        for rb in(.01,.5,1.,1.5,2.,3.,np.inf):
            if v0==.60 and slope!=1/12: continue
            P,r=case(P0,slope,v0,rb if np.isfinite(rb) else 1.,var if np.isfinite(rb) else "drawn"); d=r["dcut"]; fin=np.isfinite(d); moving=r["vend"]>.005
            row=[rb,round(slope,3),v0,np.median(np.where(fin,d,9)),np.percentile(np.where(fin,d,9),95),100*(~fin).mean(),100*r["tipped"].mean(),100*r["lift"].mean(),100*np.median(r["vend"]),100*np.percentile(r["vend"],95),np.median(r["pathc"]),np.percentile(r["pathc"],95),np.percentile(r["imax"].max(1),95),np.percentile(r["pres"].max(1),95),np.percentile(r["eres"].max(1),95)]
            rows.append(row); print(" | ".join("%.3g"%v for v in row),flush=True)
print("worst cargo (5 kg at the front rim of the bucket), down 1:12 from 0.55 and 0.60")
for v0 in(.55,.60):
    for rb in(.01,.5,1.,1.5,2.,3.):
        P,r=case(P0,1/12,v0,rb,cargo="front rim"); print("  rb %.2f v0 %.2f: tips %.1f%%, casters unload %.1f%%, max tip angle %.1f deg, stop median %.3f"%(rb,v0,100*r["tipped"].mean(),100*r["lift"].mean(),np.degrees(r["thmax"].max()),np.median(np.where(np.isfinite(r["dcut"]),r["dcut"],9))))
print("ONE relay failed open (left side unbraked), right side through 1.75 ohm (or short)")
for slope in(0.,1/12):
    for rb in(.01,1.75,3.):
        P,r=case(P0,slope,.55,rb,fail=True); y=np.degrees(r["yawturn"]); print("  slope %.3f rb %.2f: yaw in 6 s median %.0f deg, 95th %.0f deg, over 45 deg %.0f%%; travel median %.2f m 95th %.2f m; still moving %.0f%%"%(slope,rb,np.median(y),np.percentile(y,95),100*(y>45).mean(),np.median(r["pathc"]),np.percentile(r["pathc"],95),100*(r["vend"]>.02).mean()))
csv.writer(open("q5_resistor.csv","w",newline="")).writerows([["rb_ohm","slope","v0","stop_med_m","stop_p95_m","never_stops_pct","tips_pct","casters_unload_pct","creep_med_cm_s","creep_p95_cm_s","travel6s_med_m","travel6s_p95_m","peak_A_p95","peak_W_p95","J_per_side_p95"]]+[["%.4g"%v for v in r] for r in rows])
