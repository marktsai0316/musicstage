import skia, json, math, sys, subprocess, numpy as np, os
from bisect import bisect_right
W,H,FPS=1920,1080,24
D=json.load(open('timeline.json',encoding='utf8')); ENV=D['env']; CUES=D['cues']; TOTAL=D['total']
def C(h,a=1.): return skia.Color(int(h[1:3],16),int(h[3:5],16),int(h[5:7],16),int(max(0,min(1,a))*255))
def P(h,a=1.,w=0,cap=True,blur=0,shader=None,mode=None):
    p=skia.Paint(AntiAlias=True,Color=C(h,a))
    if w: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeJoin(skia.Paint.kRound_Join)
    if w and cap: p.setStrokeCap(skia.Paint.kRound_Cap)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,blur))
    if shader: p.setShader(shader)
    if mode: p.setBlendMode(mode)
    return p
def lin(x0,y0,x1,y1,cs,ps=None): return skia.GradientShader.MakeLinear([skia.Point(x0,y0),skia.Point(x1,y1)],cs,ps)
def rad(x,y,r,cs,ps=None): return skia.GradientShader.MakeRadial(skia.Point(x,y),r,cs,ps)
SCR=skia.BlendMode.kScreen; MUL=skia.BlendMode.kMultiply
fm=skia.FontMgr()
SERIF=skia.Typeface.MakeFromFile('C:/Windows/Fonts/kaiu.ttf'); SANS=skia.Typeface.MakeFromFile('C:/Windows/Fonts/msjhbd.ttc')
def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def path(*pts):
    p=skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]:
        if len(q)==2: p.lineTo(*q)
        elif len(q)==4: p.quadTo(*q)
        else: p.cubicTo(*q)
    return p
def text(c,s,x,y,size,col,a=1.,face=SERIF,align=.5,sp=0,shadow=True):
    f=skia.Font(face,size); f.setEdging(skia.Font.Edging.kAntiAlias)
    ws=[f.measureText(ch)+sp for ch in s]; w=sum(ws)-sp; x-=w*align
    for ch,cw in zip(s,ws):
        if shadow: c.drawString(ch,x+2,y+3,f,P('#000000',a*.7,blur=4))
        c.drawString(ch,x,y,f,P(col,a)); x+=cw
    return w
cue=lambda n:[t for t,k in CUES if k==n][0]
T={k:cue(k) for k in ('stage','stage_dark','enter','lamp','sit','call','hang','song1','mirror','song2','knock','xm_in','xm_out','callback','unpack','song3','lampoff','bows','credits')}
ACTS=D['acts']
# ---- 人物 ----
def face(c,look,mouth,blink,mood,makeup,child=False,man=False):
    """頭部中心 (0,0) 半徑約 50"""
    ex=20; lx=look*7
    for s in(-1,1):
        x=s*ex+lx
        if blink: c.drawPath(path((x-9,4),(x,10,x+9,4)),P('#3a2430',1,3))
        else:
            c.drawOval(skia.Rect.MakeLTRB(x-8,-6,x+8,12),P('#fffaf2')); r=6.2 if not child else 7
            c.drawCircle(x+look*2.5,3,r,P('#3b2632')); c.drawCircle(x+look*2.5+2,0,2.1,P('#ffffff'))
            c.drawPath(path((x-10,-1),(x,-12,x+10,-1)),P('#2b1a24',1,4.5 if makeup else 2.8))
            if makeup: c.drawLine(x+s*9,-2,x+s*15,-8,P('#2b1a24',1,3.5)); c.drawPath(path((x-9,-8),(x,-17,x+10,-8)),P('#b0508a',.55,5))
        by=-20-(3 if mood=='happy' else 0); d={'sad':4,'stern':-5}.get(mood,0)*s
        c.drawPath(path((x-9,by-d),(x,by-4,x+9,by+d)),P('#3a2430',.9,3.4 if not man else 5))
        c.drawCircle(x+s*7,18,9,P('#e8637a',.42 if makeup else .2 if not child else .35,blur=5))
    c.drawPath(path((lx*1.3-1,10),(lx*1.3+3,16),(lx*1.3-2,18)),P('#b9785f',.8,2.2))
    lip='#c2203e' if makeup else '#b8584f'; m=max(0,mouth); mx=lx*1.1; my=30
    if m>.12:
        w=9+4*(1-m); h=4+14*m
        c.drawOval(skia.Rect.MakeLTRB(mx-w,my-h*.4,mx+w,my+h*.6),P('#5a1420')); c.drawOval(skia.Rect.MakeLTRB(mx-w,my-h*.4,mx+w,my+h*.6),P(lip,1,3.2))
    else:
        k={'happy':8,'sad':-3,'stern':0}.get(mood,3); c.drawPath(path((mx-10,my),(mx,my+k,mx+10,my)),P(lip,1,3.6 if makeup else 3))
def limb(c,pts,col,w):
    p=skia.Path(); p.moveTo(*pts[0]); p.quadTo(*pts[1],*pts[2]); c.drawPath(p,P(col,1,w))
