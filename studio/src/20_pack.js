// ================= packs: everything made here lives in FunkeyReborn/content/<pack>/ =================
//   content.json      what the pack adds (the same file is read by FunkeyReborn/core/content.py)
//   files/…           files copied into the game folder
//   src/<id>.json     what the creators need to open the thing again
// Every row added to the game's data files carries mod="<pack>", so a pack can be taken out without touching the rest.
const PACKS='FunkeyReborn/content';
let packs=[],pack=null;
const J=o=>JSON.stringify(o,null,1),readJson=async p=>JSON.parse(new TextDecoder().decode(await readBytes(p)));
const emptyPack=(id,name)=>({format:1,id,name,author:'',version:'1.0.0',funkeys:[],items:[],decor:[]});
async function loadPacks(){packs=[];for(const [n,k] of await listDir(PACKS)){if(k!=='directory')continue;try{const p=await readJson(PACKS+'/'+n+'/content.json');if(p.id===n)packs.push({...emptyPack(n,n),...p})}catch(e){}}
  packs.sort((a,b)=>a.name.localeCompare(b.name));let last='';try{last=localStorage.getItem('fk_studio_pack')}catch(e){}
  pack=packs.find(p=>pack&&p.id===pack.id)||packs.find(p=>p.id===last)||packs[0]||null}
function usePack(p){pack=p;try{localStorage.setItem('fk_studio_pack',p.id)}catch(e){}}
const packDir=p=>PACKS+'/'+p.id;
const savePackFile=p=>writeBytes(packDir(p)+'/content.json',J(p));
async function newPack(name){let id=slug(name)||'pack';if(!/^[a-z]/.test(id))id='p_'+id;const base=id;for(let i=2;packs.some(p=>p.id===id);i++)id=base+'_'+i;const p=emptyPack(id,name);packs.push(p);await savePackFile(p);usePack(p);return p}
async function needPack(){if(pack)return pack;const i=el('input',{type:'text',value:T('My pack','Mon pack'),maxLength:40});const r=await dlg([el('h2',{},T('Name your pack','Donne un nom à ton pack')),el('p',{},T('A pack holds the Funkeys, items and pictures you make. You can share it as one file.','Un pack regroupe les Funkeys, objets et images que tu crées. Tu peux le partager en un seul fichier.')),i],[[T('Cancel','Annuler'),null],[T('Create','Créer'),()=>i.value.trim()||undefined,'pri']]);return r?newPack(r):null}

// ---------------- rows of the data files (keep in step with core/content.py)
const rowRe=id=>new RegExp('\\s*<(funkey|item|mart|message)\\b[^>]*?\\bmod="'+id+'"[^>]*?(?:/>|>[\\s\\S]*?</\\1>)','g');
// rows go right after the last one, so that taking them out gives back exactly the same file
const inEnd=(xml,tag,rows)=>{const i=xml.lastIndexOf('</'+tag+'>');if(i<0||!rows.length)return xml;const j=xml.slice(0,i).trimEnd().length;return xml.slice(0,j)+rows.map(r=>'\n  '+r).join('')+xml.slice(j)};
const ACCESS_FILES=['zones','games','gamerooms','marts'];
function fixShops(xml){return xml.replace(/<mart\b([^>]*)>([\s\S]*?)<\/mart>/g,(all,at,body)=>{if(/\bmod="/.test(at))return all;const o=attrsOf(at);const n=(body.match(/<item\b[^>]*\bmod="/g)||[]).length,base=o.mod_show||o['show-items'];if(!n&&!o.mod_show)return all;if(n){o.mod_show=base;o['show-items']=String(+base+n)}else{o['show-items']=base;delete o.mod_show}return '<mart '+attrStr(o)+'>'+body+'</mart>'})}
function packRows(p){
  const m=p.id,fk=p.funkeys.map(f=>`<funkey series="${xesc(f.series)}" id="${f.id}" url="${xesc(f.url)}" rarity="${+f.rarity||0}" name="${xesc(f.name)}" mod="${m}"><txt>${xesc(f.text||'')}</txt></funkey>`);
  const it=[];for(const i of p.items)i.variants.forEach((v,k)=>{const o={id:i.id+String.fromCharCode(97+k),name:v,type:i.type,cat:'0',loc:i.loc,cost:i.cost,r:i.rarity,f:i.file,i:i.icon,ox:i.ox,oy:i.oy,busy:i.busy};if(!i.busy)o.no_busy='1';if(!i.on_items)o.p1='1';if(i.area){o.p2='1';o.pa=i.area}o.mod=m;it.push('<item '+attrStr(o)+'/>')});
  return {fk,it}}
