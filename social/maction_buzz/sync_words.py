# Better sync than sync.py: uses real word times from vidIQ `transcribe_media` (1 credit), so captions and animations land on the word.
# usage: python sync_words.py <reel-id> voice.wav scripts/<name>.json words.txt [first-last word numbers to cut, e.g. 71-72]
# words.txt = the transcript's `words` strings joined together ("0.14 Somebody 0.42 just 2.90-3.66 football. ...")
import json,re,sys,numpy as np,wave,subprocess
n,src,script,wf=sys.argv[1:5];SR=24000;TEMPO=1.06;MAXGAP=.32
S=json.load(open(script));L=S['lines']
W=[[float(a),float(b) if b else None,w] for a,b,w in re.findall(r'(\d+\.\d+)(?:-(\d+\.\d+))? (\S+)',open(wf).read())]
for i,w in enumerate(W):
    if w[1] is None:w[1]=W[i+1][0]
if len(sys.argv)>5:a,b=map(int,sys.argv[5].split('-'));print('cut:',[w[2] for w in W[a-1:b]]);del W[a-1:b]
want=[w for l in L for w in l[1].split()];assert len(W)==len(want),(len(W),len(want))
nz=lambda s:re.sub(r'\W','',s).lower()
for a,b in zip(W,want):
    if nz(a[2])!=nz(b):print('heard',a[2],'for',b)
raw=subprocess.run(['ffmpeg','-loglevel','error','-i',src,'-ac','1','-ar',str(SR),'-f','s16le','-'],capture_output=True).stdout;A=np.frombuffer(raw,'<i2')/32768.
def tempo(x):
    r=subprocess.run(['ffmpeg','-loglevel','error','-f','s16le','-ar',str(SR),'-ac','1','-i','-','-af',f'atempo={TEMPO}','-f','s16le','-'],input=(np.clip(x,-1,1)*32767).astype('<i2').tobytes(),capture_output=True).stdout;return np.frombuffer(r,'<i2')/32768.
def fade(x):
    k=min(len(x)//2,int(.012*SR));x=x.copy();x[:k]*=np.linspace(0,1,k);x[-k:]*=np.linspace(1,0,k);return x
buf=[np.zeros(int(.1*SR))];t=.1;out=[];p=0
for li,(who,tx,sc,*m) in enumerate(L):
    ws=tx.split();g=W[p:p+len(ws)];p+=len(ws);nxt=W[p][0] if p<len(W) else len(A)/SR
    seg=[];cur=[g[0][0]-.05,None];off=[]
    for i,w in enumerate(g):
        if i and w[0]-g[i-1][1]>MAXGAP:seg.append([cur[0],g[i-1][1]+MAXGAP*.55]);cur=[w[0]-MAXGAP*.45,None]
        off.append((len(seg),w[0]))
    seg.append([cur[0],min(g[-1][1]+.12,nxt-.03)]);st=np.cumsum([0]+[b-a for a,b in seg])
    x=np.concatenate([fade(A[max(0,int(a*SR)):int(b*SR)]) for a,b in seg]);x=x/np.sqrt(np.mean(x**2))*.13;x=tempo(np.clip(x,-1,1));dur=len(x)/SR
    words=[[w,round(t+max(0,(st[k]+a-seg[k][0])/TEMPO),3)] for w,(k,a) in zip(ws,off)]
    out.append(dict(who=who,text=tx,scene=sc,mood=m[0] if m else '',t0=round(t,3),t1=round(t+dur,3),words=words));buf.append(x);t+=dur
    gp=S.get('beats',{}).get(str(li),.09);buf.append(np.zeros(int(gp*SR)));t+=int(gp*SR)/SR
buf.append(np.zeros(int(.8*SR)));a=np.concatenate(buf)
w=wave.open(f'vo/{n}.wav','w');w.setparams((1,2,SR,0,'NONE',''));w.writeframes((a/np.abs(a).max()*.95*32767).astype('<i2').tobytes())
raw=[o['scene'] for o in out]
for i,o in enumerate(out):
    if '@' not in raw[i]:continue
    k=raw.index(raw[i]);ws=[(re.sub(r'[,.?!]','',q),c) for x,r in zip(out,raw) if r==raw[i] for q,c in x['words']]
    o['scene']=re.sub(r'(@+)([\w-]+)',lambda m:'%.2f'%([c for q,c in ws if q==m[2]][len(m[1])-1]-out[k]['t0']+.06),raw[i])
H=SR//30;json.dump({n:dict(title=S['title'],dur=len(a)/SR,lines=out,amp=[round(float(np.sqrt(np.mean(a[i:i+H]**2))),3) for i in range(0,len(a),H)])},open('timing.json','w'));print(n,round(len(a)/SR,1),'s');[print(o['t0'],o['scene']) for o in out]
