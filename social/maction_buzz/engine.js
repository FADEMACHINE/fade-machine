const c=document.getElementById('c'),X=c.getContext('2d'),R='#e10600',W=1080;let TOP=230,BOT=1000;
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),eo=x=>1-Math.pow(1-cl(x),3),lerp=(a,b,p)=>a+(b-a)*p,ss=x=>{x=cl(x);return x*x*(3-2*x)};
const back=x=>{x=cl(x);return 1+2.9*Math.pow(x-1,3)+1.9*Math.pow(x-1,2)};
const rnd=n=>{const s=Math.sin(n*127.1+311.7)*43758.5453;return s-Math.floor(s)};
const T={TOL:['Toledo','#15397f','#ffcd00'],BUF:['Buffalo','#0a63c4','#ffffff'],OHIO:['Ohio','#0f6b42','#ffffff'],JSU:['Jax State','#c40000','#ffffff'],TEM:['Temple','#a41e35','#ffffff'],BALL:['Ball State','#ba0c2f','#ffffff'],BG:['Bowling Green','#e04a00','#4f2c1d']};
// ---- camera
let cam={y:-16,h:6,x:0,hy:1190,f:1150};
const P=(x,y,z=0)=>{const d=Math.max(.6,y-cam.y),s=cam.f/d;return[W/2+(x-cam.x)*s,cam.hy+(cam.h-z)*s,s,d]};
const quad=(x0,x1,y0,y1,col)=>{y0=Math.max(y0,cam.y+1);y1=Math.max(y1,cam.y+1);if(y1<=y0)return;const a=P(x0,y0),b=P(x1,y0),d=P(x1,y1),e=P(x0,y1);X.fillStyle=col;X.beginPath();X.moveTo(a[0],a[1]);X.lineTo(b[0],b[1]);X.lineTo(d[0],d[1]);X.lineTo(e[0],e[1]);X.fill()};
const ezc={};function ez(name,col,trim){const k=name;if(!ezc[k]){const o=document.createElement('canvas');o.width=1600;o.height=300;const g=o.getContext('2d');g.fillStyle=col;g.fillRect(0,0,1600,300);g.fillStyle=trim=='#4f2c1d'?'#fff':trim;g.font='230px Anton';g.textAlign='center';g.textBaseline='middle';g.fillText(name.toUpperCase(),800,160,name.length>9?700:480);ezc[k]=o}return ezc[k]}
function field(home,t,hype){ // home = team whose end zone this is
 X.save();X.beginPath();X.rect(0,TOP,W,BOT-TOP);X.clip();
 let g=X.createLinearGradient(0,TOP,0,cam.hy+60);g.addColorStop(0,'#07080c');g.addColorStop(1,'#1a1d26');X.fillStyle=g;X.fillRect(0,TOP,W,BOT-TOP);
 for(let i=0;i<1300;i++){const x=(rnd(i)-.5)*110,r=Math.floor(rnd(i+5000)*20),yy=17+r*1.1,z=1.8+r*1.15+(hype?Math.abs(Math.sin(t*11+i))*0.7*hype:0),p=P(x,yy,z);if(p[0]<-9||p[0]>W+9||p[1]<TOP)continue;const q=rnd(i+900);X.fillStyle=q<.34?home[1]:q<.5?home[2]:q<.75?'#5a5f6e':'#8b8f9c';X.globalAlpha=.55+.45*rnd(i+Math.floor(t*6));const s=Math.max(3,p[2]*.42);X.fillRect(p[0],p[1],s,s*1.15)}
 X.globalAlpha=1;for(let i=0;i<6;i++)if(hype&&rnd(i+Math.floor(t*14)*7)>.45){const x=rnd(i*3+Math.floor(t*14))*W,y=TOP+20+rnd(i*9+Math.floor(t*14))*150;const f=X.createRadialGradient(x,y,0,x,y,34);f.addColorStop(0,'#fff');f.addColorStop(1,'#fff0');X.fillStyle=f;X.fillRect(x-34,y-34,68,68)}
 quad(-90,90,cam.y,15,'#14532a');{const a=P(-90,15,1.5),b=P(90,15);X.fillStyle='#0c0d12';X.fillRect(0,a[1],W,b[1]-a[1]);X.fillStyle=R;X.fillRect(0,a[1],W,Math.max(3,a[2]*.12))}
 for(let y=-70;y<0;y+=5)quad(-26.7,26.7,y,y+5,(y/5)%2?'#1f7a3b':'#1a6b33');
 {const im=ez(home[0],home[1],home[2]);const n=260;for(let i=0;i<n;i++){const y0=10-i*10/n,y1=10-(i+1)*10/n;if(y1<cam.y+1)break;const a=P(-26.7,y0),b=P(26.7,y0),e=P(0,y1);X.drawImage(im,0,i*300/n,1600,300/n,a[0],a[1],b[0]-a[0],e[1]-a[1]+1)}}
 const w='#ffffffdd';for(let y=-70;y<0;y+=5)quad(-26.7,26.7,y-.09,y+.09,w);quad(-26.7,26.7,-.14,.14,'#fff');quad(-26.7,26.7,9.9,10.1,w);quad(-27.3,-26.7,cam.y,10,w);quad(26.7,27.3,cam.y,10,w);
 for(let y=-69;y<0;y++)if(y%5)for(const x of[-26,-6.2,6.2,26])quad(x-.35,x+.35,y-.06,y+.06,w);
 X.fillStyle='#fffc';X.textAlign='center';X.textBaseline='middle';for(let y=-60;y<0;y+=10)for(const x of[-15,15]){if(y<cam.y+3)continue;const p=P(x,y+.2);X.save();X.translate(p[0],p[1]);X.scale(p[2]/100,p[2]*cam.h/p[3]/100*1.0);X.font='210px Anton';X.fillText(String(y<-50?100+y:-y),0,0);X.restore()}
 X.restore()}
