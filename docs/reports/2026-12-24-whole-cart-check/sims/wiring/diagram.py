"""Draws ../../wiring.svg: every number by hand, nothing calculated. python diagram.py [folder]; then open the svg in a browser for the png (2400 x 3200)."""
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
W,H=2400,3200
tx(44,44,'DRAFT wiring for the electrical team to review. The team decides. Not built, not tested, not certified, no claim that it is safe.',27,RED,'start',1)
tx(44,78,'Contacts are drawn with NO power and the E-stop button NOT pressed: every relay is at rest, so both motors sit on their brake resistors.   Red = battery plus.  Black = minus.  Blue = motor leads.  Green = stop loop.  Orange = signals.',17,GRY,'start')
# ---------- panel 1
panel(96,740,'1  Motor power and power-off braking')
box(56,230,190,190,'#fdf3e7'); tx(151,268,'Battery',21,b=1); tx(151,296,'12.8 V 20 Ah LiFePO4\nown protection:\n30 A, 40 A for 3 s\nPowerpole plug',15)
y=300
ln((246,y),(1190,y),c=RED,w=6)
fuse(320,y,'F1  30 A',RED); tx(320,y-42,'main fuse, in the lead\nnext to the battery',14)
o.append(f'<rect x="417" y="{y-6}" width="50" height="12" fill="#fff"/>'); no(442,y,RED); tx(442,y+36,'S1  main\ndisconnect',15)
dot(560,y,RED); tx(560,y+30,'BUS',18,RED,b=1); 
fuse(680,y,'F2  20 A (max 25)',RED)
o.append(f'<rect x="813" y="{y-6}" width="54" height="12" fill="#fff"/>'); no(840,y,RED); tx(840,y+36,'K1 contactor\n(only this opens\nRoboClaw power)',15)
dot(560,y,RED); dot(960,y,RED)
ln((960,y),(960,205),(560,205),(560,y),c=RED); dio(760,205,'l',RED)
tx(760,160,'D1  regeneration diode: arrow and stripe (cathode) toward the BATTERY',16,RED,b=1); tx(760,181,'Backwards or shorted, it feeds the RoboClaw past K1',15,RED)
# precharge
dot(960,y,RED); ln((960,y),(960,640),c=GRN); res(960,470,1,GRN); tx(938,462,'R1 pre-charge\n220 ohm 5 W',15,a='end'); dio(960,570,'u',GRN); tx(938,576,'D6',15,a='end'); tx(960,665,'from point OK\n(panel 2)',15,GRN,b=1)
# lamp bleed
dot(1070,y,RED); ln((1070,y),(1070,760),c=BLK); res(1070,470,1); tx(1092,452,'R2 bleed\n2.2k 1 W\n+ red LED\n"MOTOR\nPOWER ON"',14,a='start')
# roboclaw
box(1190,240,250,500,'#eaf2fb'); tx(1315,268,'RoboClaw 2x30A',20,b=1)
tx(1200,306,'B+',16,a='start'); tx(1200,436,'LB+  (logic)',16,a='start'); tx(1200,561,'S4  E-stop in',16,a='start'); tx(1200,731,'B-',16,a='start')
tx(1315,600,'jumper LB-MB\nREMOVED\ncurrent limit 6 A/motor\nmax battery 15.5 V\ntimeout 0.3 s\n',14,GRY)
ln((1150,430),(1190,430),c=RED); tx(1146,424,'F8 1 A',14,RED,'end'); tx(1146,441,'(panel 3)',13,GRY,'end') if 0 else None
ln((1110,555),(1190,555),c=ORG); 
tx(1180,580,'K5 (panel 2)',14,ORG,'end')
ln((151,420),(151,760),(1190,760),(1190,725),c=BLK,w=6); tx(620,750,'battery minus, 12 AWG, bolted, no switch or fuse in it',15)
dot(1070,760)
def chan(y0,m,k,r,f,enc,side):
    # y0 = M A line
    tx(1432,y0+6,m+'A',16,a='end'); tx(1432,y0+176,m+'B',16,a='end')
    ln((1440,y0),(1694,y0),c=BLU,w=5); fuse(1530,y0,f+' 10 A',BLU)
    term(1700,y0); term(1700,y0+66); ln((1810,y0+33),(1700,y0+60),c=BLU,w=5); term(1810,y0+33)
    tx(1700,y0-16,'NO',14); tx(1680,y0+72,'NC',14,a='end'); tx(1822,y0+14,k+' changeover',17,BLU,'start',1)
    ln((1816,y0+33),(2100,y0+33),c=BLU,w=5); ln((1700,y0+72),(1700,y0+170),c=BLU,w=5); res(1700,y0+118,1,BLU)
    tx(1724,y0+100,r+' brake resistor\n1.5 ohm 50 W, on\naluminium plate',15,a='start')
    ln((1440,y0+170),(2100,y0+170),c=BLU,w=5); dot(1700,y0+170,BLU)
    ln((2100,y0+33),(2100,y0+60),c=BLU,w=5); ln((2100,y0+170),(2100,y0+142),c=BLU,w=5)
    o.append(f'<circle cx="2100" cy="{y0+101}" r="42" fill="#fff" stroke="{BLU}" stroke-width="4"/>'); tx(2100,y0+110,'M',26,b=1)
    tx(2156,y0+68,side+' motor\ngoBILDA 5204\nleads 470 mm 18 AWG\n+ 16 AWG extension\nencoder, 4 wires:\nto '+enc+' (+5 V, 0 V, A, B)',14,a='start')
