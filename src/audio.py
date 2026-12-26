import numpy as np, soundfile as sf, json, pyworld as pw, os
from scipy.signal import butter, sosfilt, fftconvolve, sosfiltfilt
from play import *
SINGV={'an':'HsiaoChe','mi':'HsiaoChe','gd':'YunJheNe','xm':'HsiaoYuN'}
SR=48000; rng=np.random.default_rng(7)
hz=lambda m:440*2**((m-69)/12)
def filt(x,kind,f,o=2): return sosfilt(butter(o,f,kind,fs=SR,output='sos'),x)
def load(p):
    x,_=sf.read(p,dtype='float64')
    a=np.abs(x); i=np.where(a>0.012)[0]
    return x[max(0,i[0]-900):i[-1]+2400] if len(i) else x
def rms(x):
    a=np.abs(x); m=a>a.max()*.05
    return np.sqrt(np.mean(x[m]**2))+1e-9
# ---------- 樂器 ----------
_pc={}
def piano(m,dur,vel=.5):
    key=(m,round(dur,2))
    if key not in _pc:
        n=int((dur+1.6)*SR); t=np.arange(n)/SR; f=hz(m); y=np.zeros(n)
        for h in range(1,11):
            fh=f*h*np.sqrt(1+.0004*h*h)
            if fh>9000: break
            for d in (-.3,.35):
                y+=np.sin(2*np.pi*(fh+d*.6)*t+h)*np.exp(-t*(.9+.42*h)*(f/260)**.5)/(h**1.55)
        y+=filt(rng.standard_normal(n),'low',900)*np.exp(-t*90)*.25
        rel=np.clip((dur+1.6-t)/1.5,0,1)**2; y*=rel*np.clip(t/.004,0,1)
        _pc[key]=y/np.abs(y).max()
    return _pc[key]*vel
def pad(m,dur,vel=.3,cut=1400,att=.7):
    n=int((dur+1.2)*SR); t=np.arange(n)/SR; y=np.zeros(n)
    for d in (-.09,-.03,.04,.1):
        f=hz(m+d); ph=2*np.pi*f*t+rng.random()*6+.4*np.sin(2*np.pi*4.9*t+rng.random()*6)
        for h in range(1,9):
            if f*h<6000: y+=np.sin(h*ph)/h**1.3
    env=np.clip(t/att,0,1)*np.clip((dur+1.2-t)/1.2,0,1)
    return filt(y,'low',cut)*env*vel/6
def bell(m,dur,vel=.3):
    n=int(2.2*SR); t=np.arange(n)/SR; f=hz(m)
    return (np.sin(2*np.pi*f*t)*np.exp(-t*2.4)+.4*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*6)+.2*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*12))*vel*np.clip(t/.002,0,1)
def bass(m,dur,vel=.4):
    n=int((dur+.3)*SR); t=np.arange(n)/SR; f=hz(m)
    return (np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t)+.12*np.sin(6*np.pi*f*t))*np.exp(-t*.9)*np.clip(t/.01,0,1)*np.clip((dur+.3-t)/.3,0,1)*vel
CH={'C':(0,4,7),'Am':(9,12,16),'F':(5,9,12),'G':(7,11,14),'Dm':(2,5,9),'E':(4,8,11),'Em':(4,7,11)}
DEG={'1':0,'2':2,'3':4,'4':5,'5':7,'6':9,'7':11}
def note(tok,key):
    d,b=tok.split(':'); return key+DEG[d[0]]+12*d.count("'")-12*d.count(','),float(b)
# ---------- 歌聲 (WORLD) ----------
_an={}
def analyse(ab,ch):
    k=(ab,ch)
    if k not in _an:
        x=load(f'tts/syl_{ab}_{ord(ch):x}.wav'); x=x/np.abs(x).max()*.8
        f0,t=pw.harvest(x,SR,f0_floor=70,f0_ceil=600); f0=pw.stonemask(x,f0,t,SR)
        sp=pw.cheaptrick(x,f0,t,SR); ap=pw.d4c(x,f0,t,SR)
        e=np.sqrt(sp.sum(1)); v=(f0>0)&(e>e.max()*.08); idx=np.where(v)[0]
        runs=np.split(idx,np.where(np.diff(idx)>4)[0]+1); r=max(runs,key=len)
        _an[k]=(sp,ap,e,r[0],r[-1])
    return _an[k]
