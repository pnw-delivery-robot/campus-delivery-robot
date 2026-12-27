"""Simulation only: the second check's flat (2D) model of the cart pitching nose-down; python nose_down.py prints the table in README.md.
Pitch inertia 1.35 kg.m2 and every stiffness are guesses (1.0 to 1.9 kg.m2 moved the peak by under 10 %).
 x forward, z up, th nose-down. Contacts: drive tyre, anti-tip, caster = spring-dampers with friction."""
import math
G=9.81
def body(cargo=0, com=(-.123,.255), m=21.93, high=.51):
    # pitch inertia about com: frame-ish box 0.6 x 0.45 plus mast/high parts; from part list
    I=1.35*m/21.93
    if cargo:
        M=m+cargo; cx=(m*com[0]+cargo*-.22)/M; cz=(m*com[1]+cargo*high)/M
        I=I+m*((com[0]-cx)**2+(com[1]-cz)**2)+cargo*((-.22-cx)**2+(high-cz)**2)+cargo*.02
        return M,cx,cz,I
    return m,com[0],com[1],I
def run(k_at=300e3, cargo=0, axle=.216, r=.0254, clear=.032, v0=0., stop=0., slope=0., J=0., hJ=.7, TJ=.15, th0=0., mu=.7, com=(-.123,.255), m=21.93, wheels=True, T=2.5, k_dr=80e3, one=False, lift=0., spin=0.):
    """k_at N/m per anti-tip wheel. stop=1: drive wheels locked. J N.s at height hJ over TJ."""
    M,cx,cz,I=body(cargo,com,m)
    pts=[(0.,.096,.096,2*k_dr,.10,'d'),(-.40,.075,.075,2*150e3,.1,'c')]
    if wheels: pts.append((axle,clear+r,r,(1 if one else 2)*k_at,.15,'a'))
    # state com x,z,th; start on wheels
    gx,gz=G*math.sin(slope),-G*math.cos(slope)
    x,th=0.,th0
    # place so lowest contact just touches
    def rel(px,pz,th): a,b=px-cx,pz-cz; return a*math.cos(th)+b*math.sin(th), -a*math.sin(th)+b*math.cos(th)
    z=max(-(rel(p[0],p[1],th)[1]-p[2]) for p in pts)+lift
    if th0==0 and not lift: z-=.0006
    vx,vz,w=v0,0.,spin
    dt=4e-5; pk=0.; thm=th; t=0; Fm=0; peakI=0
    n=int(T/dt)
    for i in range(n):
        Fx,Fz,Tq=M*gx,M*gz,0.
        if J and t<TJ:
            f=J/TJ; dx,dz=rel(-.45,hJ,th); Fx+=f; Tq+= f*dz     # nose-down positive: force fwd at height above com
        for px,pz,R,k,ze,kd in pts:
            dx,dz=rel(px,pz,th)
            pen=R-(z+dz)
            if pen<=0: continue
            vzp=vz-w*dx
            # contact point (dx, dz-R)
            vxp=vx+w*(dz-R)
            c=2*ze*math.sqrt(k*M/3)
            N=max(0.,k*pen-c*vzp)
            fx=0.
            if kd=='d' and stop: fx=-mu*N*math.tanh(vxp/.02)
            Fx+=fx;Fz+=N
            Tq+= -N*dx+fx*(dz-R)
            if kd=='a': 
                pk=max(pk,N/(1 if one else 2))
        vx+=Fx/M*dt;vz+=Fz/M*dt;w+=Tq/I*dt
        x+=vx*dt;z+=vz*dt;th+=w*dt;t+=dt
        thm=max(thm,th)
        if th>1.2: return round(pk),'OVER',round(math.degrees(thm),1)
    return round(pk),'ok',round(math.degrees(thm),1)


if __name__ == "__main__":
    for k in (100e3, 200e3, 400e3):
        print(f"{k / 1000:.0f} N/mm a wheel: N on each wheel, outcome, largest angle")
        for v in (0.60, 0.85):
            print("  wheels locked from", v, "m/s down 1:12, 5 kg:", run(k_at=k, v0=v, stop=1, slope=1 / 12, cargo=5, mu=.9))
        for J_ in (16, 24, 32, 34, 36):
            print("  shove of", J_, "N.s on the mast at 0.7 m:", run(k_at=k, J=J_, stop=1, mu=.9, T=2.))