const itemIds=i=>i.variants.map((v,k)=>i.id+String.fromCharCode(97+k));
function applyPack(files,p){const m=p.id;for(const n in files)files[n]=files[n].replace(rowRe(m),'');return files}
function addPack(files,p){const m=p.id,{fk,it}=packRows(p);files.funkeys=inEnd(files.funkeys,'funkeys',fk);files.items=inEnd(files.items,'items',it);
  for(const f of p.funkeys)if(f.like)for(const n of ACCESS_FILES)files[n]=files[n].replace(new RegExp('<funkey\\s+id="'+f.like+'"\\s*/>','g'),s=>s+`<funkey id="${f.id}" mod="${m}"/>`);
  for(const i of p.items)for(const s of i.shops||[])files.marts=files.marts.replace(new RegExp('(<mart\\b[^>]*\\bid="'+s+'"[^>]*>[\\s\\S]*?<items>)'),(a)=>a+itemIds(i).map(x=>`<item id="${x}" mod="${m}"/>`).join(''));
  if(p.shop&&(p.items.length||(p.shop.sells||[]).length)){const s=p.shop,ids=p.items.flatMap(itemIds).concat(s.sells||[]),acc=[...new Set([...files.funkeys.matchAll(/<funkey\b[^>]*\bid="([^"]+)"/g)].map(q=>q[1]))];
    files.marts=inEnd(files.marts,'marts',[`<mart id="${s.id}" url="${xesc(s.look)}" show-items="${ids.length}" currency="coins" mod="${m}"><access>${acc.map(a=>`<funkey id="${a}"/>`).join('')}</access><items>${ids.map(x=>`<item id="${x}"/>`).join('')}</items></mart>`]);
    files.messages=inEnd(files.messages,'messages',[`<message id="mart_${s.id}" txt="${xesc(s.name)}" mod="${m}"/>`])}
  return files}
async function syncData(removed,added){const names=['funkeys','items','messages',...ACCESS_FILES],files={},before={};for(const n of names)before[n]=files[n]=await readSys(n);
  if(removed)applyPack(files,removed);if(added)addPack(files,added);files.marts=fixShops(files.marts);for(const n of names)if(files[n]!==before[n])await writeSys(n,files[n]);await loadDB()}
async function filesOf(base,rel){const out=[];for(const [n,k] of await listDir(base+(rel?'/'+rel:''))){const r=rel?rel+'/'+n:n;if(k==='directory')out.push(...await filesOf(base,r));else out.push(r)}return out}
// only these folders of the game may receive files from a pack
const FILE_OK=/^(funkeys|items|zones|misc\/codex)\/[\w.-]+\.(swf|png|jpg)$/;
// …and only under names that belong to the pack: a pack never replaces a picture of the game
const ownFile=(p,f)=>FILE_OK.test(f)&&(f.split('/').pop().toLowerCase().startsWith(p.id+'_')||p.items.some(i=>f==='items/'+i.file&&i.file===i.id+'.swf'||f==='items/'+i.icon&&i.icon===i.id+'_i.swf')||p.funkeys.some(k=>f==='misc/codex/auto_'+k.id+'.png'));
async function installPack(p){await syncData(p,p);for(const f of await filesOf(packDir(p)+'/files',''))if(ownFile(p,f))await writeBytes(f,await readBytes(packDir(p)+'/files/'+f))}
async function uninstallPack(p){await syncData(p,null);for(const f of await filesOf(packDir(p)+'/files',''))if(ownFile(p,f))await removePath(f)}
async function installed(p){return (await readSysOr('funkeys')).includes('mod="'+p.id+'"')||(await readSysOr('items')).includes('mod="'+p.id+'"')}
// add or replace one thing: {kind:'funkeys'|'items'|'decor', row, files:{path:bytes}, src}
async function putInPack(p,kind,row,files,src){const key=kind==='decor'?'url':'id',i=p[kind].findIndex(x=>x[key]===row[key]);if(i<0)p[kind].push(row);else p[kind][i]=row;
  for(const f in files)await writeBytes(packDir(p)+'/files/'+f,files[f]);if(src)await writeBytes(packDir(p)+'/src/'+kind+'_'+slug(row[key])+'.json',JSON.stringify(src));
  await savePackFile(p);await syncData(p,p);for(const f in files)await writeBytes(f,files[f])}
async function dropFromPack(p,kind,row){const key=kind==='decor'?'url':'id';p[kind]=p[kind].filter(x=>x[key]!==row[key]);const fs=kind==='funkeys'?['funkeys/'+row.url,'misc/codex/auto_'+row.id+'.png']:kind==='items'?['items/'+row.file,'items/'+row.icon]:['zones/'+row.url];
  for(const f of fs){await removePath(f);await removePath(packDir(p)+'/files/'+f)}await removePath(packDir(p)+'/src/'+kind+'_'+slug(row[key])+'.json');await savePackFile(p);await syncData(p,p)}
const taken=(kind,id)=>DB[kind].some(x=>x.id===id||kind==='items'&&parseInt(x.id)===+id)||packs.some(p=>p[kind].some(x=>x.id===id));
function newId(kind){for(;;){const id=kind==='funkeys'?'0F'+Math.floor(Math.random()*0x1000000).toString(16).toUpperCase().padStart(6,'0'):String(10000+Math.floor(Math.random()*59999));if(!taken(kind,id))return id}}

// ---------------- zip (stored or deflated entries, enough for our own files and for zips made by the system)
const CRC=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xEDB88320^c>>>1:c>>>1;t[n]=c>>>0}return t})();
const crc32=b=>{let c=~0>>>0;for(let i=0;i<b.length;i++)c=CRC[(c^b[i])&255]^c>>>8;return ~c>>>0};
function zipMake(files){const parts=[],dirs=[];let off=0;for(const n in files){const d=files[n],nb=new TextEncoder().encode(n),c=crc32(d),h=new Out().u32(0x04034b50).u16(20,0x800,0,0,0x5A21).u32(c).u32(d.length).u32(d.length).u16(nb.length,0).raw(nb).b;parts.push(h,d);dirs.push(new Out().u32(0x02014b50).u16(20,20,0x800,0,0,0x5A21).u32(c).u32(d.length).u32(d.length).u16(nb.length,0,0,0,0).u32(0).u32(off).raw(nb).b);off+=h.length+d.length}
  const cd=cat(...dirs);return new Blob([...parts,cd,new Out().u32(0x06054b50).u16(0,0,dirs.length,dirs.length).u32(cd.length).u32(off).u16(0).b],{type:'application/zip'})}
