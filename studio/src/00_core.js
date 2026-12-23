// ================= language: English, or French when the browser is in French =================
let LANG=(navigator.language||'en').slice(0,2)==='fr'?'fr':'en';
try{LANG=localStorage.getItem('fk_studio_lang')||LANG}catch(e){}
const T=(en,fr)=>LANG==='fr'?fr:en;
document.documentElement.lang=LANG;

// ================= small helpers =================
const $=(s,r)=>(r||document).querySelector(s),$$=(s,r)=>[...(r||document).querySelectorAll(s)];
const esc=s=>String(s==null?'':s).replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),sleep=ms=>new Promise(r=>setTimeout(r,ms));
// el('button',{class:'pri',onclick:f},'text',child…): text is always text, never HTML
function el(tag,at,...kids){const e=document.createElement(tag);for(const k in at||{}){const v=at[k];if(v==null||v===false)continue;if(k.startsWith('on'))e.addEventListener(k.slice(2),v);else if(k==='class')e.className=v;else if(k in e&&k!=='list'&&k!=='style')e[k]=v;else e.setAttribute(k,v===true?'':v)}for(const c of kids.flat())if(c!=null&&c!==false)e.append(c);return e}
function canvas(w,h){const c=document.createElement('canvas');c.width=Math.max(1,Math.round(w));c.height=Math.max(1,Math.round(h));return c}
const c2=c=>c.getContext('2d',{willReadFrequently:true});
function msg(t,ms){const m=$('#msg');m.textContent=t;m.classList.add('on');clearTimeout(msg.t);msg.t=setTimeout(()=>m.classList.remove('on'),ms||3200)}
// dialog: resolves with the value of the clicked button, null when closed
function dlg(body,buttons){return new Promise(res=>{const d=$('#dlg'),b=$('#dlgBody');b.replaceChildren(...[].concat(typeof body==='string'?el('p',{},body):body));
  const end=v=>{d.close();d.oncancel=null;res(v)};d.oncancel=e=>{e.preventDefault();end(null)};
  $('#dlgBtns').replaceChildren(...(buttons||[[T('Close','Fermer'),null,'pri']]).map(([t,v,c])=>el('button',{class:c||'',type:'button',onclick:async()=>{if(typeof v!=='function')return end(v);const bs=$$('#dlgBtns button');bs.forEach(b=>b.disabled=true);const r=await v();if(r!==undefined)end(r);else bs.forEach(b=>b.disabled=false)}},t)));
  if(!d.open)d.showModal()})}
const ask=(text,yes)=>dlg(text,[[T('Cancel','Annuler'),false],[yes||'OK',true,'pri']]);
function download(name,blob){const u=URL.createObjectURL(blob),a=el('a',{href:u,download:name});document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),5000)}
const pickFiles=(accept,multiple)=>new Promise(r=>{const i=el('input',{type:'file',accept,multiple:!!multiple});i.onchange=()=>r([...i.files]);i.oncancel=()=>r([]);i.click()});
const slug=s=>s.normalize('NFD').replace(/[^\w]+/g,'_').replace(/^_+|_+$/g,'').toLowerCase().slice(0,24);