chan(300,'M1','K2','R3','F9','EN1','left'); chan(535,'M2','K3','R4','F10','EN2','right')
tx(1815,768,'At rest: motor OFF the RoboClaw first (NO opens), THEN joined through the resistor (NC closes). The resistor is always in the path, so an arc or a bridged relay\ngives the RoboClaw at most about 10 A, not a dead short.',15,BLU)
# ---------- panel 2
panel(852,560,'2  Stop loop: any break stops the cart. Releasing the button does not restart it')
y=960
ln((60,y),(1190,y),c=GRN,w=4); tx(60,y-14,'BUS',18,RED,'start',1)
fuse(150,y,'F6  5 A',GRN)
def gap(x): o.append(f'<rect x="{x-24}" y="{y-5}" width="48" height="10" fill="#fff"/>')
dot(230,y,GRN)
gap(330); no(330,y,GRN); tx(330,y+34,'K6 low-voltage relay\nclosed only above\n10.5 V',15)
gap(500); nc(500,y,GRN); tx(500,y-36,'E-STOP contact 1 (NC)',16,RED,b=1); tx(500,y+34,'opens when\npressed',15)
gap(660); no(660,y,GRN); tx(660,y-36,'radio stop',16,b=1); tx(660,y+34,'optional relay,\nclosed only while\nthe signal is good.\nNone: wire link.\nBest: 2nd pole\nbeside E-stop 2',15)
gap(830); no(830,y,GRN); tx(830,y-36,'K8 HEARTBEAT',16,RED,b=1); tx(830,y+34,'closed only while\nthe Pi keeps pulsing\n(panel 5)',15)
dot(745,y,ORG); ln((745,y),(745,y+150),c=ORG,w=2); tx(745,y+170,'to Pi: "before"',14,ORG); dot(918,y,ORG); ln((918,y),(918,y+128),c=ORG,w=2); tx(918,y+148,'to Pi: "OK"',14,ORG)
dot(960,y,GRN); tx(960,y-16,'OK',19,GRN,b=1); ln((960,y),(960,y+75),c=GRN); tx(972,y+95,'D6, R1\n(panel 1)',14,GRN)
ln((230,y+130),(270,y+130),c=RED,w=3); dot(230,y+130,RED); tx(276,y+135,'12 V to the heartbeat board (panel 5)',14,RED,'start')
dot(1010,y,GRN); gap(1100); no(1100,y,GRN); tx(1100,y-36,'GREEN start button',16,GRN,b=1)
ln((1010,y),(1010,y+90),(1190,y+90),(1190,y),c=GRN,w=4); o.append(f'<rect x="1076" y="{y+84}" width="48" height="12" fill="#fff"/>'); no(1100,y+90,GRN); tx(1100,y+124,'K4 contact: holds\nitself in',15)
dot(1190,y,GRN); ln((1190,y),(1980,y),c=GRN,w=4); tx(1235,y-16,'RUN',19,GRN,b=1)
dot(1255,y,RED); ln((1255,y),(1255,y+215),c=RED,w=4); tx(1255,y+238,'to F11, the\nBRAKES (panel 4)',15,RED,b=1)
yr=y+260
def coil(x,n,sub,series,par):
    dot(x,y,GRN); ln((x,y),(x,yr),c=GRN); dot(x,yr,GRN)
    if series: dio(x,y+50,'d',GRN); tx(x-22,y+56,series,15,a='end')
    box(x-34,y+120,68,50,'#e9f7ee',GRN,3,3); tx(x,y+153,n,20,b=1); tx(x-42,y+140,sub,14,a='end')
    ln((x,y+95),(x+72,y+95),(x+72,y+195),(x,y+195),c=GRN,w=2); dot(x,y+95,GRN); dot(x,y+195,GRN)
    if par=='MOV': box(x+60,y+125,24,40,'#fff',GRN,2,0); tx(x+90,y+142,('MOV1' if n=='K1' else 'inside\nK4')+('\n(fast)' if n=='K1' else ''),14,a='start')
    else: dio(x+72,y+145,'u',GRN); tx(x+92,y+142,par+'\n(slow)',14,a='start')
