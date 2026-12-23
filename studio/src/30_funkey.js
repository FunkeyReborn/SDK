// ================= Funkey creator =================
// A Funkey is a flip-book of 55 x 62 pictures.  The game jumps to fixed frame numbers, so the layout below is not a choice:
//   1 idle clip · 2-4 faces · 5-84 eight walks of 10 · 85-92 turns · 93 appear · 100 disappear · 105 shake (112 frames)
const FW=55,FH=62,DIRS=['left_down','left','left_up','up','right_up','right','right_down','down'];
const IDLE=[['foot_tapping',10],['tapping',7],['head_move',24],['scratch_head',7],['scratch',17],['look_around',26]];
const SHEET=[...IDLE,['faces',3],...DIRS.map(d=>[d,10]),['turns',8],['shake',7]],SHEET_COLS=26;
const slots=(()=>{const o=[];SHEET.forEach(([k,n],r)=>{for(let i=0;i<n;i++)o.push({k,i,r})});return o})(),slotAt=(k,i)=>slots.findIndex(s=>s.k===k&&s.i===i);
// which way the body looks in a slot
const dirOf=s=>DIRS.includes(s.k)?s.k:s.k==='turns'?['left_down','left_up','up','right_up','right','right_down','right_down','left_down'][s.i]:s.k==='shake'?['right','right_down','down','left_down','down','right_down','right'][s.i]:'down';

// pictures of an existing Funkey, in the order of `slots`
async function readFunkey(u8){const S=await swfOpen(u8);
  const seq=async tags=>{const out=[];let cur=null;for(const [t,d] of tags){if(t===26&&d[0]&2)cur=u16(d,3);if(t===28)cur=null;if(t===1)out.push(cur)}return out};
  const root=await seq(S.tags),spr=async id=>{const o=S.dict.get(id);return o&&o.k==='sprite'?seq(o.tags):[]};
  const pic=async id=>{const o=S.dict.get(id);if(!o)return null;if(o.k==='sprite'){return pic((await seq(o.tags))[0])}if(o.k!=='shape')return null;const f=readShape(o).parts.find(q=>q.fill&&q.fill.b!=null&&q.fill.b!==65535);return f?{c:await swfBits(S,f.fill.b),m:f.fill.m}:null};
  const fit=async id=>{const p=await pic(id);if(!p||!p.c)return null;const c=canvas(FW,FH),g=c2(c);g.imageSmoothingQuality='high';g.drawImage(p.c,p.m[4],p.m[5],p.c.width*p.m[0]/20,p.c.height*p.m[3]/20);return c};
  const lab={};{let f=1;for(const [t,d] of S.tags){if(t===1)f++;else if(t===43)lab[cstr(d,0)[0]]=f}}
  if(!lab.left_down||!lab.turns)throw new Error(T('This file is not a walking Funkey.','Ce fichier n\'est pas un Funkey qui marche.'));
  const idle=await spr(root[0]),shake=lab.shake?await spr(root[lab.shake-1]):[],out=[];let n=0;const at=k=>IDLE.slice(0,IDLE.findIndex(x=>x[0]===k)).reduce((a,x)=>a+x[1],0);
  for(const s of slots){let id;if(IDLE.some(x=>x[0]===s.k))id=idle[at(s.k)+s.i]??idle[0]??root[74];else if(s.k==='faces')id=root[[lab.head,lab.headlib,lab.headlib_][s.i]-1]??(lab.head?root[lab.head-1]:null);else if(s.k==='shake')id=shake[s.i]??root[74+s.i];else id=root[lab[s.k]-1+s.i];
    const c=id!=null?await fit(id):null;if(c)n++;out.push(c)}
  if(n<80)throw new Error(T('Not enough pictures in this file.','Pas assez d\'images dans ce fichier.'));
  return out.map((c,i)=>c||(slots[i].k==='faces'?null:out[slotAt('down',0)]))}