FP=.005
def sing(who,notes,total,shift=0,harm=False):
    """notes: [(開始秒,長度秒,midi,字)] -> 單聲道音軌"""
    ab=SINGV[who]; N=int(total/FP); nb=1025
    F0=np.zeros(N); SP=np.full((N,nb),1e-12); AP=np.ones((N,nb))
    warp={'an':1.0,'mi':.95,'gd':1.0,'xm':1.09}[who]
    gi=np.clip(np.arange(nb)/warp,0,nb-1)
    prev=None
    for j,(s,d,m,ch) in enumerate(notes):
        sp,ap,e,v0,v1=analyse(ab,ch); m=m+shift
        L=max(v1-v0,8); on=int(s/FP)
        nxt=notes[j+1][0] if j+1<len(notes) else 1e9
        gap=nxt-(s+d); leg=gap<.05
        nextpre=0
        if leg:
            _,_,_,b0,_=analyse(ab,notes[j+1][3]); nextpre=min(b0,28)
        nf=int(d/FP)-(nextpre if leg else 0); nf=max(nf,12)
        pre=min(v0,28); emax=e[v0:v1+1].max()
        def put(fr,src,g,f):
            if not 0<=fr<N: return
            i=int(np.clip(src,0,len(sp)-1)); a=sp[i][gi.astype(int)]; b=ap[i][gi.astype(int)]
            SP[fr]=a*g*g+1e-12; AP[fr]=b; F0[fr]=f
        for i in range(pre): put(on-pre+i,v0-pre+i,.8*min(1,(i+1)/4)/emax,0)
        for i in range(nf):
            u=i/nf; att=min(18,.3*L)
            if i<att: src=v0+i
            else:
                w=(i-att)/max(1,nf-att)
                src=v0+att+(L-att)*np.interp(w,[0,.72,1],[0,.38,.88])
            src=min(src,v0+L*.92)
            tt=i*FP
            f=m
            if prev is not None and tt<.09: f=prev+(m-prev)*(.5-.5*np.cos(np.pi*tt/.09))
            elif prev is None and tt<.12: f=m-.7*(1-tt/.12)
            f+=.32*np.clip((tt-.35)/.4,0,1)*np.sin(2*np.pi*5.4*tt)+.05*np.sin(2*np.pi*1.7*(s+tt))
            amp=min(1,.45+tt/.07)*(1-.18*u)
            if not leg: amp*=np.clip((nf-i)*FP/.22,0,1)
            else: amp*=np.clip((nf-i)*FP/.02,.55,1)
            es=max(e[int(min(src,len(e)-1))],emax*.12)
            put(on+i,src,amp/es,hz(f))
        prev=m if leg else None
    y=pw.synthesize(F0,np.ascontiguousarray(SP),np.ascontiguousarray(np.clip(AP,0,1)),SR,FP*1000)
    y=filt(y,'high',120 if who!='gd' else 80); 
    y=y+.35*filt(filt(y,'high',2500),'low',7000)
    return y/(rms(y))*.1
# ---------- 音效 ----------
def applause(d):
    n=int(d*SR); y=np.zeros(n+4000); t=np.arange(1400)/SR
    for _ in range(int(d*420)):
        i=rng.integers(0,n); c=rng.standard_normal(1400)*np.exp(-t*rng.uniform(150,420))
        y[i:i+1400]+=c*rng.uniform(.1,1)
    y=filt(filt(y,'high',500),'low',5200)[:n]; tt=np.arange(n)/SR
    return y/np.abs(y).max()*np.clip(tt/1.,0,1)*np.clip((d-tt)/2.6,0,1)*.5
def sfx(name):
    t=np.arange(int(1.6*SR))/SR; r=rng.standard_normal(len(t))
    if name=='click': return (filt(r,'high',1800)*np.exp(-t*260)+.6*np.sin(2*np.pi*320*t)*np.exp(-t*120))*.28
    if name=='door':
        y=filt(r,'low',240)*np.exp(-np.abs(t-.85)*22)*2.4*(t>.84)
        y+=.05*np.sin(2*np.pi*(330+60*np.sin(6*t))*t)*np.clip(t/.2,0,1)*np.clip((.8-t)/.3,0,1)*(np.sin(2*np.pi*31*t)>.3)
        return filt(y,'low',2500)*.7+(filt(r,'high',2000)*np.exp(-t*200))*.15
    if name=='knock':
        y=np.zeros(len(t))
        for s in (.1,.36,.62):
            u=np.clip(t-s,0,None); y+=(t>=s)*(np.sin(2*np.pi*190*u)+.6*np.sin(2*np.pi*410*u)+.25*r)*np.exp(-u*48)
        return y*.4
    if name=='phone':
        t=np.arange(int(2.8*SR))/SR; y=np.zeros(len(t))
        for b in (0,1.35):
            for i,m in enumerate((76,79,83,79,76,79)):
                s=b+i*.13; k=int(s*SR); q=bell(m,1,.22)[:len(t)-k]; y[k:k+len(q)]+=q
        return y
    if name=='shimmer':
        y=np.zeros(int(4*SR))
        for i,m in enumerate((69,76,81,83,88,93)):
            k=int(i*.14*SR); q=bell(m,1,.14); y[k:k+len(q)]+=q
        return y
