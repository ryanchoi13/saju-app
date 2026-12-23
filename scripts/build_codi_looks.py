"""[옛 배치용 · 12/23부터 build_vertical_looks.py 를 쓴다. 이 스크립트를 돌리면 새 세로 그림을 덮어쓴다]
겨울 코디 그림 만들기 (2026-12-20 정오님 그림 검토 반영).

assets/dalha-illustrations 의 원본(그림 + 칸 지도)을 옷별로 잘라 비율·신발·패딩 길이를 고치고,
원래 그림자와 배경을 걷어 낸 뒤 모든 그림에 같은 배경과 같은 그림자를 넣어
assets/dalha-looks 에 저장한다. 원본은 바꾸지 않는다.

칸 지도 빨강 값: 0 = 그대로 둠(배경·그림자·밑창·양털), n = n번 칸, 100+n = 접힌 밑단(밝게),
200+n = 청바지 박음질(밝은 실), 99 = 구두 안쪽 가죽(고정 색).
실행: pip install opencv-python-headless scipy pillow && python scripts/build_codi_looks.py
검토 기준: 프로젝트 문서 claude/decisions-2026-12-20-codi-visual-review.md
"""
import json,re
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'assets'/'dalha-illustrations'
OUT=ROOT/'assets'/'dalha-looks'
LIN=99


SRC2=OUT/'sources'   # 12/21부터 새로 그린 원본(build_look_sources.py)
class c:   # 원본 그림의 칸 이름
    new={x['id']:x for x in json.loads((SRC2/'sources.json').read_text())} if (SRC2/'sources.json').exists() else {}
    cat={e['id']:e for e in json.loads(re.search(r'illustrations\s*=\s*(\[.*\])',(SRC/'catalog-data.js').read_text(),re.S)[1])}
    prov={x['id']:x for x in json.loads((SRC/'expansion-provenance.json').read_text())}
    @classmethod
    def slots(k,i): return k.cat[i]['slots'] if i in k.cat else [s['field'] for s in (k.new.get(i) or k.prov[i])['slots']]


SOLES=OUT/'sources'/'soles'   # 12/22 운동화 밑창을 다시 그린 원본(patch_sneaker_soles.py). 있으면 먼저 읽는다
SOLE_RGB=np.array([233,229,221])
def load(i,patched=True):
    d=SOLES if patched and (SOLES/f'{i}.webp').exists() else SRC2 if i in c.new else SRC
    return np.asarray(Image.open(d/f'{i}.webp').convert('RGB')),np.asarray(Image.open(d/f'{i}-layers.png').convert('RGB'))
def _load_old(i): return np.asarray(Image.open(SRC/f'{i}.webp').convert('RGB')),np.asarray(Image.open(SRC/f'{i}-layers.png').convert('RGB'))
def comps(m,rid,thr=70,amin=45):
    lab,n=nd.label((m[...,0]==rid)&(m[...,1]<thr)); a=np.bincount(lab.ravel())
    return lab,[k for k in range(1,n+1) if a[k]>=amin]
def bgcol(s): return np.median(s[:12].reshape(-1,3),0)
def shoe_tile(s,m,r):
    ys,xs=np.where(m[...,0]==r); b=(xs.min()-4,ys.min()-4,xs.max()+5,ys.max()+5); return b,460/max(b[2]-b[0],b[3]-b[1])
def off(p,dx,dy): return [(x+dx,y+dy) for x,y in p]
P47=[(170,116),(230,72),(288,32),(304,28),(300,55),(278,88),(240,122),(205,158),(200,140),(188,124)]
P50=[(182,98),(240,62),(300,30),(322,26),(318,48),(298,78),(258,114),(214,152),(210,134),(198,108)]
P20=[(200,86),(250,50),(300,26),(314,30),(312,50),(296,80),(268,102),(240,112),(225,105)]
P70=[[(106,122),(150,66),(200,34),(222,36),(224,60),(205,98),(175,150),(160,142)],[(158,265),(200,208),(240,178),(255,180),(252,205),(235,245),(205,300),(195,290),(165,272)]]
Fb=[(195,297),(300,172),(390,90),(410,92),(405,130),(375,212),(320,302),(260,347),(212,342)]
LINE={'all-047':[P47,off(P47,122,102)],'all-050':[P50,off(P50,107,102)],
'all-049':[[(82,195),(303,28),(307,50),(260,110),(225,160),(190,195),(150,213),(110,208)],[(205,313),(415,118),(420,145),(385,190),(340,265),(310,310),(270,335),(230,328)]],
'all-020':[P20,off(P20,115,107)],'all-022':[off(P20,5,0),off(P20,122,104)],'all-023':[off(P20,-18,0),off(P20,100,110)],
'all-069':[[(170,90),(200,50),(245,32),(272,40),(268,65),(240,105),(210,126),(178,120)],[(175,252),(190,225),(250,165),(265,167),(245,205),(210,250),(185,257)]],
'all-070':P70,'all-078':[off(p,0,2) for p in P70],
'all-072':[[(150,110),(180,62),(220,34),(248,42),(245,75),(220,115),(190,140),(165,132)],[(178,255),(210,210),(250,178),(262,185),(245,215),(215,258),(195,266)]],
'all-071':[[(160,108),(180,68),(225,36),(260,40),(262,70),(235,112),(202,138),(175,130)],[(190,240),(230,195),(275,160),(285,170),(260,210),(230,245),(200,252)]],
'all-074':[[(32,215),(65,140),(110,70),(145,48),(162,58),(155,110),(130,180),(110,235),(80,255),(45,250)],[(65,385),(120,300),(165,225),(198,200),(198,225),(180,290),(140,360),(100,385)]],
'f-formal-b':[Fb,off(Fb,-115,-125)]}
LINE['all-021']=LINE['all-020']
def lining(i,s,m):
    r=c.slots(i).index('shoeColor')+1
    if i not in LINE: return s,m
    drawn=(m[...,0]==LIN).any()   # 12/22 구두 안쪽을 다시 그린 원본(patch_shoe_interiors.py): 칸이 이미 정확하다
    m=m.copy()
    if not drawn:
        b,f=shoe_tile(s,m,r); k=np.zeros(m.shape[:2],'uint8')
        for p in LINE[i]: cv2.fillPoly(k,[np.array([[round(b[0]+x/f),round(b[1]+(y-18)/f)] for x,y in p],'int32')],1)
        m[...,0][(k>0)&np.isin(m[...,0],[r,4] if i=='f-formal-b' else [r])]=LIN
        if i=='f-formal-b': z=m[...,0]==4; l,n=nd.label(z); q=np.bincount(l.ravel()); q[0]=0; m[...,0][z&(l!=q.argmax())&(nd.binary_dilation(np.isin(m[...,0],[r,LIN]),iterations=8))]=LIN
    if i=='f-formal-b':
        s=s.copy(); s0,m0=load(i,patched=False); rm=np.zeros(m.shape[:2],bool); mn=rm.copy()
        for r0,bad in((1,(84,195)),(2,(78,131)),(3,(4,65,79)),(4,(16,81))):
            l,ks=comps(m0,r0,thr=70,amin=60)
            for q in ks: (rm if q in bad else mn)[l==q]=True
        # 그림자 띠와 그 바깥 선: 옷 쪽보다 띠에 가까우면 지운다
        z=(m[...,0]>0)&~np.isin(m[...,0],[LIN,INSOLE])&(nd.distance_transform_edt(~rm)+1.5<nd.distance_transform_edt(~mn)); z|=rm; z&=~((m0[...,0]==4)&(np.arange(768)[:,None]<408)); s[z]=bgcol(s); m[z]=0
    if i=='all-022': z=np.zeros(m.shape[:2],bool); z[236:290,392:420]=1; z&=m[...,0]!=5; m[z]=(5,0,90)
    if drawn: return s,m
    m=rim(m,r)
    if i=='f-formal-b': m=flat_insole(m,r)
    return s,m