// ---------------- colours
const rgb2hsl=(r,g,b)=>{r/=255;g/=255;b/=255;const M=Math.max(r,g,b),m=Math.min(r,g,b),l=(M+m)/2,d=M-m;if(!d)return [0,0,l];const s=d/(1-Math.abs(2*l-1)||1);let h=M===r?(g-b)/d%6:M===g?(b-r)/d+2:(r-g)/d+4;return [(h*60+360)%360,Math.min(1,s),l]};
const hsl2rgb=(h,s,l)=>{const c=(1-Math.abs(2*l-1))*s,x=c*(1-Math.abs(h/60%2-1)),m=l-c/2,[r,g,b]=h<60?[c,x,0]:h<120?[x,c,0]:h<180?[0,c,x]:h<240?[0,x,c]:h<300?[x,0,c]:[c,0,x];return [(r+m)*255,(g+m)*255,(b+m)*255]};
const hex2rgb=h=>[1,3,5].map(i=>parseInt(h.substr(i,2),16)),rgb2hex=c=>'#'+c.map(v=>clamp(Math.round(v),0,255).toString(16).padStart(2,'0')).join('');
// position of a colour for grouping: its hue counts more than its light (3D shading must stay in one group)
const cpos=(r,g,b)=>{const l=(r+g+b)/3,k=1/(40+l);return [(r-g)*k*2.2,(g-b)*k*2.2,(r-b)*k*1.6,l/255*.55]};
const cdist=(a,b)=>(a[0]-b[0])**2+(a[1]-b[1])**2+(a[2]-b[2])**2+(a[3]-b[3])**2;
function palette(cans,k){const px=[];for(const c of cans){const d=c2(c).getImageData(0,0,c.width,c.height).data;for(let i=0;i<d.length;i+=4*3)if(d[i+3]>200)px.push([d[i],d[i+1],d[i+2],...cpos(d[i],d[i+1],d[i+2])])}
  if(!px.length)return [];let cs=[px[0].slice(3)];while(cs.length<k){let best=null,bd=-1;for(let i=0;i<px.length;i+=5){const p=px[i].slice(3),m=Math.min(...cs.map(c=>cdist(c,p)));if(m>bd){bd=m;best=p}}if(bd<.012)break;cs.push(best)}
  let G;for(let it=0;it<9;it++){G=cs.map(()=>[0,0,0,0,0,0,0,0]);for(const p of px){let b=0,bd=1e9;cs.forEach((c,i)=>{const d=cdist(c,p.slice(3));if(d<bd){bd=d;b=i}});const g=G[b];for(let i=0;i<7;i++)g[i]+=p[i];g[7]++}cs=G.map((g,i)=>g[7]?g.slice(3,7).map(v=>v/g[7]):cs[i])}
  const L=G.map((g,i)=>({g,pos:cs[i]})).filter(o=>o.g[7]/px.length>.008).sort((a,b)=>b.g[7]-a.g[7]),out=[];
  // light and shade of one colour are one swatch
  for(const o of L){const c=[0,1,2].map(i=>o.g[i]/o.g[7]),[h,s,l]=rgb2hsl(...c),m=out.find(q=>{const d=Math.abs((q.h-h+540)%360-180);return q.s>.2&&s>.2?d<16:q.s<=.2&&s<=.2?Math.abs(q.l-l)<.3:d<22&&Math.min(l,q.l)<.3&&Math.abs(q.s-s)<.3});
    if(m){m.poss.push(o.pos);m.n+=o.g[7]}else out.push({poss:[o.pos],n:o.g[7],hex:rgb2hex(c),h,s,l})}
  return out.map(({poss,n,hex})=>({poss,n:n/px.length,hex}))}
// swaps: [{poss, hex, to}] ; adj: {h,s,l}
function recolour(c,swaps,adj){const on=swaps&&swaps.some(s=>s.to&&s.to!==s.hex),ad=adj&&(adj.h||adj.s||adj.l);if(!on&&!ad)return c;const o=canvas(c.width,c.height),g=c2(o);g.drawImage(c,0,0);const im=g.getImageData(0,0,o.width,o.height),d=im.data;
  const S=(swaps||[]).map(s=>({poss:s.poss,f:rgb2hsl(...hex2rgb(s.hex)),t:s.to&&s.to!==s.hex?rgb2hsl(...hex2rgb(s.to)):null}));
  for(let i=0;i<d.length;i+=4){if(!d[i+3])continue;let [h,s,l]=[0,0,0],hit=null;if(on){const p=cpos(d[i],d[i+1],d[i+2]);let bd=1e9;for(const q of S)for(const o of q.poss){const e=cdist(o,p);if(e<bd){bd=e;hit=q}}}
    if(!ad&&!(hit&&hit.t))continue;[h,s,l]=rgb2hsl(d[i],d[i+1],d[i+2]);
    if(hit&&hit.t){const {f,t}=hit;h=t[0];s=clamp(t[1]*(f[1]>.12?clamp(s/f[1],.6,1.25):1),0,1);const k=t[2]/Math.max(.04,f[2]);l=l<=f[2]?l*k:1-(1-l)*(1-t[2])/Math.max(.04,1-f[2])}
    if(ad){h=(h+(adj.h||0)+360)%360;s=clamp(s*(1+(adj.s||0)/100),0,1);l=clamp(l+(adj.l||0)/200,0,1)}
    const r=hsl2rgb(h,s,l);d[i]=r[0];d[i+1]=r[1];d[i+2]=r[2]}
  g.putImageData(im,0,0);return o}

// ---------------- where the head is: top of the outline, middle of its upper part
function headOf(c){const b=bbox(c,60);if(!b)return null;const {width:w}=c,d=c2(c).getImageData(0,b.y,w,Math.max(1,Math.round(b.h*.34))).data;let n=0,sx=0,x0=w,x1=0;for(let i=3,j=0;i<d.length;i+=4,j++)if(d[i]>60){const x=j%w;sx+=x;n++;if(x<x0)x0=x;if(x>x1)x1=x}return {x:sx/n,y:b.y,w:x1-x0+1,b}}