async function zipRead(b){let e=b.length-22;while(e>=0&&u32(b,e)!==0x06054b50)e--;if(e<0)throw new Error(T('This is not a zip file.','Ce fichier n\'est pas un zip.'));const out={};let p=u32(b,e+16),tot=0;for(let i=u16(b,e+10);i>0;i--){if(u32(b,p)!==0x02014b50)break;const m=u16(b,p+10),cs=u32(b,p+20),us=u32(b,p+24),nl=u16(b,p+28),o=u32(b,p+42),n=new TextDecoder().decode(b.subarray(p+46,p+46+nl));p+=46+nl+u16(b,p+30)+u16(b,p+32);if(n.endsWith('/'))continue;
    tot+=us;if(tot>4e8)throw new Error(T('This pack is too large.','Ce pack est trop gros.'));const s=o+30+u16(b,o+26)+u16(b,o+28),d=b.subarray(s,s+cs);if(m===8)out[n]=await pipe(d,new DecompressionStream('deflate-raw'));else if(m===0)out[n]=d}return out}
async function exportPack(p){const base=packDir(p),files={};for(const f of await filesOf(base,''))files[p.id+'/'+f]=await readBytes(base+'/'+f);download(p.id+'-'+p.version+'.zip',zipMake(files))}
// -> error text or null
function checkPack(p){const bad=T('This pack is damaged: ','Ce pack est abîmé : '),L=x=>Array.isArray(x);if(!p||!/^[a-z][a-z0-9_]{0,30}$/.test(p.id||''))return bad+'id';if(!L(p.funkeys)||!L(p.items)||!L(p.decor))return bad+'content.json';
  for(const f of p.funkeys)if(!/^[0-9A-F]{8}$/.test(f.id)||!/^[\w.-]+\.swf$/.test(f.url)||typeof f.name!=='string'||f.like&&!/^[0-9A-F]{8}$/.test(f.like))return bad+'funkeys';
  for(const i of p.items)if(!/^\d{1,5}$/.test(i.id)||+i.id>=70000||!/^[\w. -]+\.swf$/.test(i.file)||!/^[\w. -]+\.swf$/.test(i.icon)||!L(i.variants)||!i.variants.length||i.variants.length>26||!['floor','wall','all','air'].includes(i.loc)||(i.shops||[]).some(s=>!/^\d+$/.test(s)))return bad+'items';
  if(p.shop&&(!/^\d+$/.test(p.shop.id)||typeof p.shop.look!=='string'||!L(p.shop.sells||[])||(p.shop.sells||[]).some(s=>!/^\d{1,5}[a-z]{1,2}$/.test(s))))return bad+'shop';return null}