INSOLE=98   # 칸 지도: 구두 안쪽 바닥(연한 베이지)
def flat_insole(m,r):
    """12/21 정오님: 플랫 안쪽에 겉 색 띠(검정 선)가 끼지 않게. 안쪽 전체를 묶어 가장자리 띠는 안쪽 가죽(99), 바닥은 연한 베이지(98)"""
    from scipy.spatial import ConvexHull
    shoe=np.isin(m[...,0],[r,LIN]); sil=nd.binary_fill_holes(nd.binary_closing(shoe,iterations=3))
    seed=(m[...,0]==LIN)|((m[...,0]==0)&sil); lab,n=nd.label(nd.binary_closing(seed,iterations=2)); m=m.copy(); H=m.shape[0]
    din=nd.distance_transform_edt(sil); yy,xx=np.mgrid[0:H,0:H]
    for k in range(1,n+1):
        ys,xs=np.where(lab==k)
        if len(ys)<400: continue
        pts=np.c_[xs,ys]; hull=pts[ConvexHull(pts).vertices]; o=np.zeros((H,H),'uint8'); cv2.fillPoly(o,[hull.astype('int32')],1)
        o=(o>0)&(din>3.2)&sil
        side=o&(nd.distance_transform_edt(o)<=7); bot=o&~side
        m[...,0][side]=LIN; m[...,0][bot]=INSOLE; m[...,1][o]=0; m[...,2][o]=0
        e=o&~nd.binary_erosion(o,iterations=1); m[...,1][e]=150   # 안쪽 입구 테두리 선 한 줄만
        m[...,0][e]=r
    return m
def rim(m,r,w=3.2):
    """12/21 정오님: 구두 안쪽 색이 바깥 선을 덮지 않게. 구두 밖에서 w픽셀 안쪽과 선이 그어진 곳은 구두 칸으로 되돌린다"""
    L=m[...,0]==LIN
    if not L.any(): return m
    shoe=L|(m[...,0]==r); d=nd.distance_transform_edt(shoe)
    back=L&((d<=w)|((m[...,1]>110)&(d<=w+3))); m=m.copy(); m[...,0][back]=r
    L=m[...,0]==LIN; S=cv2.GaussianBlur(L.astype('float32'),(0,0),1.4)>.5   # 계단 같은 가장자리를 고른다
    m[...,0][L&~S]=r; m[...,0][S&~L&(m[...,0]==r)&(d>w)&(m[...,1]<=110)]=LIN; return m
def warp(s,m,ys,yt,keep=None):
    """세로 구간별 늘이기. ys(원본)→yt(결과). keep: 건드리지 않을 네모(x0,y0,x1,y1) 목록"""
    H=s.shape[0]; src=np.interp(np.arange(H),yt,ys).astype('float32'); X,_=np.meshgrid(np.arange(H,dtype='float32'),src); Y=np.repeat(src[:,None],H,1)
    s0,m0=s.copy(),m.copy(); bg=bgcol(s).astype('uint8')
    for x0,y0,x1,y1 in keep or []: s0[y0:y1,x0:x1]=bg; m0[y0:y1,x0:x1]=0
    o=cv2.remap(s0,X,Y,cv2.INTER_LINEAR); q=np.dstack([cv2.remap(m0[...,0],X,Y,cv2.INTER_NEAREST),cv2.remap(m0[...,1],X,Y,cv2.INTER_LINEAR),cv2.remap(m0[...,2],X,Y,cv2.INTER_NEAREST)])
    return o,q
def alpha(s,m,box):
    x0,y0,x1,y1=box; d=np.abs(s[y0:y1,x0:x1].astype(int)-bgcol(s)).max(-1)
    a=(m[y0:y1,x0:x1,0]>0)|(d>14); a=nd.binary_fill_holes(nd.binary_closing(a,iterations=2)); l,n=nd.label(a)
    if n: z=np.bincount(l.ravel()); a=a&(z[l]>150)
    return a
def paste(s,m,s2,m2,box,at,f=1,rmap=None,only=None,tight=False):
    if only:
        k=~np.isin(m2[...,0],[0]+only+[100+r for r in only]); k=nd.binary_dilation(k,iterations=2); s2=s2.copy();m2=m2.copy(); s2[k]=bgcol(s2); m2[k]=0
    x0,y0,x1,y1=box; a=alpha(s2,m2,box)
    if tight:   # 옷 칸과 진한 선만(원래 배경·그림자의 밝은 테두리는 뺀다)
        q=m2[y0:y1,x0:x1,0]>0; lum=s2[y0:y1,x0:x1]@np.array([.2126,.7152,.0722]); a=a&(nd.binary_dilation(q,iterations=1)&(q|(lum<175)))
    a=a.astype('uint8'); w,h=round((x1-x0)*f),round((y1-y0)*f); R=lambda z,i:cv2.resize(z,(w,h),interpolation=i)
    A=cv2.GaussianBlur(R(a.astype('float32'),cv2.INTER_LINEAR),(0,0),2.2)>.5 if f>1.05 else R(a,cv2.INTER_NEAREST)>0; S=R(s2[y0:y1,x0:x1],cv2.INTER_AREA); q=m2[y0:y1,x0:x1]
    M=np.dstack([R(q[...,0],cv2.INTER_NEAREST),R(q[...,1],cv2.INTER_LINEAR),R(q[...,2],cv2.INTER_NEAREST)])
    if rmap: M[...,0]=np.vectorize(lambda v:rmap.get(v,v))(M[...,0])
    X,Y=at; H=s.shape[0]; X=max(0,X); hh=min(h,H-Y); A=A[:hh];S=S[:hh];M=M[:hh];h=hh; s=s.copy();m=m.copy(); s[Y:Y+h,X:X+w][A]=S[A]; m[Y:Y+h,X:X+w][A]=M[A]; return s,m
def erase(s,m,box):
    s=s.copy();m=m.copy();x0,y0,x1,y1=box; s[y0:y1,x0:x1]=bgcol(s);m[y0:y1,x0:x1]=0; return s,m
def bb(m,rids,pad=7):
    l,n=nd.label(np.isin(m[...,0],rids)); z=np.bincount(l.ravel()); z[0]=0; ys,xs=np.where(z[l]>120); H=m.shape[0]; return max(0,xs.min()-pad),max(0,ys.min()-pad),min(H,xs.max()+pad),min(H,ys.max()+pad)