SKIN='#f3cdb2'
def woman(c,x,y,s,t,outfit='gown',look=0,mouth=0,mood='',pose='stand',flip=False,phone=False,sway=0,alpha=1):
    """y = 腳底;身高約 430*s"""
    c.save(); c.translate(x,y); c.scale(-s if flip else s,s)
    if alpha<1: c.saveLayerAlpha(None,int(alpha*255))
    br=math.sin(t*1.7)*2; sw=sway*math.sin(t*1.5)*6; gown=outfit=='gown'
    blink=(t*.31+x*.01)%1<.035
    sit=pose=='sit'; dy=95 if sit else 0
    c.translate(sw*.4,0)
    main='#a81f3c' if gown else '#7f9fc4'; dark='#6d1029' if gown else '#5b7aa1'
    if not sit: c.drawOval(skia.Rect.MakeLTRB(-90,-10,90,14),P('#000000',.35,blur=10))
    # 腿 / 裙
    if gown:
        p=path((-34,-255),(-60,-120,-118-sw,0),(0,16,118-sw,0),(60,-120,34,-255)); p.close()
        c.drawPath(p,P('#ffffff',1,shader=lin(-110,0,110,0,[C(dark),C(main),C('#d44660'),C(dark)])))
        for k in(-60,-22,20,62): c.drawPath(path((k*.35,-230),(k*.7,-110,k-sw,-4)),P(dark,.55,4))
        for k in range(14):
            a=k*2.4; c.drawCircle(math.sin(a)*70*(.4+.04*k),-30-k*13,2.6,P('#ffe9b0',.4+.5*abs(math.sin(t*2+k))))
    elif sit:
        for s2 in(-1,1):
            limb(c,((s2*15,-165+0),(s2*30+45,-168),(s2*14+62,-105)),dark,34); limb(c,((s2*14+62,-105),(s2*14+64,-50),(s2*14+58,-12)),dark,28)
            c.drawOval(skia.Rect.MakeLTRB(s2*14+42,-18,s2*14+86,2),P(SKIN))
    else:
        for s2 in(-1,1):
            limb(c,((s2*15,-190),(s2*19,-90),(s2*20,-14)),dark,36); c.drawOval(skia.Rect.MakeLTRB(s2*20-16,-16,s2*20+22,2),P('#f4e6d4'))
    c.translate(0,dy*.62 if sit else 0); c.translate(0,br)
    # 後髮
    if gown: c.drawCircle(-6,-432,30,P('#2c1a26')); c.drawCircle(-6,-432,30,P('#5a3548',1,3))
    else: c.drawPath(path((-54,-372),(-74,-300,-56,-258),(0,-236,56,-258),(74,-300,54,-372)),P('#33202c'))
    # 軀幹
    p=path((-38,-306),(-48,-280,-33,-240),(-36,-215,-40 if not gown else -34,-185 if not gown else -248),(40 if not gown else 34,-185 if not gown else -248),(36,-215,33,-240),(48,-280,38,-306),(0,-318,-38,-306)); p.close()
    c.drawPath(p,P('#ffffff',1,shader=lin(-40,0,44,0,[C(dark),C(main),C(main)])))
    if gown: c.drawPath(path((-26,-309),(0,-286,26,-309),(0,-322,-26,-309)),P(SKIN))
    else:
        c.drawLine(0,-304,0,-190,P('#dfe9f5',.7,2.5)); [c.drawCircle(0,-286+k*28,3.4,P('#f2f6fb')) for k in range(4)]
    c.drawRoundRect(skia.Rect.MakeLTRB(-11,-335,11,-300),8,8,P('#dfae92'))
    # 手
    ac=SKIN if gown else main; g=math.sin(t*1.5)
    if pose=='sing': A=[((-38,-296),(-80,-262),(-104,-322+g*10)),((38,-296),(82,-250),(112,-300-g*12))]
    elif pose=='bow': A=[((-38,-296),(-70,-240),(-34,-205)),((38,-296),(70,-240),(30,-203))]
    elif pose=='heart': A=[((-38,-296),(-76,-236),(-10,-262)),((38,-296),(84,-240),(78,-190+g*4))]
    elif pose=='reach': A=[((-38,-296),(-62,-240),(-52,-188)),((38,-296),(80,-280),(128,-288+g*3))]
    elif sit: A=[((-38,-296),(-60,-235),(-4,-205)),((38,-296),(66,-240),(30,-203))]
    else: A=[((-38,-296),(-64,-240),(-50,-182+g*2)),((38,-296),(64,-240),(50,-182-g*2))]
    if phone: A[1]=((38,-296),(92,-268),(60,-352))
    for q in A: limb(c,q,ac,20); c.drawCircle(q[2][0],q[2][1],11,P(SKIN))
    if gown: [limb(c,(q[1],((q[1][0]+q[2][0])/2,(q[1][1]+q[2][1])/2),q[2]),'#8d1a34',18) for q in ()]
    if phone: c.drawRoundRect(skia.Rect.MakeLTRB(52,-392,66,-338),4,4,P('#1d2130')); c.drawCircle(58,-366,24,P('#9fd0ff',.25,blur=12))
    # 頭
    c.save(); c.translate(0,-376); c.rotate(look*3+math.sin(t*.9)*1.6)
    c.drawCircle(-49+look*4,6,8,P('#e5b598')); c.drawCircle(49+look*4,6,8,P('#e5b598'))
    c.drawPath(path((-48,-10),(-50,34,0,55),(50,34,48,-10),(46,-56,0,-58),(-46,-56,-48,-10)),P(SKIN))
    if gown: c.drawCircle(-50,20,5,P('#ffe08a')); c.drawCircle(50,20,5,P('#ffe08a'))
    face(c,look,mouth,blink,mood,gown)
    hp=path((-54,6),(-62,-62,0,-68),(62,-62,54,6),(48,-30,18,-40),(-10,-18,-46,-22),(-50,-10,-54,6)); hp.close(); c.drawPath(hp,P('#33202c')); c.drawPath(path((-30,-50),(0,-62,32,-46)),P('#6b4355',.7,4))
    if gown: [c.drawCircle(-34+k*12,-52-6*math.sin(k*.7),3.4,P('#ffe9b0')) for k in range(6)]
    c.restore()
    if alpha<1: c.restore()
    c.restore()
def girl(c,x,y,s,t,look=0,mouth=0,mood='happy',wave=False,flip=False):
    c.save(); c.translate(x,y); c.scale(-s if flip else s,s); br=math.sin(t*2.1)*1.5; blink=(t*.27+.4)%1<.035
    c.drawOval(skia.Rect.MakeLTRB(-60,-8,60,10),P('#000000',.35,blur=8))
    for k in(-1,1): limb(c,((k*13,-80),(k*14,-45),(k*15,-12)),SKIN,18); c.drawOval(skia.Rect.MakeLTRB(k*15-14,-16,k*15+18,2),P('#ef8fa8'))
    c.translate(0,br); p=path((-26,-165),(-40,-110,-52,-60),(0,-48,52,-60),(40,-110,26,-165)); p.close(); c.drawPath(p,P('#f5c451'))
    for k in range(7): c.drawCircle(-32+k*11,-78-(k%3)*26,4,P('#fff3cf'))
    A=[((-26,-155),(-52,-125),(-22,-104))]; A.append(((26,-155),(60,-150),(62,-208+math.sin(t*8)*9)) if wave else ((26,-155),(52,-125),(24,-104)))
    if not wave: # 玩偶
        c.drawOval(skia.Rect.MakeLTRB(-20,-128,20,-80),P('#c79a74')); c.drawCircle(0,-134,17,P('#d3a983')); c.drawCircle(-13,-148,7,P('#c79a74')); c.drawCircle(13,-148,7,P('#c79a74')); c.drawCircle(-5,-136,2,P('#3a2430')); c.drawCircle(6,-136,2,P('#3a2430'))
    for q in A: limb(c,q,'#f5c451',15); c.drawCircle(*q[2],8.5,P(SKIN))
    c.translate(0,-212)
    for k in(-1,1): c.drawOval(skia.Rect.MakeLTRB(k*62-17,-20,k*62+17,34),P('#4a2c25')); c.drawCircle(k*52,-14,7,P('#e8506a'))
    c.drawPath(path((-48,-8),(-52,38,0,48),(52,38,48,-8),(46,-54,0,-55),(-46,-54,-48,-8)),P('#f7d3ba')); face(c,look,mouth,blink,mood,False,True)
    hp=path((-54,4),(-60,-64,0,-66),(60,-64,54,4),(48,-22,40,-24),(0,-14,-40,-24),(-48,-22,-54,4)); hp.close(); c.drawPath(hp,P('#4a2c25')); c.restore()