function post(hit){const p=(x,z)=>P(x,10,z);X.save();X.beginPath();X.rect(0,TOP,W,BOT-TOP);X.clip();const s=P(0,10)[2];X.strokeStyle=hit?'#fff':'#ffd21a';X.shadowColor='#ffd21a';X.shadowBlur=hit?50:8;X.lineWidth=Math.max(5,s*.2);X.lineCap='round';X.beginPath();const L=(a,b)=>{X.moveTo(a[0],a[1]);X.lineTo(b[0],b[1])};L(p(0,0),p(0,3.33));L(p(-3.1,3.33),p(3.1,3.33));L(p(-3.1,3.33),p(-3.1,15));L(p(3.1,3.33),p(3.1,15));X.stroke();X.restore()}
function ball(x,y,z,rot,tr){const p=P(x,y,z),s=Math.max(20,p[2]*.62);if(p[3]<1)return;
 if(z<9){const q=P(x,y,0);X.fillStyle='#0005';X.beginPath();X.ellipse(q[0],q[1],s*.55,s*.18,0,0,7);X.fill()}
 X.save();X.translate(p[0],p[1]);X.rotate(rot);if(tr){X.shadowColor='#fff';X.shadowBlur=26}X.fillStyle='#8a4418';X.beginPath();X.moveTo(-s*.72,0);X.quadraticCurveTo(0,-s*.68,s*.72,0);X.quadraticCurveTo(0,s*.68,-s*.72,0);X.fill();X.shadowBlur=0;X.strokeStyle='#fff';X.lineWidth=Math.max(2,s*.07);X.beginPath();X.moveTo(-s*.24,0);X.lineTo(s*.24,0);for(const i of[-.16,0,.16]){X.moveTo(s*i,-s*.1);X.lineTo(s*i,s*.1)}X.moveTo(-s*.45,-s*.2);X.lineTo(-s*.45,s*.2);X.moveTo(s*.45,-s*.2);X.lineTo(s*.45,s*.2);X.stroke();X.restore()}
function trail(fn,p,col){for(let i=14;i>0;i--){const q=p-i*.016;if(q<0)continue;const b=fn(q),s=P(...b);if(s[3]<5.5||s[1]<TOP+8)continue;X.globalAlpha=(1-i/15)*.55;X.fillStyle=col;X.beginPath();X.arc(s[0],s[1],Math.max(6,s[2]*.26)*(1-i/18),0,7);X.fill()}X.globalAlpha=1}
// billboard player. pose: run, set, up (arms raised), throw, dive, kick
function man(x,y,z,team,pose,ph,o={}){const p=P(x,y,z),s=p[2];if(p[3]<5.2)return;const J=team[1],K=team[2];const q=P(x,y,0);X.fillStyle='#0005';X.beginPath();X.ellipse(q[0],q[1],s*.6,s*.17,0,0,7);X.fill();
 X.save();X.translate(p[0],p[1]);X.scale(s*1.12,s*1.12);if(pose=='dive')X.rotate((o.dir||1)*1.15);else if(pose=='run')X.rotate(Math.sin(ph)*.05);X.lineCap='round';X.lineJoin='round';
 const ln=(w,col,...pt)=>{X.strokeStyle=col;X.lineWidth=w;X.beginPath();X.moveTo(pt[0],pt[1]);for(let i=2;i<pt.length;i+=2)X.lineTo(pt[i],pt[i+1]);X.stroke()};
 const S='#e9c4a0',sk=o.sk||['#7a4a2b','#c98d62','#5a3520'][Math.floor(rnd(x*7.3+(o.id||0))*3)];const pants=K=='#ffffff'?'#f1f1f4':K;
 let l=.0,r=.0;if(pose=='run'||pose=='kick'){l=Math.sin(ph)*.42;r=-l}
 const leg=(sx,k)=>{const lift=Math.max(0,k);ln(.23,pants,sx,-.92,sx*1.15,-.52+(-lift*.35));ln(.18,'#f4f4f4',sx*1.15,-.52-lift*.35,sx*1.2,-.12-lift*.75);ln(.2,'#111',sx*1.2,-.08-lift*.75,sx*1.2+.05,-.06-lift*.75)};
 if(pose=='set'){ln(.24,pants,-.16,-.85,-.34,-.5);ln(.24,pants,.16,-.85,.34,-.5);ln(.18,'#f4f4f4',-.34,-.5,-.32,-.1);ln(.18,'#f4f4f4',.34,-.5,.32,-.1)}else{leg(-.17,l);leg(.17,r)}
 X.fillStyle=J;X.beginPath();X.roundRect(-.38,-1.62,.76,.78,.2);X.fill();X.fillStyle=K=='#4f2c1d'?'#fff':K;X.fillRect(-.36,-1.0,.72,.07);
 const am=(a,b)=>{ln(.2,J,a*.4,-1.45,a*b[0],b[1]);ln(.15,sk,a*b[0],b[1],a*b[2],b[3])};
 if(pose=='up'){const w=Math.sin(ph*1.3)*.08;am(-1,[.58,-1.85,.5+w,-2.3]);am(1,[.58,-1.85,.5-w,-2.3])}
 else if(pose=='run'){am(-1,[.56,-1.2+l*.3,.36,-1.05+l*.6]);am(1,[.56,-1.2+r*.3,.36,-1.05+r*.6])}
 else if(pose=='throw'){am(-1,[.6,-1.3,.8,-1.5]);am(1,[.6,-1.7,.45+ph*.3,-2.15+ph*.5])}
 else am(-1,[.6,-1.2,.66,-1.5]),am(1,[.6,-1.2,.66,-1.5]);
 X.fillStyle=J;X.beginPath();X.arc(0,-1.86,.27,0,7);X.fill();X.fillStyle=K=='#4f2c1d'?'#fff':K;X.fillRect(-.045,-2.13,.09,.4);
 if(o.face){X.fillStyle=sk;X.beginPath();X.roundRect(-.15,-1.88,.3,.2,.05);X.fill();ln(.04,'#ddd',-.18,-1.74,.18,-1.74)}
 if(o.ball){X.fillStyle='#8a4418';X.beginPath();X.ellipse(.42,-1.15,.2,.12,-.6,0,7);X.fill()}
 X.restore()}