def split(i,s,m,rids):
    """옆에 따로 놓인 옷(바지)을 떼어 낸다: (바지만, 나머지)"""
    k=np.isin(m[...,0],rids); k=nd.binary_dilation(k,iterations=3)&((m[...,0]==0)|k); a=(s.copy(),m.copy()); b=(s.copy(),m.copy()); bg=bgcol(s)
    a[0][~k]=bg;a[1][~k]=0;b[0][k]=bg;b[1][k]=0; return a,b
def over(base,top):
    k=top[1][...,0]>0; d=np.abs(top[0].astype(int)-bgcol(top[0])).max(-1)>14; k|=d; s,m=base[0].copy(),base[1].copy(); s[k]=top[0][k];m[k]=top[1][k]; return s,m
def iso(s,m,rids):
    k=np.isin(m[...,0],rids); l,n=nd.label(k); z=np.bincount(l.ravel()); z[0]=0; k=z[l]>30
    g=nd.binary_fill_holes(nd.binary_dilation(k,iterations=2)); near=nd.binary_dilation(k,iterations=9)&(m[...,0]==0); bg=bgcol(s); dif=np.abs(s.astype(int)-bg).max(-1)>14
    oth=(m[...,0]>0)&~k; near&=dif&(nd.distance_transform_edt(~k)<nd.distance_transform_edt(~oth)); k=k|near|(g&(m[...,0]==0)&dif)
    a=(s.copy(),m.copy());b=(s.copy(),m.copy());a[0][~k]=bg;a[1][~k]=0;b[0][k]=bg;b[1][k]=0;return a,b
def put(base,sp,rids,dx,dy):
    b=bb(sp[1],rids,14); return paste(*base,*sp,b,(b[0]+dx,b[1]+dy))
def sid(i,n): return c.slots(i).index(n)+1
def shoe_from(s,m,i,j,f=1.0,dx=0,dy=0):
    """신발만 다른 승인 그림(j, 구두 안쪽 칠한 것)에서 가져온다. 옛 가을 그림의 구두 안쪽을 맞추려고 쓴다."""
    r=sid(i,'shoeColor'); b0=bb(m,[r],9); s,m=over_erase(s,m,r)
    s2,m2=map(np.array,load(j)); s2,m2=lining(j,s2,m2); r2=sid(j,'shoeColor'); b2=bb(m2,[r2,LIN,INSOLE],22)
    k=f*min((b0[2]-b0[0]+26)/(b2[2]-b2[0]),(b0[3]-b0[1]+26)/(b2[3]-b2[1]))   # 원래 신발 자리 크기에 맞춤
    w,h=(b2[2]-b2[0])*k,(b2[3]-b2[1])*k; cx,cy=(b0[0]+b0[2])/2,(b0[1]+b0[3])/2
    return paste(s,m,s2,m2,b2,(int(cx-w/2+dx),int(cy-h/2+dy)),k,{r2:r},[r2,LIN,INSOLE])
def fill_left(s,m,B,oth):
    """다른 옷에 가려져 이가 빠진 바지 왼쪽 가장자리를 위아래 선으로 이어 채운다"""
    P=np.isin(m[...,0],[B,100+B]); ys=np.where(P.any(1))[0]; L=np.array([np.where(P[y])[0].min() for y in ys])
    hid=np.array([oth[y,max(0,l-3):l+1].any() for y,l in zip(ys,L)]); ok=~hid
    if hid.sum()<3 or ok.sum()<10: return s,m
    e=np.interp(ys,ys[ok],L[ok]); s=s.copy(); m=m.copy(); col=np.median(s[P&(m[...,1]<40)],0)
    for y,l,x0 in zip(ys,L,e):
        x0=int(round(x0))
        if l-x0>1:
            s[y,x0:l]=col; m[y,x0:l]=(B,0,40); s[y,x0:x0+2]=(col*.55).astype('uint8'); m[y,x0:x0+2]=(B,230,168)
    return s,m
def side(s,m,i,j):
    """12/21 정오님: 겉옷 왼쪽 위 · 바지 오른쪽 · 신발 왼쪽 아래(다른 그림과 같은 배치)로 다시 놓는다.
    세로로 놓인 원본은 바지 허리가 니트에 가려져 있어, 바지는 옆 배치 승인 그림 j의 것을 같은 자리에 쓴다"""
    H=768; B=sid(i,'bottomColor'); S=[sid(i,'shoeColor'),LIN,INSOLE]
    sh,r=iso(s,m,S); _,top=split(i,*r,[B,100+B,200+B]); bg=bgcol(s).astype('uint8')
    s2,m2=map(np.array,load(j)); B2=sid(j,'bottomColor'); oth=nd.binary_dilation((m2[...,0]>0)&~np.isin(m2[...,0],[B2,100+B2]),iterations=4)
    pants,_=split(j,s2,m2,[B2,100+B2]); pants=fill_left(*pants,B2,oth)
    pants=(pants[0],pants[1].copy()); q=pants[1][...,0]; q[q==B2]=B; q[q==100+B2]=100+B
    o=(np.full_like(s,bg),np.zeros_like(m)); bp=bb(pants[1],[B,100+B],4); dx=min(60,H-24-bp[2])   # 바지를 오른쪽으로 붙인다
    o=paste(*o,*pants,bp,(bp[0]+dx,bp[1]),1.0)
    bt=bb(top[1],[v for v in np.unique(top[1][...,0]) if v],10); ft=min(450/(bt[2]-bt[0]),380/(bt[3]-bt[1]))
    o=paste(*o,*top,bt,(22,26),ft,tight=True)   # 12/21 정오님: 겹친 곳에 밝은 테두리가 떠 보이지 않게
    bs=bb(sh[1],S,14); fs=min(1.7,260/(bs[2]-bs[0]),265/(bs[3]-bs[1])); th=(bt[3]-bt[1])*ft   # 다른 그림 신발과 비슷한 크기
    o=paste(*o,*sh,bs,(44,int(max(26+th+24,H-30-(bs[3]-bs[1])*fs))),fs)
    return o
def pants_from(s,m,i,j):
    """바지만 다른 승인 그림 j의 것으로 바꾼다(겉옷·상의·신발은 그대로). 12/21: 블루종 크기를 다른 블루종 그림과 맞추려고"""
    B=sid(i,'bottomColor'); _,rest=split(i,s,m,[B,100+B,200+B])
    s2,m2=map(np.array,load(j)); B2=sid(j,'bottomColor'); oth=nd.binary_dilation((m2[...,0]>0)&~np.isin(m2[...,0],[B2,100+B2]),iterations=4)
    pants,_=split(j,s2,m2,[B2,100+B2]); pants=fill_left(*pants,B2,oth); q=pants[1][...,0]; q[q==B2]=B; q[q==100+B2]=100+B
    bg=bgcol(s).astype('uint8'); o=(np.full_like(s,bg),np.zeros_like(m)); return over(over(o,pants),rest)
