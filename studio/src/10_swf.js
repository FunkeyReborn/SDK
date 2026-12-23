// ================= Flash files: read pictures, draw the first image, write flip-books =================
async function pipe(u8,s){const w=s.writable.getWriter();w.write(u8).catch(()=>{});w.close().catch(()=>{});return new Uint8Array(await new Response(s.readable).arrayBuffer())}
const inflate=u8=>pipe(u8,new DecompressionStream('deflate')),deflate=u8=>pipe(u8,new CompressionStream('deflate'));
const isSwf=u8=>(u8[0]===0x46||u8[0]===0x43)&&u8[1]===0x57&&u8[2]===0x53;
class BitIn{constructor(b,p){this.b=b;this.p=p*8}
  u(n){let v=0;while(n-->0){v=v*2+((this.b[this.p>>3]>>(7-(this.p&7)))&1);this.p++}return v}
  s(n){const v=this.u(n);return n&&v>=2**(n-1)?v-2**n:v}
  al(){this.p=(this.p+7)&~7;return this.p>>3}}
const cstr=(b,p)=>{let e=p;while(b[e])e++;return [new TextDecoder('latin1').decode(b.subarray(p,e)),e+1]};
const u16=(b,p)=>b[p]|b[p+1]<<8,u32=(b,p)=>(b[p]|b[p+1]<<8|b[p+2]<<16)+b[p+3]*16777216;
function readRect(b,p){const r=new BitIn(b,p),n=r.u(5),v=[r.s(n)/20,r.s(n)/20,r.s(n)/20,r.s(n)/20];return [{x0:v[0],x1:v[1],y0:v[2],y1:v[3]},r.al()]}
function readMatrix(b,p){const r=new BitIn(b,p);let a=1,d=1,bb=0,c=0,n;if(r.u(1)){n=r.u(5);a=r.s(n)/65536;d=r.s(n)/65536}if(r.u(1)){n=r.u(5);bb=r.s(n)/65536;c=r.s(n)/65536}n=r.u(5);const x=r.s(n)/20,y=r.s(n)/20;return [[a,bb,c,d,x,y],r.al()]}
function readCx(b,p,alpha){const r=new BitIn(b,p),ha=r.u(1),hm=r.u(1),n=r.u(4),k=alpha?4:3,o={m:[256,256,256,256],a:[0,0,0,0]};if(hm)for(let i=0;i<k;i++)o.m[i]=r.s(n);if(ha)for(let i=0;i<k;i++)o.a[i]=r.s(n);return [o,r.al()]}
function swfTags(b,p){const out=[];while(p+2<=b.length){const h=u16(b,p);p+=2;const t=h>>6;let l=h&63;if(l===63){l=u32(b,p);p+=4}out.push([t,b.subarray(p,p+l)]);p+=l;if(!t)break}return out}
async function swfOpen(u8){
  const b=u8[0]===0x43?await inflate(u8.subarray(8)):u8.subarray(8);const [rect,p]=readRect(b,0);
  const S={rect,fps:b[p+1],frames:u16(b,p+2),tags:swfTags(b,p+4),dict:new Map(),jt:null,exports:{}};
  const walk=ts=>{for(const [t,d] of ts){if(t===8)S.jt=d;else if([2,22,32,83,46,84].includes(t))S.dict.set(u16(d,0),{k:'shape',t,d});else if([6,20,21,35,36,90].includes(t))S.dict.set(u16(d,0),{k:'bits',t,d});else if(t===39)S.dict.set(u16(d,0),{k:'sprite',tags:swfTags(d,4),n:u16(d,2)});else if(t===56){let q=2;for(let i=u16(d,0);i>0;i--){const id=u16(d,q),[s,e]=cstr(d,q+2);S.exports[s]=id;q=e}}}};
  walk(S.tags);return S}
