# turn a vidIQ dialogue recording + its per-turn timings into vo/<id>.wav and timing.json
import json,re,sys,numpy as np,wave,subprocess
n,mp3,script,turns=sys.argv[1:5];SR=24000;TEMPO=1.12
S=json.load(open(script));T=json.load(open(turns));L=S['lines'];assert len(L)==len(T)
fake=mp3=='none'
if fake:
    a=np.zeros(int((T[-1][0]+T[-1][1]+1)*SR));rng=np.random.default_rng(1)
    for s,d in T:i=int((s+.15)*SR);j=int((s+d-.3)*SR);a[i:j]=rng.normal(size=j-i)*.15
else:
    raw=subprocess.run(['ffmpeg','-loglevel','error','-i',mp3,'-ac','1','-ar',str(SR),'-f','s16le','-'],capture_output=True).stdout;a=np.frombuffer(raw,'<i2')/32768.
h=int(.01*SR)
def rms(x):return np.array([np.sqrt(np.mean(x[i:i+h]**2)) for i in range(0,len(x)-h,h)])
def runs(e,th,mn):
    o=[];i=0
    while i<len(e):
        if e[i]<th:
            j=i
            while j<len(e) and e[j]<th:j+=1
            if j-i>=mn:o.append((i,j))
            i=j
        else:i+=1
    return o
def segcost(c,br,wt,dur):
    talk=dur-sum(q[2]-q[1] for q in c);st=0;p=0;k=0
    for q,b in list(zip(c,br))+[((0,dur,dur),len(wt)-1)]:
        want=(wt[b]-p)/wt[-1]*talk;got=q[1]-st;k+=abs(np.log(max(got,.02)/want))-q[0]*.004;st=q[2];p=wt[b]
    return k
def tempo(x):
    r=subprocess.run(['ffmpeg','-loglevel','error','-f','s16le','-ar',str(SR),'-ac','1','-i','-','-af',f'atempo={TEMPO}','-f','s16le','-'],input=(np.clip(x,-1,1)*32767).astype('<i2').tobytes(),capture_output=True).stdout;return np.frombuffer(r,'<i2')/32768.
buf=[np.zeros(int(.12*SR))];t=.12;out=[]
for (who,tx,sc,*m),(s,d) in zip(L,T):
    x=a[int(s*SR):int((s+d)*SR)];e=rms(x);th=max(.008,e.max()*.06);on=np.flatnonzero(e>th);x=x[max(0,on[0]-3)*h:(on[-1]+8)*h]
    e=rms(x);keep=[];p=0
    for i,j in runs(e,th,26):          # tighten long pauses to ~0.28s
        keep+=[x[p*h:(i+11)*h]];p=j-11
    keep.append(x[p*h:]);x=np.concatenate(keep);x=x/np.abs(x).max()*.85;x=tempo(x)
    dur=len(x)/SR;e=rms(x);th=max(.008,e.max()*.06);g=[(j-i,i*.01,j*.01) for i,j in runs(e,th,10) if i>3 and j<len(e)-6]
    ws=tx.split();br=[q for q,w in enumerate(ws[:-1]) if w[-1] in ',.?!']
    if len(g)>=len(br) and br:
        # choose pauses closest to where the letters say each break should be
        wt=np.cumsum([len(re.sub(r'\W','',w))+1.6 for w in ws]);cuts=[];last=0
        import itertools
        g=sorted(sorted(g,reverse=True)[:max(len(br),min(len(g),len(br)+3))],key=lambda q:q[1]);best=min(itertools.combinations(g,len(br)),key=lambda c:segcost(c,br,wt,dur));cuts=[(b+1,q) for b,q in zip(br,best)]
    else:cuts=[]
    W=[];s0=0;st=0.
    for en,q in cuts+[(len(ws),(0,dur,dur))]:
        part=ws[s0:en];wt=[len(re.sub(r'\W','',w))+1.6 for w in part];c=st
        for w,k in zip(part,wt):W.append([w,round(t+c,3)]);c+=(q[1]-st)*k/sum(wt)
        st=q[2];s0=en
    out.append(dict(who=who,text=tx,scene=sc,mood=m[0] if m else '',t0=round(t,3),t1=round(t+dur,3),words=W));buf.append(x);t+=dur;gp=.12 if who=='R' else .15;buf.append(np.zeros(int(gp*SR)));t+=int(gp*SR)/SR
buf.append(np.zeros(int(.9*SR)));a=np.concatenate(buf)
w=wave.open(f'vo/{n}.wav','w');w.setparams((1,2,SR,0,'NONE',''));w.writeframes((a/np.abs(a).max()*.95*32767).astype('<i2').tobytes())
# "@word" in a scene = when that word is said, in seconds from the scene's start ("@@word" = second time it's said)
raw=[o['scene'] for o in out]
for i,o in enumerate(out):
    if '@' not in raw[i]:continue
    k=raw.index(raw[i]);g=[x for x,r in zip(out,raw) if r==raw[i]];ws=[(re.sub(r'[,.?!]','',w),c) for x in g for w,c in x['words']]
    def f(m):return '%.2f'%([c for w,c in ws if w==m[2]][len(m[1])-1]-out[k]['t0']+.06)
    o['scene']=re.sub(r'(@+)([\w-]+)',f,raw[i])
H=SR//30;json.dump({n:dict(title=S['title'],dur=len(a)/SR,lines=out,amp=[round(float(np.sqrt(np.mean(a[i:i+H]**2))),3) for i in range(0,len(a),H)])},open('timing.json','w'));print(n,round(len(a)/SR,1),'s')
