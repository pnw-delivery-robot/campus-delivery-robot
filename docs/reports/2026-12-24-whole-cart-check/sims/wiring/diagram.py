"""Draws ../../wiring.svg: every number by hand, nothing calculated. python diagram.py [folder]; then open the svg in a browser for the png (2400 x 3690)."""
import sys
from pathlib import Path

o=[]
RED,BLK,BLU,GRN,ORG,GRY='#c0392b','#222','#1f5fa8','#1e7d3c','#b9770e','#777'
def ln(*p,c=BLK,w=3,dash=''):
    o.append(f'<polyline points="{" ".join(f"{x},{y}" for x,y in p)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
def tx(x,y,s,sz=17,c=BLK,a='middle',b=0):
    for i,t in enumerate(s.split('\n')):
        t=t.replace('&','&amp;').replace('<','&lt;')
        o.append(f'<text x="{x}" y="{y+i*sz*1.22:.0f}" font-size="{sz}" fill="{c}" text-anchor="{a}"'+(' font-weight="700"' if b else '')+f'>{t}</text>')
def box(x,y,w,h,f='#fff',c=BLK,s=2,r=6,dash=''): o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{c}" stroke-width="{s}"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
def dot(x,y,c=BLK): o.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{c}"/>')
def term(x,y): o.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#fff" stroke="#222" stroke-width="2.5"/>')
def fuse(x,y,t,c=RED): box(x-28,y-12,56,24,'#fff',c,3,4); ln((x-28,y),(x+28,y),c=c,w=2); tx(x,y+36,t,15)
def no(x,y,c):  ln((x-26,y),(x+22,y-24),c=c); term(x-26,y); term(x+26,y)
def nc(x,y,c):  ln((x-26,y),(x+30,y-9),c=c); ln((x+26,y),(x+26,y-16),c=c); term(x-26,y); term(x+26,y)
def res(x,y,v=0,c=BLK): box(x-(13 if v else 32),y-(32 if v else 13),26 if v else 64,64 if v else 26,'#fff',c,3,0)
def dio(x,y,d,c=BLK):   # d: direction of current r,l,d,u
    k={'r':(1,0),'l':(-1,0),'d':(0,1),'u':(0,-1)}[d]; px,py=-k[1],k[0]; s=14
    a=(x-k[0]*s,y-k[1]*s); b=(x+k[0]*s,y+k[1]*s)
    o.append(f'<polygon points="{a[0]+px*s},{a[1]+py*s} {a[0]-px*s},{a[1]-py*s} {b[0]},{b[1]}" fill="{c}"/>'); ln((b[0]+px*s,b[1]+py*s),(b[0]-px*s,b[1]-py*s),c=c,w=4)
def panel(y,h,t): box(24,y,2352,h,'none','#bbb',2,10); tx(44,y+32,t,23,a='start',b=1)
def wh(x,y,w=52): o.append(f'<rect x="{x-w/2}" y="{y-6}" width="{w}" height="12" fill="#fff"/>')
def NO(x,y,c,t='',u='',b=0,tc=BLK):
    wh(x,y); no(x,y,c)
    if t: tx(x,y-34,t,16,tc,b=b)
    if u: tx(x,y+32,u,14)
def NC(x,y,c,t='',u='',b=0,tc=BLK):
    wh(x,y); nc(x,y,c)
    if t: tx(x,y-34,t,16,tc,b=b)
    if u: tx(x,y+32,u,14)
def T(x,y,s): # a screw terminal on the control board
    o.append(f'<rect x="{x-7}" y="{y-7}" width="14" height="14" fill="#ffd54a" stroke="#222" stroke-width="2"/>')
    if s: tx(x,y-13,s,12,'#8a6500')
def cap(x,y,c=BLK): wh(x,y,12); o.append(f'<rect x="{x-6}" y="{y-7}" width="12" height="14" fill="#fff"/>'); ln((x-24,y-7),(x+24,y-7),c=c,w=5); ln((x-24,y+7),(x+24,y+7),c=c,w=5)
def zen(x,y,c=BLK):  # stripe up
    ln((x-16,y-6),(x-16,y-14),(x+16,y-14),(x+16,y-22),c=c,w=4); o.append(f'<polygon points="{x-15},{y+14} {x+15},{y+14} {x},{y-14}" fill="{c}"/>')
def lamp(x,y,f): o.append(f'<circle cx="{x}" cy="{y}" r="22" fill="{f}" stroke="#222" stroke-width="3"/>'); ln((x-15,y-15),(x+15,y+15),w=2); ln((x+15,y-15),(x-15,y+15),w=2)
def coilbox(x,y,n,f='#e9f7ee',c=GRN): box(x-34,y-25,68,50,f,c,3,3); tx(x,y+8,n,20,b=1)
W,H=2400,3690
tx(44,44,'DRAFT 26 Dec 2026, round 10 (after the council reviewed it), for the electrical team to review. The team decides. Not built, not tested, not certified, no claim that it is safe.',26,RED,'start',1)
tx(44,78,'Contacts are drawn with NO power and the E-stop button NOT pressed.   Red = 12 V plus or 24 V.  Black = minus.  Blue = motor leads.  Green = stop loop.  Orange = signals.',17,GRY,'start')
T(1690,72,''); tx(1706,78,'= a screw terminal on the control board, with the name printed on it',17,GRY,'start')
# ---------- panel 1
panel(96,760,'1  Motor power and power-off braking')
box(56,230,190,190,'#fdf3e7'); tx(151,268,'Battery',21,b=1); tx(151,296,'12.8 V 20 Ah LiFePO4\n10 to 14.6 V\nown protection:\n30 A, 40 A for 3 s\nPowerpole plug',15)
y=300
ln((246,y),(1190,y),c=RED,w=6)
fuse(320,y,'F1  30 A',RED); tx(254,y-46,'in-line holder, at most\n180 mm from the battery',14,a='start')
wh(442,y); no(442,y,RED); tx(442,y+36,'S1  main\nbreaker 30 A',15)
dot(560,y,RED); tx(560,y+30,'BUS',18,RED,b=1); tx(560,y+50,'= stud of the\nfuse block',14)
fuse(680,y,'F2  20 A',RED)
wh(840,y); no(840,y,RED); tx(840,y+36,'K1 contactor\n(only this opens\nRoboClaw power)',15)
dot(960,y,RED); ln((960,y),(960,205),(560,205),(560,y),c=RED,w=5); dio(760,205,'l',RED)
tx(760,160,'D1  return diode: stripe (cathode) toward the BATTERY',16,RED,b=1); tx(760,181,'Backwards or shorted, it feeds the RoboClaw past K1',15,RED)
tx(330,470,'D1 is a bridge rectifier GBPC3510 used as one diode:\nboth ~ tabs together to B+ of the RoboClaw,\nthe + tab to BUS, the - tab stays free (tape it).',15,GRY,'start')
x=1030; dot(x,y,RED); ln((x,y),(x,640),c=RED); box(x-11,312,22,34,'#fff',RED,3,3); tx(x+18,326,'F14 1 A, in-line,',13,RED,'start',1); tx(x+18,342,'at K1',13,RED,'start',1); T(x,372,''); tx(x+14,377,'B+',14,'#8a6500','start')
ln((x,400),(x-110,400),(x-110,670),c=GRN); dot(x,400,RED); res(x-110,480,1,GRN); tx(x-132,470,'R1 pre-charge\n220 ohm 3 W',15,a='end'); dio(x-110,580,'u',GRN); tx(x-132,586,'D6',15,a='end'); tx(x-110,694,'from point OK\n(panel 2)',15,GRN,b=1)
ln((x,640),(x,790),w=3); res(x,560,1); tx(x-18,630,'R2\n2.2k',15,a='end'); dot(x,790)
dot(x,430,RED); ln((x,430),(x+90,430),(x+90,790),c=RED,w=2); res(x+90,500,1); tx(x+70,474,'R9\n3.3k',15,a='end'); lamp(x+90,660,'#ff9b8f'); tx(x+122,650,'red lamp\nMOTOR\nPOWER ON',14,a='start'); dot(x+90,790)
box(1260,240,220,560,'#eaf2fb'); ln((1190,y),(1260,y),c=RED,w=6); tx(1370,268,'RoboClaw 2x30A',20,b=1)
tx(1270,306,'B+',16,a='start'); tx(1270,436,'LB+ (logic)',16,a='start'); tx(1270,581,'S4 (stop)',16,a='start'); tx(1270,785,'B-',16,a='start')
tx(1370,640,'jumper LB-MB\nREMOVED\ncurrent limit 6 A/motor\nmax battery 15.5 V\ntimeout 0.3 s',14,GRY)
ln((1200,430),(1260,430),c=RED); tx(1194,424,'F8',14,RED,'end'); tx(1194,442,'(panel 5)',13,GRY,'end')
ln((1200,575),(1260,575),c=ORG); tx(1194,570,'K5',14,ORG,'end'); tx(1194,588,'(panel 4)',13,GRY,'end')
ln((151,420),(151,820),(1230,820),(1230,790),(1260,790),c=BLK,w=6); ln((1030,790),(1030,820)); ln((1120,790),(1120,820)); dot(1030,820); dot(1120,820); tx(640,808,'battery minus, 12 AWG, to the minus bar; no switch or fuse in it',15)
o.append(f'<rect x="270" y="806" width="90" height="28" fill="#222" rx="4"/>'); tx(315,826,'0 V BAR',15,'#fff',b=1)
def chan(y0,m,k,r,f,enc,side):
    tx(1472,y0+6,m+'A',16,a='end'); tx(1472,y0+176,m+'B',16,a='end')
    ln((1480,y0),(1734,y0),c=BLU,w=5); fuse(1580,y0,f+' 10 A',BLU)
    term(1740,y0); term(1740,y0+66); ln((1850,y0+33),(1740,y0+60),c=BLU,w=5); term(1850,y0+33)
    tx(1740,y0-16,'NO (14)' if k=='K2' else 'NO (14)',14); tx(1720,y0+72,'NC (12)',14,a='end'); tx(1862,y0+14,k+' first pole',17,BLU,'start',1); tx(1866,y0+58,'11',14,a='start')
    ln((1856,y0+33),(2130,y0+33),c=BLU,w=5); ln((1740,y0+72),(1740,y0+170),c=BLU,w=5); res(1740,y0+118,1,BLU)
    tx(1764,y0+100,r+' brake resistor\n1.5 ohm 50 W, on\nthe drive plate',15,a='start')
    ln((1480,y0+170),(2130,y0+170),c=BLU,w=5); dot(1740,y0+170,BLU)
    ln((2130,y0+33),(2130,y0+60),c=BLU,w=5); ln((2130,y0+170),(2130,y0+142),c=BLU,w=5)
    o.append(f'<circle cx="2130" cy="{y0+101}" r="42" fill="#fff" stroke="{BLU}" stroke-width="4"/>'); tx(2130,y0+110,'M',26,b=1)
    tx(2184,y0+68,side+' motor\ngoBILDA 5204\nleads 18 AWG\n+ 16 AWG extension\nencoder, 4 wires:\nto '+enc+' (+5 V, 0 V, A, B)',14,a='start')
chan(300,'M1','K2','R3','F9','EN1','left'); chan(535,'M2','K3','R4','F10','EN2','right')
tx(1890,772,'At rest the motor comes OFF the RoboClaw first (NO opens), THEN joins its resistor (NC closes).\nThe resistor is always in the path: an arc or a bridged relay gives the RoboClaw at most about 10 A.\nThe relays\' second poles are in panel 4.',15,BLU)
# ---------- panel 2
panel(872,640,'2  Stop loop: any break stops the cart. Letting the button out does not restart it')
y=1000
ln((60,y),(1310,y),c=GRN,w=4); tx(60,y-14,'BUS',18,RED,'start',1)
fuse(140,y,'F6  3 A',GRN); dot(220,y,GRN); tx(220,y-16,'L0',17,GRN,b=1)
NO(320,y,GRN,'K6','low-voltage relay:\nclosed only above\n10.5 V')
NC(480,y,GRN,'E-STOP middle block','opens when pressed,\nAND when it comes\noff the button',1,RED)
NO(640,y,GRN,'radio stop','first build: a wire\nlink. Later: closed\nwhile the radio\nsignal is good')
T(720,y,'from RADIO')
NO(850,y,GRN,'K8 HEARTBEAT','both poles in series.\nClosed only while the\nPi keeps pulsing\n(panel 4)',1,RED)
dot(760,y,ORG); ln((760,y),(760,y+130),c=ORG,w=2); tx(760,y+150,'to Pi: "before"\n(panel 4)',14,ORG)
dot(945,y,GRN); tx(945,y-16,'OK',19,GRN,b=1); tx(905,y+236,'also to K11\'s coil\n(panel 3)',14,GRN,b=1); ln((945,y),(945,y+190),c=GRN,w=2); dot(945,y+80,ORG); ln((945,y+80),(975,y+80),c=ORG,w=2); tx(980,y+76,'to Pi: "after"\n(panel 4)',14,ORG,'start'); dot(945,y+150,GRN)
ln((945,y+150),(1050,y+150),(1050,y+250),c=GRN,w=2); res(1050,y+205,1); tx(1070,y+198,'R10\n150',15,a='start'); lamp(1050,y+270,'#fff'); ln((1050,y+292),(1050,y+330)); tx(1050,y+350,'0 V',15,b=1); tx(1078,y+262,'white lamp: steady\n= press green',15,a='start')
tx(990,y+186,'D6, R1',14,GRN,'start')
T(1040,y,'GREEN a'); T(1240,y,'GREEN b'); wh(1140,y); no(1140,y,GRN); tx(1140,y-36,'GREEN button',16,GRN,b=1)
dot(1010,y,GRN); ln((1010,y),(1010,y+56),(1280,y+56),(1280,y),c=GRN,w=4); wh(1140,y+56); no(1140,y+56,GRN); tx(1140,y+88,'K4, both poles in series:\nholds itself in',15) 
dot(1280,y,GRN); ln((1310,y),(2290,y),c=GRN,w=4); tx(1325,y-16,'RUN',19,GRN,b=1)
yr=y+300
def coil(x,n,series,par,extra=''):
    dot(x,y,GRN); ln((x,y),(x,yr),c=GRN); dot(x,yr,GRN)
    if series:
        if ',' in series: dio(x,y+34,'d',GRN); dio(x,y+74,'d',GRN); tx(x-20,y+46,series.replace(', ','\n'),15,a='end')
        else: dio(x,y+54,'d',GRN); tx(x-20,y+60,series,15,a='end')
    coilbox(x,y+175,n)
    ln((x,y+120),(x+72,y+120),(x+72,y+230),(x,y+230),c=GRN,w=2); dot(x,y+120,GRN); dot(x,y+230,GRN)
    if par=='MOV1': box(x+60,y+155,24,40,'#fff',GRN,2,0); tx(x+90,y+170,'MOV1\nfast',14,a='start')
    else: dio(x+72,y+175,'u',GRN); tx(x+92,y+180,par,14,a='start')
coil(1400,'K1','','MOV1'); coil(1570,'K4','D13','D14'); coil(1740,'K2','D2, D24','D4'); coil(1910,'K3','D3, D25','D5'); coil(2080,'K9','D10, D11','D12')
tx(1400,y+250,'',14); 
dot(2080,y+100,GRN); ln((2080,y+100),(2215,y+100),(2215,y+380),(2200,y+380),c=RED,w=3) if 0 else None
dot(2250,y,RED); ln((2250,y),(2250,y+70),c=RED,w=3); tx(2250,y+92,'to K10\'s coil\n(panel 3)',14,RED,b=1)
ln((1400,yr),(1400,yr),c=GRN); ln((1330,yr),(2130,yr),c=GRN,w=4); tx(1322,yr+6,'RET',19,GRN,'end',1)
T(2130,yr,''); tx(2130,yr-14,'E2 a',12,'#8a6500'); ln((2130,yr),(2280,yr),c=GRN,w=4); NC(2205,yr,GRN); T(2280,yr,'E2 b'); ln((2280,yr),(2330,yr),w=4); tx(2338,yr+6,'0 V',18,a='start',b=1); tx(2215,yr-44,'E-STOP side block',16,RED,b=1)
dot(2145,yr,RED) if 0 else None
ln((2130,yr),(2130,yr+74),(2280,yr+74),(2280,yr),c=RED,w=3); wh(2205,yr+74); no(2205,yr+74,RED); tx(2205,yr+108,'S5 contact 2 (brake release held)',14,RED)
# S5 contact 1
ys=yr+110
ln((220,y),(220,ys),(1960,ys),c=GRN,w=3); ln((1960,ys),(1960,y+112) if 0 else (1960,ys),c=RED,w=3)
T(1420,ys,'S5 a'); T(1590,ys,'S5 b'); wh(1505,ys); no(1505,ys,RED); tx(1505,ys+34,'S5 contact 1: BRAKE RELEASE, black button,\nsprings back, guarded. Contact 3: panel 3',15,RED)
res(1750,ys); tx(1750,ys+36,'R8 10 ohm 1 W',15); ln((1960,ys),(2010,ys),c=GRN,w=3); tx(2018,ys+6,'to K9 (A1)',15,GRN,'start',1)
dot(220,ys-70,GRN); ln((220,ys-70),(320,ys-70),c=GRN,w=2); tx(328,ys-65,'to K8 and the heartbeat, and to the chain K2, K3, K7, K5 (panel 4)',15,GRN,'start')
tx(300,ys+36,'S5 lets go of the brakes to push the cart by hand, also with the stop button in. It never feeds K1 to K4: the motors stay off.\nThe two diodes in front of K2, K3 and K9 take off about 1.4 V: a full battery has 14.6 V, their coils allow 13.2 V. D4, D5, D12, D14 stop the coils\' spark.',15,GRY,'start')
# ---------- panel 3
panel(1528,620,'3  Brakes: springs clamp both wheels unless they get 24 V. Two separate relays must both be on: K9 in the plus wire, K11 in the minus wire')
y=1640
ln((60,y),(640,y),c=RED,w=4); tx(60,y-14,'BUS',18,RED,'start',1); fuse(170,y,'F11  5 A',RED)
NO(300,y,RED,'K9 pole 1'); NO(430,y,RED,'K9 pole 2'); tx(365,y+34,'in series: one welded\npole does not matter',14)
box(560,y-36,220,80,'#fff'); tx(670,y-6,'12 to 24 V converter\n3 A, sealed, by the battery',15)
ln((780,y),(2090,y),c=RED,w=4); tx(806,y-12,'24 V',17,RED,'start',1)
y0=y+450; ln((670,y+44),(670,y0),c=BLK,w=3); ln((520,y0),(714,y0),c=BLK,w=5); ln((766,y0),(1920,y0),c=GRY,w=5); ln((2180,y0),(2280,y0),c=BLK,w=5); tx(2292,y0+6,'0 V',18,a='start',b=1); dot(670,y0)
NO(740,y0,BLK,'K11 pole 1'); tx(600,y0+28,'0 V',18,b=1); tx(1340,y0+28,'BM = the brakes\' own minus (grey wires). It reaches 0 V ONLY through K11. Never join it to the 0 V bar.',15,GRY,b=1)
xk=520; tx(xk,y+64,'OK (panel 2)',15,GRN,b=1); ln((xk,y+72),(xk,y0),c=GRN); dio(xk,y+100,'d',GRN); tx(xk-22,y+106,'D26',15,a='end'); dot(xk,y+140,GRN); ln((xk,y+140),(700,y+140),c=RED,w=2); dio(590,y+140,'l',RED); tx(590,y+172,'D27',14); tx(708,y+134,'from S5',14,RED,'start',1); tx(708,y+150,'contact 3',14,RED,'start',1)
coilbox(xk,y+240,'K11'); ln((xk,y+190),(xk+72,y+190),(xk+72,y+290),(xk,y+290),c=GRN,w=2); dot(xk,y+190,GRN); dot(xk,y+290,GRN); dio(xk+72,y+240,'u',GRN); tx(xk+92,y+246,'D28',14,a='start'); dot(xk,y0)
tx(686,y+330,'K11 pole 2 tells the Pi',14,ORG,'start',1); tx(686,y+347,'"K11 is not at rest"',14,ORG,'start',1); tx(686,y+364,'(panel 4)',14,ORG,'start',1)
x=930; dot(x,y,RED); ln((x,y),(x,y0)); res(x,y+100,1); dot(x,y+45); dot(x,y+155)
ln((x,y+45),(x+70,y+45),(x+70,y+155),(x,y+155)); dio(x+70,y+100,'u'); tx(x-22,y+86,'R5\n22 ohm\n5 W',15,a='end'); tx(x+92,y+94,'D7\n1N5822',15,a='start')
cap(x,y+270); tx(x-34,y+262,'+',20,a='end',b=1); tx(x+40,y+264,'C1 22 mF 35 V\nstripe to 0 V',15,a='start'); dot(x,y0)
x=1190; dot(x,y,RED); ln((x,y),(x,y0),c=RED); zen(x,y+100,RED); tx(x+26,y+94,'Z1 zener\n15 V 3 W',15,a='start'); coilbox(x,y+250,'K7','#fdecea',RED); tx(x+44,y+242,'9 V coil: lets go\nbelow about 15 V',15,a='start'); dot(x,y0)
x=1420; dot(x,y,RED); ln((x,y),(x,y0),c=RED,w=2); lamp(x,y+250,'#ffe08a'); tx(x+32,y+242,'amber lamp\nBRAKES OFF',15,a='start'); dot(x,y0)
for x,n,dn,adr in((1680,'LEFT','D8','0x40'),(1920,'RIGHT','D9','0x41')):
    dot(x,y,RED); ln((x,y),(x,y0),c=RED)
    o.append(f'<rect x="{x-6}" y="{y+34}" width="12" height="52" fill="#fff"/>'); ln((x,y+86),(x+9,y+30),c=RED); ln((x,y+34),(x+16,y+34),c=RED); term(x,y+34); term(x,y+86); tx(x+28,y+56,'K10 pole '+('1' if n=='LEFT' else '2')+'\nclosed at rest',14,a='start')
    ln((x,y+112),(x+82,y+112),(x+82,y+340),(x,y+340),c=RED,w=2); dot(x,y+112,RED); box(x-48,y+130,96,40,'#fff',ORG,3,4); tx(x,y+156,'INA260',16,ORG,b=1); tx(x-54,y+146,'0.48 A',14,GRY,'end'); tx(x-54,y+164,adr,14,ORG,'end')
    box(x-50,y+200,100,76,'#f7b0b5',RED,3,3); tx(x,y+232,n+'\nbrake',17,b=1); dot(x,y+340,RED); dio(x+82,y+238,'u',RED); tx(x+102,y+244,dn,15,a='start'); dot(x,y0)
x=2180; tx(x,y+16,'RUN (panel 2)',15,GRN,b=1); ln((x,y+26),(x,y0),c=GRN); dio(x,y+62,'d',GRN); tx(x-22,y+68,'D17',15,a='end'); coilbox(x,y+175,'K10')
ln((x,y+125),(x+72,y+125),(x+72,y+225),(x,y+225),c=GRN,w=2); dot(x,y+125,GRN); dot(x,y+225,GRN); dio(x+72,y+175,'u',GRN); tx(x+92,y+180,'D18',14,a='start')
box(x-42,y+260,84,62,'#fff'); tx(x,y+288,'Q4',18,b=1); tx(x,y+308,'2N3904',14); dot(x,y0)
ln((x+42,y+290),(x+170,y+290),c=ORG,w=2); res(x+84,y+290,0,ORG); tx(x+84,y+270,'1k',14); tx(x+128,y+246,'Pi pin\nTEST',14,ORG,'start',1); term(x+176,y+290); dot(x+128,y+290,ORG); ln((x+128,y+290),(x+128,y0-20),(x,y0-20),w=2) ; res(x+128,y+360,1); tx(x+146,y+364,'4.7k',14,a='start'); dot(x,y0-20)
tx(44,y+84,'K9 falls with RUN, K11 with point OK: two coils,\ntwo wires, two contacts. A 12 V wire that touches\na brake wire cannot open the brakes: K11 has\ncut their way back.',15,BLK,'start',1)
tx(44,y+176,'K10 is a test relay. Before a trip the Pi switches it\non for a moment: both springs clamp, the motors\npush gently. A wheel that turns has a weak brake.',15,BLK,'start')
tx(44,y+252,'D17 is a MUST. Without it, one insulation fault\ninside K10 sends the 24 V into RUN and\nholds K9 in.',15,RED,'start',1)
tx(44,y+326,'K7 stops the RoboClaw when the 24 V is missing.\nIt does not see one open coil: the two sensors\nand the Pi do (under 0.30 A for 0.2 s).',15,BLK,'start')
tx(44,y+396,'R5 limits the rush into C1 to 1.1 A. D7 lets C1\nempty past R5: the brakes clamp about 0.6 s\nafter a stop (0.36 to 0.95 s, sums).',15,GRY,'start')
# ---------- panel 4
panel(2164,880,'4  Control board: heartbeat, and the chain that frees the RoboClaw')
y=2270; z=y+380
ln((60,y),(1140,y),c=RED,w=4); tx(60,y-12,'L0 (panel 2)',16,RED,'start',1); ln((60,z),(1290,z),w=5); tx(1302,z+6,'0 V',18,a='start',b=1)
term(76,y+230); tx(60,y+164,'Pi pin PULSE,\n10 pulses\na second',15,ORG,'start',1); ln((82,y+230),(250,y+230),c=ORG); res(150,y+230,0,ORG); tx(150,y+266,'R20 1k',15); dot(214,y+230,ORG); ln((214,y+230),(214,z)); res(214,y+318,1); tx(192,y+324,'R26\n4.7k',15,a='end'); dot(214,z)
box(250,y+196,84,68,'#fff'); tx(292,y+226,'Q1',18,b=1); tx(292,y+248,'2N3904',14); ln((292,y+264),(292,z)); dot(292,z)
ln((292,y),(292,y+196)); dot(292,y,RED); res(292,y+75,1); tx(316,y+80,'R21 1k\n0.5 W',15,a='start'); dot(292,y+150)
ln((292,y+150),(428,y+150)); ln((444,y+150),(498,y+150)); ln((514,y+150),(600,y+150))
for x in (428,444,498,514): ln((x,y+128),(x,y+172),w=5)
tx(471,y+204,'C20, C21\n2.2 uF each',15); dot(560,y+150); tx(560,y+136,'A',16,b=1)
ln((560,y+150),(560,z)); dio(560,y+290,'u'); tx(582,y+296,'D20',15,a='start'); dot(560,z)
ln((600,y+150),(960,y+150)); dio(640,y+150,'r'); tx(640,y+192,'D21',15)
x=730; dot(x,y+150); ln((x,y+150),(x,z)); cap(x,y+268); tx(x+12,y+316,'C22\n1 uF',15,a='start'); dot(x,z)
x=815; dot(x,y+150); ln((x,y+150),(x,z)); res(x,y+260,1); tx(x+10,y+316,'R22\n130k',15,a='start'); dot(x,z)
x=900; dot(x,y+150); ln((x,y+150),(x,z)); zen(x,y+268); tx(x+12,y+316,'Z2\n12 V',15,a='start'); dot(x,z)
box(960,y+116,110,68,'#fff'); tx(1015,y+146,'Q2',18,b=1); tx(1015,y+168,'IRLZ44N',14); ln((1040,y+184),(1040,z)); dot(1040,z)
ln((1040,y+116),(1040,y)); dio(1040,y+14,'d') if 0 else None; coilbox(1040,y+66,'K8'); dot(1040,y,RED); tx(1180,y+30,'In series with K8: D23 and TH1, a switch that opens at 50 C.',15,RED,'start',1); tx(1180,y+50,'Fan dead or box too hot: K8 lets go, the cart stops and clamps.',15,RED,'start',1)
ln((1040,y+104),(1120,y+104),(1120,y+30),(1040,y+30),w=2); dio(1120,y+66,'u'); tx(1140,y+72,'D22',15,a='start'); dot(1040,y+30); dot(1040,y+104)
# off pin
dot(945,y+150); ln((945,y+150),(945,y+60),(700,y+60),w=2); res(860,y+60); tx(860,y+38,'R25 100',14); box(616,y+30,84,60,'#fff'); tx(658,y+56,'Q3',18,b=1); tx(658,y+78,'2N3904',13); ln((640,y+90),(640,y+106)); tx(640,y+122,'0 V',13,b=1)
ln((616,y+60),(500,y+60),c=ORG); res(570,y+60,0,ORG); tx(570,y+38,'R23 10k',14); tx(494,y+54,'Pi pin OFF',15,ORG,'end',1); tx(494,y+72,'(R24 4.7k to 0 V)',13,GRY,'end')
tx(1180,y+140,'On paper: holds with pulses up to 0.08 s late;\nopens 0.2 to 0.75 s after the last pulse.\nPin OFF high: opens at once (about 0.02 s).',15,GRY,'start')
tx(1180,y+230,'Never use hardware PWM or a thread of its own for\nthe pulses: those go on when the program hangs.',15,RED,'start',1)
tx(1180,y+282,'Sense wires: "before" (terminal from RADIO) and "after"\n(point OK), each through 10k to its Pi pin; there 2.7k and\na 3.3 V zener to 0 V (R30, R31, Z3 and R32, R33, Z4).\nK11 pole 2 joins "before" to the "after" pin through R34 10k:\nK11 not at rest reads as "K8 closed". Plug "K11 back".',15,ORG,'start')
# chain
yc=z+130
ln((60,yc),(1140,yc),c=GRN,w=4); tx(60,yc-14,'L0',17,GRN,'start',1); T(130,yc,'chain out')
NO(260,yc,GRN,'K2 pole 2','left motor relay\nhas moved'); NO(430,yc,GRN,'K3 pole 2','right motor relay\nhas moved'); NO(600,yc,RED,'K7','the brakes have\ntheir 24 V',1,RED); T(720,yc,'chain in'); dio(810,yc,'r',GRN); tx(810,yc+36,'D16',15)
coilbox(930,yc,'K5'); tx(930,yc+48,'D15 across it',14); tx(1150,yc+6,'0 V',18,a='start',b=1)
ln((1400,yc),(1900,yc),c=ORG,w=3); T(1440,yc,'S4'); NC(1620,yc,ORG,'K5 pole 1','closed at rest: pulls S4 low =\nRoboClaw stopped'); T(1810,yc,'sig 0V'); tx(1390,yc+6,'RoboClaw S4',17,ORG,'end',1); tx(1912,yc+6,'0 V of the RoboClaw\'s S4 plug',16,a='start',b=1)
tx(60,yc+96,'S4 is freed only after BOTH motor relays have moved over AND the brakes have their 24 V. A broken chain = stop. But a broken S4 wire = no interlock: the Pi must read "E-stop" from the RoboClaw at each start.\n"sig 0V" is NOT joined to the board\'s 0 V: it goes only to the RoboClaw, so no motor current can take this way home.\nBefore every start and after every stop the Pi tests the loop: pulses off (K8, K1, D1, K11, S5 stuck?), on (pre-charge there? K9 bridged? K4 or green stuck?), off (K8 lets go?), on. Then the white lamp, then a person presses green.\nThe Pi cannot start the cart. When it comes back after a hang the cart stays stopped: K4 has let go.',16,BLK,'start')
box(1640,y-20,706,408,'#fffdf5','#b9770e',2,8,'9 6')
tx(1660,y+10,'OPTION, not in the first build: one DRV110 per brake',18,ORG,'start',1)
xx=1760; ln((1690,y+50),(1690+140,y+50),c=RED,w=4); tx(1684,y+38,'24 V',15,RED,'start',1); dot(xx,y+50,RED); ln((xx,y+50),(xx,y+350))
box(xx-44,y+72,88,34,'#fff',ORG,3,4); tx(xx,y+95,'INA260',15,ORG,b=1); box(xx-44,y+128,88,48,'#f7b0b5',RED,3,3); tx(xx,y+158,'brake',17,b=1)
ln((xx,y+62),(xx+70,y+62),(xx+70,y+190),(xx,y+190),c=RED,w=2); dot(xx,y+62,RED); dot(xx,y+190,RED); dio(xx+70,y+126,'u',RED)
box(xx-44,y+208,88,44,'#fff'); tx(xx,y+236,'MOSFET',15); res(xx,y+300,1); tx(xx-20,y+296,'sense\nresistor',14,a='end'); tx(xx+14,y+366,'0 V',16,a='start',b=1)
box(xx+110,y+208,110,60,'#fff'); tx(xx+165,y+236,'DRV110',16,b=1); tx(xx+165,y+256,'14-pin',14); ln((xx+110,y+230),(xx+44,y+230)); ln((xx+110,y+256),(xx+70,y+256),(xx+70,y+264),(xx,y+264),w=2); dot(xx,y+264)
ln((xx+165,y+268),(xx+165,y+320),c=ORG); tx(xx+165,y+340,'EN from the Pi, and\n10k to 0 V: MUST',14,ORG,b=1)
tx(2000,y+50,'Full voltage for about 1 s, then\n0.24 A: 3.0 h of driving, not 2.4.\nC1 becomes 15 mF, or the clamp\ncomes 0.9 s after a stop.',15,a='start')
tx(2000,y+150,'Lets the Pi test each brake alone.\nLeft open, EN means ON (the maker\npulls it up): hence the 10k.\nThe Pi leaves EN on in a stop from\nspeed: switching it off skips C1.',15,a='start')
tx(2000,y+275,'First measure on the sample that the\nbrake stays open at 0.24 A, hot, cold\nand shaken. Not published.',15,RED,a='start')
# ---------- panel 5
panel(3060,600,'5  Always on (stays alive after an E-stop), and signal cables')
y=3150; ln((60,y),(330,y),c=RED,w=5); tx(60,y-14,'BUS',18,RED,'start',1)
rows=[('F4  5 A','15 V converter U3V70F15','Jetson Orin Nano: round plug 5.5 x 2.5 mm, middle = plus'),('F5  5 A','5 V converter D24V50F5','Raspberry Pi 5: header pins 2, 4 (5 V) and 6, 9 (0 V)'),('F7  3 A','12 V converter S18V20F12','Unitree L2 3D LiDAR'),
 ('F8  1 A','','RoboClaw LB+ (its logic and the encoders)'),('F13  2 A','','light switch S2, then 2 headlights + red rear light'),('','through two 1N4007','fan 60 mm, always on. Too hot (50 C): TH1 stops the cart')]
ln((330,y),(330,y+4*88),c=RED,w=5)
for i,(f,c1,c2) in enumerate(rows):
    yy=y+i*88 if i<5 else y+4*88+70
    if i<5: ln((330,yy),(860,yy),c=RED); fuse(430,yy,f,RED)
    else: dot(560,yy-70,RED); ln((560,yy-70),(560,yy),(860,yy),c=RED)
    if c1: box(600,yy-24,250,48,'#fff'); tx(725,yy+6,c1,16)
    box(860,yy-24,470,48,'#fdf3e7'); tx(1095,yy+6,c2,16)
tx(60,y+36,'fuse block Blue Sea 5046,\neight ways: F2 20, F4 5, F5 5,\nF6 3, F7 3, F8 1, F11 5, F13 2.\nIt has no minus side.',15,a='start')
tx(60,y+146,'Each branch has its own\nminus wire back to the\n0 V bar (Blue Sea 2304).',15,a='start')
tx(60,y+240,'In-line holders:\nF1 30, F9 10, F10 10.',15,a='start')
tx(60,y+480,'Every wire with gauge, colour, length and both ends: sims/wiring/wire_list.csv. Where the boxes sit and the cables run: layout_1, 2, 3.png there.',17,BLK,'start',1)
box(1380,3120,960,524,'#fff','#bbb'); tx(1400,3152,'Signal cables',19,a='start',b=1)
tx(1400,3184,'Pi USB > RoboClaw, clipped at both ends\nPi USB > RPLIDAR C1, GPS, USB-Ethernet > L2\nGamepad > Pi by Bluetooth, the radio on the Pi itself (no metal over its antenna).\n     Option: a 3 m USB-C cable in the socket of the GPS, for indoor tests\nPi Ethernet > Jetson\nJetson USB 3 > OAK-D Lite, right-angle USB-C plug at the camera\nPi I2C bus 1 > IMU, two curb sensors (under 0.5 m)\nPi, a SECOND I2C bus, slow > two coil sensors INA260 on the brake board (2.7 to 5.5 V: use 3.3 V)\nPi pins PULSE, OFF, "before", "after", 0 V > control board, 5-way plug\nPi pin TEST, 0 V > brake board;  brake board K11 BACK a, b > control board, 2-way plug\nEncoders > RoboClaw EN1, EN2: twisted, away from the motor leads; A and B in the order that counts up driving forward\nControl board S4, sig 0V > RoboClaw S4 plug: twisted pair',16,a='start')
tx(1400,3432,'Rules for every wire',19,a='start',b=1)
tx(1400,3462,'Fine-stranded copper. A ferrule in every screw terminal, a ring in every #8 or M5 screw, a push-on tab on every blade.\nPull each crimp by hand; it must hold. Clamp every cable within 80 mm of its connector.\nBend radius: 4 x the outside diameter or more (12 AWG: 16 mm, 16 AWG: 12 mm, USB 3 cable: 25 mm).\nTwo labels on each wire, one per end, with the number in wire_list.csv.\nHot, keep 10 mm of air and no plastic: R5, R3, R4, the 15 V and the 5 V converter.\nK2, K3 and K9 have a small lever for tests. Never lock it: a locked lever is a relay that cannot let go.\nPink and grey brake wires never share a bundle or a clip with a red 12 V wire.',16,a='start')
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial, Helvetica, sans-serif"><rect width="{W}" height="{H}" fill="#fff"/>'+''.join(o)+'</svg>'
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
(out / 'wiring.svg').write_text(svg)
