"""python3 scripts/swiss_plate.py BE 5806   Swiss plates drawn after real ones: colour + relief for rear (500x110, arms) and front (300x80) -> assets/rs6/plate_{rear,front}.png / _h.npy"""
import sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
KT,NUM=sys.argv[1:3]; U=.26                                                 # U: mm per unit of the measured photo, letters are 270 units = 70 mm high
def cr(P,n=14,closed=True):                                                 # smooth curve through points
    o=[]; m=len(P)
    for i in range(m if closed else m-1):
        a,b,c,d=(np.array(P[(i+k)%m] if closed else P[min(max(i+k,0),m-1)],float) for k in(-1,0,1,2))
        for t in np.linspace(0,1,n,endpoint=False): o.append(tuple(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)))
    return o+([] if closed else [tuple(P[-1])])
def sup(cx,cy,rx,ry,e=2.25): return [(cx+rx*math.copysign(abs(math.cos(t))**(2/e),math.cos(t)),cy+ry*math.copysign(abs(math.sin(t))**(2/e),math.sin(t))) for t in np.linspace(0,math.tau,480,endpoint=False)]
def rr(x0,y0,x1,y1,r,c=(1,1,1,1)):                                          # box, corners tl tr br bl rounded or not
    o=[]
    for (cx,cy,a),k in zip(((x0,y0,180),(x1,y0,270),(x1,y1,0),(x0,y1,90)),c):
        if not k: o.append((cx,cy)); continue
        mx=cx+(r if cx==x0 else -r); my=cy+(r if cy==y0 else -r); o+=[(mx+r*math.cos(math.radians(a+i*9)),my+r*math.sin(math.radians(a+i*9))) for i in range(11)]
    return o
# each glyph: width, list of (polygon, ink?) with y from 0 (top) to 270
nine=sup(68,89,68,89,2.2)
tail=[(136,88)]+cr([(136,88),(132,146),(118,193),(93,234),(62,262),(27,279)],closed=False)+[(14,248)]+cr([(14,248),(48,226),(71,198),(80,177),(100,130)],closed=False)
nin=sup(66,90,33,52); r180=lambda P:[(136-x,279-y-4.5) for x,y in P]
G={'B':(136,[(rr(0,0,133,137,42,(0,1,1,0)),1),(rr(0,125,136,270,44,(0,1,1,0)),1),(rr(33,38,102,117,14),0),(rr(33,154,104,234,14),0)]),
   'E':(138,[(rr(0,0,137,270,1,(0,0,0,0)),1),(rr(37,38,150,119,5,(1,0,0,1)),0),(rr(37,154,150,233,5,(1,0,0,1)),0),(rr(101,100,150,170,1,(0,0,0,0)),0)]),
   '0':(136,[(sup(68,135,68,137,2.5),1),(sup(68,135,33,101,2.5),0)]),
   '5':(141,[(sup(71,181,70,90),1),(sup(71,181,35,54),0),([(-20,125),(0,131),(36,141),(52,132),(71,181),(32,211),(0,224),(-20,232)],0),([(0,0),(122,0),(122,37),(36,37),(36,103),(48,96),(52,128),(36,141),(0,131)],1)]),
   '6':(136,[(r180(nine),1),(r180(tail),1),(r180(nin),0)]), '9':(136,[(nine,1),(tail,1),(nin,0)]),
   '8':(137,[(sup(68,66,62,68),1),(sup(68,185,68.5,87),1),(sup(68,69,27.5,31),0),(sup(69,185,33,49),0)])}
RED,GOLD,BLK,WHT=(206,10,16),(250,178,8),(9,9,10),(226,226,222)
def shield(d,ox,oy,s,q,arms):                                               # ox,oy: top left in mm, s: mm per unit; 157 x 203 units
    P=rr(0,0,157,60,9,(1,1,0,0))[:22]+[(157,100)]+[tuple((1-t)**3*np.array((157,100.))+3*(1-t)**2*t*np.array((157,150.))+3*(1-t)*t*t*np.array((122,186.))+t**3*np.array((78.5,203.))) for t in np.linspace(0,1,30)]; P+=[(157-x,y) for x,y in P[:21:-1]]
    f=lambda L:[((ox+x*s)*q,(oy+y*s)*q) for x,y in L]; return f,P