// ---------------- a character from 1 to 3 drawings: the drawing is cut at the feet and the two feet step in turn
function puppet(P,opt,s,S){const d=dirOf(s),W=FW*S,H=FH*S,c=canvas(W,H),g=c2(c);g.imageSmoothingQuality='high';
  const left=d.startsWith('left'),right=d.startsWith('right'),up=d.endsWith('up'),diag=d.includes('_');
  let im=P.front,flip=false,sq=1,side=false;
  if(d==='left'||d==='right'){im=P.side||P.front;flip=P.side?right:left;side=!!P.side;if(!P.side)sq=.82}
  else if(up){im=P.back||P.front;if(diag){sq=.93;flip=right}}
  else if(diag){im=P.front;sq=.93;flip=left}
  if(!im)return c;
  const k=Math.min(opt.size*S/im.height,W*.98/im.width),w=im.width*k*sq,h=im.height*k,cx=W/2+(opt.x||0)*S,base=(57+(opt.y||0))*S;
  const walk=DIRS.includes(s.k),ph=s.i/10*2*Math.PI,cut=Math.round(im.height*(1-opt.feet/100)),fh=(im.height-cut)*k;
  let lift=0,ax=0,ay=0,bx=0,by=0,rot=0,dx=0,sy=1;
  if(walk){lift=Math.abs(Math.sin(ph))*opt.bob*S;rot=Math.sin(ph)*opt.lean*Math.PI/180*(side?.4:1);const st=opt.step*S;if(side){ax=Math.cos(ph)*st*(flip?-1:1);bx=-ax;ay=Math.max(0,Math.sin(ph))*st*.6;by=Math.max(0,-Math.sin(ph))*st*.6}else{ay=Math.max(0,Math.sin(ph))*st;by=Math.max(0,-Math.sin(ph))*st}}
  else if(s.k==='foot_tapping'||s.k==='tapping'){by=(s.i%4===2?1:s.i%2)*opt.step*S*.6;sy=1}
  else if(s.k==='head_move'){rot=Math.sin(s.i/24*2*Math.PI)*.07;sy=1+Math.sin(s.i/12*2*Math.PI)*.012}
  else if(s.k==='scratch_head'||s.k==='scratch'){rot=.05;dx=(s.i%2?.5:-.5)*S*(s.k==='scratch'?1:s.i/7)}
  else if(s.k==='look_around'){rot=Math.sin(s.i/26*2*Math.PI)*.1;dx=Math.sin(s.i/26*2*Math.PI)*1.2*S}
  else if(s.k==='shake'){rot=Math.sin(s.i/7*2*Math.PI)*.3;lift=Math.abs(Math.sin(s.i/7*2*Math.PI))*4*S}
  g.translate(cx+dx,base);if(flip)g.scale(-1,1);
  // feet behind, body over them
  const half=im.width/2;if(opt.feet>0){g.save();g.beginPath();g.rect(-W*2,-fh-ay-2*S,W*2,fh+ay+4*S);g.drawImage(im,0,cut,half,im.height-cut,-w/2+ax,-fh-ay,w/2,fh);g.drawImage(im,half,cut,half,im.height-cut,bx,-fh-by,w/2,fh);g.restore()}
  const over=opt.feet>0?Math.min(cut,Math.round(im.height*.02)+1):0,bh=(opt.feet>0?cut:im.height)*k;
  g.translate(0,-fh*(opt.feet>0?1:0));g.rotate(flip?-rot:rot);g.scale(1,sy);g.drawImage(im,0,0,im.width,opt.feet>0?cut:im.height,-w/2,-bh-lift*.7+(opt.feet>0?over*k*.5:0),w,bh+(opt.feet>0?lift*.7:0));
  return c}

// ---------------- project -> 187 pictures
const newFunkey=()=>({v:1,name:'',rarity:0,series:'1',text:'',like:'00000047',id:'',mode:'base',base:'',swaps:[],adj:{h:0,s:0,l:0},pics:{},opt:{size:50,feet:16,bob:2,lean:4,step:4,x:0,y:0,face:55},acc:[],sheet:null});
const toUrl=c=>c.toDataURL('image/png');
async function fromUrl(u){const bm=await createImageBitmap(await (await fetch(u)).blob()),c=canvas(bm.width,bm.height);c2(c).drawImage(bm,0,0);return c}
async function fileCanvas(f,max){let c=await bytesToCanvas(new Uint8Array(await f.arrayBuffer()));if(!c)throw new Error(T('No picture in this file.','Pas d\'image dans ce fichier.'));const k=Math.min(1,(max||1024)/Math.max(c.width,c.height));if(k<1){const o=canvas(c.width*k,c.height*k),g=c2(o);g.imageSmoothingQuality='high';g.drawImage(c,0,0,o.width,o.height);c=o}return c}
// F: loaded pictures of the project {base:[canvas], front, side, back, acc:[{front,side,back}], sheet:canvas}
function face(cv,opt,size,ring){const o=canvas(size,size),g=c2(o),b=bbox(cv,40);if(!b)return o;g.imageSmoothingQuality='high';const h=b.h*opt.face/100,m=size*.07,k=Math.min((size-2*m)/b.w,(size-2*m)/h),w=b.w*k,t=canvas(size,size),tg=c2(t);tg.imageSmoothingQuality='high';tg.beginPath();tg.rect(0,0,size,(size+h*k)/2);tg.clip();tg.drawImage(cv,b.x,b.y,b.w,b.h,(size-w)/2,(size-h*k)/2,w,b.h*k);
  if(ring){const r=canvas(size,size),rg=c2(r);for(let a=0;a<12;a++)rg.drawImage(t,Math.cos(a/6*Math.PI)*size*.035,Math.sin(a/6*Math.PI)*size*.035);rg.globalCompositeOperation='source-in';rg.fillStyle='#fff';rg.fillRect(0,0,size,size);g.drawImage(r,0,0)}g.drawImage(t,0,0);return o}