def man(c,x,y,s,t,look=0,mouth=0,mood='',pose='phone'):
    c.save(); c.translate(x,y); c.scale(s,s); blink=(t*.23+.7)%1<.035
    c.drawOval(skia.Rect.MakeLTRB(-90,-10,90,12),P('#000000',.35,blur=10))
    for k in(-1,1): limb(c,((k*19,-215),(k*22,-110),(k*24,-14)),'#2a2f45',42); c.drawOval(skia.Rect.MakeLTRB(k*24-22,-18,k*24+30,3),P('#17131a'))
    c.translate(0,math.sin(t*1.6)*2); p=path((-56,-345),(-62,-270,-50,-195),(50,-195),(62,-270,56,-345),(0,-362,-56,-345)); p.close(); c.drawPath(p,P('#ffffff',1,shader=lin(-55,0,55,0,[C('#2b3350'),C('#47537c')])))
    c.drawPath(path((-18,-354),(0,-280),(18,-354)),P('#f4efe6')); c.drawPath(path((0,-346),(-8,-300),(0,-284),(8,-300),(0,-346)),P('#d9973a'))
    g=math.sin(t*1.8)
    A=[((-54,-332),(-92,-262),(-60 if pose!='sing' else -120,-215 if pose!='sing' else -330+g*8))]; A.append(((54,-332),(112,-296),(62,-390)) if pose=='phone' else ((54,-332),(92,-262),(60 if pose!='sing' else 122,-215 if pose!='sing' else -326-g*8)))
    if pose=='phone': c.drawRoundRect(skia.Rect.MakeLTRB(54,-432,68,-374),4,4,P('#11131c'))
    for q in A: limb(c,q,'#3b466b',26); c.drawCircle(*q[2],13,P('#e6b796'))
    c.drawRoundRect(skia.Rect.MakeLTRB(-13,-378,13,-342),8,8,P('#cf9c7d')); c.translate(0,-416); c.rotate(look*3+math.sin(t*1.1)*2)
    c.drawPath(path((-48,-10),(-52,36,0,56),(52,36,48,-10),(46,-56,0,-58),(-46,-56,-48,-10)),P('#e9bd9d')); face(c,look,mouth,blink,mood,False,man=True)
    for k in(-1,1): c.drawCircle(k*20+look*7,3,15,P('#1d1a24',1,3))
    c.drawLine(-5+look*7,2,5+look*7,2,P('#1d1a24',1,3))
    hp=path((-52,-4),(-60,-66,4,-70),(64,-62,53,-4),(50,-30,30,-36),(-10,-40,-34,-30),(-48,-26,-52,-4)); hp.close(); c.drawPath(hp,P('#262029')); c.restore()
# ---- 舞台 ----
FL=850
def pic(fn):
    r=skia.PictureRecorder(); cv=r.beginRecording(skia.Rect.MakeLTRB(-200,-200,W+200,H+200)); fn(cv); return r.finishRecordingAsPicture()
def _prosc(c):
    # 上緣布幔、兩側幕、台口
    for s in(0,1):
        c.save()
        if s: c.translate(W,0); c.scale(-1,1)
        for k in range(5):
            x=k*42; c.drawPath(path((x-30,-40),(x+60-k*3,-40),(x+34-k*8,500,x+46-k*2,935),(x-30,935)),P('#fff',1,shader=lin(x-20,0,x+52,0,[C('#3a0711'),C('#a01a30'),C('#4a0916')])))if 0 else c.drawRect(skia.Rect.MakeXYWH(x,-40,43,975),P('#ffffff',1,shader=lin(x,0,x+43,0,[C('#3a0711'),C('#9c1a2f'),C('#480915')])))
        c.drawRect(skia.Rect.MakeLTRB(0,640,212,660),P('#d8a948')); [c.drawLine(4+k*9,660,4+k*9,690,P('#c08f33',1,4)) for k in range(24)]
        c.restore()
    for k in range(12):
        x=k*160; c.drawPath(path((x,-20),(x,95),(x+80,190,x+160,95),(x+160,-20)),P('#ffffff',1,shader=lin(x,0,x+160,0,[C('#4a0916'),C('#a81d34'),C('#4a0916')])))
        c.drawPath(path((x,95),(x+80,190,x+160,95)),P('#d8a948',1,7))
    c.drawRect(skia.Rect.MakeLTRB(-200,935,W+200,H+200),P('#120a0d')); c.drawRect(skia.Rect.MakeLTRB(-200,930,W+200,948),P('#6b4a22'))
    for k in range(13):
        x=60+k*150; c.drawPath(path((x-34,958),(x-26,930,x,928),(x+26,930,x+34,958)),P('#2c1c14')); c.drawOval(skia.Rect.MakeLTRB(x-60,900,x+60,950),P('#ffcf7a',.18,blur=16))
PROSC=pic(_prosc)
def curtain(c,o):
    """o:0 閉 1 開"""
    if o>=1: return
    w=(W/2+30)*(1-o)+0
    for s in(0,1):
        c.save()
        if s: c.translate(W,0); c.scale(-1,1)
        n=11; fw=w/n
        for k in range(n): c.drawRect(skia.Rect.MakeXYWH(k*fw,-10,fw+1,948),P('#ffffff',1,shader=lin(k*fw,0,(k+1)*fw,0,[C('#42070f'),C('#ad1f37'),C('#520a18')])))
        c.drawRect(skia.Rect.MakeLTRB(0,880,w,896),P('#d8a948')); c.drawRect(skia.Rect.MakeLTRB(0,0,w,935),P('#ffffff',1,shader=lin(0,0,0,935,[C('#000000',.55),C('#000000',0),C('#000000',.45)]))); c.restore()
def _audience(c):
    rs=np.random.RandomState(3)
    for r in range(2):
        for k in range(24):
            x=k*86+r*43+rs.randint(-12,12); y=1040+r*46+rs.randint(-8,8); c.drawCircle(x,y,30,P('#07050a' if r else '#0d090f')); c.drawOval(skia.Rect.MakeLTRB(x-54,y+22,x+54,y+140),P('#07050a' if r else '#0d090f'))
AUD=pic(_audience)
def floor(c,a,b):
    c.drawRect(skia.Rect.MakeLTRB(0,FL-110,W,940),P('#ffffff',1,shader=lin(0,FL-110,0,940,[C(a),C(b)])))
    for k in range(-12,13): c.drawLine(W/2+k*85,FL-110,W/2+k*150,940,P('#000000',.22,2.5))