# ---------- 時間軸 ----------
says=[]; songs=[]; cues=[]; acts=[]; fx=[]; t=0.; k=0
for e in EVENTS:
    if e[0]=='gap': t+=e[1]
    elif e[0]=='cue': cues.append((t,e[1]))
    elif e[0]=='act': acts.append((t,e[1],e[2])); cues.append((t,'act'))
    elif e[0]=='sfx': fx.append((t,e[1]))
    elif e[0]=='say':
        x=load(f'tts/say{k:03d}.wav'); d=len(x)/SR; k+=1
        says.append(dict(t=t,d=d,who=e[1],text=e[2],kind=e[3],x=x)); t+=d
    elif e[0]=='song':
        S=SONGS[e[1]]; b=60/S['bpm']; T=t+S['intro']*S['bar']*b; L=[]; bt=0
        for w,tx,ns,cs in S['lines']:
            q=0; nn=[]
            for ch,tok in zip(tx,ns.split()):
                m,l=note(tok,S['key']); nn.append((T+(bt+q)*b,l*b,m,ch)); q+=l
            L.append(dict(who=w,text=tx,notes=nn,t=nn[0][0],e=nn[-1][0]+nn[-1][1],chords=cs.split(),bt=bt))
            bt+=len(cs.split())*S['bar']
        end=T+bt*b+S['outro']*S['bar']*b
        songs.append(dict(id=e[1],title=S['title'],t=t,e=end,T=T,b=b,lines=L,**{q:S[q] for q in('key','bar','intro','outro')})); t=end
TOTAL=t+1.0; N=int(TOTAL*SR)+SR*6
dry=np.zeros((N,2)); wet=np.zeros((N,2)); vox=np.zeros((N,2)); vwet=np.zeros((N,2)); mus=np.zeros((N,2)); mwet=np.zeros((N,2))
def add(bus,x,t,pan=0.,g=1.):
    i=int(t*SR); x=x[:N-i]; a=(pan+1)*np.pi/4
    bus[i:i+len(x),0]+=x*np.cos(a)*g*1.414; bus[i:i+len(x),1]+=x*np.sin(a)*g*1.414