def build(v):
    i,*op=v.split('+'); s,m=map(np.array,load(i)); H=768
    sd=[o for o in op if o.startswith('side=')]
    if sd:
        return side(*build('+'.join([i]+[o for o in op if o not in sd])),i,sd[0][5:])
    pf=[o for o in op if o.startswith('pants=')]
    if pf: return pants_from(s,m,i,pf[0][6:])
    sh=[o for o in op if o.startswith('shoe=')]
    if sh:
        j,*a=sh[0][5:].split(':'); a=[float(x) for x in a]+[1,0,0][len(a):]
        return shoe_from(s,m,i,j,a[0],int(a[1]),int(a[2]))
    if not {'snk','jean'}&set(op): s,m=lining(i,s,m)   # 운동화로 바꿀 그림은 구두 안쪽을 칠하지 않는다
    else: m[...,0][np.isin(m[...,0],[LIN,INSOLE])]=sid(i,'shoeColor')   # 다시 그린 구두 안쪽 칸도 신발로 보고 같이 지운다
    if i=='all-074':   # 재킷 소매 숨기기 → 상체 늘리고 바지 줄이기
        o,ov=sid(i,'outerColor'),sid(i,'overOuter.color'); L=lambda y:np.interp(y,[60,95,165,200,240,300],[330,322,331,325,314,303]); R=lambda y:np.interp(y,[60,95,165,200,240,300],[412,428,430,437,448,466])
        yy,xx=np.mgrid[0:H,0:H]; k=(m[...,0]==o)&(yy>92)&((xx<L(yy)-1)|(xx>R(yy)+1)); m=m.copy(); m[...,0][k]=ov; m[...,2][k]=127; m[...,1][k]=0
        e=k&~nd.binary_erosion(k,iterations=1)&nd.binary_dilation(m[...,0]==o,iterations=2); m[...,1][e]=230
        S=[sid(i,'shoeColor'),LIN,INSOLE]; B=[sid(i,'bagColor')]; sh,r=iso(s,m,S); bag,r=iso(*r,B)
        w=warp(*r,[0,15,300,507,735,767],[0,15,352,556,700,767]); return put(put(w,bag,B,14,32),sh,S,-12,28)
    if i in('all-049','all-050'):
        b=sid(i,'bottomColor'); S=[sid(i,'shoeColor'),LIN,INSOLE]; B=[sid(i,'bagColor')]; sh,r=iso(s,m,S); bag,r=iso(*r,B); pants,rest=split(i,*r,[b])
        # 코트 소매 뒤에 가려진 바지 왼쪽을 채운다
        P=pants[1][...,0]==b; yy,xx=np.mgrid[0:H,0:H]; ys,xs=np.where(P); t=ys<ys.min()+30; p0=(xs[t].min(),ys[t][xs[t].argmin()]); p1=(xs.min(),ys[xs.argmin()]); ln=p0[0]+(yy-p0[1])*(p1[0]-p0[0])/(p1[1]-p0[1])
        rw=np.arange(p0[1]+8,p0[1]+45); ft=np.polyfit(rw,[np.where(P[y])[0].min() for y in rw],1); E=np.maximum(np.polyval(ft,np.arange(H)),ln[:,0]-9); ln=np.repeat(E[:,None],H,1); E2=np.interp(np.interp(np.arange(H),[0,150,715,767],[0,130,745,767]),np.arange(H),E)[:,None]
        ctr=np.array([np.where(P[y])[0].max() if P[y].any() else 0 for y in range(H)])[:,None]; hid=(xx>=ln)&(xx<ctr)&(yy>p0[1])&(yy<p1[1])&(nd.binary_dilation(rest[1][...,0]>0,iterations=34))&~P
        fix=hid|(P&nd.binary_dilation(hid,iterations=5)&nd.binary_dilation(rest[1][...,0]>0,iterations=5)); pants[0][fix]=np.median(s[P],0); pants[1][fix]=(b,0,0)
        rest=warp(*rest,[0,15,365,490,767],[0,15,418,540,767]); pants=warp(*pants,[0,130,745,767],[0,150,715,767])
        o=over(pants,rest); l,n=nd.label(o[1][...,0]==0); z=np.bincount(l.ravel()); q=(o[1][...,0]==0)&(z[l]<900)&(xx>=E2)&nd.binary_dilation(o[1][...,0]==b,iterations=12)&(xx>300); o[0][q]=np.median(s[P],0); o[1][q]=(b,0,0)
        C=nd.binary_dilation(np.isin(o[1][...,0],[sid(i,'overOuter.color')]),np.ones((1,19))); D=nd.binary_dilation(o[1][...,0]==b,np.ones((1,19))); q=(o[1][...,0]==0)&C&D&(yy>160)&(yy<545)&(xx>=E2); q=nd.binary_dilation(q,iterations=1)&(o[1][...,0]==0); o[0][q]=np.median(s[P],0); o[1][q]=(b,0,0)
        return put(put(o,bag,B,-6,36),sh,S,0,30)
    if i=='all-077' and 'snk' in op:   # 12/20 정오님 기준 8: 50대 남성 캐주얼은 부츠 대신 운동화
        s,m=build('all-077'); r=sid(i,'shoeColor'); b0=bb(m,[r],9); s,m=over_erase(s,m,r); j='all-018'
        s2,m2=load(j); r2=sid(j,'shoeColor'); b2=bb(m2,[r2],22); return paste(s,m,s2,m2,b2,(max(8,b0[0]-128),b0[1]-6),.86,{r2:r},[r2])   # 운동화가 부츠보다 넓어 왼쪽으로 옮긴다
    if i=='all-077':
        # 재킷은 늘린 길이 그대로, 니트 밑단은 재킷 밑단에 맞추고, 바지는 원래 길이. 긴 종이에 놓고 전체를 줄인다
        O,T,B,S=[sid(i,n) for n in('outerColor','topColor','bottomColor','shoeColor')]; HH=820; bg=bgcol(s).astype('uint8')
        def tall(q): z=np.full((HH,HH,3),bg,'uint8'),np.zeros((HH,HH,3),'uint8'); z[0][:H,26:26+H]=q[0];z[1][:H,26:26+H]=q[1]; return z
        sh,r=iso(s,m,[S]); pants,r=split(i,*r,[B]); knit,jac=split(i,*r,[T]); k=(408-25)/(338-25)
        yy,xx=np.mgrid[0:HH,0:HH]; z=tall(jac); body=(z[1][...,0]==O)&(xx>275)&(xx<525); hem=np.where(body)[0].max(); hem2=25+(hem-25)*k
        jac=warp(*z,[0,25,338,HH],[0,25,408,HH+70]); kh=np.where(tall(knit)[1][...,0]==T)[0].max(); knit=warp(*tall(knit),[0,25,kh-42,kh,HH],[0,25,hem2-40,hem2+3,HH])
        P=tall(pants); dy=int(round(hem2-kh))+2; p=(np.full_like(P[0],bg),np.zeros_like(P[1])); p[0][dy:]=P[0][:HH-dy]; p[1][dy:]=P[1][:HH-dy]
        o=over(over(p,knit),jac); o=put(o,tall(sh),[S],0,dy)
        g=(o[1][...,0]==0)&(yy>hem2-70)&(yy<hem2+25); l,n=nd.label(g); c0=np.bincount(l.ravel()); q=g&(c0[l]<500); o[0][q]=np.median(s[m[...,0]==B],0); o[1][q]=(B,0,0)
        g=(o[1][...,0]==0)&(yy>35)&(yy<190)&(xx>300)&(xx<520); J=nd.binary_dilation(o[1][...,0]==O,iterations=7)&nd.binary_dilation(o[1][...,0]==T,iterations=7); q=g&J; o[0][q]=np.median(s[m[...,0]==T],0); o[1][q]=(T,0,90)
        kn=(o[1][...,0]==T)&(yy>hem2-30); l,n=nd.label(kn); c0=np.bincount(l.ravel()); c0[0]=0; q=kn&(l!=c0.argmax()); o[0][q]=bg; o[1][q]=0
        R=lambda a,f:cv2.resize(a,(H,H),interpolation=f)
        return R(o[0],cv2.INTER_AREA),np.dstack([R(o[1][...,0],cv2.INTER_NEAREST),R(o[1][...,1],cv2.INTER_AREA),R(o[1][...,2],cv2.INTER_NEAREST)])
    if i=='all-073' and 'mid' in op:
        return mid(s,m,i)
    if i=='all-021' and 'jean' in op:   # 패딩·카디건·셔츠는 그대로, 바지는 all-019 청바지, 신발은 운동화
        b=sid(i,'bottomColor'); r=sid(i,'shoeColor'); sh,q=iso(s,m,[r]); _,rest=split(i,*q,[b]); j='all-019'; s2,m2=map(np.array,load(j)); b2=sid(j,'bottomColor'); jp,jr=split(j,s2,m2,[b2,100+b2]); P=jp[1][...,0]==b2; yy,xx=np.mgrid[0:H,0:H]
        ys,xs=np.where(P); top=ys.min(); rw=np.arange(top+8,top+40); e0=np.array([np.where(P[y])[0].min() for y in rw]); ft=np.polyfit(rw,e0,1); low=np.where([P[y].any() and not nd.binary_dilation(jr[1][...,0]>0,iterations=4)[y,np.where(P[y])[0].min()] for y in range(H)])[0]; low=low[low>top+200]; lw=np.arange(480,620); fl=np.polyfit(lw,[np.where(P[y])[0].min() for y in lw],1)
        yv=np.arange(H); F1=np.polyval(fl,yv); E=np.where(yv>top+130,F1,np.maximum(np.polyval(ft,yv),F1)); mx=np.array([np.where(P[y])[0].max() if P[y].any() else 0 for y in range(H)]); y1=468
        hid=(yy>top+20)&(yy<=y1)&(xx>=E[:,None])&(xx<mx[:,None])&~P&(nd.binary_dilation(jr[1][...,0]>0,iterations=6)|((yy>375)&(xx<E[:,None]+30))); fix=hid|(P&nd.binary_dilation(hid,iterations=4)&nd.binary_dilation(jr[1][...,0]>0,iterations=4))|((yy>375)&(yy<=y1)&(xx>=E[:,None])&(xx<E[:,None]+26)); jp[0][fix]=np.median(s2[P],0); jp[1][fix]=(b2,0,0)
        ed=fix&(xx<E[:,None]+2.2); jp[1][ed]=(b2,230,128)
        mm=jp[1][...,0]; mm[mm==b2]=b; mm[mm==100+b2]=100+b
        o=over(jp,rest); g=(o[1][...,0]==0)&nd.binary_dilation(rest[1][...,0]>0,iterations=4)&nd.binary_dilation(o[1][...,0]==b,iterations=4)&(yy>330)&(yy<425)&(xx>=E[:,None]); o[0][g]=np.median(s2[P],0); o[1][g]=(b,0,0); k='all-018'; s3,m3=load(k); r3=sid(k,'shoeColor'); bx=bb(m3,[r3],22); return paste(*o,s3,m3,bx,(bx[0]+4,bx[1]+6),.97,{r3:r},[r3])
    if i=='all-063':
        b,t=sid(i,'bottomColor'),None; pants,rest=split(i,s,m,[b]); bx=bb(m,[b]); rest=erase(*rest,bb(m,[sid(i,'shoeColor')],12)); f=1.22
        w,h=(bx[2]-bx[0])*f,(bx[3]-bx[1])*f; o=paste(*rest,*pants,bx,(int(bx[0]-18),int(752-h)),f)
        j='all-018'; s2,m2=load(j); r2=sid(j,'shoeColor'); b2=bb(m2,[r2],22); return paste(*o,s2,m2,b2,(88,508),.95,{r2:sid(i,'shoeColor')},[r2])
    if 'snk' in op or i=='all-056':
        r=sid(i,'shoeColor'); b0=(158,470,296,700) if i=='all-066' else bb(m,[r],9); s,m=erase(s,m,b0) if i=='all-066' else over_erase(s,m,r); j={'all-066':'all-073','all-046':'all-045','all-056':'all-018','all-019':'all-018','all-021':'all-018'}[i]
        s2,m2=load(j); r2=sid(j,'shoeColor'); b2=bb(m2,[r2],22); at=(b0[0]-20,b0[1]-5) if i=='all-066' else (b0[0]-37,b0[1]-4)
        return paste(s,m,s2,m2,b2,at,1 if i=='all-066' else .95,{r2:r},[r2])
    return s,m
