import sys,json,io,numpy as np
from PIL import Image
def gray(im):
    a=np.asarray(im.convert('RGB'),dtype=np.float64)
    return 0.299*a[...,0]+0.587*a[...,1]+0.114*a[...,2]
def boxgrid(g,W,H):
    h,w=g.shape;out=np.zeros((H,W))
    for y in range(H):
        y0=y*h//H;y1=max(y0+1,(y+1)*h//H)
        for x in range(W):
            x0=x*w//W;x1=max(x0+1,(x+1)*w//W)
            out[y,x]=g[y0:y1,x0:x1].mean()
    return out
def dhash(im):
    g=boxgrid(gray(im),9,8)
    bits=(g[:,1:]>g[:,:-1]).flatten()
    return ''.join('%x'%int(''.join('1' if b else '0' for b in bits[i:i+4]),2) for i in range(0,64,4))
def as_upload(im):  # what report.html sends/sees: max side 1024, JPEG q85
    s=min(1,1024/max(im.size));im=im.convert('RGB')
    if s<1: im=im.resize((round(im.width*s),round(im.height*s)),Image.BILINEAR)
    b=io.BytesIO();im.save(b,'JPEG',quality=85);return Image.open(io.BytesIO(b.getvalue()))
def sig(im, N=16, C=4):
    im=im.convert('RGB');a=np.asarray(im,dtype=np.float64)
    g=0.299*a[...,0]+0.587*a[...,1]+0.114*a[...,2]
    b=boxgrid(g,N+1,N);bits=(b[:,1:]>b[:,:-1]).flatten()
    col=np.concatenate([boxgrid(a[...,c],C,C).flatten() for c in range(3)])
    return np.packbits(bits),np.round(col).astype(int)
def trim(im, tol=12):
    a=np.asarray(im.convert('RGB'),dtype=np.int16);g=a.mean(2)
    def edge(v,ref): return np.abs(v-ref).max()<tol
    t,b,l,r=0,g.shape[0],0,g.shape[1]
    ref=g[0,0]
    while t<b-8 and edge(g[t,l:r],ref): t+=1
    ref=g[b-1,0]
    while b>t+8 and edge(g[b-1,l:r],ref): b-=1
    ref=g[t,0]
    while l<r-8 and edge(g[t:b,l],ref): l+=1
    ref=g[t,r-1]
    while r>l+8 and edge(g[t:b,r-1],ref): r-=1
    return im.convert('RGB').crop((l,t,r,b))