// a picture of the library -> canvas with straight alpha (cached)
async function swfBits(S,id){const o=S.dict.get(id);if(!o||o.k!=='bits')return null;if(o.c!==undefined)return o.c;o.c=null;
  const {t,d}=o;
  if(t===20||t===36){const fmt=d[2],w=u16(d,3),h=u16(d,5),al=t===36;let q=7,pal=0;if(fmt===3){pal=d[7]+1;q=8}const raw=await inflate(d.subarray(q)),c=canvas(w,h),g=c2(c),im=g.createImageData(w,h),o8=im.data;
    const put=(i,r,gg,b,a)=>{if(a&&a<255){r=Math.min(255,r*255/a);gg=Math.min(255,gg*255/a);b=Math.min(255,b*255/a)}o8[i]=r;o8[i+1]=gg;o8[i+2]=b;o8[i+3]=a};
    if(fmt===5)for(let i=0;i<w*h*4;i+=4)put(i,raw[i+1],raw[i+2],raw[i+3],al?raw[i]:255);
    else if(fmt===3){const ps=al?4:3,st=(w+3)&~3;for(let y=0;y<h;y++)for(let x=0;x<w;x++){const k=raw[pal*ps+y*st+x]*ps;put((y*w+x)*4,raw[k],raw[k+1],raw[k+2],al?raw[k+3]:255)}}
    else if(fmt===4){const st=(w*2+3)&~3;for(let y=0;y<h;y++)for(let x=0;x<w;x++){const v=raw[y*st+x*2]<<8|raw[y*st+x*2+1];put((y*w+x)*4,(v>>10&31)*8.2,(v>>5&31)*8.2,(v&31)*8.2,255)}}
    g.putImageData(im,0,0);return o.c=c}
  let j,alpha=null;if(t===35||t===90){const n=u32(d,2),q=t===90?8:6;j=d.subarray(q,q+n);if(d.length>q+n+2)alpha=await inflate(d.subarray(q+n)).catch(()=>null)}else j=d.subarray(2);
  // broken but legal in Flash: FFD9FFD8 at the start or in the middle of the JPEG
  if(t===6&&S.jt){const n=new Uint8Array(S.jt.length+j.length);n.set(S.jt);n.set(j,S.jt.length);j=n}
  let f8=j;{const cut=[];for(let i=0;i<j.length-3;i++)if(j[i]===0xFF&&j[i+1]===0xD9&&j[i+2]===0xFF&&j[i+3]===0xD8){cut.push(i);i+=3}if(cut.length){let q=0;const L=[];for(const c of cut){L.push(j.subarray(q,c));q=c+4}L.push(j.subarray(q));f8=cat(...L)}}
  const type=f8[0]===0x89?'image/png':f8[0]===0x47?'image/gif':'image/jpeg';let bm;try{bm=await createImageBitmap(new Blob([f8],{type}))}catch(e){return null}
  const c=canvas(bm.width,bm.height),g=c2(c);g.drawImage(bm,0,0);
  if(alpha&&alpha.length>=bm.width*bm.height){const im=g.getImageData(0,0,c.width,c.height),o8=im.data;for(let i=0;i<c.width*c.height;i++){const a=alpha[i];o8[i*4+3]=a;if(a&&a<255)for(let k=0;k<3;k++)o8[i*4+k]=Math.min(255,o8[i*4+k]*255/a)}g.putImageData(im,0,0)}
  return o.c=c}
