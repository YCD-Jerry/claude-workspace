"""Layout sketches the painter paints over.  python layouts.py aerial | after"""
import math, sys
import cv2, numpy as np
from comp import field
from film import R


def aerial():
    """the view from the air: thousands of crowns, light from the right, mist in the valleys, one clearing"""
    W,H=1920,1088; g=np.random.default_rng(12); C=(960,648); A=np.zeros((H,W,3),np.float32)+np.float32([26,56,62])
    hill=field(760,235,150,40,0,3,21,W,H); hb=cv2.GaussianBlur(hill,(0,0),22); hx=cv2.Sobel(hb,cv2.CV_32F,1,0,ksize=5); hy=cv2.Sobel(hb,cv2.CV_32F,0,1,ksize=5); sl=-hx/np.percentile(np.abs(hx),97)*.75+hy/np.percentile(np.abs(hy),97)*.35; sun=np.clip(.46+.42*sl+(hb-.5)*1.5,0,1); wood=field(330,120,0,0,0,3,33,W,H)
    G=[((30,66,64),(54,98,72),(92,132,72),(168,166,84)),((28,60,66),(48,94,84),(78,126,96),(146,168,108)),((34,64,56),(74,108,58),(122,142,62),(206,184,88)),((30,56,60),(62,92,60),(108,124,58),(190,158,72)),((26,58,60),(44,88,68),(76,118,66),(150,158,78))]
    def blob(x,y,r,sq,seed,k=13):
        a=np.linspace(0,2*math.pi,k*3,endpoint=False); q=np.random.default_rng(seed); p=q.random(4)*6; m=1+.13*np.sin(a*3+p[0])+.10*np.sin(a*5+p[1])+.07*np.sin(a*8+p[2]); return np.int32(np.stack([x+np.cos(a)*r*m,y+np.sin(a)*r*sq*m],1)*8)
    def fill(P,c): cv2.fillPoly(A,[P],tuple(float(v) for v in c),cv2.LINE_AA,3)
    y=-30.
    while y<H+70:
        u=np.clip(y/H,0,1); r0=10+25*u**1.15; x=-40+g.random()*r0
        while x<W+40:
            r=r0*g.uniform(.72,1.42); yy=y+g.normal()*r0*.28; xx=x; x+=r0*g.uniform(1.15,1.75)
            d=math.hypot((xx-C[0])/118,(yy-C[1])/58)
            if d<1.0: continue
            i,j=min(max(int(yy),0),H-1),min(max(int(xx),0),W-1); s=float(sun[i,j]); s=np.clip(s+.22*(xx/W-.5),0,1); n=int(g.integers(1<<30))
            if g.random()<(.62 if wood[i,j]>.60 else (.20 if wood[i,j]>.54 else .03)):                                   # cedar
                h=r*g.uniform(1.7,2.5); w=r*.66; k=7; L=[(xx,yy-h)]; R=[]
                for q in range(1,k+1): t=q/k; w2=w*t**.8; L.append((xx+w2*g.uniform(.85,1.15),yy-h*(1-t)*1.0)); L.append((xx+w2*.62,yy-h*(1-t)+h*.02)); R.append((xx-w2*g.uniform(.85,1.15),yy-h*(1-t))); R.append((xx-w2*.62,yy-h*(1-t)+h*.02))
                fill(np.int32(np.array(L+R[::-1])*8),np.float32([22,50,56])*g.uniform(.9,1.15)); 
                fill(np.int32(np.array([(xx,yy-h)]+[(xx+w*(t**.8)*(1.0 if q%2 else .7),yy-h*(1-t)) for q,t in enumerate(np.linspace(.1,.9,9))]+[(xx+w*.25,yy-h*.12)])*8),np.float32([64,96,72])*(1-s)+np.float32([150,146,78])*s); continue
            c=G[int(g.choice(len(G),p=[.30,.22,.20,.10,.18]))]; v=g.uniform(.92,1.08)
            fill(blob(xx,yy,r*1.04,.90,n),np.float32(c[0])*v)
            for q in range(int(4+r*.25)):                         # dabs, darker low and left, golden high and right
                a=g.uniform(0,6.283); z=r*.66*math.sqrt(g.random()); px,py=xx+math.cos(a)*z,yy+math.sin(a)*z*.85-r*.10; l=np.clip(.33+.34*(px-xx)/r-.50*(py-yy)/r+(s-.5)*1.35+g.normal()*.09,0,1); f=l*2.999; k=int(f); col=np.float32(c[min(k+(0 if g.random()>f-k else 1),3)]); fill(blob(px,py,r*g.uniform(.24,.42),.78,n+q),col*v)
        y+=r0*.80
    # the clearing
    fill(blob(C[0],C[1]+4,100,.47,3,20),(38,72,58)); fill(blob(C[0]+4,C[1],92,.45,4,20),(112,142,74)); fill(blob(C[0]+18,C[1]+2,66,.40,5,20),(170,178,92))
    A/=255; Y,X=np.mgrid[0:H,0:W].astype(np.float32)
    sm=lambda a,b,x: np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
    m=np.clip((.455-hb)*7.5,0,1)*np.clip(field(420,70,0,0,0,4,8,W,H)*1.8-.35,0,1)*(.55+.45*sm(.95*H,.1*H,Y)); m*=1-np.exp(-((X-C[0])/190)**2-((Y-C[1])/95)**2); A=A*(1-m[...,None]*.80)+np.float32([.95,.90,.84])*m[...,None]*.80
    hz=(.62*sm(420,-40,Y))[...,None]; A=A*(1-hz)+np.float32([.98,.88,.69])*hz; gl=np.exp(-((X-1720)/760)**2-((Y+60)/520)**2)[...,None]; A=1-(1-A)*(1-gl*np.float32([.50,.36,.16]))
    A=cv2.GaussianBlur(A,(0,0),1.0); cv2.imwrite(f"{R}/paint/init12.png",(np.clip(A,0,1)[...,::-1]*255).astype(np.uint8))


def after():
    """the last shot: the forest of the first shot, now with the sun in it"""
    a=cv2.imread(f"{R}/paint/bg01_c.png").astype(np.float32)[...,::-1]/255; h,w=a.shape[:2]; Y,X=np.mgrid[0:h,0:w].astype(np.float32)
    g=a*np.float32([1.42,1.16,.80])+np.float32([.06,.045,.0]); r=np.exp(-(((X-560)/420)**2+((Y-60)/330)**2)); g=1-(1-np.clip(g,0,1))*(1-np.float32([.62,.44,.16])*r[...,None]*.75)
    cv2.imwrite(f"{R}/paint/init15.png",(np.clip(g,0,1)[...,::-1]*255).astype(np.uint8))


if __name__ == "__main__": globals()[sys.argv[1]]()