coil(1330,'K1','','','MOV'); coil(1530,'K4','','','MOV'); coil(1750,'K2','','D2','D4'); coil(1980,'K3','','D3','D5')
ln((1330,yr),(2300,yr),c=GRN,w=4); o.append(f'<rect x="2126" y="{yr-5}" width="48" height="10" fill="#fff"/>'); nc(2150,yr,GRN); tx(2150,yr-36,'E-STOP contact 2 (NC)',16,RED,b=1); tx(2300,yr+26,'0 V',18,b=1)
tx(2190,y+18,'K1, K4 drop first (10-20 ms),\nK2, K3 after them (diode = slower).\nD2, D3 keep K1 from borrowing\ntheir diodes and dropping late.',15,GRY,'middle')
y2=1310
ln((230,y),(230,y2),(1000,y2),c=GRN,w=3)
for x,n in((340,'K2'),(500,'K3'),(660,'K7')):
    o.append(f'<rect x="{x-24}" y="{y2-5}" width="48" height="10" fill="#fff"/>'); no(x,y2,GRN if n!='K7' else RED); tx(x,y2+32,n+(' second\npole (NO)' if n!='K7' else ' (NO): brakes\nhave 24 V'),15,BLK if n!='K7' else RED,b=int(n=='K7'))
box(760,y2-24,68,48,'#e9f7ee',GRN,3,3); tx(794,y2+8,'K5',20,b=1); tx(794,y2+46,'signal relay, + diode',14); tx(1010,y2+6,'0 V',18,a='start',b=1)
ln((1180,y2),(1560,y2),c=ORG,w=3); o.append(f'<rect x="1346" y="{y2-5}" width="48" height="10" fill="#fff"/>'); nc(1370,y2,ORG)
tx(1172,y2+6,'RoboClaw S4',17,ORG,'end',1) ; tx(1570,y2+6,'signal 0 V',17,a='start',b=1); tx(1370,y2+32,'K5 contact (NC): closed at rest,\npulls S4 low = RoboClaw stopped',15)
tx(1700,y2-16,'S4 is freed only after BOTH motor relays have moved over AND the\nbrakes have their 24 V (K7). A broken K5 circuit = stop. But a broken S4 wire = no interlock:\nthe Pi must read "E-stop" from the RoboClaw at each start.',16,GRY,'start')
# ---------- panel 3
panel(1428,508,'3  Always on (stays alive after an E-stop), and signal cables')
y=1500; ln((60,1530),(330,1530),c=RED,w=5); tx(60,1516,'BUS',18,RED,'start',1); tx(60,1566,'eight-way fuse block:\nF2, F4 to F8, F12, F13',15,a='start')
rows=[('F4  5 A','18 AWG 0.35 m','12 V converter, 3 A or more, not chosen','Jetson Orin Nano'),('F5  5 A','18 AWG 0.40 m','5 V 5 A converter','Raspberry Pi 5: 14 AWG, 0.70 m on the 5 V side'),
('F7  3 A','18 AWG','12 V 2 A: Pololu S18V20F12','Unitree L2 3D LiDAR, a converter of its own'),('F13  2 A','18 AWG 0.80 m, switch S2','','2 headlights + red rear light'),('F8  1 A','20 AWG 0.60 m','','RoboClaw LB+ (logic and encoder supply)')]
ln((330,1500),(330,1500+4*78+30),c=RED,w=5)
for i,(f,wr,c1,c2) in enumerate(rows):
    yy=1500+i*78+30; ln((330,yy),(860 if c1 else 900,yy),c=RED); fuse(420,yy,f,RED); tx(650,yy-10,wr,14)
    if c1: box(640+0,yy+2-0,0,0); box(860,yy-24,330,48,'#fff'); tx(1025,yy+6,c1,16); ln((1190,yy),(1240,yy),c=RED); box(1240,yy-24,420,48,'#fdf3e7'); tx(1450,yy+6,c2,16)
    else: box(900,yy-24,420,48,'#fdf3e7'); tx(1110,yy+6,c2,16)
