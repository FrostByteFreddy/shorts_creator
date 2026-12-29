"""python3 scripts/swiss_arms.py   draws the two shields of a Swiss rear plate (Confederation, Canton of Bern) -> assets/rs6/ch.png be.png"""
from PIL import Image, ImageDraw
import math
S=4; W,H=512*S,600*S; RED=(214,18,28,255); GOLD=(250,200,20,255); BLK=(10,10,10,255)
def shield():
    p=[(0,0),(W,0),(W,H*.52)]+[(W/2+W/2*math.cos(a)**.85,H*.52+H*.48*math.sin(a)**1.0) for a in [i*math.pi/2/40 for i in range(41)]]
    p+=[(W-x,y) for x,y in p[:2:-1]]+[(0,H*.52)]; m=Image.new('L',(W,H),0); ImageDraw.Draw(m).polygon(p,fill=255); return m
def out(im,n):
    r=Image.new('RGBA',(W,H),(0,0,0,0)); r.paste(im,(0,0),shield()); r.resize((512,600),Image.LANCZOS).save(f'assets/rs6/{n}.png')
a=Image.new('RGBA',(W,H),RED); d=ImageDraw.Draw(a); c=(W/2,H*.46); u=W*.78/32
d.rectangle([c[0]-16*u,c[1]-5*u,c[0]+16*u,c[1]+5*u],fill='white'); d.rectangle([c[0]-5*u,c[1]-16*u,c[0]+5*u,c[1]+16*u],fill='white'); out(a,'ch')
# bear drawn walking to the left on a level strip, then the whole strip is turned so that it climbs to the upper left
L=int(W*2.2); T=int(H*.40); s=Image.new('RGBA',(L,T),GOLD); d=ImageDraw.Draw(s); k=T/100; ox=L/2-118*k; q=lambda P:[(ox+x*k,y*k) for x,y in P]
body=[(22,44),(26,37),(35,32),(38,25),(44,25),(47,31),(60,29),(80,22),(105,20),(135,21),(165,20),(188,25),(203,36),(208,50),(206,62),(212,76),(220,86),(219,91),(200,91),(196,82),(186,70),(176,68),(172,78),(178,87),(177,91),(159,91),(156,80),(152,68),(130,71),(108,70),(98,72),(92,82),(80,88),(66,91),(62,87),(70,82),(76,72),(74,66),(66,66),(56,74),(44,80),(32,82),(29,78),(40,71),(50,62),(52,54),(44,55),(33,54),(24,51)]
d.polygon(q(body),fill=BLK); d.polygon(q([(23,49),(14,52),(12,56),(26,53)]),fill=RED); d.ellipse([ox+38*k,34*k,ox+42*k,38*k],fill=GOLD)
for x,y in((62,89),(29,80),(159,90),(200,90)):
    for i in range(3): d.polygon(q([(x+i*4,y-3),(x-4+i*4,y+4),(x+3+i*4,y)]),fill=RED)
d.polygon(q([(206,44),(216,46),(214,52),(207,52)]),fill=BLK)
a=Image.new('RGBA',(W,H),RED); r=s.rotate(-math.degrees(math.atan2(H*.92,W)),expand=True,resample=Image.BICUBIC); a.paste(r,(int(W/2-r.width/2),int(H*.46-r.height/2)),r); out(a,'be')
