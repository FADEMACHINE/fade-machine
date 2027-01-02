import json,re,sys,numpy as np,soundfile as sf,os
from kokoro_onnx import Kokoro
k=Kokoro('voice/model.onnx','voice/voices.bin');S=json.load(open(sys.argv[1]));SR=24000;SP=float(sys.argv[2]) if len(sys.argv)>2 else 1.12;os.makedirs('vo',exist_ok=True);out={}
fix=lambda t:t.replace("BYU's","B Y U's").replace("BYU","B Y U").replace("just, The.","just, thee.").replace("The U.","Thee U.").replace("INTO","into").replace("WHAT","what").replace("LEFT?","left?").replace("SO mad","so mad").replace("just, tah","just, tah")
def trim(a):
    e=np.abs(a)>.012;i=np.flatnonzero(e);return a[max(0,i[0]-int(.02*SR)):i[-1]+int(.05*SR)]
for n,d in S.items():
    buf=[np.zeros(int(.12*SR))];t=.12;L=[]
    for ln in d['lines']:
        who,tx,sc=ln[:3];a,_=k.create(fix(tx),voice='bm_george' if who=='C' else 'am_puck',speed=SP,lang='en-gb' if who=='C' else 'en-us');a=trim(a);a=a/np.abs(a).max()*.9
        # word timing: split at real pauses, then share time by letters
        ws=tx.split();h=int(.01*SR);env=np.array([np.sqrt(np.mean(a[i:i+h]**2)) for i in range(0,len(a)-h,h)]);
        gaps=[];i=0
        while i<len(env):
            if env[i]<.02:
                j=i
                while j<len(env) and env[j]<.02:j+=1
                if j-i>=9 and i>3 and j<len(env)-3:gaps.append((j-i,i*.01,j*.01))
                i=j
            else:i+=1
        br=[q for q,w in enumerate(ws[:-1]) if w[-1] in',.?!'];dur=len(a)/SR
        gs=sorted(sorted(gaps,reverse=True)[:len(br)],key=lambda g:g[1]) if len(gaps)>=len(br) else []
        W=[];seg=[];s0=0;st=0.
        cuts=[(b+1,g) for b,g in zip(br,gs)] if gs else []
        for e,g in cuts+[(len(ws),(0,dur,dur))]:
            part=ws[s0:e];wt=[len(re.sub(r'\W','',w))+1.6+(4 if w.strip('.,?!').isupper() and len(w)>2 and w.strip('.,?!') in('BYU','ACC','SEC') else 0) for w in part];tot=sum(wt);c=st
            for w,x in zip(part,wt):W.append([w,round(t+c,3)]);c+=(g[1]-st)*x/tot
            st=g[2];s0=e
        L.append(dict(who=who,text=tx,scene=sc,mood=ln[3] if len(ln)>3 else '',t0=round(t,3),t1=round(t+dur,3),words=W,**(ln[4] if len(ln)>4 else {})));buf.append(a);t+=dur
        gap=(.13 if who=='R' else .16)+(ln[4].get('gap',0) if len(ln)>4 else 0);buf.append(np.zeros(int(gap*SR)));t+=int(gap*SR)/SR
    # "@word" in a scene = when that word is said, in seconds from the scene's start
    raw=[o['scene'] for o in L];wd=lambda w:re.sub(r'[,.?!]','',w)
    for i,o in enumerate(L):
        ws=[(wd(w),c) for w,c in o['words']]
        if 'fx' in o:
            q,w=o['fx'].split('@');o['fx']=[q,round(o['t0'] if w=='0' else dict(ws)[w],3)]
        if '@' in raw[i]:
            g=dict([(wd(w),c) for x,r in zip(L,raw) if r==raw[i] for w,c in x['words']][::-1]);q0=raw.index(raw[i])
            o['scene']=re.sub(r'@(\w+)',lambda m:'%.2f'%(g[m[1]]-L[q0]["t0"]+.06),raw[i])
    buf.append(np.zeros(int(.9*SR)));a=np.concatenate(buf);sf.write(f'vo/{n}.wav',a,SR);h=SR//30;amp=[float(np.sqrt(np.mean(a[i:i+h]**2))) for i in range(0,len(a),h)]
    out[n]=dict(title=d['title'],dur=len(a)/SR,lines=L,amp=[round(x,3) for x in amp]);print(n,round(len(a)/SR,1),'s')
json.dump(out,open('timing.json','w'))