// shape -> list of {path,fill} (enough of the format for props, furniture and characters)
function readShape(o){if(o.s)return o.s;const {t,d}=o,al=t===32||t===83,out=[];let [box,p]=readRect(d,2);if(t===83)p=readRect(d,p)[1]+1;if(t===46||t===84)return o.s={box,parts:[]};
  let fills,lines;
  const col=()=>{const c=[d[p],d[p+1],d[p+2],al?d[p+3]:255];p+=al?4:3;return c};
  const fillStyle=()=>{const k=d[p++];if(k===0)return {c:col()};if(k===0x10||k===0x12||k===0x13){const [m,q]=readMatrix(d,p);p=q;const n=d[p++]&15,st=[];for(let i=0;i<n;i++){const r=d[p++]/255;st.push([r,col()])}if(k===0x13)p+=2;return {g:k===0x10?'l':'r',m,st}}const id=u16(d,p),[m,q]=readMatrix(d,p+2);p=q;return {b:id,m,rep:!(k&1)}};
  const styles=()=>{let n=d[p++];if(n===255&&t!==2){n=u16(d,p);p+=2}fills=[];for(let i=0;i<n;i++)fills.push(fillStyle());n=d[p++];if(n===255){n=u16(d,p);p+=2}lines=[];for(let i=0;i<n;i++){const w=u16(d,p)/20;p+=2;if(t===83){const f=d[p];p+=2;if((f>>4&3)===2)p+=2;if(f&8)lines.push({w,...fillStyle()});else lines.push({w,c:col()})}else lines.push({w,c:col()})}};
  styles();
  let edges=[],ls=[];const flush=()=>{fills.forEach((f,i)=>{const es=edges.filter(e=>e.f===i+1);if(es.length)out.push({fill:f,path:chain(es)})});lines.forEach((l,i)=>{const es=ls.filter(e=>e.f===i+1);if(es.length)out.push({line:l,path:chain(es,1)})});edges=[];ls=[]};
  let r=new BitIn(d,p),nf=r.u(4),nl=r.u(4),x=0,y=0,f0=0,f1=0,l=0;
  for(let guard=0;guard<200000&&(r.p>>3)<d.length;guard++){
    if(!r.u(1)){const f=r.u(5);if(!f)break;if(f&1){const n=r.u(5);x=r.s(n)/20;y=r.s(n)/20}if(f&2)f0=r.u(nf);if(f&4)f1=r.u(nf);if(f&8)l=r.u(nl);if(f&16){flush();p=r.al();styles();r=new BitIn(d,p);nf=r.u(4);nl=r.u(4);f0=f1=l=0}}
    else{const x0=x,y0=y;let c=null;if(r.u(1)){const n=r.u(4)+2;if(r.u(1)){x+=r.s(n)/20;y+=r.s(n)/20}else if(r.u(1))y+=r.s(n)/20;else x+=r.s(n)/20}else{const n=r.u(4)+2;const cx=x+r.s(n)/20,cy=y+r.s(n)/20;x=cx+r.s(n)/20;y=cy+r.s(n)/20;c=[cx,cy]}
      if(f1)edges.push({f:f1,a:[x0,y0],b:[x,y],c});if(f0)edges.push({f:f0,a:[x,y],b:[x0,y0],c});if(l)ls.push({f:l,a:[x0,y0],b:[x,y],c})}}
  flush();return o.s={box,parts:out}}
function chain(es,open){const key=p=>Math.round(p[0]*20)+','+Math.round(p[1]*20),P=new Path2D(),by=new Map();es.forEach(e=>{const k=key(e.a);(by.get(k)||by.set(k,[]).get(k)).push(e)});
  const used=new Set();for(const s of es){if(used.has(s))continue;let e=s;P.moveTo(e.a[0],e.a[1]);while(e&&!used.has(e)){used.add(e);if(e.c)P.quadraticCurveTo(e.c[0],e.c[1],e.b[0],e.b[1]);else P.lineTo(e.b[0],e.b[1]);e=(by.get(key(e.b))||[]).find(q=>!used.has(q))}if(!open)P.closePath()}return P}
function displayList(tags,frame){const L=new Map();let f=1,label=typeof frame==='string';for(const [t,d] of tags){
    if(t===1){if(!label&&f>=frame)break;f++}
    else if(t===43&&label&&cstr(d,0)[0]===frame){label=false;frame=f}
    else if(t===26||t===70){const fl=d[0];let p=1,f2=0;if(t===70){f2=d[1];p=2}const dp=u16(d,p);p+=2;if(f2&8||(f2&16&&fl&2))p=cstr(d,p)[1];const o=(fl&1&&L.get(dp))||{m:[1,0,0,1,0,0]},n={...o};if(fl&2){n.id=u16(d,p);p+=2}if(fl&4){[n.m,p]=readMatrix(d,p)}if(fl&8){[n.cx,p]=readCx(d,p,1)}if(fl&16){n.ratio=u16(d,p);p+=2}if(fl&32){[n.name,p]=cstr(d,p)}if(fl&64){n.clip=u16(d,p)}L.set(dp,n)}
    else if(t===4){const [m]=readMatrix(d,4);L.set(u16(d,2),{id:u16(d,0),m})}
    else if(t===28)L.delete(u16(d,0));else if(t===5)L.delete(u16(d,2))}
  return [...L.entries()].sort((a,b)=>a[0]-b[0])}