def over_erase(s,m,r):
    k=nd.binary_dilation(m[...,0]==r,iterations=7)&((m[...,0]==r)|(m[...,0]==0)); s=s.copy();m=m.copy();s[k]=bgcol(s);m[k]=0;return s,m
def mid(s,m,i,cut=100,y0=352):
    """롱패딩 아랫부분을 퀼팅 한두 칸만큼 올려 허벅지 중간 길이로"""
    o,b=sid(i,'outerColor'),sid(i,'bottomColor'); H=768; cx=390; k=m[...,0]==o; bg=bgcol(s); s1,m1=s.copy(),m.copy(); yy,xx=np.mgrid[0:H,0:H]
    body=(m[...,0]==o)|((m[...,0]==0)&(np.abs(s.astype(int)-bg).max(-1)>14))
    low=body&(yy>y0)&(yy<528)&(xx>185)&(xx<592)
    s1[low]=bg; m1[low]=0; z=(yy>y0)&(yy<530)&(xx>165)&(xx<600)&(m[...,0]!=b); z&=~((yy<345)&(xx>560)); s1[z]=bg; m1[z]=0
    ed=[]   # 좌우 판의 바깥·안쪽 선(직선으로 근사)
    for side in(0,1):
        O=[];I=[];Y=range(y0-15,470,4)
        for y in Y:
            q=np.where(k[y]&((np.arange(H)<cx-60) if side==0 else (np.arange(H)>cx+60)))[0]; q=q[(q>185)&(q<592)]; O.append(q.min() if side==0 else q.max()); 
            p=np.where(m[y,:,0]==b)[0]; I.append(p.min() if side==0 else p.max())
        ed.append((np.polyfit(list(Y),O,1),np.polyfit(list(Y),I,1)))
    for y in range(y0+1,528-cut):
        ys=y+cut
        for side in(0,1):
            (po,pi)=ed[side]; a,b1=np.polyval(po,y),np.polyval(pi,y); A,B=np.polyval(po,ys),np.polyval(pi,ys); lo,hi=sorted((a,b1)); lo-=14 if side==0 else 8; hi+=8 if side==0 else 14
            for x in range(int(lo),int(hi)):
                u=int(round(A+(x-a)*(B-A)/(b1-a)))
                if 0<=u<H and body[ys,u] and xx[ys,u]>185 and m[ys,u,0] in(0,o): s1[y,x]=s[ys,u]; m1[y,x]=m[ys,u]
    l,n=nd.label(m1[...,0]>0); z=np.bincount(l.ravel()); z[0]=9999; q=(z[l]<260)&(yy>y0); s1[q]=bg; m1[q]=0
    # 새로 드러난 바지 옆선
    P=m1[...,0]==b;l,n=nd.label(P);z=np.bincount(l.ravel());z[0]=9999;q=(z[l]<260)&(yy>y0)&(yy<530);s1[q]=bg;m1[q]=0;P&=~q; e=P&~nd.binary_erosion(P,iterations=2)&(yy>y0); near=nd.binary_dilation(m1[...,0]==0,iterations=2); m1[...,1][e&near]=np.maximum(m1[...,1][e&near],210)
    d=(m1[...,0]>0)|(np.abs(s1.astype(int)-bg).max(-1)>10); l,n=nd.label(d); z=np.bincount(l.ravel()); z[0]=9999; q=(z[l]<400)&(yy>y0); s1[q]=bg; m1[q]=0
    q=(m1[...,0]==0)&(yy>428)&(yy<528)&(xx>165)&(xx<600); s1[q]=bg
    return s1,m1