def _hall(c):
    c.drawRect(skia.Rect.MakeWH(W,940),P('#ffffff',1,shader=lin(0,0,0,760,[C('#1a1030'),C('#3b1f4e'),C('#6b2f55')])))
    for k in range(7):
        x=330+k*210; h=250+90*math.sin(k*1.9); c.drawRect(skia.Rect.MakeLTRB(x-70,740-h,x+70,745),P('#241539',.85))
        for i in range(3):
            for j in range(int(h//60)): c.drawRect(skia.Rect.MakeXYWH(x-48+i*36,760-h+j*52,18,26),P('#ffcf7a',.5 if (i*7+j*5+k)%3 else .12))
    c.drawCircle(1360,250,86,P('#ffe9c4',.95)); c.drawCircle(1360,250,140,P('#ffe9c4',.25,blur=50)); floor(c,'#5b3340','#2a1520')
HALL=pic(_hall)
# 房間:床(左) 窗(中左) 鏡台(中右) 門(右)
WIN=(640,235,960,540); MIR=(1160,300,1370,650)
def _room(c):
    c.drawRect(skia.Rect.MakeWH(W,940),P('#ffffff',1,shader=lin(0,0,0,760,[C('#7d7899'),C('#a08fa3')])))
    for k in range(40): c.drawLine(k*50,0,k*50,740,P('#ffffff',.05,8))
    c.drawRect(skia.Rect.MakeLTRB(0,722,W,744),P('#5a4358')); floor(c,'#8c6048','#4e3229')
    c.drawOval(skia.Rect.MakeLTRB(720,800,1330,905),P('#6b84a8',.75)); c.drawOval(skia.Rect.MakeLTRB(748,810,1302,895),P('#e9ddc8',.7,5))
    # 海報與層架
    c.drawRect(skia.Rect.MakeLTRB(300,250,440,440),P('#f0e4d0')); c.drawRect(skia.Rect.MakeLTRB(310,260,430,430),P('#8e2840')); c.drawCircle(370,325,34,P('#f5c451')); c.drawPath(path((330,430),(370,340,410,430)),P('#33202c'))
    c.drawRect(skia.Rect.MakeLTRB(470,300,585,310),P('#5b3b30')); [c.drawRect(skia.Rect.MakeXYWH(478+k*17,300-h,14,h),P(q)) for k,(h,q) in enumerate(((58,'#4b7a8c'),(70,'#c46a55'),(52,'#d7b35f'),(64,'#5f6f9c'),(48,'#8c9f6a')))]
    # 門
    c.drawRect(skia.Rect.MakeLTRB(1470,300,1670,765),P('#4e342c')); c.drawRect(skia.Rect.MakeLTRB(1484,314,1656,765),P('#8a5c45'))
    for y in(340,560): c.drawRect(skia.Rect.MakeLTRB(1508,y,1632,y+170),P('#74493a',1,6))
    c.drawCircle(1504,550,9,P('#e5c067'))
    # 鏡台
    c.drawRoundRect(skia.Rect.MakeLTRB(1138,278,1392,672),24,24,P('#6d4334')); c.drawRect(skia.Rect.MakeLTRB(1090,672,1440,696),P('#7b4d3b')); c.drawRect(skia.Rect.MakeLTRB(1106,696,1424,760),P('#643d30')); c.drawCircle(1190,728,6,P('#e5c067')); c.drawCircle(1340,728,6,P('#e5c067'))
    for x in(1112,1406): c.drawRect(skia.Rect.MakeLTRB(x,760,x+14,822),P('#4e2f26'))
    for x,q,h in((1108,'#e07a8a',30),(1132,'#f0d9a0',22),(1398,'#9ec7c0',34),(1420,'#d9a0c0',24)): c.drawRoundRect(skia.Rect.MakeLTRB(x-8,672-h,x+8,672),4,4,P(q))
ROOM=pic(_room)
def _bed(c):
    c.drawRoundRect(skia.Rect.MakeLTRB(232,560,262,850),8,8,P('#5b3b30')); c.drawRect(skia.Rect.MakeLTRB(245,730,640,800),P('#6d4636')); c.drawRoundRect(skia.Rect.MakeLTRB(250,680,645,748),20,20,P('#efe4d4'))
    c.drawPath(path((370,676),(520,655,650,684),(656,770),(560,790,480,772),(420,790,366,770)),P('#ffffff',1,shader=lin(370,660,650,790,[C('#6f93c4'),C('#46689c')])));
    for k in range(5): c.drawCircle(420+k*48,712+(k%2)*22,5,P('#dbe7f6',.7))
    c.drawRoundRect(skia.Rect.MakeLTRB(262,640,372,700),24,24,P('#fff8ec')); c.drawRect(skia.Rect.MakeLTRB(255,800,273,852),P('#4e2f26')); c.drawRect(skia.Rect.MakeLTRB(618,800,636,852),P('#4e2f26'))
BED=pic(_bed)
def window(c,t,op,neon,dawn=0):
    x0,y0,x1,y1=WIN; c.save(); c.clipRect(skia.Rect.MakeLTRB(*WIN))
    c.drawRect(skia.Rect.MakeLTRB(*WIN),P('#ffffff',1,shader=lin(0,y0,0,y1,[C('#0f1534'),C('#2d2a5c'),C('#6a3f6d')])))
    for k in range(14): c.drawCircle(x0+(k*83)%320,y0+12+(k*47)%110,1.6,P('#ffffff',.4+.4*math.sin(t*1.3+k)))
    rs=np.random.RandomState(5)
    for k in range(7):
        h=rs.randint(90,220); x=x0+k*48; c.drawRect(skia.Rect.MakeLTRB(x,y1-h,x+44,y1),P('#141230'))
        for i in range(3):
            for j in range(h//24):
                if rs.rand()<.45: c.drawRect(skia.Rect.MakeXYWH(x+6+i*12,y1-h+8+j*24,7,11),P('#ffd98a',.75 if (j+i+k+int(t*.3))%5 else .2))
    for i,(nx,ny,nw,nh,q) in enumerate(((x0+58,y0+150,18,92,'#ff4f8b'),(x0+200,y0+120,70,24,'#43e0e8'),(x0+256,y0+185,20,80,'#ffb03b'))):
        a=neon*(.55+.45*(math.sin(t*(1.6+i*.7)+i*2)>-.3)); r=skia.Rect.MakeXYWH(nx,ny,nw,nh); c.drawRoundRect(r,5,5,P(q,a*.6,blur=12)); c.drawRoundRect(r,5,5,P(q,a,4))
        c.drawLine(nx+5,ny+8,nx+nw-5,ny+8,P(q,a,3))
    c.restore(); c.drawRect(skia.Rect.MakeLTRB(*WIN),P('#f0e6d8',1,12)); c.drawLine((x0+x1)/2,y0,(x0+x1)/2,y1,P('#f0e6d8',1,8)); c.drawRect(skia.Rect.MakeLTRB(x0-16,y1+4,x1+16,y1+20),P('#f0e6d8'))
    w=70+100*(1-op)   # 藍窗簾
    for s in(0,1):
        c.save(); c.translate(x0-34 if not s else x1+34,0); c.scale(-1 if s else 1,1)
        for k in range(5):
            f=w/5; ww=math.sin(t*.9+k)*3; c.drawPath(path((k*f,y0-32),(k*f+f+1,y0-32),(k*f+f+1+ww,y1+52),(k*f+ww,y1+52)),P('#ffffff',1,shader=lin(k*f,0,k*f+f,0,[C('#28508c'),C('#5f97d6'),C('#2f5b9a')])))
        c.restore()
    c.drawLine(x0-60,y0-34,x1+60,y0-34,P('#caa45c',1,9)); [c.drawCircle(x,y0-34,10,P('#caa45c')) for x in(x0-62,x1+62)]
def lamp(c,on):
    x=690; c.drawRect(skia.Rect.MakeLTRB(662,708,742,718),P('#5b3b30')); c.drawRect(skia.Rect.MakeLTRB(672,718,732,840),P('#6d4636')); c.drawLine(702,706,702,650,P('#d9b36a',1,7)); c.drawOval(skia.Rect.MakeLTRB(680,698,724,710),P('#d9b36a'))
    c.drawPath(path((680,608),(724,608),(744,656),(660,656),(680,608)),P('#ffe2a0' if on>.5 else '#a8977c'))
def suitcase(c,opened,x=1010,y=868):
    if opened<=0:
        c.drawRoundRect(skia.Rect.MakeLTRB(x-46,y-150,x+46,y-8),12,12,P('#c25b3f')); [c.drawLine(x+k,y-140,x+k,y-18,P('#9c4430',1,4)) for k in(-24,0,24)]; c.drawRect(skia.Rect.MakeLTRB(x-20,y-196,x+20,y-150),P('#8b8f9c',1,6)); c.drawCircle(x-32,y-4,8,P('#1d1a24')); c.drawCircle(x+32,y-4,8,P('#1d1a24')); c.drawRoundRect(skia.Rect.MakeLTRB(x-18,y-118,x+20,y-92),4,4,P('#f5c451'))
    else:
        c.drawPath(path((x-100,y-46),(x-86,y-46-96*opened),(x+86,y-46-96*opened),(x+100,y-46)),P('#a84a33')); c.drawPath(path((x-88,y-48),(x-76,y-48-80*opened),(x+76,y-48-80*opened),(x+88,y-48)),P('#e8cfa8'))
        for k,q in enumerate(('#7fa0c9','#f5c451','#d9738a','#8fb59a')): c.drawRoundRect(skia.Rect.MakeLTRB(x-84+k*42,y-66-(k%2)*8,x-44+k*42,y-34),8,8,P(q))
        c.drawRoundRect(skia.Rect.MakeLTRB(x-104,y-50,x+104,y),10,10,P('#c25b3f'))
def clothesline(c,t,p):
    if p<=0: return
    c.drawPath(path((1000,262),(1080,290,1450,262)),P('#efe6d6',p,3))
    # 掛在天花板前方的晾衣繩
    for k,(q,x) in enumerate((('#7fa0c9',1030),('#f5c451',1100),('#d9738a',1420))): pass
def spot(c,x,y,r,a,col='#fff1cf',top=(0,-60)):
    tx=x+top[0]; c.drawPath(path((tx-24,top[1]),(tx+24,top[1]),(x+r,y),(x-r,y)),P('#ffffff',1,blur=18,shader=lin(0,0,0,y,[C(col,.26*a),C(col,.03*a)]),mode=SCR)); c.drawOval(skia.Rect.MakeLTRB(x-r*1.05,y-r*.2,x+r*1.05,y+r*.22),P(col,.34*a,blur=14,mode=SCR))
def dim(c,holes,amb='#1b1c40'):
    """正片疊底的光照層 holes:(x,y,r,color,a)"""
    c.saveLayer(None,skia.Paint(BlendMode=MUL)); c.drawColor(C(amb))
    for x,y,r,q,a in holes: c.drawCircle(x,y,r,P('#ffffff',1,shader=rad(x,y,r,[C(q,a),C(q,a*.55),C(q,0)],[0,.45,1]),mode=SCR))
    c.restore()
def mouth(w,t):
    e=ENV[w]; i=t*24; k=int(i); 
    if k+1>=len(e): return 0
    return min(1,(e[k]*(1-i+k)+e[k+1]*(i-k))*1.25)
def cur(t):
    for s in D['says']:
        if s['t']-.1<=t<=s['t']+s['d']+.25: return s
def song(t):
    for s in D['songs']:
        if s['t']<=t<s['e']: return s
def line(S,t):
    for L in S['lines']:
        if L['t']-.25<=t<L['e']+.35: return L
def particles(c,t,a,col='#ffe7b0',n=46):
    for k in range(n):
        x=(k*397+math.sin(t*.4+k)*50)%1500+210; y=900-((t*(14+k%7*4)+k*131)%820); c.drawCircle(x,y,2+k%3,P(col,a*(.25+.35*math.sin(t*1.7+k)**2),blur=1.5))
# ---- 鏡頭 ----
def mirror_ref(c,t,kind,al=1,mth=0,look=0,mood='',pose='stand'):
    x0,y0,x1,y1=MIR; c.save(); rr=skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(*MIR),14,14); c.clipRRect(rr,True)
    c.drawRect(skia.Rect.MakeLTRB(*MIR),P('#ffffff',1,shader=lin(x0,y0,x1,y1,[C('#5a6590'),C('#8d97bd'),C('#4c5580')])))
    if kind=='gown':
        c.drawCircle(1265,460,190,P('#ff9fc0',.30*al+.08*math.sin(t*2),blur=40)); woman(c,1265,846,1.0,t,'gown',look,mth,mood,pose,alpha=al)
    elif kind: woman(c,1265,846,1.0,t,kind,look,mth,mood,pose)
    c.drawPath(path((x0,y0+110),(x0+110,y0),(x0+150,y0),(x0,y0+160)),P('#ffffff',.13)); c.restore()
    on=1 if kind else .25
    for k in range(6):
        for x in(1149,1381): c.drawCircle(x,310+k*66,8,P('#fff0c0' if on==1 else '#8a7a66')); on==1 and c.drawCircle(x,310+k*66,22,P('#ffd98a',.35,blur=9))
def stagewrap(c,o,t):
    c.drawPicture(PROSC); curtain(c,o); c.drawPicture(AUD)
def cam(c,z,cx,cy):
    z=max(1,z); cx=min(max(cx,W/2/z),W-W/2/z); cy=min(max(cy,H/2/z),H-H/2/z)
    c.translate(W/2,H/2); c.scale(z,z); c.translate(-cx,-cy)
KEYS=[]  # (t,zoom,cx,cy,cut)
def K(t,z,x,y,cut=False): KEYS.append((t,z,x,y,cut))
def buildcam():
    w=(1,960,540); K(0,*w)
    K(T['stage'],1.0,960,540); K(T['stage']+5,1.12,960,560); K(T['stage_dark'],1.12,960,560); K(T['stage_dark']+9,1.9,960,560); K(ACTS[0][0]-.05,2.0,960,560)
    for a in ACTS: K(a[0],1,960,540,True)
    K(T['enter'],1,960,540,True); K(T['enter']+3.4,1.25,1180,590); K(T['lamp'],1.25,1040,590); K(T['lamp']+2.5,1.25,950,590); K(T['sit'],1.55,760,600)
    K(T['call'],1.2,960,570,True); K(T['hang'],1.28,900,570); K(T['hang']+.8,2.1,560,590,True); K(T['song1']-.1,2.25,560,580)
    def sc(S,shots):
        L=S['lines']; ts=[S['t']]+[l['t']-.2 for l in L]
        for i,(a,b) in shots.items(): 
            e=ts[i+1] if i+1<len(ts) else S['e']
            K(ts[i],*a,True); K(e-.02,*b)
    s1,s2,s3=D['songs']
    sc(s1,{0:((1.0,960,540),(1.12,1080,560)),1:((1.7,1150,560),(1.8,1150,550)),2:((1.8,1150,550),(1.9,1160,540)),3:((2.4,1262,480),(2.5,1262,480)),4:((2.0,1030,560),(2.1,1030,560)),5:((1.1,960,560),(1.18,960,560)),6:((1.18,960,560),(1.25,960,560)),7:((1.7,960,560),(1.8,960,560)),8:((2.0,1000,560),(1.05,960,540))})
    K(T['mirror'],1.15,1080,560,True); K(T['mirror']+3,1.7,1130,540)
    ds=[s for s in D['says'] if T['mirror']<s['t']<s2['t']]
    for i,s in enumerate(ds):
        z=(2.35,1262,480) if s['who']=='mi' else (2.2,985,530)
        if i in(3,7,8,): z=(1.6,1130,545)
        K(s['t']-.25,*z,True); K(s['t']+s['d']+.2,z[0]+.1,z[1],z[2])
    sc(s2,{0:((1.05,960,540),(1.2,1080,550)),1:((1.9,1262,500),(2.0,1262,495)),2:((1.5,1130,545),(1.45,1080,545)),3:((1.9,930,560),(2.0,930,555)),4:((1.5,860,560),(1.45,860,560)),5:((1.05,960,540),(1.1,960,545)),6:((1.35,900,520),(1.45,870,500)),7:((1.9,850,560),(2.0,850,555)),8:((1.5,960,550),(1.0,960,540))})
    K(T['knock'],1.3,1200,570,True); K(T['xm_in']+1.4,1.5,1300,600)
    ds=[s for s in D['says'] if T['xm_in']<s['t']<T['xm_out']]
    for i,s in enumerate(ds):
        z=(2.2,1480,650) if s['who']=='xm' else (2.1,1250,530)
        if i in(2,7,9): z=(1.55,1330,600)
        K(s['t']-.25,*z,True); K(s['t']+s['d']+.2,z[0]+.08,z[1],z[2])
    K(T['xm_out'],1.35,1250,580,True); K(T['xm_out']+3,1.7,1230,550); K(ACTS[3][0]-.05,2.1,1230,530)
    K(T['callback'],1.2,960,570,True); K(T['unpack']-.1,1.35,900,570); K(T['unpack'],1.6,950,620,True); K(s3['t']-.05,1.3,960,580)
    sc(s3,{0:((1.0,960,540),(1.15,960,550)),1:((1.9,870,560),(2.0,870,555)),2:((2.0,1262,500),(2.1,1262,495)),3:((1.7,430,520),(1.8,430,515)),4:((2.0,1510,650),(2.1,1510,645)),5:((1.0,960,540),(1.05,960,542)),6:((1.05,960,542),(1.1,960,545)),7:((1.25,960,560),(1.3,960,560)),8:((1.3,960,560),(1.05,960,540)),9:((1.9,870,560),(1.2,960,550))})
    K(s3['e'],1.4,1060,560,True); K(T['lampoff'],1.5,1040,560); K(T['lampoff']+2.5,1.2,960,540)
    K(T['bows'],1,960,540,True); K(TOTAL,1,960,540)
    KEYS.sort(key=lambda k:k[0])
buildcam(); KT=[k[0] for k in KEYS]
def camera(t):
    i=max(0,bisect_right(KT,t)-1); a=KEYS[i]
    if i+1>=len(KEYS): return a[1:4]
    b=KEYS[i+1]
    if b[4]: return a[1:4]
    u=ease((t-a[0])/max(.01,b[0]-a[0])); return tuple(a[k]+(b[k]-a[k])*u for k in(1,2,3))
def roomscene(c,t):
    S=song(t); L=line(S,t) if S else None; sid=S['id'] if S else ''; who=L['who'].split('+') if L else []
    s=cur(t); lampon=ease((t-T['lamp']-.1)/.3) if t<T['lampoff'] else 1-ease((t-T['lampoff'])/.35)
    li=S['lines'].index(L) if L else -1
    c.drawPicture(ROOM); window(c,t,1,1.0)
    changed=t>=ACTS[1][0]     # 第二幕起換上睡衣
    ml=mouth('an',t); mm=mouth('mi',t); after=t>=T['mirror']
    # 鏡中
    if after:
        al=ease((t-T['mirror']-.6)/2) ; out=sid=='s3' or (t>=T['bows'])
        gone=T['knock']<=t<D['songs'][2]['t']
        if gone: mirror_ref(c,t,'pj' if False else '',1)
        else: mirror_ref(c,t,'gown',al,mm,-.8 if sid!='s3' else -.4,'stern' if not sid and t<D['songs'][1]['t']-14 else 'happy' if sid or t>D['songs'][2]['e'] else 'sad','sing' if 'mi' in who else 'stand')
    elif sid=='s1' : mirror_ref(c,t,'gown',1,ml,-.5,'sad','stand')
    else: mirror_ref(c,t,'')
    # 門
    dopen=0
    if T['enter']<=t<T['enter']+3.2: dopen=ease((t-T['enter'])/.7)*(1-ease((t-T['enter']-2.3)/.8))
    if T['xm_in']<=t<T['xm_out']+1.2: dopen=ease((t-T['xm_in'])/.8)*(1-ease((t-T['xm_out']-.3)/.7))
    if sid=='s3' and t>S['lines'][3]['t']-1.5: dopen=ease((t-S['lines'][3]['t']+1.5)/.8)
    if dopen>0:
        c.drawRect(skia.Rect.MakeLTRB(1484,314,1656,765),P('#ffe0a0')); w=172*(1-.82*dopen); c.drawPath(path((1656,314),(1656-w,314-20*dopen),(1656-w,765+26*dopen),(1656,765)),P('#8a5c45')); c.drawPath(path((1484,765),(1656,765),(1600,900),(1330,900)),P('#ffe0a0',.35*dopen,blur=14))
    c.drawPicture(BED); lamp(c,lampon)
    opened=ease((t-T['unpack']-.2)/.8)
    entering=t<T['lamp']; ex=1560-(1560-1120)*ease((t-T['enter']-.5)/2.6)
    if entering and t>T['enter']+.4: suitcase(c,0,ex+110,872)
    elif not entering: suitcase(c,opened,1230 if t<T['unpack'] else 1080,888)
    if t>=T['unpack'] and sid=='s3' and li!=-1 or t>D['songs'][2]['t']+8:
        # 晾起來的衣服,在窗簾桿上
        p=ease((t-(D['songs'][2]['lines'][3]['t']))/1.2)
        if p>0:
            c.drawPath(path((446,480),(560,506,640,462)),P('#efe6d6',p,3)); 
            for k,(q,x,y) in enumerate((('#7fa0c9',488,490),('#f5c451',545,492),('#d9738a',602,480))):
                c.save(); c.translate(x,y); c.rotate(math.sin(t*1.3+k)*4); c.drawPath(path((-22,0),(22,0),(30,18),(18,24),(18,66),(-18,66),(-18,24),(-30,18),(-22,0)),P(q,p)); c.restore()
    # 沈安
    of='pj' if changed else 'gown'; holes=[]
    if sid=='s3' : ax=870
    lk=0; mood=''; pose='stand'; ph=False; ax,ay=900,880; sw=0
    if entering: ax=ex; lk=-.7; mood='sad'; walk=t<T['enter']+3.1; ay=878+(abs(math.sin(t*6))*-5 if walk else 0); show=t>T['enter']+.35
    else:
        show=True
        if t<T['sit']: ax=1120-(1120-800)*ease((t-T['lamp']+.0)/1.4) if False else 1120-300*ease((t-T['lamp']-.3)/2.2); lk=-.5; mood='sad'
        elif sid!='s1' and t<ACTS[1][0]:
            ax=560; ay=878; pose='bedsit'; ph=T['call']<=t<T['hang']; lk=.3; mood='sad'
        elif sid=='s1':
            if li<=3 and t<S['lines'][4]['t']-.3: ax=1040; lk=.9; pose='heart'
            else: ax=960; lk=.1; pose='sing' if L else 'heart'; sw=1
            mood='sad'
        elif t<D['songs'][1]['t']: ax=985; lk=.9; mood='sad'
        elif sid=='s2':
            t3=S['lines'][2]['t']; ax=985-120*ease((t-t3+.8)/2); lk=.7 if li<2 else -.1; pose='sing' if 'an' in who else 'heart'; sw=1; mood='happy' if li>=4 else ''
        elif t<ACTS[2][0]: ax=865
        elif t<ACTS[3][0]: ax=1250 if t>T['knock']+1.2 else 900+350*ease((t-T['knock']-.2)/1); lk=.8 if t<T['xm_out']+1 else -.2; mood='happy' if t>T['xm_in']+14 else ''; pose='heart' if t>T['xm_out']+2 else 'stand'
        elif t<T['unpack']: ax=560; ay=878; pose='bedsit'; ph=t<T['unpack']-.2; lk=.3; mood='happy' if s and s['who']=='an' and 'xx' else ''
        elif sid=='s3': ax=870; pose='sing' if 'an' in who else 'heart'; lk=0 if 'an' in who else .5; mood='happy'; sw=1
        elif t>=D['songs'][2]['e']: ax=985; lk=.8; mood='happy'
        else: ax=900; pose='reach'; lk=.6; mood='happy'
    if show:
        if pose=='bedsit' and of=='gown': woman(c,ax,ay+12,1.0,t,of,lk,ml,mood,'bow',phone=ph)
        elif pose=='bedsit': woman(c,ax,ay+2,1.0,t,of,lk,ml,mood,'sit',phone=ph)
        else: woman(c,ax,ay,1.0,t,of,lk,ml,mood,pose,sway=sw)
    # 小滿
    gx=None
    if T['xm_in']+.5<=t<T['xm_out']+.9:
        gx=1590-90*ease((t-T['xm_in']-.5)/1.2)+90*ease((t-T['xm_out']-.0)/.9); girl(c,gx,880,1.0,t,-.8,mouth('xm',t),'happy',wave=t>T['xm_out']-3.2)
    if sid=='s3' and t>S['lines'][3]['t']-1: gx=1600-90*ease((t-S['lines'][3]['t']+1)/1); girl(c,gx,880,1.0,t,-.4,mouth('xm',t),'happy',wave='xm' in who)
    # 國棟:分割舞台左/右側聚光
    mx=None
    call=T['call']<=t<T['hang'] or T['callback']<=t<T['unpack']
    if call: mx=1400
    if sid=='s3' and t>S['lines'][2]['t']-.8: mx=430
    # 光
    la=lampon; key='#ffd9a0'
    holes=[(702,640,620,'#ffb765',.85*la),(ax,590,430,key,.85),(800,380,300,'#6f7fd0',.55)]
    if after and not(T['knock']<=t<D['songs'][2]['t']): holes.append((1265,480,360,'#ffb0cc',.75*ease((t-T['mirror'])/2)))
    if sid=='s1': holes.append((1265,480,300,'#ffe0b0',.7))
    if gx: holes.append((gx,760,300,'#ffe0a0',.9))
    if dopen>0: holes.append((1570,620,420,'#ffdc98',.7*dopen))
    if sid=='s3': holes.append((960,560,900,'#ffcf98',.55*min(1,max(0,li)/4+.15)))
    if sid=='s2' and li>=4: holes.append((800,430,760,'#5f9fff',.6))
    if t>T['unpack'] and not sid: holes.append((1080,800,300,key,.5))
    amb='#2c2c56'
    if t<T['lamp']: amb='#20234a'
    if T['lampoff']<=t: k=1-ease((t-T['lampoff'])/2.4); holes=[(x,y,r,q,a*(.25+.75*k)*(1 if x!=702 else k)) for x,y,r,q,a in holes]
    if mx and call:  # 通話時,右半舞台變成國棟的空間
        c.save(); c.clipRect(skia.Rect.MakeLTRB(1080,0,W,940)); c.drawRect(skia.Rect.MakeLTRB(1080,0,W,940),P('#ffffff',1,shader=lin(0,0,0,900,[C('#181b33'),C('#3a3350')]))); floor(c,'#3d2f45','#1c1524')
        for k in range(5): c.drawRect(skia.Rect.MakeLTRB(1130+k*130,200,1220+k*130,520),P('#ffd98a',.10+.05*(k%2)))
        c.drawLine(1080,0,1080,940,P('#000000',.8,26,blur=12)); man(c,mx,885,.98,t,-.4,mouth('gd',t),'happy' if t<T['hang'] else ('sad' if t>T['unpack']-7 else ''),'phone'); c.restore(); holes.append((mx,560,720,'#ffe6c4',1)); holes.append((mx,520,300,'#ffe0b0',.6)); holes=[h for h in holes if h[0]!=1265]
    elif mx: man(c,mx,888,.96,t,.4,mouth('gd',t),'happy','sing' if 'gd' in who else 'stand'); holes.append((mx,560,430,key,.85))
    dim(c,holes,amb)
    if la>0: c.drawCircle(702,634,150,P('#ffcf7a',.36*la,blur=55,mode=SCR))
    if call: spot(c,mx,888,130,.5)
    if sid: spot(c,ax,890,150,.65,'#ffe9c4' if sid!='s2' else '#cfe2ff'); 
    if sid=='s2' and li>=4:   # 窗簾化成海
        a=ease((t-S['lines'][4]['t']+.3)/2.5)*(1-ease((t-S['e']+3)/2.5))
        for k in range(6):
            y=690+k*42; p=skia.Path(); p.moveTo(-10,960)
            for x in range(-10,W+40,40): p.lineTo(x,y+math.sin(x*.007+t*(1+.18*k)+k*1.3)*17+math.sin(x*.017-t*.8+k)*6)
            p.lineTo(W+40,960); p.close(); c.drawPath(p,P(('#2f6fc0','#3a82d0','#2a62ae','#4a95de','#2b5fa6','#23518f')[k],.27*a))
            q=skia.Path(); first=True
            for x in range(-10,W+40,40):
                yy=y+math.sin(x*.007+t*(1+.18*k)+k*1.3)*17+math.sin(x*.017-t*.8+k)*6; (q.moveTo if first else q.lineTo)(x,yy); first=False
            c.drawPath(q,P('#e6f3ff',.35*a,3))
        particles(c,t,a,'#cfe6ff')
    if sid=='s3': particles(c,t,ease((t-S['lines'][4]['t'])/2)*1.3)
def subtitle(c,t):
    S=song(t); s=cur(t); y=1032
    if S:
        L=line(S,t)
        if t<S['T']-.3:
            a=ease((t-S['t'])/.6)*(1-ease((t-S['T']+1)/.6)); text(c,f'《{S["title"]}》',960,y,44,'#ffe3a6',a,sp=6)
        if L:
            ws=L['who'].split('+'); nm='合唱' if len(ws)>2 else '、'.join(NM[w] for w in ws); f=skia.Font(SERIF,54); n=len(L['text']); full=n*(54+8)-8; x=960-full/2
            c.drawRect(skia.Rect.MakeLTRB(0,960,W,H),P('#ffffff',1,shader=lin(0,950,0,1010,[C('#000000',0),C('#000000',.72)])))
            text(c,nm,x-26,y-4,30,NC.get(ws[0]) if len(ws)<3 else '#ffe3a6',1,SANS,1.0)
            for i,(ts,d,m,ch) in enumerate(L['notes']):
                on=ease((t-ts+.05)/.18); xx=x+i*62; c.drawString(ch,xx+2,y+3,f,P('#000000',.8,blur=4)); c.drawString(ch,xx,y,f,P('#d9d4cc',.75)); c.drawString(ch,xx,y,f,P('#ffd76e',on))
    elif s and s['t']-.05<=t<=s['t']+s['d']+.2:
        c.drawRect(skia.Rect.MakeLTRB(0,950,W,H),P('#ffffff',1,shader=lin(0,950,0,1010,[C('#000000',0),C('#000000',.72)])))
        tx=s['text'].translate(FW); mono=s['kind']=='m'; size=46 if len(tx)<30 else 42
        if mono: text(c,'（獨白）'+tx,960,y,size,'#d8d2ff',1,SERIF)
        else:
            f1=skia.Font(SANS,32); w1=sum(f1.measureText(q) for q in NM[s['who']])+24; f2=skia.Font(SANS,size-4); w2=sum(f2.measureText(q) for q in tx); x=960-(w1+w2)/2
            text(c,NM[s['who']],x,y-2,32,NC[s['who']],1,SANS,0); text(c,tx,x+w1,y,size-4,'#ffffff',1,SANS,0)
FW=str.maketrans({',':'，','?':'？','!':'！'})
NM={'an':'沈安','mi':'鏡中人','gd':'國棟','xm':'小滿'}; NC={'an':'#ffc98f','mi':'#ff9fbd','gd':'#9fc4ff','xm':'#ffe27a'}
def frame(c,t):
    c.clear(C('#050308')); z=camera(t); act=None
    for a in ACTS:
        if a[0]<=t<a[0]+3.4: act=a
    if t<T['stage'] or act or t>=T['credits']+1.6:
        c.save(); c.drawPicture(HALL); stagewrap(c,0,t); c.drawRect(skia.Rect.MakeWH(W,H),P('#000000',.45)); c.drawCircle(960,470,640,P('#ffd9a0',.16,blur=120,mode=SCR)); c.restore()
        if t<T['stage']:
            a=ease((t-.8)/1.2)*(1-ease((t-T['stage']+.7)/.6)); text(c,'留一盞燈',960,480,170,'#ffe3a6',a,sp=30); text(c,'原創音樂舞台劇',960,600,50,'#f3dfd0',ease((t-1.8)/1)*a,sp=16); c.drawLine(760,640,1160,640,P('#d8a948',a*.8,2))
        elif act:
            u=t-act[0]; a=ease((u-.2)/.6)*(1-ease((u-2.8)/.5)); text(c,act[1],960,400,56,'#e8c8a8',a,sp=20); text(c,act[2],960,560,140,'#ffe3a6',a,sp=36)
        else:
            u=t-T['credits']-1.6; a=ease(u/.8)
            for i,(q,sz,co) in enumerate((('《留一盞燈》',84,'#ffe3a6'),('沈安 ・ 鏡中人 ・ 國棟 ・ 小滿',46,'#ffffff'),('故事、對白、詞曲皆為原創',42,'#f3dfd0'),('意念取材自歌曲〈自己的房間〉的情境',36,'#d8c8c0'),('語音與歌聲:電腦合成',36,'#d8c8c0'))): text(c,q,960,330+i*105,sz,co,a*ease((u-i*.35)/.8),sp=6)
        if t<1: c.drawRect(skia.Rect.MakeWH(W,H),P('#000000',1-ease(t)))
        if t>TOTAL-1.4: c.drawRect(skia.Rect.MakeWH(W,H),P('#000000',ease((t-TOTAL+1.4)/1.2)))
        return
    o=1.
    if t<T['stage']+2: o=ease((t-T['stage'])/1.8)
    for a in ACTS:
        if t>=a[0]+3.4: st=a[0]+3.4; o=ease((t-st)/1.5) if t<st+1.6 else o
        if 0<=a[0]-t<1.0: o=1-ease((1.0-(a[0]-t))/.95)
    if T['bows']<=t<T['bows']+2: o=ease((t-T['bows'])/1.5)
    if t>=T['credits']: o=1-ease((t-T['credits'])/1.5)
    if 0<=T['bows']-t<.9: o=1-ease((.9-(T['bows']-t))/.85)
    if o<1: 
        q=min(1,o*1.6); z=(1+(z[0]-1)*q if q<1 else z[0],960+(z[1]-960)*q,540+(z[2]-540)*q)
    c.save(); cam(c,*z); c.clipRect(skia.Rect.MakeLTRB(0,-10,W,H+140))
    if t<ACTS[0][0]:
        c.drawPicture(HALL); dk=ease((t-T['stage_dark'])/1.6); woman(c,960,890,1.05,t,'gown',0,mouth('an',t) if t<T['stage_dark'] else 0,'happy' if t<T['stage_dark']+.8 else 'sad','heart' if t<T['stage_dark'] else 'bow')
        dim(c,[(960,600,1000,'#ffdcc0',.8*(1-dk)),(960,640,360,'#fff0d8',1-.25*dk)],'#4a4062' if dk<.01 else '#%02x%02x%02x'%(int(74-60*dk),int(64-50*dk),int(98-70*dk)))
        spot(c,960,895,170,1-.45*dk)
        if dk<1: 
            for k,(x,q) in enumerate(((420,'#ff7f9f'),(1500,'#8fb0ff'))): spot(c,x+math.sin(t*.8+k)*60,890,130,.7*(1-dk),q,top=((960-x)*-.4,-60))
        particles(c,t,(1-dk)*1.4)
    elif t>=T['bows']:
        c.drawPicture(HALL); u=t-T['bows']-2; b=max(0,math.sin(max(0,min(1,(u-.6)/2.4))*math.pi))*22; b2=max(0,math.sin(max(0,min(1,(u-3.4)/2))*math.pi))*22; b=max(b,b2)
        for x,f in ((560,lambda:man(c,0,0,.95,t,.2,0,'happy','stand')),(820,lambda:woman(c,0,0,1,t,'pj',0,0,'happy','bow')),(1090,lambda:woman(c,0,0,1,t,'gown',0,0,'happy','bow')),(1330,lambda:girl(c,0,0,1.05,t,-.2,0,'happy',wave=b<2))):
            c.save(); c.translate(x,888); c.scale(1,1-b*.009); c.skew(-b*.004,0); f(); c.restore()
        dim(c,[(960,560,1100,'#ffe6cc',1)]+[(x,640,330,'#ffe6cc',.8) for x in(560,820,1090,1330)],'#6a5a70'); [spot(c,x,892,150,.6) for x in(560,820,1090,1330)]; particles(c,t,1.4,'#ffd0dc')
    else: roomscene(c,t)
    stagewrap(c,o,t); c.restore()
    # 暗角
    c.drawRect(skia.Rect.MakeWH(W,H),P('#ffffff',1,shader=rad(960,520,1180,[C('#000000',0),C('#000000',0),C('#000000',.55)],[0,.6,1])))
    subtitle(c,t)
def rend(a,b,out):
    s=skia.Surface(W,H); p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-threads','2',out],stdin=subprocess.PIPE)
    buf=np.zeros((H,W,4),np.uint8)
    for i in range(a,b):
        with s as c: frame(c,i/FPS)
        s.readPixels(skia.ImageInfo.Make(W,H,skia.kBGRA_8888_ColorType,skia.kPremul_AlphaType),buf); p.stdin.write(buf.tobytes())
    p.stdin.close(); p.wait()
if __name__=='__main__':
    if sys.argv[1]=='seg': rend(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
    else:
        import time
        s=skia.Surface(W,H)
        for a in sys.argv[2:]:
            t0=time.time()
            with s as c: frame(c,float(a))
            s.makeImageSnapshot().save(f'{sys.argv[1]}_{float(a):07.2f}.png'); print(a,round(time.time()-t0,3))
