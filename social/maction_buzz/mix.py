import json,sys,numpy as np,wave
n=sys.argv[1];SR=48000;D=json.load(open('timing.json'))[n];w=wave.open(f'vo/{n}.wav');v=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768.
v=np.interp(np.arange(len(v)*2)/2,np.arange(len(v)),v);N=len(v);rng=np.random.default_rng(3);m=np.zeros(N);fx=np.zeros(N)
def add(b,x,t,g=1):
    i=int(t*SR)
    if 0<=i<N:x=x[:N-i];b[i:i+len(x)]+=x*g
T=lambda d:np.arange(int(d*SR))/SR
def lp(x,k):c=np.ones(k)/k;return np.convolve(x,c,'same')
pl=lambda f,d=.4:(np.sin(2*np.pi*f*T(d))+.35*np.sin(4*np.pi*f*T(d)))*np.exp(-T(d)*11)
kick=np.sin(2*np.pi*(50*T(.25)+35*(1-np.exp(-T(.25)*30))/30*3))*np.exp(-T(.25)*14);hat=(lambda x:x-lp(x,6))(rng.normal(size=int(.06*SR)))*np.exp(-T(.06)*70)
b=60/96;root={'0':57,'1':52,'2':50,'3':48,'4':55}.get(n[0],52);hz=lambda q:440*2**((q-69)/12);prog=[0,-4,3,-2];t=0;k=0
while t<N/SR-.4:
    ch=root+prog[(k//8)%4];mn=[0,7,12,15,12,7,3,7][k%8];add(m,pl(hz(ch+mn+12)),t,.22)
    if k%8==0:add(m,np.sin(2*np.pi*hz(ch-12)*T(b*3.6))*np.exp(-T(b*3.6)*1.1),t,.35)
    if k%4==0:add(m,kick,t,.5)
    if k%2:add(m,hat,t,.12)
    t+=b/2;k+=1
wh=lp(rng.normal(size=int(.35*SR)),14)*np.sin(np.pi*T(.35)/.35)**2;boom=np.sin(2*np.pi*(38*T(.9)+3*(1-np.exp(-T(.9)*12))))*np.exp(-T(.9)*5)
z=T(3.2);roar=lp(rng.normal(size=len(z)),9)*np.minimum(1,z*4)*np.exp(-np.maximum(0,z-1)*1.6);horn=lambda f:np.sign(np.sin(2*np.pi*f*T(.5)))*np.minimum(1,T(.5)*30)*np.exp(-T(.5)*5)
last=None
for L in D['lines']:
    s=L['scene'];t0=max(0,L['t0']-.06)
    if s!=last:
        add(fx,wh,max(0,t0-.12),1.5)
        k=s.split(':')[0];o={'td':1.9,'fumble':2.6,'fg':2.3,'clipwin':0,'perfect':0}.get(k)
        if k=='td' and s.count(',')==6:o=float(s.split(',')[-1])
        if s=='fumble:late':add(fx,boom,t0+6.315,.6);o=None
        if s.startswith('card:IOWA,25'):o=.9
        if o is not None:add(fx,roar,t0+o,1.5);add(fx,boom,t0+o,.35)
        if k in('vs','boss','curse','bigU','ice','wmu'):add(fx,boom,t0+(.45 if k=='vs' else 0),.6)
        try:hits=[float(q) for q in s.split(':')[1].split(',')]
        except (IndexError,ValueError):hits=[]
        if k in('graves','killer'):
            for q in hits:add(fx,boom,t0+q,.6)
        if k=='pick':
            for q in hits[1:]:add(fx,pl(880,.3),t0+q,.5);add(fx,boom,t0+q,.3)
        if k=='comeback':add(fx,roar,t0+hits[2]+.45,1.5);add(fx,boom,t0+hits[2]+.45,.5)
        if k in('crime','survivor'):add(fx,boom,t0+(hits[0] if hits else 0),.7)
        if k=='party':add(fx,roar,t0,1)
        last=s
    if 'fx' in L:                       # meme sound on a word: "fx":"boing@word" in the script, sounds in sfx/
        q=wave.open(f"sfx/{L['fx'][0]}.wav");y=np.frombuffer(q.readframes(q.getnframes()),'<i2').reshape(-1,q.getnchannels()).mean(1)/32768.;r=q.getframerate()
        y=np.interp(np.arange(int(len(y)*SR/r))*r/SR,np.arange(len(y)),y)[:int(1.8*SR)];y=y*np.minimum(1,np.arange(len(y))[::-1]/(.15*SR));add(fx,y/np.abs(y).max(),L['fx'][1],.55)
    if L['mood']=='shock':add(fx,horn(196),t0,.05);add(fx,horn(208),t0,.05)
e=np.sqrt(lp(v**2,4801));duck=1-.6*np.clip(e/.08,0,1);a=v+.24*m*lp(duck,2401)+.55*fx*(.55+.45*duck);a=np.tanh(a*.95)
o=wave.open(f'vo/{n}.mix.wav','w');o.setparams((1,2,SR,0,'NONE',''));o.writeframes((a/np.abs(a).max()*.95*32767).astype('<i2').tobytes());print(n,'mixed',round(N/SR,1))