BG=np.array([249,247,231.])
SOLE_NOW=False   # 지금 만드는 그림의 신발이 운동화인지(밑창 칸을 만들지)
SNK_NOW=False   # 지금 만드는 그림이 운동화로 바꾼 판인지(원본 모양표는 구두라도)
def sil(s,m,i):
    """옷 모양만 남긴다(원래 배경·그림자 제외)"""
    bg=bgcol(s); lum=s@np.array([.2126,.7152,.0722]); z=m[...,0]==0; dif=np.abs(s.astype(int)-bg).max(-1); r=sid(i,'shoeColor'); fur=i in('all-066','all-068'); yy=np.mgrid[0:768,0:768][0]
    l,n=nd.label(z&(lum>=168)); out=np.isin(l,np.setdiff1d(np.unique(np.r_[l[0],l[-1],l[:,0],l[:,-1]]),[0])); cnt=np.bincount(l.ravel()); nb=np.bincount(l.ravel(),weights=(dif<=7).ravel())
    b=bb(m,[r],22); box=np.zeros(z.shape,bool); box[b[1]:b[3],b[0]:b[2]]=1
    hole=(nb/np.maximum(cnt,1)>.3)&(cnt>25); H=hole[l]&(l>0)
    if not fur:
        e=(l>0)&~out&~box&(cnt[l]>25)
        if i=='all-078': e&=yy>150
        H|=e
    A=~(out|H); A=nd.binary_opening(A)|(A&~z)
    sn=sneaker(i)
    if sn:
        q=box&((m[...,0]==r)|(z&(dif>(14 if i!='all-073' else 14)))); q&=nd.binary_dilation(m[...,0]==r,iterations=16); q=nd.binary_fill_holes(nd.binary_closing(q,nd.generate_binary_structure(2,2),iterations=9 if i in('all-066','all-073') else 2)); q&=box; L,n=nd.label(q); k=np.bincount(L.ravel()); k[0]=0; A|=q&(k[L]>200)
        A|=box&z&(np.abs(s.astype(int)-SOLE_RGB).max(-1)<=5)&nd.binary_dilation(m[...,0]==r,iterations=24)   # 12/22 다시 그린 밑창(고무색)은 배경으로 지우지 않는다
    L,n=nd.label(A); k=np.bincount(L.ravel()); k[0]=0; return A&(k[L]>250)

def sneaker(i): return '운동화' in str((c.cat.get(i) or c.new.get(i) or {}).get('shape',{}).get('shoe')) or i in('all-066','all-046','all-056','all-021','all-019') or SNK_NOW
SOLE=230   # 칸 지도: 230+n = n번 칸(운동화)의 고무 밑창. 운동화가 검정이면 밑창도 검정(12/21 정오님)
def mark_sole(s,m,r):
    lum=s@np.array([.2126,.7152,.0722]); sat=s.max(-1)-s.min(-1)
    l0,n0=nd.label(m[...,0]==r); k0=np.bincount(l0.ravel()); k0[0]=0; body=np.isin(l0,np.argsort(k0)[-2:])&(l0>0)   # 신발 두 짝(가장 큰 두 덩어리)
    near=nd.binary_dilation(body,iterations=12)
    exact=(m[...,0]==0)&near&(np.abs(s-SOLE_RGB).max(-1)<=5)   # 다시 그린 밑창(고무색 한 색)
    if exact.sum()>400:
        near=nd.binary_dilation(body,iterations=30)   # 다시 그린 밑창은 두꺼워 더 아래까지
        exact=(m[...,0]==0)&near&(np.abs(s-SOLE_RGB).max(-1)<=5); l,n=nd.label(exact); k=np.bincount(l.ravel()); k[0]=0; exact&=k[l]>20
        ink=(m[...,0]==0)&near&(((lum<215)&nd.binary_dilation(exact|body,iterations=6))|((lum<228)&nd.binary_dilation(exact,iterations=2)))   # 밑창 둘레 선과 번진 점
        z=(nd.binary_fill_holes(body|exact|ink)|exact|(ink&nd.binary_dilation(exact,iterations=2)))&(m[...,0]==0)&near   # 선으로 닫힌 밑창 안쪽 전부
        m=m.copy(); m[...,0][z]=SOLE+r; m[...,1][z]=np.clip((205-lum[z])/110,0,1)*255; m[...,2][z]=0; return m
    z=(m[...,0]==0)&near&(lum>150)&(sat<60)
    l,n=nd.label(z); k=np.bincount(l.ravel()); k[0]=0; z&=k[l]>25
    for _ in range(2): z|=(m[...,0]==0)&near&nd.binary_dilation(z,iterations=2)&(lum>60)   # 밑창 바깥 선·사이에 남은 점
    z|=nd.binary_fill_holes(z|body)&(m[...,0]==0)&near
    m=m.copy(); m[...,0][z]=SOLE+r; m[...,1][z]=np.clip((205-lum[z])/110,0,1)*255; m[...,2][z]=0; return m
def smooth_edges(m):
    """칸 경계의 선 픽셀이 두 칸에 번갈아 붙어 점선처럼 보이는 것을 고른다"""
    r=m[...,0]; ids=[v for v in np.unique(r) if v]; near=np.zeros(r.shape,bool)
    for v in ids: near|=nd.binary_dilation(r==v,iterations=2)&(r!=v)&(r>0)
    near|=nd.binary_dilation(near,iterations=1); t=near&(m[...,1]>40)&(r>0)&(r<99)
    S=np.stack([cv2.GaussianBlur((r==v).astype('float32'),(0,0),1.6) for v in ids]); best=np.array(ids)[S.argmax(0)]; ok=t&(best<99); m=m.copy(); m[...,0][ok]=best[ok]; return m