tx(60,1640,'Each branch has its\nown minus wire back\nto one minus bus bar',15,a='start')
box(1720,1490,630,420,'#fff','#bbb'); tx(1740,1520,'Signal cables',19,a='start',b=1)
tx(1740,1550,'Pi USB > RoboClaw, 0.75 m, clipped at both ends\nPi USB > RPLIDAR C1, GPS, gamepad receiver, USB-Ethernet > L2\nPi Ethernet > Jetson\nJetson USB 3 > OAK-D Lite, right-angle USB-C plug at the camera\nPi I2C > IMU, two curb sensors (under 0.5 m)\nPi, a SECOND I2C bus, slow > two coil sensors INA260 (0.7 m)\nPi pin > heartbeat board; two sense wires back\nEncoders > RoboClaw EN1, EN2: twisted, away from motor leads;\n   A and B in the order that counts up when driving forward\nK5 > RoboClaw S4 and signal 0 V: twisted pair, 0.3 m\nE-stop box on rear mast: 4 wires, 20 AWG, 0.80 m, one cable',16,a='start')
tx(1740,1800,'Wire sizes: battery to F2 and minus: 12 AWG. RoboClaw feed: 12 AWG.\nMotor leads: 16 AWG, 0.70 m right, 0.85 m left.  Loop and brakes: 18 AWG.\nLengths: square path between CAD centres x 1.25 + 100 mm.\nMeasure with string before cutting.',16,GRY,'start')
# ---------- panel 4
panel(1952,584,'4  Brakes: springs clamp both drive wheels unless they get 24 V. Fed from RUN, so any stop, a dead battery or a blown fuse clamps them')
y=2090
ln((60,y),(420,y),c=RED,w=4); tx(60,y-16,'from RUN (panel 2)',16,RED,'start',1); fuse(300,y,'F11  4 A',RED)
ln((60,y+130),(420,y+130),c=RED,w=4); tx(60,y+114,'from BUS',16,RED,'start',1); fuse(300,y+130,'F12  4 A',RED)
term(426,y); term(426,y+130); ln((520,y+65),(430,y+8),c=RED,w=5); term(526,y+65); ln((532,y+65),(640,y+65),c=RED,w=4)
tx(420,y+202,'S5 BRAKE RELEASE, springs back, guarded.\nAt rest: RUN. Held: battery, to push the cart by hand.\nMotors stay off: K1 to K4 are not fed by it.',15)
box(640,y+20,210,90,'#fff'); tx(745,y+56,'12 to 24 V converter\n3 A, sealed',16)
ln((850,y+65),(2130,y+65),c=RED,w=4); tx(900,y+50,'24 V',17,RED,b=1)
y0=y+380; ln((745,y+110),(745,y0),c=BLK,w=3); ln((745,y0),(2200,y0),c=BLK,w=5); tx(2212,y0+6,'0 V',18,a='start',b=1)
# C1 with R5 and D7
x=1010; dot(x,y+65,RED); ln((x,y+65),(x,y0),c=BLK); res(x,y+145,1); dot(x,y+95); dot(x,y+200)
ln((x,y+95),(x+70,y+95),(x+70,y+200),(x,y+200),c=BLK); dio(x+70,y+147,'u'); tx(x-22,y+132,'R5\n22 ohm\n5 W',15,a='end'); tx(x+92,y+140,'D7 Schottky\n3 A 40 V',15,a='start')
o.append(f'<rect x="{x-6}" y="{y+262}" width="12" height="14" fill="#fff"/>'); ln((x-26,y+262),(x+26,y+262),w=5); ln((x-26,y+276),(x+26,y+276),w=5); tx(x-34,y+262,'+',20,a='end',b=1)
tx(x+40,y+264,'C1 22 mF 35 V\nstripe to 0 V\n(15 mF with DRV110)',15,a='start'); dot(x,y0)
# K7
x=1330; dot(x,y+65,RED); ln((x,y+65),(x,y0),c=RED); ln((x-16,y+136),(x-16,y+128),(x+16,y+128),(x+16,y+120),c=RED,w=4)
o.append(f'<polygon points="{x-15},{y+156} {x+15},{y+156} {x},{y+128}" fill="{RED}"/>'); tx(x+26,y+140,'Z1 zener\n15 V 3 W',15,a='start')
box(x-34,y+225,68,50,'#fdecea',RED,3,3); tx(x,y+258,'K7',20,b=1); tx(x+44,y+242,'9 V coil. Lets go\nbelow about 15 V',15,a='start'); dot(x,y0)
# lamp
x=1580; dot(x,y+65,RED); ln((x,y+65),(x,y0),c=RED,w=2); o.append(f'<circle cx="{x}" cy="{y+220}" r="24" fill="#ffe08a" stroke="#222" stroke-width="3"/>'); ln((x-17,y+203),(x+17,y+237),w=2); ln((x+17,y+203),(x-17,y+237),w=2); tx(x+32,y+212,'amber lamp\nBRAKES OFF',15,a='start'); dot(x,y0)
for x,n,dn in((1810,'LEFT','D8'),(2060,'RIGHT','D9')):
    dot(x,y+65,RED); ln((x,y+65),(x,y0),c=RED); box(x-50,y+180,100,76,'#f7b0b5',RED,3,3); tx(x,y+212,n+'\nbrake',17,b=1)
    ln((x,y+90),(x+82,y+90),(x+82,y+300),(x,y+300),c=RED,w=2); dot(x,y+90,RED); box(x-44,y+116,88,40,'#fff',ORG,3,4); tx(x,y+142,'INA260',16,ORG,b=1); dot(x,y+300,RED); dio(x+82,y+218,'u',RED); tx(x+102,y+224,dn,15,a='start'); dot(x,y0)
    tx(x-54,y+142,'0.48 A',14,GRY,'end')