// ================= RDF: the game's data files (XML in Latin-1, lightly scrambled) =================
/*TABLES*/
function hex2arr(h){const a=new Uint8Array(h.length/2);for(let i=0;i<a.length;i++)a[i]=parseInt(h.substr(i*2,2),16);return a}
const COL=RDF_T.col.map(hex2arr),END=RDF_T.end.map(hex2arr),START=[0xFF,0x00,0xFF,0xAC,0xEB,0x96,0xC4,0x2A];
const INV=COL.map(c=>{const m=new Int16Array(256).fill(-1);for(let i=255;i>=0;i--)m[c[i]]=i;return m});
function latin1(u8){let s='';for(let i=0;i<u8.length;i+=8192)s+=String.fromCharCode.apply(null,u8.subarray(i,i+8192));return s}
function rdfDecode(u8){const out=new Uint8Array(u8.length);let end=0;for(let k=0;k<u8.length;k++){const i=INV[k%8][u8[k]];out[k]=i<0?0:i;if(i===0x3E)end=k+1}return latin1(out.subarray(START.length,end))}
function rdfEncode(str){str=str.replace(/[^\x00-\xff]/g,c=>({'’':"'",'‘':"'",'“':'"','”':'"','–':'-','—':'-','…':'...','œ':'oe','Œ':'OE'}[c]||'?'));const n=str.length,e=END[n%8],o=new Uint8Array(START.length+n+e.length);o.set(START,0);for(let k=0;k<n;k++)o[START.length+k]=COL[k%8][str.charCodeAt(k)];o.set(e,START.length+n);return o}
const xesc=s=>esc(s).replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g,'');
const attrsOf=s=>{const o={};for(const m of s.matchAll(/([\w-]+)="([^"]*)"/g))o[m[1]]=m[2].replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"').replace(/&apos;/g,"'").replace(/&amp;/g,'&');return o};
const attrStr=o=>Object.keys(o).filter(k=>o[k]!=null).map(k=>k+'="'+xesc(o[k])+'"').join(' ');

// ================= the game folder (File System Access API) =================
let dir=null;
async function fsDir(path,create){let h=dir;for(const p of path.split('/').filter(Boolean))h=await h.getDirectoryHandle(p,{create:!!create});return h}
async function fsFile(path,create){const a=path.split('/').filter(Boolean),n=a.pop();return (a.length?await fsDir(a.join('/'),create):dir).getFileHandle(n,{create:!!create})}
async function readBytes(path){return new Uint8Array(await (await (await fsFile(path)).getFile()).arrayBuffer())}
async function writeBytes(path,data){const w=await (await fsFile(path,true)).createWritable();await w.write(data);await w.close()}
async function exists(path){try{await fsFile(path);return true}catch(e){return false}}
async function isDir(path){try{await fsDir(path);return true}catch(e){return false}}
async function removePath(path,recursive){const a=path.split('/').filter(Boolean),n=a.pop();try{await (await fsDir(a.join('/'))).removeEntry(n,{recursive:!!recursive});return true}catch(e){return false}}
async function listDir(path){const out=[];try{for await(const [n,h] of (await fsDir(path)).entries())out.push([n,h.kind])}catch(e){}return out}
const sysPath=n=>'data/system/'+n+'.rdf';
async function readSys(n){return rdfDecode(await readBytes(sysPath(n)))}
async function readSysOr(n){try{return await readSys(n)}catch(e){return ''}}
// the first version of every data file is kept as <name>.rdf.bak
async function writeSys(n,xml){const p=sysPath(n);if(await exists(p)&&!await exists(p+'.bak'))await writeBytes(p+'.bak',await readBytes(p));await writeBytes(p,rdfEncode(xml))}

// ================= what the game knows (names for the lists) =================
const DB={funkeys:[],items:[],marts:[],rooms:[],zones:[],games:[],cats:[],msgs:{}};
async function loadDB(){
  const rows=(t,tag)=>[...t.matchAll(new RegExp('<'+tag+'\\b([^>]*)>','g'))].map(m=>attrsOf(m[1]));
  const [f,i,m,g,z,ga,gu,me]=await Promise.all(['funkeys','items','marts','gamerooms','zones','games','guide','messages'].map(readSysOr));
  DB.msgs={};for(const r of rows(me,'message'))DB.msgs[r.id]=r.txt;
  DB.funkeys=rows(f,'funkey').filter(r=>r.url);DB.items=rows(i,'item');DB.zones=rows(z,'zone');
  DB.marts=rows(m,'mart').map(r=>({...r,name:DB.msgs['mart_'+r.id]||(r.url||'').replace(/\.swf$/i,'').replace(/_/g,' ')}));
  DB.rooms=rows(g,'gameroom').map(r=>({...r,name:DB.msgs['gr_'+r.id]||r.name||r.id}));
  DB.games=rows(ga,'game').filter(r=>r.url).map(r=>({...r,name:r.name||r.id}));
  DB.cats=rows(gu,'category').filter(r=>+r.id!==25);
}
const FK_KIND=['','rare','very rare'],fkLabel=f=>f.name+(+f.rarity?' ('+[T('normal','normal'),T('rare','rare'),T('very rare','très rare')][+f.rarity]+')':'');