async function preload(S,tags,frame,seen){for(const [,o] of displayList(tags,frame)){const c=S.dict.get(o.id);if(!c||seen.has(o.id))continue;seen.add(o.id);if(c.k==='shape')for(const q of readShape(c).parts){const b=(q.fill||q.line).b;if(b!=null&&b!==65535)await swfBits(S,b)}else if(c.k==='sprite')await preload(S,c.tags,S.sub||1,seen)}}
function drawList(g,S,tags,frame,alpha){const L=displayList(tags,frame);let clipTo=0;for(const [dp,o] of L){
    if(clipTo&&dp>clipTo){g.restore();clipTo=0}
    const c=S.dict.get(o.id);if(!c)continue;
    if(o.clip){if(clipTo)g.restore();g.save();clipTo=o.clip;if(c.k==='shape'){const P=new Path2D();for(const q of readShape(c).parts)if(q.fill)P.addPath(q.path,new DOMMatrix(o.m));g.clip(P)}continue}
    const a=alpha*(o.cx?clamp((o.cx.m[3]+o.cx.a[3])/256,0,1):1);if(a<=0)continue;
    g.save();g.transform(...o.m);
    if(c.k==='shape')for(const q of readShape(c).parts){const f=q.fill||q.line;g.globalAlpha=a;let st=null;
        const tint=k=>{const cx=o.cx;return cx?k.slice(0,3).map((v,i)=>clamp(v*cx.m[i]/256+cx.a[i],0,255)).concat(k[3]):k},css=k=>{k=tint(k);return `rgba(${k[0]|0},${k[1]|0},${k[2]|0},${k[3]/255})`};
        if(f.c)st=css(f.c);else if(f.g){const G=f.g==='l'?g.createLinearGradient(-819.2,0,819.2,0):g.createRadialGradient(0,0,0,0,0,819.2);for(const [r,k] of f.st)G.addColorStop(clamp(r,0,1),css(k));st=G}
        else if(f.b!=null){const im=S.dict.get(f.b);if(!im||!im.c)continue;st=g.createPattern(im.c,'repeat');st.setTransform(new DOMMatrix([f.m[0]/20,f.m[1]/20,f.m[2]/20,f.m[3]/20,f.m[4],f.m[5]]))}
        if(!st)continue;
        if(q.fill){if(f.g){g.save();g.clip(q.path,'evenodd');g.transform(...f.m);g.fillStyle=st;g.fillRect(-2e3,-2e3,4e3,4e3);g.restore()}else{g.fillStyle=st;g.fill(q.path,'evenodd')}}
        else{g.strokeStyle=st;g.lineWidth=Math.max(f.w,.5);g.lineJoin=g.lineCap='round';g.stroke(q.path)}}
    else if(c.k==='sprite')drawList(g,S,c.tags,S.sub||1,a);
    g.restore()}
  if(clipTo)g.restore()}
// draw one frame -> {c: trimmed canvas, x, y: its place on the stage} or null when nothing is drawn
async function swfRender(S,frame,pad){pad=pad||200;await preload(S,S.tags,frame,new Set());const w=S.rect.x1-S.rect.x0,h=S.rect.y1-S.rect.y0;const c=canvas(clamp(w,60,1800)+pad*2,clamp(h,60,1800)+pad*2),g=c2(c);g.translate(pad,pad);drawList(g,S,S.tags,frame,1);const t=trim(c);return t&&{c:t.c,x:t.x-pad,y:t.y-pad}}
function bbox(c,min){const {width:w,height:h}=c,d=c2(c).getImageData(0,0,w,h).data;let x0=w,y0=h,x1=-1,y1=-1;for(let y=0;y<h;y++)for(let x=0;x<w;x++)if(d[(y*w+x)*4+3]>(min||8)){if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y}return x1<0?null:{x:x0,y:y0,w:x1-x0+1,h:y1-y0+1}}
function trim(c){const b=bbox(c);if(!b)return null;const o=canvas(b.w,b.h);c2(o).drawImage(c,-b.x,-b.y);return {c:o,x:b.x,y:b.y}}
// any picture file of the game or of the user (the game has .png and .jpg files that are really Flash movies)
async function bytesToCanvas(u8){if(isSwf(u8)){const S=await swfOpen(u8);// some movies start empty: look further, on the main timeline and inside the clips
    for(const [f,sub] of [[1,1],[S.frames,1],[2,2],[5,12],[S.frames,40],[1,90]]){S.sub=sub;const r=await swfRender(S,Math.min(f,S.frames));if(r&&r.c.width*r.c.height>9)return Object.assign(r.c,{ox:r.x,oy:r.y,swf:true})}return null}const bm=await createImageBitmap(new Blob([u8])),c=canvas(bm.width,bm.height);c2(c).drawImage(bm,0,0);return c}