tx(2060,y+18,'',14)
ln((2130,y+65),(2060,y+65),c=RED,w=4)
tx(44,y+300,'K7 catches: converter dead, F11 blown, a broken\n24 V or 0 V wire before K7. The RoboClaw then stops\nby itself, so the motors do not push against the brakes.',16,BLK,'start')
tx(44,y+376,'K7 does NOT see one coil or its wire open: that brake drags.',16,RED,'start',1)
tx(44,y+400,'The two coil sensors (INA260) and the Pi do: under 0.30 A for 0.2 s,\nthe pulses stop, the loop opens. D8, D9 sit across sensor AND coil.',16,RED,'start')
tx(2240,y+110,'R5 limits the rush\ninto C1 to 1.1 A.\nD7 goes round R5 on\nthe way out: the\nbrakes clamp about\n0.6 s after a stop.',15,GRY,'start') if 0 else None
tx(1400,y+425,'R5 limits the rush into C1 to 1.1 A. D7 lets C1 empty past R5, so the brakes clamp about 0.6 s after a stop (0.36 to 0.95 s: the voltage at which they let go is not published).',16,GRY)
# ---------- panel 5
panel(2552,624,'5  Heartbeat board: K8 stays in only while the Pi pin keeps CHANGING. Stuck high, stuck low, or not connected: K8 lets go')
y=2640; z=y+380
ln((60,y),(1140,y),c=RED,w=4); tx(60,y-12,'12 V after F6 (panel 2)',16,RED,'start',1); ln((60,z),(1290,z),w=5); tx(1302,z+6,'0 V',18,a='start',b=1)
term(80,y+230); tx(60,y+176,'Pi pin,\n10 pulses\na second',15,ORG,'start',1); ln((86,y+230),(250,y+230),c=ORG); res(165,y+230,0,ORG); tx(165,y+266,'R20 1k',15)
box(250,y+196,84,68,'#fff'); tx(292,y+226,'Q1',18,b=1); tx(292,y+248,'2N3904',14); ln((292,y+264),(292,z)); dot(292,z)
ln((292,y),(292,y+196)); dot(292,y,RED); res(292,y+75,1); tx(316,y+80,'R21 1k',15,a='start'); dot(292,y+150)
ln((292,y+150),(428,y+150)); ln((444,y+150),(498,y+150)); ln((514,y+150),(600,y+150))
for x in (428,444,498,514): ln((x,y+128),(x,y+172),w=5)
tx(471,y+98,'C20, C21\n2.2 uF each',15); dot(560,y+150); tx(560,y+136,'A',16,b=1)
ln((560,y+150),(560,z)); dio(560,y+270,'u'); tx(582,y+276,'D20',15,a='start'); dot(560,z)
ln((600,y+150),(960,y+150)); dio(640,y+150,'r'); tx(640,y+192,'D21',15)
x=720; dot(x,y+150); ln((x,y+150),(x,z)); o.append(f'<rect x="{x-6}" y="{y+262}" width="12" height="14" fill="#fff"/>'); ln((x-24,y+262),(x+24,y+262),w=5); ln((x-24,y+276),(x+24,y+276),w=5); tx(x+12,y+318,'C22\n1 uF',15,a='start'); dot(x,z)
x=810; dot(x,y+150); ln((x,y+150),(x,z)); res(x,y+268,1); tx(x+20,y+318,'R22\n130k',15,a='start'); dot(x,z)
x=890; dot(x,y+150); ln((x,y+150),(x,z)); ln((x-16,y+262),(x-16,y+254),(x+16,y+254),(x+16,y+246),w=4); o.append(f'<polygon points="{x-15},{y+282} {x+15},{y+282} {x},{y+254}" fill="{BLK}"/>'); tx(x+20,y+318,'Z2\n12 V',15,a='start'); dot(x,z)
box(960,y+116,110,68,'#fff'); tx(1015,y+146,'Q2',18,b=1); tx(1015,y+168,'IRLZ44N',14); ln((1040,y+184),(1040,z)); dot(1040,z)
ln((1040,y+116),(1040,y+98)); box(1006,y+48,68,50,'#e9f7ee',GRN,3,3); tx(1040,y+81,'K8',20,b=1); ln((1040,y+48),(1040,y))
ln((1040,y+108),(1120,y+108),(1120,y+30),(1040,y+30),w=2); dio(1120,y+72,'u'); tx(1140,y+78,'D22',15,a='start'); dot(1040,y+30); dot(1040,y+108)
tx(1100,y+150,'K8: the same relay as K4, TE V23074-H1005-A502.\nOn paper: holds with pulses up to 0.08 s late;\nopens 0.2 to 0.75 s after the last pulse.',15,GRY,'start')
tx(1100,y+232,'Sense wires "before" and "OK" to the Pi: 10k, then\n2.7k and a 3.3 V zener to 0 V, at each pin.',15,ORG,'start')
tx(1100,y+290,'White lamp from OK to 0 V: steady = press green.',15,BLK,'start')
tx(60,z+36,'The program must change the pin in the same loop that drives the motors (cart_base/heartbeat.py). NEVER with hardware PWM or a thread of its own: those pulse on when the program hangs.',16,RED,'start',1)
tx(60,z+66,'Before every start and after every stop the Pi tests the loop: pulses off (K8, K1, D1, S5 stuck?), on (pre-charge there? K4 or green stuck?), off (K8 lets go?), on. Then the lamp, then a person presses green.\nThe Pi cannot start the cart, and when it comes back after a hang the cart stays stopped: K4 has let go.',16,BLK,'start')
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
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial, Helvetica, sans-serif"><rect width="{W}" height="{H}" fill="#fff"/>'+''.join(o)+'</svg>'
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
(out / 'wiring.svg').write_text(svg)