def bear(d,f):
    k=lambda L:f([((x-15)*157/165,(y-25)*203/192) for x,y in L])
    B=[(47,50),(55,46),(61,41),(69,38),(74,40),(78,36),(83,40),(83,48),(90,56),(104,60),(120,63),(136,69),(149,80),(155,93),(156,101),(151,101),(149,116),(146,134),(139,148),(129,157),(117,156),(123,146),(131,137),(131,124),(124,113),(118,114),(112,126),(105,137),(97,140),(87,134),(92,126),(99,120),(100,108),(95,100),(86,103),(79,110),(75,120),(65,124),(53,119),(59,111),(67,106),(67,96),(60,91),(51,96),(41,98),(33,90),(37,80),(47,78),(56,79),(62,74),(62,66),(55,61),(47,58)]
    d.polygon(k([(-40,-32),(-40,82.5),(260,255.5),(260,141.5)]),fill=GOLD); d.polygon(k(cr(B,6)),fill=BLK); d.polygon(k(cr([(49,52),(41,49),(35,40),(38,39),(44,46),(51,49)],5)),fill=RED); e=k([(65,45),(69,49)]); d.ellipse([*e[0],*e[1]],fill=WHT)
    for x,y,a in((33,92,200),(41,98,150),(35,82,215),(54,120,190),(61,124,130),(88,135,190),(96,140,130),(118,156,190),(126,158,130)):
        c,s_=math.cos(math.radians(a)),math.sin(math.radians(a)); d.polygon(k([(x-3*s_,y+3*c),(x+3*s_,y-3*c),(x+9*c,y+9*s_)]),fill=RED)
def make(tag,W,H,sc,arms):
    q=16; im=Image.new('RGB',(W*q,H*q),WHT); d=ImageDraw.Draw(im); ink=Image.new('L',im.size,0); di=ImageDraw.Draw(ink); u=U*sc; seq=list(KT)+['.']+list(NUM); gap=38 
    ws=[]; x=0
    for i,c in enumerate(seq):
        w=40 if c=='.' else G[c][0]; ws.append(x); x+=w+(36 if c=='.' or(i+1<len(seq) and seq[i+1]=='.') else gap)
    tot=(x-gap)*u; x0=(W-tot)/2; y0=(H-270*u)/2
    for c,wx in zip(seq,ws):
        g=Image.new('L',im.size,0); dg=ImageDraw.Draw(g); T=lambda P:[((x0+(wx+a)*u)*q,(y0+b*u)*q) for a,b in P]
        if c=='.': dg.polygon(T(sup(20,137,20,20,2)),fill=255)
        else:
            for P,k in G[c][1]: dg.polygon(T(P),fill=255 if k else 0)
        ink.paste(255,mask=g)
    im.paste(BLK,mask=ink)
    if arms:
        sg=24                                                              # mm between shield and number
        for ox,ch in((x0-sg-157*U,True),(x0+tot+sg,False)):
            f,P=shield(d,ox,(H-203*U)/2,U,q,None); m=Image.new('L',im.size,0); ImageDraw.Draw(m).polygon(f(P),fill=255); a=Image.new('RGB',im.size,RED); da=ImageDraw.Draw(a)
            if ch:
                cross=[f(rr(16,69,141,104,5)),f(rr(61,25,96,148,5))]; [da.polygon(p,fill=WHT) for p in cross]
                hm=m.copy(); [ImageDraw.Draw(hm).polygon(p,fill=0) for p in cross]
            else: bear(da,f); hm=m
            im.paste(a,mask=m); ink.paste(255,mask=hm)
    print(tag,'text',round(tot,1),'mm of',W); im.resize((W*8,H*8),Image.LANCZOS).save(f'assets/rs6/plate_{tag}.png')
    s=ink.resize((W*8,H*8),Image.BOX); s=s.filter(ImageFilter.GaussianBlur(1.5*8)).point(lambda v:255 if v>255*.17 else 0); s=s.filter(ImageFilter.GaussianBlur(.48*8)); h=np.asarray(s,'f4')/255
    np.save(f'assets/rs6/plate_{tag}_h.npy',h[::2,::2][::-1]); return im,h
a,h=make('rear',500,110,1,True); b,_=make('front',300,80,.76,False)
v=Image.new('RGB',(2000,800),'gray'); v.paste(a.resize((2000,440),Image.LANCZOS),(0,0)); v.paste(b.resize((1200,320),Image.LANCZOS),(0,460)); v.save('assets/rs6/plates2d.png')