PAN={'an':-.08,'mi':.3,'gd':.12,'xm':.3}
env={w:np.zeros(int(TOTAL*24)+48) for w in NAMES}
def mark(who,x,t,scale=1.):
    h=SR//24
    for i in range(len(x)//h):
        f=int(t*24)+i
        if f<len(env[who]): env[who][f]=max(env[who][f],min(1,np.sqrt(np.mean(x[i*h:i*h+h]**2))*scale))
for s in says:
    x=s['x']/rms(s['x'])*.105
    if s['kind']=='d': mark(s['who'],x,s['t'],7)
    if s['kind']=='m': add(vox,x,s['t'],0,.95); add(vwet,x,s['t'],0,.42)
    elif s['who']=='gd':
        p=filt(filt(x,'high',380,3),'low',3300,3); p=np.tanh(p*5)/5; add(vox,p,s['t'],.12,1.25); add(vwet,p,s['t'],.1,.05)
    elif s['who']=='mi': add(vox,x,s['t'],.25,.95); add(vwet,x,s['t'],-.2,.6)
    else: add(vox,x,s['t'],PAN[s['who']]); add(vwet,x,s['t'],PAN[s['who']],.16)
def ctone(m,ch,key,up=False):
    c={(key+x)%12 for x in CH[ch]}
    for d in range(3,10):
        if (m-d)%12 in c: return m-d
    return m-4
for S in songs:
    b,bar,key=S['b'],S['bar'],S['key']; t0=S['t']
    parts={}
    for L in S['lines']:
        ws=L['who'].split('+')
        for w in ws:
            nn=[]
            for (ts,d,m,ch) in L['notes']:
                mm=m
                if w=='gd': mm=m-12
                if w=='mi' and len(ws)>1:
                    ci=min(int(((ts-S['T'])/b-L['bt'])/bar+1e-6),len(L['chords'])-1); mm=ctone(m,L['chords'][ci],key)
                nn.append((ts-t0,d,mm,HOMO.get(ch,ch)))
            parts.setdefault(w,[]).append((nn,len(ws)))
    for w,ls in parts.items():
        for nn,c in ls:
            st=nn[0][0]-.3; q=[(a-st,d,m,ch) for a,d,m,ch in nn]
            y=sing(w,q,q[-1][0]+q[-1][1]+.4)
            g={1:1.0,2:.82,4:.62}[c]*(.72 if (w=='mi' and c>1) else 1)*(.85 if w=='xm' and c>1 else 1)
            pan=PAN[w] if c==1 else {'an':-.05,'mi':.35,'gd':-.35,'xm':.2}[w]
            add(vox,y,t0+st,pan,g); add(vwet,y,t0+st,-pan,g*.34); mark(w,y,t0+st,8)
    # 伴奏
    seq=[c for L in S['lines'] for c in L['chords']]; first,last=S['lines'][0]['chords'],seq[-1]
    n0=S['intro']; seq=(first*4)[:n0]+seq+[last]*S['outro']; nb=len(seq)
    for i,c in enumerate(seq):
        tb=t0+i*bar*b; ch=[key+x for x in CH[c]]; p=max(0,i-n0)/max(1,nb-n0); lift=.55+.6*min(1,p*1.6) if n0<=i else .55
        out=i>=nb-S['outro']; end=i==nb-1
        root=ch[0]-24 if ch[0]-24>=36 else ch[0]-12
        while root>48: root-=12
        tones=[x-12 if x>key+9 else x for x in ch]; tones.sort()
        if end:
            for j,x in enumerate([root,root+12]+tones+[tones[0]+12]): add(mus,piano(x,bar*b,.17),tb+j*.07,-.2+.08*j)
        elif bar==4:
            pat=[0,1,2,1,3,2,1,2]; tt=tones+[tones[0]+12]
            for j in range(8): add(mus,piano(tt[pat[j]],b,.15*(1.15 if j%4==0 else .85)*(.8+.3*lift)),tb+j*b/2+rng.normal(0,.004),-.25+.1*pat[j])
            add(mus,piano(root,2*b,.2),tb,-.2)
        else:
            add(mus,piano(root,2*b,.22),tb,-.25)
            for j in (1,2):
                for x in tones: add(mus,piano(x,.7*b,.1*(1 if j==1 else .8)),tb+j*b+rng.normal(0,.004),.1)
            if i%2==1 or i<n0: add(mus,bell(tones[(i//2)%3]+24,1,.045),tb+b*1.5,.45)
        if i>=n0-1:
            add(mus,bass(root,bar*b*.95,.13*lift),tb,0)
            for j,x in enumerate(tones): add(mwet,pad(x,bar*b,.10*lift),tb-.15,(-.6,0,.6)[j]); add(mus,pad(x,bar*b,.07*lift),tb-.15,(-.6,0,.6)[j])
            if p>.45: add(mwet,pad(tones[-1]+12,bar*b,.06*lift,2600),tb-.1,.4)
    # 前奏旋律
    b0=0
    for (ts,d,m,ch) in S['lines'][-1 if S['id']=='s3' else 0]['notes']:
        tt=t0+(ts-S['lines'][-1 if S['id']=='s3' else 0]['t'])
        add(mus,bell(m+12,1,.085) if S['id']!='s1' else piano(m+12,d,.16),tt,.2)
    S['env']=None
# 對白襯底音樂
def under(a,bend,seq,key,step,vel=1.,tw=True):
    i=0; tt=a
    while tt<bend-1:
        ch=[key+x for x in CH[seq[i%len(seq)]]]; d=min(step,bend-tt)
        for j,x in enumerate(ch): add(mwet,pad(x-12,d,.085*vel,800,1.6),tt,(-.6,0,.6)[j])
        for j,(q,x) in enumerate(((0,ch[0]-12),(.25,ch[1]),(.45,ch[2]),(.7,ch[1]+12))):
            if tt+q*step<bend-1: add(mus,piano(x,step*.5,.085*vel),tt+q*step,-.3+.2*j); add(mwet,piano(x,step*.5,.05*vel),tt+q*step,.2)
        if tw and i%2: add(mwet,bell(ch[2]+12,1,.03*vel),tt+step*.85,.5)
        tt+=step; i+=1
cu=lambda n:[c[0] for c in cues if c[1]==n][0]
s1,s2,s3=songs
under(0.6,cu('stage')-.3,['C','F'],60,2.9,1.7)
under(cu('stage_dark'),acts[0][0]+3,['Am','F','Dm','E'],60,5.2)
under(cu('lamp'),cu('sit')+.5,['Am','F'],60,4.6,.9)
under(cu('mirror')+1,s2['t']-.6,['Am','Em','F','E'],62,5.4,1.05)
under(cu('xm_in')+1.5,cu('xm_out')+13,['C','Am','F','G'],65,4.2,1.0)
under(cu('callback'),s3['t']-.4,['F','C','Dm','G'],60,4.8,1.)
under(s3['e']+.3,cu('lampoff')+3,['F','C'],60,5,.8)
# 謝幕:藍色窗簾主題
b=60/104; tt=cu('bows')+1.2
i=0
while tt+3*b<TOTAL-2.2:
    prog=['C','Am','F','C','C','F','G','G','C','Am','F','C','Dm','G','C','C']; c=prog[i%16]; ch=sorted(key-12 if key>69 else key for key in [60+x for x in CH[c]])
    add(mus,piano(ch[0]-12,2*b,.25),tt,-.2)
    for j in(1,2):
        for x in ch: add(mus,piano(x,.7*b,.12),tt+j*b,.1)
    for j,x in enumerate(ch): add(mwet,pad(x,3*b,.12),tt-.1,(-.6,0,.6)[j])
    tt+=3*b; i+=1
mel=[n for L in SONGS['s2']['lines'][:4] for n in [L]]
tm=cu('bows')+1.2
for li,L in enumerate(mel):
    q=0
    for tok in L[2].split():
        m,l=note(tok,60); w=tm+(li*12+q)*b
        if w<tt-.1: add(mus,piano(m+12,l*b,.24),w,.15); add(mus,bell(m+12,1,.07),w,.3)
        q+=l
add(mus,piano(48,3,.25),tt,-.2)
for j,x in enumerate((60,64,67,72)): add(mus,piano(x,3,.2),tt+.08*j,0)
# 音效、環境
for tt,n in fx:
    x=applause(7 if tt<30 else 11) if n=='applause' else sfx(n); g=.55 if n=='applause' else .8
    if n=='applause': add(dry,x,tt,-.4,g); add(dry,np.roll(x,2100),tt,.4,g); add(vwet,x,tt,0,.25)
    else: add(dry,x,tt,.25 if n in('knock','door') else 0,g); add(vwet,x,tt,.2,g*.25)
def amb(a,z):
    n=int((z-a)*SR); tt=np.arange(n)/SR; x=filt(filt(rng.standard_normal(n),'low',420),'high',60)*(1+.4*np.sin(tt*.35))
    add(dry,x*np.clip(tt/2,0,1)*np.clip((z-a-tt)/2,0,1),a,0,.02)
amb(cu('enter'),cu('bows'))
def ir(d,cut):
    n=int(d*SR); tt=np.arange(n)/SR; r=np.stack([filt(rng.standard_normal(n),'low',cut) for _ in(0,1)],1)
    r*=np.exp(-tt*6.5/d)[:,None]*np.clip(tt/.012,0,1)[:,None]; return r/np.sqrt((r**2).sum(0))
def rev(x,r): return np.stack([fftconvolve(x[:,c],r[:,c])[:N] for c in(0,1)],1)
hall=ir(2.6,5000)
music=mus+rev(mwet+mus*.28,hall)
voice=vox+rev(vwet,hall)*.75
# 閃避
e=np.abs(vox).sum(1); e=sosfiltfilt(butter(1,3,fs=SR,output='sos'),e); duck=1-.32*np.clip(e/.09,0,1)
def loud(x): 
    m=np.abs(x).sum(1)>.02; return np.sqrt(np.mean(x[m]**2))
music*=.055/loud(music); 
mix=voice*.9+music*duck[:,None]*1.0+dry*.7
mix=mix[:int(TOTAL*SR)]
mix[-int(1.5*SR):]*=np.linspace(1,0,int(1.5*SR))[:,None]
pk=np.percentile(np.abs(mix),99.95); mix=np.tanh(mix/pk*.8)*.95
sf.write('mix.wav',mix,SR,subtype='PCM_16')
for s in says: s.pop('x')
json.dump(dict(total=TOTAL,says=says,songs=songs,cues=cues,acts=acts,env={w:[round(float(v),3) for v in a] for w,a in env.items()}),open('timeline.json','w',encoding='utf8'),ensure_ascii=False)
print('TOTAL',TOTAL,[(s['id'],round(s['t'],1),round(s['e'],1)) for s in songs]); print([(round(a,1),b) for a,b in cues])
print('voice/music loud',loud(voice),loud(music))
