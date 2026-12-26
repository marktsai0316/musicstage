import subprocess,sys,json,math,time
n=math.ceil(json.load(open('timeline.json',encoding='utf8'))['total']*24); k=24; t=time.time()
E=[round(i*n/k) for i in range(k+1)]; q=list(range(k)); r={}; bad=[]
while q or r:
    while q and len(r)<7:
        i=q.pop(0); r[i]=subprocess.Popen([sys.executable,'render.py','seg',str(E[i]),str(E[i+1]),f'seg{i:02d}.mp4'])
    for i,p in list(r.items()):
        if p.poll() is not None:
            print('seg',i,p.returncode,round(time.time()-t),flush=True); bad+=[i]*(p.returncode!=0); del r[i]
    time.sleep(.5)
open('list.txt','w').write(''.join(f"file 'seg{i:02d}.mp4'\n" for i in range(k)))
sys.exit(1 if bad else subprocess.call(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','list.txt','-i','mix.wav','-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-15:TP=-1.5:LRA=11','-ar','48000','-c:a','aac','-b:a','192k','-movflags','+faststart','final.mp4']))