// the picture of a map tile fills its whole tile
async function tileCanvas(u8){if(!isSwf(u8))return createImageBitmap(new Blob([u8]));const S=await swfOpen(u8);for(const [id,o] of S.dict)if(o.k==='bits')return swfBits(S,id);throw new Error('no picture')}

// ---------------- writer
class Out{constructor(){this.a=[]}u8(...v){for(const x of v)this.a.push(x&255);return this}u16(...v){for(const x of v)this.a.push(x&255,x>>8&255);return this}u32(v){this.a.push(v&255,v>>>8&255,v>>>16&255,v>>>24&255);return this}str(s){for(const c of new TextEncoder().encode(s))this.a.push(c);this.a.push(0);return this}raw(b){for(let i=0;i<b.length;i++)this.a.push(b[i]);return this}get b(){return new Uint8Array(this.a)}}
class BitOut{constructor(){this.v=[]}u(n,x){for(let i=n-1;i>=0;i--)this.v.push(Math.floor(x/2**i)%2);return this}s(n,x){return this.u(n,x<0?x+2**n:x)}get b(){const o=new Uint8Array(Math.ceil(this.v.length/8));this.v.forEach((b,i)=>{if(b)o[i>>3]|=128>>(i&7)});return o}}
const sbits=(...v)=>{let n=1;for(const x of v)while(x<-(2**(n-1))||x>=2**(n-1))n++;return n};
const wRect=(x0,x1,y0,y1)=>{const v=[x0,x1,y0,y1].map(q=>Math.round(q*20)),n=sbits(...v),b=new BitOut().u(5,n);v.forEach(q=>b.s(n,q));return b.b};
const wMatrix=m=>{const [a,b,c,d,x,y]=m,o=new BitOut();const A=Math.round(a*65536),D=Math.round(d*65536),B=Math.round(b*65536),C=Math.round(c*65536);if(A!==65536||D!==65536){const n=sbits(A,D);o.u(1,1).u(5,n).s(n,A).s(n,D)}else o.u(1,0);if(B||C){const n=sbits(B,C);o.u(1,1).u(5,n).s(n,B).s(n,C)}else o.u(1,0);const X=Math.round(x*20),Y=Math.round(y*20),n=X||Y?sbits(X,Y):0;o.u(5,n);if(n)o.s(n,X).s(n,Y);return o.b};
const wAlpha=a=>{const A=Math.round(clamp(a,0,1)*256),n=sbits(256,A),o=new BitOut().u(1,0).u(1,1).u(4,n);[256,256,256,A].forEach(v=>o.s(n,v));return o.b};
const cat=(...p)=>{let n=0;for(const x of p)n+=x.length;const o=new Uint8Array(n);n=0;for(const x of p){o.set(x,n);n+=x.length}return o};
const wTag=(t,b)=>{b=b||new Uint8Array(0);const long=b.length>=63||t===36||t===32||t===39;const h=new Out().u16(t<<6|(long?63:b.length));if(long)h.u32(b.length);return cat(h.b,b)};
const wLabel=s=>wTag(43,new Out().str(s).b),FRAME=wTag(1);
// o: {depth,id,m,alpha,move,name,clipActions}
function wPlace(o){const w=new Out();let f=(o.move?1:0)|(o.id!=null?2:0)|(o.m?4:0)|(o.alpha!=null?8:0)|(o.name?32:0);w.u8(f).u16(o.depth);if(o.id!=null)w.u16(o.id);if(o.m)w.raw(wMatrix(o.m));if(o.alpha!=null)w.raw(wAlpha(o.alpha));if(o.name)w.str(o.name);return wTag(26,w.b)}
const wRemove=d=>wTag(28,new Out().u16(d).b);
// actions: compiled from src/*.as by build_studio.py
const wAction=hex=>wTag(12,cat(hex2arr(hex),new Uint8Array(1)));
class SwfOut{
  constructor(w,h,fps){Object.assign(this,{w,h,fps,id:1,defs:[],body:[],frames:0,pics:new Map()})}
  // picture -> library id of its bitmap (premultiplied ARGB, lossless). Same picture twice = stored once.
  async bits(c){const w=c.width,h=c.height,d=c2(c).getImageData(0,0,w,h).data,o=new Uint8Array(w*h*4);let hash=2166136261;for(let i=0;i<d.length;i+=4){const a=d[i+3];o[i]=a;o[i+1]=d[i]*a/255;o[i+2]=d[i+1]*a/255;o[i+3]=d[i+2]*a/255;hash=Math.imul(hash^(o[i]|o[i+1]<<8|o[i+2]<<16|o[i+3]<<24),16777619)}
    const k=w+'x'+h+':'+hash;if(this.pics.has(k))return this.pics.get(k);const id=this.id++;this.defs.push(wTag(36,cat(new Out().u16(id).u8(5).u16(w,h).b,await deflate(o))));this.pics.set(k,id);return id}
  // picture drawn as a rectangle, top left corner at 0,0; scale = size on screen of one of its pixels
  async pic(c,scale){scale=scale||1;const b=await this.bits(c),k='s'+b+':'+scale;if(this.pics.has(k))return this.pics.get(k);const id=this.shape([[0,0,c.width*scale,c.height*scale]],{bits:b,scale});this.pics.set(k,id);return id}
  shape(rects,fill){const id=this.id++;let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(const r of rects){x0=Math.min(x0,r[0]);y0=Math.min(y0,r[1]);x1=Math.max(x1,r[2]);y1=Math.max(y1,r[3])}
    const w=new Out().u16(id).raw(wRect(x0,x1,y0,y1)).u8(1);if(fill.bits!=null)w.u8(0x41).u16(fill.bits).raw(wMatrix([20*fill.scale,0,0,20*fill.scale,0,0]));else w.u8(0,...fill.color);w.u8(0);
    const b=new BitOut().u(4,1).u(4,0);rects.forEach((r,i)=>{const [X0,Y0,X1,Y1]=r.map(v=>Math.round(v*20)),n=sbits(X0,Y0);b.u(1,0).u(1,0).u(1,0).u(1,i?0:1).u(1,0).u(1,1).u(5,n).s(n,X0).s(n,Y0);if(!i)b.u(1,1);for(const [dx,dy] of [[X1-X0,0],[0,Y1-Y0],[X0-X1,0],[0,Y0-Y1]]){const v=dx||dy,m=Math.max(2,sbits(v));b.u(1,1).u(1,1).u(4,m-2).u(1,0).u(1,dy?1:0).s(m,v)}});b.u(1,0).u(5,0);
    this.defs.push(wTag(32,cat(w.b,b.b)));return id}
  // invisible button with the outline of the picture
  hitButton(c,scale,x,y){const band=Math.max(4,Math.round(8/scale)),d=c2(c).getImageData(0,0,c.width,c.height).data,R=[];for(let t=0;t<c.height;t+=band){let a=1e9,z=-1;for(let v=t;v<Math.min(c.height,t+band);v++)for(let u=0;u<c.width;u++)if(d[(v*c.width+u)*4+3]>24){if(u<a)a=u;if(u>z)z=u}if(z>=0)R.push([a*scale+x,t*scale+y,(z+1)*scale+x,Math.min(c.height,t+band)*scale+y])}
    const s=this.shape(R.length?R:[[0,0,10,10]],{color:[0,0,0,255]}),id=this.id++;this.defs.push(wTag(34,cat(new Out().u16(id).u8(0).u16(0).u8(8).u16(s,1).b,wMatrix([1,0,0,1,0,0]),wAlpha(1),new Uint8Array(1))));return id}
  sprite(tags,frames){const id=this.id++;this.defs.push(wTag(39,cat(new Out().u16(id,frames).b,...tags,wTag(0))));return id}
  add(...t){this.body.push(...t)}
  frame(){this.body.push(FRAME);this.frames++}
  exportAs(list){this.defs.push(wTag(56,cat(new Out().u16(list.length).b,...list.map(([id,n])=>new Out().u16(id).str(n).b))))}
  async bytes(){const body=cat(wRect(0,this.w,0,this.h),new Out().u16(this.fps<<8,this.frames).b,wTag(9,new Uint8Array([255,255,255])),...this.defs,...this.body,wTag(0)),z=await deflate(body);return cat(new Out().u8(0x43,0x57,0x53,8).u32(body.length+8).b,z)}
}