function confetti(t,cols,n=130){for(let i=0;i<n;i++){const a=rnd(i)*6.283,v=300+rnd(i+77)*760,x=540+Math.cos(a)*v*t*(1-.25*t)+Math.sin(t*6+i)*12,y=1230+Math.sin(a)*v*.7*t-520*t+620*t*t;if(y<TOP-40)continue;X.save();X.translate(x,y);X.rotate(t*8+i);X.globalAlpha=cl(2.2-t);X.fillStyle=[cols[1],cols[2],'#fff',R][i%4];X.fillRect(-9,-5,18,10*Math.abs(Math.cos(t*9+i))+2);X.restore()}}
function txt(s,x,y,sz,col,al='left',f='Anton',maxw){X.font=`${f=='BC'?'700 ':''}${sz}px ${f}`;X.textAlign=al;X.textBaseline='middle';X.fillStyle=col;X.fillText(s.toUpperCase(),x,y,maxw)}
function slam(s,dt,y,sz,col,bgc){if(dt<0)return;const k=dt<.16?2.1-1.1*eo(dt/.16):1+.03*Math.sin(dt*14);X.save();X.translate(540,y);X.scale(k,k);X.rotate(-.045);X.globalAlpha=cl(dt/.06);X.font=`${sz}px Anton`;const w=Math.min(980,X.measureText(s.toUpperCase()).width+70);X.fillStyle=bgc;X.shadowColor='#000a';X.shadowBlur=30;X.fillRect(-w/2,-sz*.68,w,sz*1.36);X.shadowBlur=0;txt(s,0,4,sz,col,'center','Anton',930);X.restore()}
// ---- kicks
function kick(len,p,by,opp,home,t,hit,lat=.9){const y0=10-len,ye=26,pk=len>40?10.5:len>30?9.5:9;const fn=q=>{const u=cl(q,0,1.25);return[lerp(0,lat*1.7,u),lerp(y0,ye,u),4*pk*u*(1-u)+.15]};
 const b=fn(Math.max(0,p));cam.y=Math.min(lerp(y0-9,-7.5,ss(p*1.35)),b[1]-7);cam.h=p>0?Math.max(lerp(3.6,4.4,ss(p*1.35)),b[2]-1.1):3.6;cam.x=0;
 field(home,t,hit);const pp=(10-y0)/(ye-y0),behind=p>pp;if(behind&&p<1.1)ball(...b,p*26,1);post(hit&&p>pp&&p<pp+.35);
 for(let i=0;i<6;i++){const x=(i-2.5)*1.7;man(x,y0+7.6,p>0?Math.sin(cl(p*4)*3.14)*.7:0,opp,'up',i,{face:1,id:i})}for(let i=0;i<6;i++)man((i-2.5)*1.7,y0+6.2,0,by,'set',0,{id:i+9});
 if(p<.3)man(-.9+cl(p*3+1)*.3,y0-1.1,0,by,'kick',p<0?2+p*8:1.57,{id:3});
 if(!behind){if(p>0)trail(fn,p,'#fff');ball(...b,p*26,1)}return pp}
