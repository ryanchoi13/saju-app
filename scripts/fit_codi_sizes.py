import json,sys,numpy as np,cv2
from PIL import Image,ImageDraw
sys.path.insert(0,'.')
from fashion_v2.look_catalog import OUTFITS
D='assets/dalha-looks/'
reg={e['id']:e for e in json.load(open(D+'looks.json'))}
g={o['drawing']:o['gender'] for o in OUTFITS}
def grp(sl,names):
    out=[]
    for n in names:
        if n in sl: k=sl.index(n)+1; out+=[k,100+k,200+k]
    return out
def upper(i):
    sl=reg[i]['slots']; m=np.asarray(Image.open(D+i+'-layers.png'))[...,0]
    U=np.isin(m,grp(sl,('outer','over','suit','top','tie','scarf'))).astype('uint8')
    n,l,st,_=cv2.connectedComponentsWithStats(U); k=1+np.argmax(st[1:,4]); U=(l==k).astype('uint8')
    ys,xs=np.where(U); w=np.array([U[y].sum() for y in range(768)])
    mx=w.max(); ya=int(np.argmax(w>=0.6*mx)); cx=float(np.median(xs[(ys>ya)&(ys<ya+150)]))
    return U,ya,cx
WIN=(-30,190)
def crop(U,ya,cx,s):
    # 기준점(어깨선 근처, 가운데)을 원점으로 s배 키운 창
    M=np.float32([[s,0,300-cx*s],[0,s,60-ya*s]])
    return cv2.warpAffine(U,M,(600,60+WIN[1]+10),flags=cv2.INTER_NEAREST)
def fit(i,ref):
    U,ya,cx=upper(i); R=crop(*ref,1.0)
    best=None
    for s in np.arange(0.75,1.30,0.01):
        C=crop(U,ya,cx,s)
        for dx in range(-12,13,3):
            Cs=np.roll(C,dx,axis=1); inter=(Cs&R).sum(); uni=(Cs|R).sum(); iou=inter/uni
            if best is None or iou>best[0]: best=(iou,s,dx)
    return best
if __name__=='__main__':
    out={}
    for gen,refid in (('male','m-blazer-slacks'),('female','f-blazer-slacks')):
        ref=upper(refid)
        for i in reg:
            if g.get(i)!=gen: continue
            iou,s,dx=fit(i,ref); out[i]=dict(g=gen,iou=round(float(iou),3),scale=round(float(s),2))
            print(gen[0],i,out[i])
    json.dump(out,open('/tmp/claude-0/fit.json','w'))