function accDraw(c,s,F,pj,S,behind){const d=dirOf(s),kind=s.k==='faces'?'front':d==='left'||d==='right'?'side':d.endsWith('up')?'back':'front';let hd=null;
  pj.acc.forEach((a,i)=>{const A=F.acc[i]||{},im=A[kind]||(kind==='back'&&a.hideBack?null:A.front);if(!im||(!!a.behind&&kind!=='back')!==behind)return;
    hd=hd||headOf(F._raw||c);if(!hd)return;const g=c2(c),k=s.k==='faces'?hd.w/(F.headW||26):S,own=A[kind]&&kind==='side',flip=own?d==='right':!own&&d.startsWith('left')&&kind!=='back',diag=d.includes('_')&&s.k!=='faces',w=a.size*k*(diag?.95:1),h=w*im.height/im.width*(diag?1/.95:1);
    const fx=(d.startsWith('left')?-1:d.startsWith('right')?1:0)*(a.follow||0)*k*(diag?.6:1),x=hd.x+(flip?-1:1)*a.x*k+fx,y=hd.y+a.y*k;
    g.save();g.imageSmoothingQuality='high';g.translate(x,y);if(flip)g.scale(-1,1);if(behind)g.globalCompositeOperation='destination-over';g.drawImage(im,-w/2,-h/2,w,h);g.restore()})}
function slotPicture(pj,F,n){const s=slots[n],S=F.S;let c;
  if(pj.mode==='sheet'&&F.sheet){const w=F.sheet.width/SHEET_COLS,h=F.sheet.height/SHEET.length;c=canvas(FW*S,FH*S);const g=c2(c);g.imageSmoothingQuality='high';g.drawImage(F.sheet,s.i*w,s.r*h,w,h,0,0,c.width,c.height)}
  else if(pj.mode==='draw'){if(s.k==='faces'){const p=puppet(F,pj.opt,slots[slotAt('down',0)],S*2),sz=s.i?55:42,q=face(p,pj.opt,sz*S,s.i===2);c=canvas(FW*S,FH*S);c2(c).drawImage(q,0,0)}else c=puppet(F,pj.opt,s,S)}
  else{const b=F.base[n]||(s.k==='faces'?null:F.base[slotAt('down',0)]);if(!b){const q=face(F.base[slotAt('down',0)],pj.opt,(s.i?55:42)*S,s.i===2);c=canvas(FW*S,FH*S);c2(c).drawImage(q,0,0)}else if(S===1)c=b;else{c=canvas(FW*S,FH*S);const g=c2(c);g.imageSmoothingQuality='high';g.drawImage(b,0,0,c.width,c.height)}}
  c=recolour(c,pj.mode==='draw'?null:pj.swaps,pj.adj);
  if(pj.acc.length&&pj.mode!=='sheet'){const o=canvas(c.width,c.height);c2(o).drawImage(c,0,0);F._raw=c;accDraw(o,s,F,pj,S,true);accDraw(o,s,F,pj,S,false);F._raw=null;c=o}
  return c}
async function loadFunkey(pj){const F={acc:[],S:1};if(pj.mode==='base'&&pj.base)F.base=await readFunkey(await readBytes('funkeys/'+pj.base));
  if(pj.mode==='sheet'&&pj.sheet){F.sheet=await fromUrl(pj.sheet);F.S=clamp(Math.round(F.sheet.width/(SHEET_COLS*FW)),1,3)}
  for(const k of ['front','side','back'])if(pj.pics[k])F[k]=await fromUrl(pj.pics[k]);
  for(const a of pj.acc)F.acc.push({front:a.front&&await fromUrl(a.front),side:a.side&&await fromUrl(a.side),back:a.back&&await fromUrl(a.back)});
  if(pj.mode==='draw')F.S=2;else if(pj.mode==='base'&&pj.acc.length)F.S=2;
  F.ready=pj.mode==='base'?!!F.base:pj.mode==='sheet'?!!F.sheet:!!F.front;
  if(F.ready){const h=headOf(slotPicture({...pj,acc:[]},F,slotAt('down',0)));F.headW=h?h.w/F.S:26}
  return F}
