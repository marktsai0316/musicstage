# 重新合成獨唱句,檢查音準
import re,numpy as np
src=open('audio.py',encoding='utf8').read().split('# ---------- 時間軸')[0]; exec(src)
for id in SONGS:
    S=SONGS[id]; b=60/S['bpm']; err=[]
    for w,tx,ns,c in S['lines']:
        w=w.split('+')[0]; q=.3; nn=[]
        for ch,tok in zip(tx,ns.split()):
            m,l=note(tok,S['key']); nn.append((q,l*b,m-(12 if w=='gd' else 0),HOMO.get(ch,ch))); q+=l*b
        y=sing(w,nn,q+.3); f,t=pw.harvest(y,SR,f0_floor=70,f0_ceil=700)
        for s,d,m,ch in nn:
            g=f[(t>s+.12)&(t<s+d*.75)]; v=g[g>0]
            if len(v)<.5*max(1,len(g)): print('弱音',id,ch,len(v),len(g)); continue
            err.append(12*np.log2(np.median(v)/hz(m)))
    e=np.array(err); print(id,'音數',len(e),'平均偏差(半音)',round(np.abs(e).mean(),3),'最大',round(np.abs(e).max(),2))
