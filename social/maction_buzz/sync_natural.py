# Natural voices: one vidIQ dialogue recording (George + Chris, audio tags, no speed-up), cut into lines and timed with a free speech recogniser.
# usage: python sync_natural.py <reel-id> voice.mp3 scripts/<name>.json voice.words.json   (words.json = [[start, word], ...] from asr_words.py)
# Writes vo/<id>.wav and replaces that reel in timing.json. Keeps the actor's own pauses, up to MAXGAP.
import json,re,sys,os,difflib,subprocess,wave,numpy as np
n,src,script,wf=sys.argv[1:5];SR=24000;MAXGAP=.5
S=json.load(open(script))[n];L=S['lines'];H=json.load(open(wf))
A=np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-i',src,'-ac','1','-ar',str(SR),'-f','s16le','-'],capture_output=True).stdout,'<i2')/32768.
clean=lambda s:re.sub(r'\[[^\]]*\]\s*','',s).strip();nz=lambda s:re.sub(r'\W','',s).lower()
want=[(i,w) for i,l in enumerate(L) for w in clean(l[1]).split()]
a=[nz(w) for _,w in want];b=[nz(w) for _,w in H];T=[None]*len(a)
for m in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks():
    for k in range(m.size):T[m.a+k]=H[m.b+k][0]
miss=[want[i][1] for i,t in enumerate(T) if t is None];print('words not matched:',miss)
known=[(i,t) for i,t in enumerate(T) if t is not None];T=list(np.interp(range(len(T)),[i for i,_ in known],[t for _,t in known]))
h=int(.01*SR);e=np.array([np.sqrt(np.mean(A[i:i+h]**2)) for i in range(0,len(A)-h,h)]);th=max(.006,np.percentile(e,95)*.05)
# cut between lines at the quietest spot just before the next line's first word
first=[next(k for k,(i,_) in enumerate(want) if i==j) for j in range(len(L))];cuts=[0.]
for j in range(1,len(L)):
    t1=T[first[j]];t0=max(T[first[j]-1]+.12,t1-1.6);r=e[int(t0/.01):max(int(t0/.01)+1,int(t1/.01)+6)];q=np.convolve(r,np.ones(5)/5,'same');best=np.flatnonzero(q<=max(th,q.min()*1.05))
    # a laugh, sigh or gasp belongs to the line it starts: cut at the first quiet spot after the previous word
    cuts.append(t0+.01*(best[min(6,len(best)-1)]))
cuts.append(len(A)/SR)
ref=20*np.log10(np.sqrt(np.mean(A**2)));buf=[np.zeros(int(.1*SR))];t=.1;out=[]
for j,(who,tx,sc,*r) in enumerate(L):
    o=r[1] if len(r)>1 else {};x=A[int(cuts[j]*SR):int(cuts[j+1]*SR)];ee=e[int(cuts[j]/.01):int(cuts[j+1]/.01)];on=np.flatnonzero(ee>th);s0=max(0,on[0]-4);s1=min(len(ee),on[-1]+9);keep=[];p=s0;i=s0
    while i<s1:                         # shorten only the very long pauses
        if ee[i]<th:
            k=i
            while k<s1 and ee[k]<th:k+=1
            if (k-i)*.01>MAXGAP:keep.append((p,i+int(MAXGAP*50)));p=k-int(MAXGAP*50)
            i=k
        else:i+=1
    keep.append((p,s1));ids=[k for k,(q,_) in enumerate(want) if q==j];W=[]
    def at(z):
        f=(z-cuts[j])/.01;d=0
        for u,v in keep:
            if f<u:return d*.01
            if f<=v:return (d+f-u)*.01
            d+=v-u
        return d*.01
    y=np.concatenate([x[u*h:v*h] for u,v in keep]);f=min(len(y)//3,int(.008*SR));y[:f]*=np.linspace(0,1,f);y[-f:]*=np.linspace(1,0,f);dur=len(y)/SR
    lv=20*np.log10(np.sqrt(np.mean(y**2)));y=np.tanh(y*10**(max(0,ref-4-lv)/20))   # lift whispers so phones can hear them
    for k in ids:W.append([want[k][1],round(t+at(T[k]),3)])
    out.append(dict(who=who,text=clean(tx),scene=sc,mood=r[0] if r else '',t0=round(t,3),t1=round(t+dur,3),words=W,**o));buf.append(y);t+=dur
    real=cuts[j+1]+0-(cuts[j]+s1*.01);gp=min(.3,max(.05,real*.6))+o.get('gap',0);buf.append(np.zeros(int(gp*SR)));t+=int(gp*SR)/SR
buf.append(np.zeros(int(.8*SR)));a=np.concatenate(buf)
w=wave.open(f'vo/{n}.wav','w');w.setparams((1,2,SR,0,'NONE',''));w.writeframes((a/np.abs(a).max()*.95*32767).astype('<i2').tobytes())
wd=lambda w:re.sub(r'[,.?!]','',w);raw=[o['scene'] for o in out]
for i,o in enumerate(out):
    ws={}
    for w_,c in o['words']:ws.setdefault(wd(w_),c)
    if 'fx' in o:
        q,w_=o['fx'].split('@');o['fx']=[q,round(o['t0'] if w_=='0' else ws[w_],3)]
    if '@' in raw[i]:
        g={}
        for z,r in zip(out,raw):
            if r==raw[i]:
                for w_,c in z['words']:g.setdefault(wd(w_),c)
        q0=raw.index(raw[i]);o['scene']=re.sub(r'@(\w+)',lambda m:'%.2f'%(g[m[1]]-out[q0]['t0']+.06),raw[i])
D=json.load(open('timing.json')) if os.path.exists('timing.json') else {};F=SR//30
D[n]=dict(title=S['title'],dur=len(a)/SR,lines=out,amp=[round(float(np.sqrt(np.mean((a[i:i+F]/np.abs(a).max()*.9)**2))),3) for i in range(0,len(a),F)]);json.dump(D,open('timing.json','w'));print(n,round(len(a)/SR,1),'s')
for o in out:print(o['t0'],o['t1'],o['who'],o['text'][:40],o['scene'][:40],o.get('fx',''))