def finish(s,m,i):
    """같은 배경·같은 그림자를 굽고, 청바지 칸에 박음질·옅은 구김을 표시한다"""
    A=sil(s,m,i); H=A.shape[0]; F=A.astype('float32')
    S=cv2.GaussianBlur(cv2.warpAffine(F,np.float32([[1,0,5],[0,1,7]]),(H,H)),(0,0),4.5)[...,None]*.17
    b=BG*(1-S)+np.array([92,80,52.])*S; a=cv2.GaussianBlur(F,(0,0),.7)[...,None]; a=np.where((m[...,0:1]>0)&A[...,None],1,a); o=s.astype(float)*a+b*(1-a)
    m=smooth_edges(m); m[...,0][~A]=0
    m=fill_seams(np.clip(np.round(o),0,255),m)
    r=sid(i,'shoeColor'); l0,n0=nd.label(m[...,0]==r); k0=np.bincount(l0.ravel()); k0[0]=0
    stray=(m[...,0]==r)&~nd.binary_dilation(np.isin(l0,np.argsort(k0)[-2:])&(l0>0),iterations=40)
    if stray.any(): m[...,0][stray]=sid(i,'outerColor')   # 신발과 떨어진 신발 칸 조각(무스탕 가장자리 등)은 겉옷 칸으로
    if SOLE_NOW:
        m=mark_sole(np.clip(np.round(o),0,255),m,sid(i,'shoeColor'))
        k=(m[...,0]==SOLE+r); l1,_=nd.label(k|(m[...,0]==r)); k1=np.bincount(l1.ravel()); k1[0]=0
        far=k&~nd.binary_dilation(np.isin(l1,np.argsort(k1)[-2:])&(l1>0),iterations=15); m[...,0][far]=0; m[...,1][far]=0   # 신발에서 떨어진 밑창 조각은 버린다
    return np.clip(np.round(o),0,255).astype('uint8'),m
def fill_seams(s,m):
    """12/22 정오님(선이 우둘투둘): 두 옷 사이 경계선에 칸 없는(0) 점이 섞여 있으면 원래 그림 색(초록·분홍 등)이
    그대로 남아 점선처럼 보인다. 둘레 8칸 중 5칸 이상이 옷 칸이거나 옷 칸에 둘러싸인 0 점은 가장 가까운 칸에 넣고,
    어두우면 선으로 칠한다."""
    r=m[...,0]; z=r==0; k=(r>0).astype('uint8')
    cnt=cv2.filter2D(k,-1,np.ones((3,3),'float32'),borderType=cv2.BORDER_CONSTANT)
    bgl=np.abs(s-BG).max(-1)<=18   # 배경(팔과 몸 사이 빈틈 등)은 그대로
    q=z&~bgl&((cnt>=5)|(nd.binary_fill_holes(r>0)&z))
    if not q.any(): return m
    _,(iy,ix)=nd.distance_transform_edt(z,return_indices=True)
    lum=s@np.array([.2126,.7152,.0722]); m=m.copy()
    near=r[iy,ix]
    m[...,0][q]=near[q]; m[...,1][q]=(np.clip((175-lum[q])/95,0,1)*255).astype('uint8'); m[...,2][q]=0
    return m
def mark_denim(s0,s,m,r):
    lum=s0@np.array([.2126,.7152,.0722]); k=m[...,0]==r; base=np.median(lum[k&(m[...,1]<26)]); inner=~nd.binary_dilation(m[...,0]==0,iterations=2)
    st=k&inner&(lum-base-18>28); e=m[...,2]>=128; sh=(m[...,2]%128*.55).astype('uint8'); m[...,2][k]=(sh+e*128)[k]; m[...,0][st]=200+r; m[...,1][st]=0; return s,m


# 새 그림 id: (만드는 방법, 청바지 여부)
LOOKS={
 'f-shearling-denim':('all-066+snk',1),'f-shortpuffer-denim':('all-054',1),'f-shortpuffer-cotton':('all-045',0),'f-midpuffer-cotton':('all-073+mid',0),'f-longpuffer-cotton':('all-073',0),
 'f-coat-cotton':('all-046+snk',0),'f-coat-slacks':('all-047',0),'f-puffer-cardigan':('all-048',0),'f-quilted-slacks':('all-075+side=all-047',0),'f-coat-dress':('all-076',0),
 'f-suit-longcoat':('all-074',0),'f-suit-coat-pumps':('all-049',0),'f-suit-coat-loafer':('all-050',0),'f-dress-jacket':('f-formal-b',0),
 'm-shortpuffer-hood':('all-018',0),'m-longpuffer-hood':('all-067',0),'m-puffer-cardigan-denim':('all-021+jean',1),'m-puffer-cardigan-cotton':('all-021+snk',0),'m-puffer-cardigan-slacks':('all-021',0),'m-shearling-denim':('all-068',1),
 'm-quilted-denim':('all-077+side=all-019',1),'m-quilted-denim-snk':('all-077+snk+side=all-019',1),'m-coat-denim':('all-019+snk',1),'m-coat-turtleneck':('all-056',0),'m-coat-halfzip':('all-070',0),'m-coat-slacks':('all-020',0),'m-coat-blazer':('all-069',0),'m-coat-vest':('all-078',0),
 'm-suit-coat':('all-022',0),
 # 0차(12/21): 옛 가을 그림을 8~12도 칸에 옮김. 구두는 안쪽을 칠한 승인 그림에서 가져온다
 'm-blouson-knit':('all-002',0),'m-blouson-hood':('all-062',0),
 'm-blazer-slacks':('m-business-a+shoe=all-070',0),'m-blouson-shirt-slacks':('all-003+shoe=all-070',0),
 'f-blouson-knit':('all-059',0),'f-blouson-denim':('all-059+pants=all-025',1),
 'f-blazer-slacks':('f-business-a+shoe=all-047',0),'f-cardigan-skirt':('n07+shoe=f-formal-b',0),   # 12/21 새로 그린 카디건(원래 all-026)
 # 1차(12/21): 새로 그린 6장(assets/dalha-looks/sources). 구두는 안쪽을 칠한 원래 승인 그림의 것을 쓴다
 'm-shortpuffer-wide':('n01',0),'m-coat-wideslacks':('n02+shoe=all-020:0.9:-42:10',0),'m-longcoat-slacks':('n03+shoe=all-020',0),
 'm-coat-muffler':('n04+shoe=all-020',0),'f-coat-muffler':('n05+shoe=all-047',0),'m-shortpuffer-cap':('n06',0),
'm-suit-coat-derby':('all-072',0),'m-suit-longpuffer':('all-071',0),
}
# 12/22 정오님: 옷 모양이 바뀌면 사람 크기도 바뀌어 보인다 → 같은 사람이 갈아입은 것처럼 윗옷 크기를 맞춘다.
# 값 = 그 그림의 윗옷(어깨선~가슴 아래 실루엣)을 기준 그림(남 m-blazer-slacks, 여 f-blazer-slacks)과 가장 잘 겹치게 하는 배율
# (scripts/fit_codi_sizes.py, 겹침 0.85 이상만, 4% 넘게 다른 것만, 0.85~1.15로 자름). 코트가 재킷보다 작게 그려져 있던 것이 대부분.
SIZE={'m-coat-denim':1.13,'m-coat-slacks':1.07,'m-coat-wideslacks':1.07,'m-longcoat-slacks':1.07,'m-coat-muffler':1.07,'m-coat-turtleneck':1.04,
      'f-coat-cotton':1.13,'f-coat-slacks':1.13,'f-coat-muffler':1.13,'f-coat-dress':1.15,'f-suit-coat-pumps':1.10,'f-suit-coat-loafer':1.14,
      'f-cardigan-skirt':1.09,'f-quilted-slacks':0.94}