const allPictures=(pj,F)=>slots.map((s,i)=>slotPicture(pj,F,i));
function sheetCanvas(pics,S){const c=canvas(SHEET_COLS*FW*S,SHEET.length*FH*S),g=c2(c);pics.forEach((p,i)=>g.drawImage(p,slots[i].i*FW*S,slots[i].r*FH*S));return c}

// ---------------- pictures -> .swf
async function funkeySwf(pics,S){const o=new SwfOut(FW,FH,30),id=[];for(const p of pics)id.push(await o.pic(p,1/S));const at=(k,i)=>id[slotAt(k,i)],show=(i,first)=>wPlace({depth:1,id:i,move:!first,m:first?[1,0,0,1,0,0]:null});
  const seq=(ids,labels,acts)=>{const t=[];ids.forEach((i,n)=>{if(labels&&labels[n])t.push(wLabel(labels[n]));t.push(show(i,!n));if(acts&&acts[n])t.push(wAction(ACT[acts[n]]));t.push(FRAME)});return o.sprite(t,ids.length)};
  const ii=[],lb={},ac={};for(const [k,n] of IDLE){lb[ii.length]=k;for(let i=0;i<n;i++)ii.push(at(k,i))}
  ac[16]='TAP';ac[40]='STOP';ac[64]='SCRATCH';ac[ii.length-1]='STOP';
  const idle=seq(ii,lb,ac),shake=seq([...Array(7)].map((_,i)=>at('shake',i)));
  const fx=(n,f)=>{const t=[];for(let i=0;i<n;i++){const [sx,sy,a]=f((i+1)/n);if(i===n-1)t.push(wAction(ACT.STOP));t.push(wPlace({depth:1,id:i?null:at('down',0),move:!!i,m:[sx,0,0,sy,FW/2*(1-sx),57*(1-sy)],alpha:a}),FRAME)}return o.sprite(t,n)};
  const appear=fx(22,t=>[t<.7?.15+t*1.35:1+(1-t)*.33,t<.7?.1+t*1.5:1+(1-t)*.5,Math.min(1,t*2)]),disappear=fx(19,t=>[1-t*.85,1+t*.4,1-t]);
  // frame 1: the idle clip waits until the game picks one of its labels
  o.add(wAction(ACT.ROOT),wLabel('stop'),wPlace({depth:1,id:idle,m:[1,0,0,1,0,-1],name:'idle_mc'}));o.frame();
  o.add(wRemove(1),wLabel('head'),show(at('faces',0),true));o.frame();o.add(wLabel('headlib'),show(at('faces',1)));o.frame();o.add(wLabel('headlib_'),show(at('faces',2)));o.frame();
  for(const d of DIRS){o.add(wLabel(d));for(let i=0;i<10;i++){o.add(show(at(d,i)));o.frame()}}
  o.add(wLabel('turns'));for(let i=0;i<8;i++){o.add(show(at('turns',i)));o.frame()}
  const hold=(l,s,n,name)=>{o.add(wRemove(1),wLabel(l),wPlace({depth:1,id:s,m:[1,0,0,1,0,0],name}));for(let i=0;i<n;i++)o.frame()};
  hold('appear',appear,7);hold('disappear',disappear,5);hold('shake',shake,8,'shake_mc');
  return o.bytes()}
// card of the F8 menu (290 x 406 like the pages of the codex)
function funkeyCard(pic,name){const c=canvas(290,406),g=c2(c),r=g.createRadialGradient(145,190,30,145,203,260);r.addColorStop(0,'#f3e3b8');r.addColorStop(1,'#c8a56a');g.fillStyle=r;g.beginPath();g.roundRect(4,4,282,398,14);g.fill();g.strokeStyle='#7a4e22';g.lineWidth=5;g.stroke();const b=trim(pic);if(b){const k=Math.min(230/b.c.width,270/b.c.height);g.imageSmoothingQuality='high';g.drawImage(b.c,145-b.c.width*k/2,170-b.c.height*k/2+10,b.c.width*k,b.c.height*k)}
  g.fillStyle='#4a2f10';g.textAlign='center';let s=30;do{g.font='700 '+s+'px "Segoe UI",sans-serif'}while(g.measureText(name).width>250&&--s>12);g.fillText(name,145,360);return c}