async function importPack(file){const z=await zipRead(new Uint8Array(await file.arrayBuffer()));const cj=Object.keys(z).find(n=>/^([^/]+\/)?content\.json$/.test(n));if(!cj)throw new Error(T('No content.json in this zip: it is not a pack.','Pas de content.json dans ce zip : ce n\'est pas un pack.'));
  const pre=cj.slice(0,-12),p={...emptyPack('',''),...JSON.parse(new TextDecoder().decode(z[cj]))},err=checkPack(p);if(err)throw new Error(err);
  const old=packs.find(q=>q.id===p.id);if(old&&!await ask(T(`Replace “${old.name}” (version ${old.version}) with version ${p.version}?`,`Remplacer « ${old.name} » (version ${old.version}) par la version ${p.version} ?`),T('Replace','Remplacer')))return null;
  if(old){await uninstallPack(old);await loadDB()}
  const others=packs.filter(q=>q!==old),clash=(k,id)=>DB[k].some(x=>k==='items'?parseInt(x.id)===+id:x.id===id)||others.some(q=>q[k].some(x=>x.id===id));
  const c=p.funkeys.find(f=>clash('funkeys',f.id))||p.items.find(i=>clash('items',i.id));if(c)throw new Error(T('An id of this pack is already used in your game: ','Un identifiant de ce pack est déjà pris dans ton jeu : ')+c.name+' ('+c.id+')');
  if(old)await removePath(packDir(old),true);
  for(const n in z)if(n.startsWith(pre)){const r=n.slice(pre.length);if(r==='content.json'||r.startsWith('files/')&&ownFile(p,r.slice(6))||/^src\/[\w.-]+\.json$/.test(r))await writeBytes(packDir(p)+'/'+r,z[n])}
  await loadPacks();const q=packs.find(x=>x.id===p.id);usePack(q);await installPack(q);return q}