UPPER=('outerColor','overOuter.color','topColor','tie.body','scarfColor')
def resize_upper(s,m,i,f):
    """윗옷 무리만 어깨선 가운데를 기준으로 f배. 겹치는 바지·신발·가방은 오른쪽·아래로 비켜 놓는다."""
    sl=c.slots(i); g=lambda names:[sid(i,n)+d for n in names if n in sl for d in (0,100,200)]
    H=768; bg=bgcol(s)
    def take(s,m,rids,reach):
        k=np.isin(m[...,0],rids)
        if not k.any(): return (np.full_like(s,np.round(bg).astype('uint8')),np.zeros_like(m)),(s,m)
        near=nd.binary_dilation(k,iterations=reach)&(m[...,0]==0)&(np.abs(s.astype(int)-bg).max(-1)>14)
        sel=k|near; a=(s.copy(),m.copy()); r=(s.copy(),m.copy()); a[0][~sel]=np.round(bg).astype('uint8'); a[1][~sel]=0; r[0][sel]=np.round(bg).astype('uint8'); r[1][sel]=0
        return a,r
    P,rest=take(s,m,g(['bottomColor']),9); S,rest=take(*rest,g(['shoeColor'])+[LIN,INSOLE],34); B,rest=take(*rest,g(['bagColor']),9); Up=rest   # 운동화 밑창(칸 없음)까지 같이 옮긴다
    if 'bottomColor' in sl:   # 윗옷에 가려 있던 바지·치마: 왼쪽 가장자리를 위아래로 잇고, 그 안의 빈 곳을 바지 색으로
        bc=sid(i,'bottomColor'); oth=nd.binary_dilation((m[...,0]>0)&~np.isin(m[...,0],[bc,100+bc,200+bc]),iterations=4); P=fill_left(*P,bc,oth)
        K=np.isin(P[1][...,0],[bc,100+bc]); yk=np.where(K.any(1))[0]
        hm=P[1][...,0]==100+bc
        if hm.any(): bad=hm&(np.arange(768)[:,None]<yk.min()+(yk.max()-yk.min())*.5); P[1][...,0][bad]=bc; K|=bad   # 위쪽에 잘못 붙은 '접힌 밑단' 칸
        holes=nd.binary_fill_holes(K)&~K&(P[1][...,0]==0)&(m[...,0]>0)
        if holes.any() or 'bad' in dir():
            col=np.median(P[0][K&(P[1][...,1]<40)],0).astype('uint8'); fix=holes|(locals().get('bad',np.zeros_like(K)))
            P[0][fix]=col; P[1][...,0][fix]=bc; P[1][...,1][holes]=0; P[1][...,2][holes]=40
    codes=g(UPPER); U=np.isin(Up[1][...,0],codes); w=U.sum(1); ya=int(np.argmax(w>=.6*w.max())); ys,xs=np.where(U)
    cx=float(np.median(xs[(ys>ya)&(ys<ya+150)]))
    def mv(part,M,interp=cv2.INTER_LANCZOS4):
        a=cv2.warpAffine(part[0],M,(H,H),flags=interp,borderValue=tuple(int(v) for v in bg))
        b=np.dstack([cv2.warpAffine(part[1][...,k],M,(H,H),flags=cv2.INTER_NEAREST,borderValue=0) for k in range(3)])
        return a,b
    up=mv(Up,np.float32([[f,0,cx-cx*f],[0,f,ya-ya*f]]))
    taken=nd.binary_dilation(up[1][...,0]>0,iterations=10)
    out=(np.full_like(s,np.round(bg).astype('uint8')),np.zeros_like(m)); out=over(out,up)
    for part,moves in ((P,[(dx,0) for dx in range(0,161,4)]),(S,[(dx,dy) for dy in range(0,121,6) for dx in (0,-20,-40,20)]),(B,[(dx,dy) for dx in range(0,121,6) for dy in (0,30,60)])):
        k=part[1][...,0]>0
        if not k.any(): continue
        best=None
        for dx,dy in moves:
            ys,xs=np.where(k); 
            if xs.min()+dx<4 or xs.max()+dx>H-4 or ys.max()+dy>H-4: continue
            hit=int(np.roll(np.roll(k,dy,0),dx,1)[taken].sum())
            if best is None or hit<best[0]: best=(hit,dx,dy)
            if hit==0: break
        dx,dy=best[1],best[2]
        moved=mv(part,np.float32([[1,0,dx],[0,1,dy]]),cv2.INTER_NEAREST); out=over(out,moved)
        taken|=nd.binary_dilation(moved[1][...,0]>0,iterations=10)
    return out
def main(only=None):
    """only: 만들 그림 id 목록. 없으면 전부. 일부만 만들 때 looks.json 의 다른 줄은 그대로 둔다."""
    global SNK_NOW,SOLE_NOW
    OUT.mkdir(exist_ok=True); old={}
    if only and (OUT/'looks.json').exists(): old={x['id']:x for x in json.loads((OUT/'looks.json').read_text())}
    reg=[]
    for k,(v,dn) in LOOKS.items():
        i=v.split('+')[0]
        if only and k not in only:
            if k in old: reg.append(old[k])
            continue
        SNK_NOW='snk' in v.split('+')[1:]
        ops=v.split('+')[1:]; shape=(c.cat.get(i) or c.new.get(i) or {}).get('shape',{})
        SOLE_NOW=SNK_NOW or 'jean' in ops or i=='all-056' or ('운동화' in str(shape.get('shoe')) and not any(o.startswith('shoe=') for o in ops))
        s,m=build(v); s,m=s.copy(),m.copy()
        if k in SIZE: s,m=resize_upper(s,m,i,SIZE[k])
        s1,m1=finish(s,m,i)
        if dn: s1,m1=mark_denim(s,s1,m1,sid(i,'bottomColor'))
        Image.fromarray(s1).save(OUT/f'{k}.webp',quality=92,method=6); Image.fromarray(m1).save(OUT/f'{k}-layers.png')
        reg.append(dict(id=k,source=v,slots=[KEY[q] for q in c.slots(i)]))
    (OUT/'looks.json').write_text(json.dumps(reg,ensure_ascii=False,indent=1)+'\n')
KEY={'scarfColor':'scarf','capColor':'cap','capCrown':'cap_crown','outerColor':'outer','topColor':'top','bottomColor':'bottom','shoeColor':'shoes','bagColor':'bag','overOuter.color':'over','tie.body':'tie'}
if __name__=='__main__':
    import sys; main(sys.argv[1:] or None)