// ---------------- screen
const RARITY=()=>[T('Normal','Normal'),T('Rare','Rare'),T('Very rare','Très rare')];
const viewFunkey={
  pj:null,F:null,row:null,p:null,dirty:false,
  async show(root,arg){
    if(arg&&arg.row){const src=await readJson(packDir(arg.p)+'/src/funkeys_'+slug(arg.row.id)+'.json').catch(()=>null);if(!src){dlg(T('The source of this Funkey is not in the pack.','La source de ce Funkey n\'est pas dans le pack.'));return openTab('pack')}this.pj={...newFunkey(),...src.pj};this.F=null}
    else if(arg&&arg.fresh||!this.pj){this.pj=newFunkey();const f=DB.funkeys.find(f=>f.id==='00000047')||DB.funkeys[0];this.pj.base=f?f.url:'';this.F=null}
    this.root=root;this.token=(this.token||0)+1;await this.draw();if(!this.F)await this.reload(true)},
  hide(){this.token++},
  async draw(){const pj=this.pj,mode=(k,l,h)=>el('button',{role:'tab','aria-selected':String(pj.mode===k),title:h,onclick:()=>{pj.mode=k;this.F=null;this.draw();this.reload(true)}},l);
    this.stage=el('canvas',{width:660,height:520,'aria-label':T('Preview of the eight walks','Aperçu des huit marches')});this.side=el('div',{class:'panel'});
    this.root.replaceChildren(el('div',{class:'split'},el('div',{class:'stage'},this.stage,this.note=el('p',{class:'hint'})),this.side));
    const g=[];
    g.push(el('div',{class:'seg',role:'tablist'},mode('base',T('From a Funkey','Depuis un Funkey')),mode('draw',T('My drawings','Mes dessins')),mode('sheet',T('Full sheet','Planche complète'))));
    if(pj.mode==='base'){const by={};for(const f of DB.funkeys.filter(f=>!/^(dirt|halo|switching|waypoint|quest_icon|super_duper)/.test(f.url)))(by[f.name.toUpperCase()]=by[f.name.toUpperCase()]||[]).push(f);
      g.push(el('label',{},T('Start from','Partir de'),el('select',{onchange:e=>{pj.base=e.target.value;pj.swaps=[];this.reload(true)}},Object.keys(by).sort().flatMap(k=>by[k]).map(f=>el('option',{value:f.url,selected:f.url===pj.base},fkLabel(f))))),this.sw=el('div'))}
    if(pj.mode==='draw')g.push(el('p',{class:'hint'},T('Transparent PNG. Only the front is needed; the studio makes it walk by moving the feet. The side must look to the left.','PNG transparent. Seule la face est obligatoire ; le studio le fait marcher en bougeant les pieds. Le profil doit regarder à gauche.')),
      el('div',{class:'drops'},...[['front',T('Front','Face')],['side',T('Side','Profil')],['back',T('Back','Dos')]].map(([k,l])=>this.drop(l,pj.pics[k],u=>{if(u)pj.pics[k]=u;else delete pj.pics[k];this.reload();this.draw()}))),
      ...[['size',T('Height','Hauteur'),20,60],['feet',T('Feet (cut)','Pieds (coupe)'),0,45],['step',T('Steps','Pas'),0,9],['bob',T('Bounce','Rebond'),0,8],['lean',T('Sway','Balancement'),0,14],['face',T('Face size','Taille du visage'),25,100]].map(([k,l,a,b])=>this.range(l,pj.opt,k,a,b)));
    if(pj.mode==='sheet')g.push(el('p',{class:'hint'},T('Every picture in one PNG, to draw in your own software. Export a sheet, paint over it, bring it back. The sheet can be 1, 2 or 3 times larger.','Toutes les images dans un seul PNG, à dessiner dans ton logiciel. Exporte une planche, peins dessus, ramène-la. La planche peut être 1, 2 ou 3 fois plus grande.')),
      el('button',{class:'pri',onclick:async()=>{const [f]=await pickFiles('image/png');if(!f)return;const c=await fileCanvas(f,1e4),ok=Math.abs(c.width/c.height-SHEET_COLS*FW/(SHEET.length*FH))<.004;if(!ok)return dlg(T(`The sheet must be ${SHEET_COLS*FW} × ${SHEET.length*FH} pixels, or 2 or 3 times that. Yours is ${c.width} × ${c.height}.`,`La planche doit faire ${SHEET_COLS*FW} × ${SHEET.length*FH} pixels, ou 2 ou 3 fois ça. La tienne fait ${c.width} × ${c.height}.`));pj.sheet=toUrl(c);this.reload()}},T('Import my sheet…','Importer ma planche…')));
    g.push(el('button',{onclick:()=>this.exportSheet()},T('Export this Funkey as a sheet (.png)','Exporter ce Funkey en planche (.png)')));
    if(pj.mode!=='sheet'){g.push(el('details',{open:pj.acc.length>0},el('summary',{},T('Accessories','Accessoires')),el('p',{class:'hint'},T('A hat, glasses, a bow: one PNG follows the head in every picture.','Un chapeau, des lunettes, un nœud : un PNG suit la tête sur toutes les images.')),...pj.acc.map((a,i)=>el('fieldset',{},el('legend',{},T('Accessory ','Accessoire ')+(i+1)),el('div',{class:'drops'},...[['front',T('Front','Face')],['side',T('Side','Profil')],['back',T('Back','Dos')]].map(([k,l])=>this.drop(l,a[k],u=>{if(u)a[k]=u;else delete a[k];this.reload();this.draw()}))),
        this.range(T('Size','Taille'),a,'size',4,60),this.range('X',a,'x',-30,30),this.range('Y',a,'y',-30,40),this.range(T('Turns with the head','Suit le regard'),a,'follow',0,16),el('label',{class:'chk'},el('input',{type:'checkbox',checked:!!a.behind,onchange:e=>{a.behind=e.target.checked;this.F&&this.refresh()}}),T('Behind the head','Derrière la tête')),el('button',{class:'bad',onclick:()=>{pj.acc.splice(i,1);this.reload();this.draw()}},T('Remove','Retirer')))),
        el('button',{onclick:async()=>{const [f]=await pickFiles('image/*');if(!f)return;pj.acc.push({front:toUrl(await fileCanvas(f,512)),size:26,x:0,y:0,follow:0});this.reload();this.draw()}},T('Add an accessory…','Ajouter un accessoire…'))));
      g.push(el('details',{},el('summary',{},T('Overall colour','Couleur générale')),this.range(T('Hue','Teinte'),pj.adj,'h',-180,180),this.range('Saturation',pj.adj,'s',-100,100),this.range(T('Light','Lumière'),pj.adj,'l',-100,100)))}
    g.push(el('h3',{},T('Card','Fiche')),el('label',{},T('Name','Nom'),this.nameI=el('input',{type:'text',value:pj.name,maxLength:30,oninput:e=>{pj.name=e.target.value}})),
      el('label',{},T('Description','Description'),el('textarea',{rows:3,maxLength:600,oninput:e=>{pj.text=e.target.value}},pj.text)),
      el('div',{class:'two'},el('label',{},T('Rarity','Rareté'),el('select',{onchange:e=>{pj.rarity=+e.target.value}},RARITY().map((r,i)=>el('option',{value:i,selected:i===+pj.rarity},r)))),
        el('label',{},T('Goes where … goes','Va où va…'),el('select',{title:T('Same worlds, games, game rooms and shops as this Funkey','Mêmes mondes, jeux, salles et boutiques que ce Funkey'),onchange:e=>{pj.like=e.target.value}},DB.funkeys.filter(f=>!f.mod&&/^0/.test(f.id)).sort((a,b)=>a.name.localeCompare(b.name)).map(f=>el('option',{value:f.id,selected:f.id===pj.like},fkLabel(f)))))),
      el('div',{class:'row end'},pj.id?el('button',{onclick:()=>openTab('funkeys',{fresh:true})},T('New Funkey','Nouveau Funkey')):null,this.saveB=el('button',{class:'pri',onclick:()=>this.save()},pj.id?T('Save','Enregistrer'):T('Put it in the game','Mettre dans le jeu'))));
    this.side.append(...g);if(pj.mode==='base')this.swatches();if(this.F){this.refresh();this.play(++this.token)}},
  drop(label,url,set){const b=el('button',{class:'drop',onclick:async()=>{const [f]=await pickFiles('image/*');if(f)load(f)}},url?el('img',{src:url,alt:''}):el('span',{},'+'),el('small',{},label)),load=async f=>{try{const c=await fileCanvas(f,512),t=trim(c);set(toUrl(t?t.c:c))}catch(e){dlg(String(e.message||e))}};b.ondragover=e=>{e.preventDefault();b.classList.add('over')};b.ondragleave=()=>b.classList.remove('over');b.ondrop=e=>{e.preventDefault();b.classList.remove('over');if(e.dataTransfer.files[0])load(e.dataTransfer.files[0])};
    return el('div',{},b,url?el('button',{class:'mini',onclick:()=>set(null)},T('Remove','Retirer')):null)},
  range(label,o,k,a,b){const out=el('output',{},String(o[k]||0));return el('label',{class:'rng'},el('span',{},label),el('input',{type:'range',min:a,max:b,value:o[k]||0,oninput:e=>{o[k]=+e.target.value;out.textContent=o[k];this.refresh()}}),out)},
  swatches(){if(!this.sw)return;const pj=this.pj;this.sw.replaceChildren(el('h3',{},T('Colours','Couleurs')),pj.swaps.length?el('div',{class:'sws'},pj.swaps.map(s=>el('label',{title:T('Click to change this colour','Clique pour changer cette couleur')},el('input',{type:'color',value:s.to||s.hex,oninput:e=>{s.to=e.target.value;this.refresh()}}),el('small',{},Math.round(s.n*100)+' %')))):el('p',{class:'hint'},'…'),
    el('div',{class:'row'},el('button',{class:'mini',onclick:()=>{pj.swaps.forEach(s=>delete s.to);this.swatches();this.refresh()}},T('Original colours','Couleurs d\'origine')),el('button',{class:'mini',onclick:()=>{pj.swaps.forEach(s=>{s.to=rgb2hex(hsl2rgb(Math.random()*360,.35+Math.random()*.6,clamp(rgb2hsl(...hex2rgb(s.hex))[2]+(Math.random()-.4)*.25,.12,.85)))});this.swatches();this.refresh()}},T('Surprise me','Au hasard'))))},
  async reload(newBase){const k=++this.token,pj=this.pj;this.note.textContent=T('Loading…','Chargement…');try{const F=await loadFunkey(pj);if(k!==this.token)return;this.F=F;
      if(pj.mode==='base'&&F.base&&!pj.swaps.length){pj.swaps=palette(['down','left','up','right_down'].map(d=>F.base[slotAt(d,0)]),10);this.swatches()}
      this.note.textContent=F.ready?'':pj.mode==='draw'?T('Add a drawing of the front to begin.','Ajoute un dessin de face pour commencer.'):pj.mode==='sheet'?T('Export a sheet, change it, then import it.','Exporte une planche, modifie-la, puis importe-la.'):'';this.refresh();this.play(k)}
    catch(e){this.note.textContent=T('Cannot read this Funkey: ','Impossible de lire ce Funkey : ')+(e.message||e)}},
  // pictures are made again only when they are shown
  refresh(){this.cache=[]},
  pic(k,i){const n=slotAt(k,i);return this.cache[n]||(this.cache[n]=slotPicture(this.pj,this.F,n))},
  play(tok){const g=this.stage.getContext('2d'),W=this.stage.width,H=this.stage.height,t0=performance.now();const step=()=>{if(tok!==this.token||!this.stage.isConnected)return;requestAnimationFrame(step);const n=Math.floor((performance.now()-t0)/1000*30);if(n===this._n)return;this._n=n;
      g.clearRect(0,0,W,H);g.fillStyle='#8fc56a';g.fillRect(0,0,W,H);g.strokeStyle='rgba(255,255,255,.16)';g.beginPath();for(let x=-H*2;x<W+H*2;x+=50){g.moveTo(x,0);g.lineTo(x+H*2,H);g.moveTo(x,0);g.lineTo(x-H*2,H)}g.stroke();
      if(!this.F||!this.F.ready)return;g.imageSmoothingQuality='high';const put=(c,x,y,k)=>{g.fillStyle='rgba(20,40,10,.22)';g.beginPath();g.ellipse(x,y,15*k,6*k,0,0,7);g.fill();g.drawImage(c,x-29*k,y-54*k,FW*k,FH*k)};
      DIRS.forEach(d=>{const a={right:0,right_down:1,down:2,left_down:3,left:4,left_up:5,up:6,right_up:7}[d]*Math.PI/4;put(this.pic(d,Math.floor(n/2)%10),W/2+Math.cos(a)*225,H/2+20+Math.sin(a)*165,1.5)});
      const il=IDLE[[2,5,0,4][Math.floor(n/120)%4]];put(this.pic(il[0],Math.min(il[1]-1,Math.floor(n%120/3)%il[1])),W/2,H/2+75,3);
      g.drawImage(this.pic('faces',1),10,10,FW*1.3,FH*1.3)};requestAnimationFrame(step)},
  async exportSheet(){if(!this.F||!this.F.ready)return msg(this.note.textContent||'…');const S=await dlg([el('h2',{},T('Size of the sheet','Taille de la planche')),el('p',{},T('Larger pictures look sharper in the game with the HD options.','Des images plus grandes sont plus nettes dans le jeu avec les options HD.')),],[[T('Cancel','Annuler'),null],['3×',3],['2×',2],[T('1× (original)','1× (original)'),1,'pri']]);if(!S)return;const F={...this.F,S},pj=this.pj;const c=sheetCanvas(allPictures(pj,F),S);c.toBlob(b=>download((slug(pj.name||pj.base.replace('.swf',''))||'funkey')+'_sheet_'+S+'x.png',b))},
  async save(){const pj=this.pj;if(!this.F||!this.F.ready)return msg(this.note.textContent||'…');if(!pj.name.trim()){this.nameI.focus();return msg(T('Give your Funkey a name.','Donne un nom à ton Funkey.'))}
    const p=await needPack();if(!p)return;this.saveB.disabled=true;msg(T('Making the Funkey…','Fabrication du Funkey…'),20000);await sleep(30);
    try{if(!pj.id||!p.funkeys.some(f=>f.id===pj.id))pj.id=newId('funkeys');const url=p.id+'_'+pj.id.toLowerCase()+'.swf',pics=allPictures(pj,this.F),swf=await funkeySwf(pics,this.F.S),front=slotPicture(pj,this.F.S<2&&pj.mode!=='sheet'?{...this.F,S:2}:this.F,slotAt('down',0)),card=funkeyCard(front,pj.name.trim());
      const png=async c=>new Uint8Array(await (await new Promise(r=>c.toBlob(r))).arrayBuffer());
      await putInPack(p,'funkeys',{id:pj.id,name:pj.name.trim(),url,series:pj.series,rarity:+pj.rarity,text:pj.text.trim(),like:pj.like},{['funkeys/'+url]:swf,['misc/codex/auto_'+pj.id+'.png']:await png(card)},{pj,thumb:toUrl(pics[slotAt('down',0)])});
      msg(T(`${pj.name} is in the game. Restart it, then F8 › Funkeys.`,`${pj.name} est dans le jeu. Relance-le, puis F8 › Funkeys.`),6000);this.draw()}
    catch(e){console.error(e);dlg(T('Could not save: ','Échec de l\'enregistrement : ')+(e.message||e))}finally{this.saveB.disabled=false}}
};