// ---------------- tab "My content"
const viewPack={
  async show(root){
    const list=async(kind,title,p)=>{const g=el('div',{class:'cards'});for(const r of p[kind]){const key=kind==='decor'?'url':'id',card=el('div',{class:'card'}),im=el('img',{alt:'',class:'pix'});
        readBytes(packDir(p)+'/src/'+kind+'_'+slug(r[key])+'.json').then(b=>{im.src=JSON.parse(new TextDecoder().decode(b)).thumb||''}).catch(()=>{if(kind==='decor')readBytes(packDir(p)+'/files/zones/'+r.url).then(b=>im.src=URL.createObjectURL(new Blob([b]))).catch(()=>{})});
        card.append(el('div',{class:'im'},im),el('b',{},r.name),el('div',{class:'row'},kind!=='decor'&&el('button',{onclick:()=>openTab(kind,{p,row:r})},T('Edit','Modifier')),el('button',{class:'bad',onclick:async()=>{if(await ask(T(`Delete “${r.name}” from the pack and from the game?`,`Supprimer « ${r.name} » du pack et du jeu ?`),T('Delete','Supprimer'))){await dropFromPack(p,kind,r);openTab('pack')}}},T('Delete','Supprimer'))));g.append(card)}
      return el('section',{},el('h2',{},title,' ',el('small',{},String(p[kind].length))),p[kind].length?g:el('p',{class:'hint'},T('Nothing yet.','Rien pour l\'instant.')))};
    const box=el('div',{class:'page'});root.replaceChildren(box);
    const bar=el('div',{class:'row'});
    if(packs.length){const s=el('select',{'aria-label':'Pack',onchange:e=>{usePack(packs.find(p=>p.id===e.target.value));openTab('pack')}},packs.map(p=>el('option',{value:p.id,selected:p===pack},p.name)));bar.append(s)}
    bar.append(el('button',{onclick:async()=>{const o=pack;pack=null;if(!await needPack())pack=o;openTab('pack')}},T('New pack…','Nouveau pack…')),el('button',{onclick:async()=>{const [f]=await pickFiles('.zip');if(!f)return;try{const p=await importPack(f);if(p){msg(T('Pack installed. Restart the game.','Pack installé. Relance le jeu.'));openTab('pack')}}catch(e){dlg(String(e.message||e))}}},T('Import a pack (.zip)…','Importer un pack (.zip)…')));
    box.append(el('h1',{},T('My content','Mon contenu')),bar);
    if(!pack){box.append(el('p',{class:'hint'},T('Create a Funkey or an item, or import the pack of a friend.','Crée un Funkey ou un objet, ou importe le pack d\'un ami.')));return}
    const p=pack,on=await installed(p),any=p.funkeys.length||p.items.length;
    const f=(k,l,max)=>el('label',{},l,el('input',{type:'text',value:p[k],maxLength:max,onchange:async e=>{p[k]=e.target.value.trim()||p[k];e.target.value=p[k];await savePackFile(p)}}));
    box.append(el('div',{class:'fields'},f('name',T('Pack name','Nom du pack'),40),f('author',T('Author','Auteur'),40),f('version','Version',12)),
      el('p',{class:'hint'},any?(on?T('In the game now. Restart the game after a change: your Funkeys and items are in the F8 menu.','Dans le jeu. Relance le jeu après un changement : tes Funkeys et objets sont dans le menu F8.'):T('Not in the game.','Pas dans le jeu.')):''),
      el('div',{class:'row'},el('button',{class:'pri',onclick:()=>exportPack(p)},T('Share (.zip)','Partager (.zip)')),any?el('button',{onclick:async()=>{on?await uninstallPack(p):await installPack(p);openTab('pack')}},on?T('Take out of the game','Retirer du jeu'):T('Put in the game','Mettre dans le jeu')):null,
        el('button',{class:'bad',onclick:async()=>{if(await ask(T(`Delete the pack “${p.name}” and everything in it?`,`Supprimer le pack « ${p.name} » et tout ce qu'il contient ?`),T('Delete','Supprimer'))){await uninstallPack(p);await removePath(packDir(p),true);pack=null;await loadPacks();openTab('pack')}}},T('Delete the pack','Supprimer le pack'))));
    if(p.items.length){const looks=DB.marts.filter(m=>/mart\.swf$/.test(m.url)&&!m.mod);const save=async()=>{await savePackFile(p);await syncData(p,p);openTab('pack')};
      box.append(el('section',{},el('h2',{},T('Your own shop','Ta propre boutique')),el('p',{class:'hint'},T('A shop that sells the items of this pack. Open it from the F8 menu, or place it in a world with the level editor.','Une boutique qui vend les objets de ce pack. Ouvre-la depuis le menu F8, ou place-la dans un monde avec l\'éditeur de niveau.')),
        p.shop?el('div',{class:'fields'},el('label',{},T('Name','Nom'),el('input',{type:'text',value:p.shop.name,maxLength:40,onchange:e=>{p.shop.name=e.target.value||p.name;save()}})),el('label',{},T('Look','Apparence'),el('select',{onchange:e=>{p.shop.look=e.target.value;save()}},looks.map(m=>el('option',{value:m.url,selected:m.url===p.shop.look},m.name)))),el('button',{onclick:()=>{delete p.shop;save()}},T('Close the shop','Fermer la boutique')))
          :el('button',{onclick:()=>{let id=300;while(DB.marts.some(m=>+m.id===id)||packs.some(q=>q.shop&&+q.shop.id===id))id++;p.shop={id:String(id),name:p.name,look:(looks[0]||{url:'bluemart.swf'}).url};save()}},T('Open a shop','Ouvrir une boutique'))))}
    box.append(await list('funkeys','Funkeys',p),await list('items',T('Items','Objets'),p),await list('decor',T('Pictures for levels','Images pour les niveaux'),p));
  }};
