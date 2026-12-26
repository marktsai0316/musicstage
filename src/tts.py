import asyncio, edge_tts, os, subprocess, json
from play import *
V={'an':('zh-TW-HsiaoChenNeural','-8%','-2Hz'),'mi':('zh-TW-HsiaoChenNeural','-14%','-14Hz'),
   'gd':('zh-TW-YunJheNeural','+4%','-4Hz'),'xm':('zh-TW-HsiaoYuNeural','-4%','+55Hz')}
MONO=('zh-TW-HsiaoChenNeural','-18%','-8Hz')
SINGV={'an':'zh-TW-HsiaoChenNeural','mi':'zh-TW-HsiaoChenNeural','gd':'zh-TW-YunJheNeural','xm':'zh-TW-HsiaoYuNeural'}
os.makedirs("tts",exist_ok=True)
jobs={}
k=0
for e in EVENTS:
    if e[0]=='say':
        v=MONO if e[3]=='m' else V[e[1]]
        jobs[f'say{k:03d}']=(e[2],)+v; k+=1
chars=set()
for s in SONGS.values():
    for w,t,n,c in s['lines']:
        for r in w.split('+'):
            for ch in t: chars.add((SINGV[r].split('-')[2][:8],SINGV[r],HOMO.get(ch,ch)))
for a,v,ch in chars: jobs[f'syl_{a}_{ord(ch):x}']=(ch+'。',v,'-20%','+0Hz')
sem=asyncio.Semaphore(2)
async def one(n,j):
    out=f'tts/{n}.wav'
    if os.path.exists(out): return
    async with sem:
        for a in range(8):
            try:
                await edge_tts.Communicate(j[0],j[1],rate=j[2],pitch=j[3]).save(f'tts/{n}.mp3'); break
            except Exception as x:
                err=x; await asyncio.sleep(2+a*2)
        else: print('FAIL',n,j[0],err); return
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'tts/{n}.mp3','-ar','48000','-ac','1',out])
    os.remove(f'tts/{n}.mp3')
async def main():
    await asyncio.gather(*[one(n,j) for n,j in jobs.items()])
asyncio.run(main())
print(len(jobs),'jobs', len([f for f in os.listdir('tts') if f.endswith('.wav')]),'wav')
