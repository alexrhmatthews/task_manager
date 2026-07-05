#!/usr/bin/env python3
"""
board_pages.py — HTML pages served by trello_server.py:
  PAGE           live kanban board (/)
  PROPOSAL_PAGE  staged-change review window (/proposal)
  NOTES_PAGE     Obsidian staging scratch file editor (/notes)
  EMAILS_PAGE    quick email draft editor (/emails)
"""

PAGE = r"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Task Board (live)</title>
<style>
  :root{
    --bg:#0f1117;--surface:#1a1d27;--card-bg:#22252f;--border:#2e3140;
    --text:#e2e4e9;--text-dim:#8b8fa3;--text-faint:#5c5f73;--accent:#6c9eff;
    --danger:#ef4444;--success:#22c55e;
  }
  @media (prefers-color-scheme:light){:root{
    --bg:#f0f2f5;--surface:#fff;--card-bg:#fff;--border:#e0e2e8;
    --text:#1a1d27;--text-dim:#6b7080;--text-faint:#9ca0b0;--accent:#4a7cdb;
    --danger:#dc2626;--success:#16a34a;}}
  *{margin:0;padding:0;box-sizing:border-box}
  body{font-family:'JetBrains Mono','SF Mono','Fira Code',monospace;
    background:var(--bg);color:var(--text);min-height:100vh}
  .header{padding:12px 20px;background:var(--surface);
    border-bottom:1px solid var(--border);display:flex;
    justify-content:space-between;align-items:center;position:sticky;top:0;z-index:5;gap:12px}
  .header h1{font-size:13px;font-weight:600;letter-spacing:.5px;
    text-transform:uppercase;color:var(--text-dim);white-space:nowrap}
  .nav{display:flex;gap:6px;align-items:center}
  .navlink{font-size:11px;color:var(--text-dim);text-decoration:none;border:1px solid var(--border);
    border-radius:14px;padding:3px 10px;white-space:nowrap}
  .navlink:hover{color:var(--text);border-color:var(--text-faint)}
  .navlink.active{color:var(--text);border-color:var(--accent);
    background:rgba(108,158,255,.12)}
  .modesw{font-size:11px;color:var(--text-dim);display:flex;align-items:center;
    gap:4px;white-space:nowrap;cursor:pointer}
  .goBtn,.talkBtn{font-size:11px;border:1px solid var(--border);border-radius:14px;
    padding:3px 12px;background:var(--card-bg);color:var(--text-dim);cursor:pointer}
  .goBtn{opacity:.35;pointer-events:none}
  .goBtn.ready{opacity:1;pointer-events:auto;background:#1f9d55;color:#fff;
    box-shadow:0 0 10px #1f9d55;animation:goPulse 1.4s ease-in-out infinite}
  .talkBtn:hover{color:var(--text);border-color:var(--text-faint)}
  @keyframes goPulse{0%,100%{box-shadow:0 0 6px #1f9d55}50%{box-shadow:0 0 14px #1f9d55}}
  .header .stats{font-size:11px;color:var(--text-faint);margin-left:auto}
  .header .done{color:var(--success)}
  .sync{font-size:11px;color:var(--text-faint);background:var(--card-bg);
    border:1px solid var(--border);border-radius:14px;padding:3px 9px;white-space:nowrap}
  .sync.writing{color:var(--accent);border-color:var(--accent)}
  .sync.err{color:var(--danger);border-color:var(--danger)}
  .gear{cursor:pointer;font-size:16px;background:none;border:none;color:var(--text-dim)}
  .gear:hover{color:var(--text)}
  .settings{position:absolute;top:46px;right:14px;background:var(--card-bg);
    border:1px solid var(--border);border-radius:8px;padding:12px 14px;
    font-size:12px;display:none;z-index:30;min-width:220px}
  .settings.open{display:block}
  .settings label{display:flex;align-items:center;gap:8px;cursor:pointer}
  .settings h3{font-size:11px;text-transform:uppercase;color:var(--text-faint);
    margin-bottom:8px;letter-spacing:.3px}
  .banner{display:none;align-items:center;gap:10px;padding:9px 16px;
    font-size:12px;border-bottom:1px solid var(--border);position:sticky;top:50px;z-index:4}
  .banner.show{display:flex}
  .banner .dot{width:12px;height:12px;border-radius:50%}
  .banner .who{margin-left:auto;color:var(--text-faint);font-size:11px}
  .bx{background:none;border:1px solid var(--border);color:var(--text-dim);
    cursor:pointer;border-radius:5px;font-size:12px;padding:2px 8px;margin-left:10px}
  .bx:hover{border-color:var(--danger);color:var(--danger)}
  .bx.ok:hover{border-color:var(--success);color:var(--success)}
  .hotkey-row{display:flex;gap:6px;margin-top:4px}
  .hotkey-btn{flex:1;background:var(--bg);border:1px solid var(--border);color:var(--text);
    border-radius:5px;padding:4px 8px;font-family:inherit;font-size:11px;cursor:pointer}
  .hotkey-btn.recording{border-color:var(--accent);color:var(--accent)}
  .hotkey-clear{background:none;border:1px solid var(--border);color:var(--text-dim);
    border-radius:5px;padding:4px 8px;cursor:pointer;font-size:11px}
  .hotkey-hint{font-size:10px;color:var(--text-faint);margin-top:5px;line-height:1.4}
  .adder{margin-bottom:6px}
  .adder .add-btn{width:100%;text-align:left;background:none;border:1px dashed var(--border);
    color:var(--text-faint);border-radius:6px;padding:6px 9px;cursor:pointer;
    font-family:inherit;font-size:12px}
  .adder .add-btn:hover{border-color:var(--accent);color:var(--accent)}
  .adder textarea{width:100%;background:var(--card-bg);border:1px solid var(--accent);
    color:var(--text);border-radius:6px;padding:7px 9px;font-family:inherit;
    font-size:12px;resize:vertical;min-height:46px;outline:none}
  .toast{position:fixed;bottom:16px;left:50%;transform:translateX(-50%);
    background:var(--card-bg);border:1px solid var(--border);color:var(--text);
    padding:8px 14px;border-radius:6px;font-size:12px;opacity:0;
    transition:opacity .2s;pointer-events:none;z-index:40}
  .toast.show{opacity:1}
  .toast.err{border-color:var(--danger);color:var(--danger)}
  .board{display:flex;gap:10px;padding:14px;overflow-x:auto;
    min-height:calc(100vh - 50px);align-items:flex-start}
  .column{min-width:248px;max-width:288px;flex-shrink:0;background:var(--surface);
    border-radius:8px;border:1px solid var(--border);display:flex;
    flex-direction:column;max-height:calc(100vh - 78px)}
  .column.dragover{border-color:var(--accent);box-shadow:0 0 0 1px var(--accent)}
  .column.done-col{border-color:var(--success)}
  .column-header{padding:10px 12px;display:flex;justify-content:space-between;
    align-items:center;border-bottom:1px solid var(--border);position:sticky;
    top:0;background:var(--surface);border-radius:8px 8px 0 0}
  .column-title{font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.3px}
  .column-count{font-size:11px;color:var(--text-faint);background:var(--bg);
    padding:2px 7px;border-radius:10px}
  .column-body{padding:8px;overflow-y:auto;flex:1;min-height:40px}
  .card{background:var(--card-bg);border:1px solid var(--border);
    border-left:3px solid var(--border);border-radius:6px;padding:8px 10px;
    margin-bottom:6px;cursor:grab;transition:opacity .15s,box-shadow .15s}
  .card:hover{border-color:var(--accent)}
  .card.dragging{opacity:.4}
  .card.hl{box-shadow:0 0 0 2px var(--hl);animation:pulse 1.4s infinite}
  .card.dimmed{opacity:.3}
  @keyframes pulse{0%,100%{box-shadow:0 0 0 2px var(--hl)}50%{box-shadow:0 0 0 4px var(--hl)}}
  .card-top{display:flex;align-items:center;gap:6px;margin-bottom:4px;font-size:11px}
  .check{width:15px;height:15px;border:1.5px solid var(--text-faint);
    border-radius:4px;cursor:pointer;flex-shrink:0;display:inline-flex;
    align-items:center;justify-content:center;font-size:11px;line-height:1}
  .check:hover{border-color:var(--success);color:var(--success)}
  .card-id{color:var(--text-faint);font-size:10px}
  .due-wrap{margin-left:auto;display:flex;align-items:center;gap:4px}
  .due-input{background:transparent;border:none;color:var(--text-dim);
    font-size:10px;font-family:inherit;cursor:pointer;width:104px}
  .due-input.overdue{color:var(--danger);font-weight:600}
  .desc{font-size:12px;line-height:1.4;color:var(--text);outline:none;
    border-radius:3px;padding:1px 2px}
  .desc:focus{background:var(--bg);box-shadow:0 0 0 1px var(--accent)}
  .annotation{font-size:10px;color:var(--text-faint);margin-top:3px;
    font-style:italic;line-height:1.3}
  .card-foot{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px;align-items:center}
  .project{font-size:10px;color:var(--accent);
    background:rgba(108,158,255,.1);padding:1px 6px;border-radius:3px}
  .swatches{display:flex;gap:3px;margin-left:auto}
  .swatch{width:11px;height:11px;border-radius:50%;cursor:pointer;border:1px solid var(--border)}
  .swatch.none{background:transparent}
  .swatch.sel{outline:2px solid var(--text);outline-offset:1px}
  .pri{font-weight:700;font-size:11px;cursor:pointer;user-select:none}
  .done-card{opacity:.7}
  .done-card .desc{text-decoration:line-through;color:var(--text-dim)}
</style></head>
<body>
  <div class="header">
    <h1>Task Board · live</h1>
    <nav class="nav" aria-label="Screens">
      <a class="navlink active" href="/">Board</a>
      <a class="navlink" href="/plan">Plan</a>
      <a class="navlink" href="/proposal">Proposals</a>
      <a class="navlink" href="/notes">Notes</a>
      <a class="navlink" href="/emails">Emails</a>
    </nav>
    <label class="modesw" title="Manual: Claude waits for Go before speaking">
      <input type="checkbox" id="modeToggle"> Manual
    </label>
    <button class="talkBtn" id="talkBtn" title="Take a turn: tell Claude you want to speak">Talk</button>
    <button class="goBtn" id="goBtn" title="Let Claude speak the staged line">Go</button>
    <div class="stats" id="stats">loading…</div>
    <div class="sync" id="sync">sync…</div>
    <button class="gear" id="gear" title="Settings">⚙</button>
  </div>
  <div class="settings" id="settings">
    <h3>Settings</h3>
    <label><input type="checkbox" id="setClaude"> Show Claude's proposals on this board</label>
    <label><input type="checkbox" id="setSwatches"> Show colour swatches on cards</label>
    <h3 style="margin-top:12px">Approve shortcut</h3>
    <div class="hotkey-row">
      <button class="hotkey-btn" id="hotkeyBtn">Ctrl+Enter</button>
      <button class="hotkey-clear" id="hotkeyClear" title="Clear shortcut">✕</button>
    </div>
    <div class="hotkey-hint">Click, then press a key combo or non-left mouse button to bind approving staged changes.</div>
  </div>
  <div class="banner" id="banner">
    <span class="dot" id="bannerDot"></span>
    <span id="bannerText"></span>
    <span class="who">proposed by Claude · approve in the GUI to write</span>
    <button class="bx ok" id="bannerOK" title="Approve · write to Trello">✓ Approve</button>
    <button class="bx" id="bannerX" title="Decline / dismiss">✕</button>
  </div>
  <div class="board" id="board"></div>
  <div class="toast" id="toast"></div>
<script>
let BOARD=null;
let HILITE={version:-1,highlight:null};
const settings={swatches:localStorage.getItem('kb_swatches')==='1',
  claude:localStorage.getItem('kb_claude')!=='0'};

function toast(msg,isErr){const t=document.getElementById('toast');
  t.textContent=msg;t.className='toast show'+(isErr?' err':'');
  setTimeout(()=>t.className='toast',1600);}

async function api(op,extra){
  const r=await fetch('/api/action',{method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify(Object.assign({op},extra))});
  const j=await r.json();
  if(!j.ok)toast(j.error||'failed',true);
  return j.ok;
}

async function load(){const r=await fetch('/api/board');BOARD=await r.json();
  HILITE={version:BOARD.highlightVersion,highlight:BOARD.highlight};render();}

function isOverdue(due){if(!due)return false;
  const d=due.slice(0,8),y=d.slice(0,4),m=d.slice(4,6),da=d.slice(6,8);
  return new Date(y+'-'+m+'-'+da)<new Date(new Date().toDateString());}
function dueValue(due){if(!due)return '';const d=due.slice(0,8);
  return d.slice(0,4)+'-'+d.slice(4,6)+'-'+d.slice(6,8);}
function firstContext(tags){for(const c of BOARD.contexts)if((tags||[]).includes(c))return c;return null;}
function swColor(name){return (BOARD.swatches[name]||'none');}

function card(t,isDone){
  const el=document.createElement('div');
  el.className='card'+(isDone?' done-card':'');
  const col=swColor(t.color||'');
  if(t.color&&col&&col!=='none')el.style.borderLeftColor=col;
  el.draggable=!isDone;el.dataset.uuid=t.uuid;

  const top=document.createElement('div');top.className='card-top';
  const chk=document.createElement('span');chk.className='check';
  if(isDone){chk.style.borderColor='var(--success)';chk.style.color='var(--success)';chk.textContent='✓';
    chk.title='Click to un-complete';chk.style.cursor='pointer';
    chk.onclick=async()=>{if(await api('undone',{uuid:t.uuid})){toast('reopened');load();}};}
  else{chk.title='Mark done';
    chk.onclick=async()=>{if(await api('done',{uuid:t.uuid})){toast('done ✓');load();}};}
  top.appendChild(chk);
  const id=document.createElement('span');id.className='card-id';
  id.textContent='#'+(t.id||'·');top.appendChild(id);

  if(t.priority){const p=document.createElement('span');p.className='pri';
    p.style.color=t.priority==='H'?'#ef4444':t.priority==='M'?'#f59e0b':'#3b82f6';
    p.textContent={H:'!!!',M:'!!',L:'!'}[t.priority];p.title='Click to cycle priority';
    if(!isDone)p.onclick=async()=>{const o=['','L','M','H'];
      const n=o[(o.indexOf(t.priority||'')+1)%4];
      if(await api('priority',{uuid:t.uuid,value:n}))load();};
    top.appendChild(p);}

  if(!isDone){const dw=document.createElement('div');dw.className='due-wrap';
    const di=document.createElement('input');di.type='date';
    di.className='due-input'+(isOverdue(t.due)?' overdue':'');
    di.value=dueValue(t.due);di.title='Set / clear due date';
    di.onchange=async()=>{if(await api('due',{uuid:t.uuid,value:di.value})){toast('due set');load();}};
    dw.appendChild(di);top.appendChild(dw);}
  el.appendChild(top);

  const desc=document.createElement('div');desc.className='desc';
  desc.textContent=t.description;
  if(!isDone){desc.contentEditable=true;
    desc.onkeydown=(e)=>{if(e.key==='Enter'){e.preventDefault();desc.blur();}};
    desc.onblur=async()=>{const v=desc.textContent.trim();
      if(v&&v!==t.description){if(await api('description',{uuid:t.uuid,value:v})){toast('saved');t.description=v;}else desc.textContent=t.description;}
      else if(!v)desc.textContent=t.description;};}
  el.appendChild(desc);

  if(t.annotations&&t.annotations.length){const a=document.createElement('div');
    a.className='annotation';
    a.textContent=t.annotations[t.annotations.length-1].description.slice(0,90);
    el.appendChild(a);}

  const foot=document.createElement('div');foot.className='card-foot';
  if(t.project){const pj=document.createElement('span');pj.className='project';
    pj.textContent=t.project;foot.appendChild(pj);}
  if(!isDone&&settings.swatches){const sw=document.createElement('div');sw.className='swatches';
    for(const name of Object.keys(BOARD.swatches)){const s=document.createElement('span');
      s.className='swatch '+(name===''?'none':'')+((t.color||'')===name?' sel':'');
      if(name!=='')s.style.background=BOARD.swatches[name];
      s.title=name||'no colour';
      s.onclick=async()=>{if(await api('color',{uuid:t.uuid,value:name})){t.color=name;load();}};
      sw.appendChild(s);}
    foot.appendChild(sw);}
  el.appendChild(foot);

  if(!isDone){el.ondragstart=(e)=>{el.classList.add('dragging');
    e.dataTransfer.setData('text/plain',t.uuid);};
    el.ondragend=()=>el.classList.remove('dragging');}
  return el;
}

function adder(ctx){
  const wrap=document.createElement('div');wrap.className='adder';
  const btn=document.createElement('button');btn.className='add-btn';btn.textContent='+ add card';
  const ta=document.createElement('textarea');
  ta.placeholder='New task… Enter to add, Esc to cancel';ta.style.display='none';
  btn.onclick=()=>{btn.style.display='none';ta.style.display='block';ta.focus();};
  ta.onkeydown=async(e)=>{
    if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();const v=ta.value.trim();
      if(v&&await api('create',{description:v,context:ctx})){toast('added ✓');load();}}
    else if(e.key==='Escape'){ta.value='';ta.style.display='none';btn.style.display='block';}};
  ta.onblur=()=>{if(!ta.value.trim()){ta.style.display='none';btn.style.display='block';}};
  wrap.appendChild(btn);wrap.appendChild(ta);return wrap;
}

function column(key,label,tasks,isDone){
  const c=document.createElement('div');c.className='column'+(isDone?' done-col':'');
  const h=document.createElement('div');h.className='column-header';
  h.innerHTML='<span class="column-title">'+label+'</span><span class="column-count">'+tasks.length+'</span>';
  c.appendChild(h);
  const b=document.createElement('div');b.className='column-body';
  if(!isDone)b.appendChild(adder(key));   // Trello-style add card at top of column
  tasks.forEach(t=>b.appendChild(card(t,isDone)));c.appendChild(b);
  if(!isDone){c.ondragover=(e)=>{e.preventDefault();c.classList.add('dragover');};
    c.ondragleave=()=>c.classList.remove('dragover');
    c.ondrop=async(e)=>{e.preventDefault();c.classList.remove('dragover');
      const u=e.dataTransfer.getData('text/plain');
      if(await api('move',{uuid:u,context:key})){toast('moved → '+key);load();}};}
  return c;
}

function applyHighlight(){
  const hl=HILITE.highlight;const banner=document.getElementById('banner');
  document.querySelectorAll('.card').forEach(c=>{c.classList.remove('hl','dimmed');c.style.removeProperty('--hl');});
  if(!settings.claude||!hl||!hl.uuids||!hl.uuids.length){banner.className='banner';return;}
  const color=BOARD.swatches[hl.color]||'#ef4444';
  const set=new Set(hl.uuids);
  document.querySelectorAll('.card').forEach(c=>{
    if(set.has(c.dataset.uuid)){c.classList.add('hl');c.style.setProperty('--hl',color);}
    else c.classList.add('dimmed');});
  document.getElementById('bannerDot').style.background=color;
  document.getElementById('bannerText').textContent=
    (hl.label||'Proposed action')+' — '+hl.uuids.length+' card'+(hl.uuids.length===1?'':'s');
  // approve button says what approving writes to
  const kinds=hl.kinds||[];
  const onlyNotes=kinds.length&&kinds.every(k=>k==='note'),hasNotes=kinds.includes('note');
  document.getElementById('bannerOK').textContent=
    onlyNotes?'✓ Write to .md':hasNotes?'✓ Approve · Trello + .md':'✓ Approve';
  banner.style.borderBottomColor=color;banner.className='banner show';
}

function render(){
  const board=document.getElementById('board');board.innerHTML='';
  const cols={};BOARD.contexts.forEach(c=>cols[c]=[]);
  BOARD.pending.forEach(t=>{const c=firstContext(t.tags);if(c)cols[c].push(t);});
  // overdue first, then newest-created first (entry descending)
  for(const c in cols)cols[c].sort((a,b)=>(isOverdue(b.due)-isOverdue(a.due))
    ||((b.entry||'')<(a.entry||'')?-1:(b.entry||'')>(a.entry||'')?1:0));
  BOARD.contexts.forEach(c=>{
    board.appendChild(column(c,BOARD.labels[c]||c,cols[c],false));});
  board.appendChild(column('done','✅ Done (since '+BOARD.doneSince.slice(0,10)+')',BOARD.done,true));
  const inb=(BOARD.inbox&&BOARD.inbox.list)?('📥 '+BOARD.inbox.count+' inbox · '):'';
  document.getElementById('stats').innerHTML=inb+BOARD.pending.length+' pending · '+
    '<span class="done">'+BOARD.done.length+' done since '+BOARD.doneSince.slice(0,10)+'</span> · '+BOARD.generated;
  applyHighlight();
}

// settings panel
const gear=document.getElementById('gear'),panel=document.getElementById('settings'),
  setSw=document.getElementById('setSwatches'),setCl=document.getElementById('setClaude');
setSw.checked=settings.swatches;setCl.checked=settings.claude;
gear.onclick=()=>panel.classList.toggle('open');
setSw.onchange=()=>{settings.swatches=setSw.checked;
  localStorage.setItem('kb_swatches',setSw.checked?'1':'0');render();};
setCl.onchange=()=>{settings.claude=setCl.checked;
  localStorage.setItem('kb_claude',setCl.checked?'1':'0');applyHighlight();};
document.addEventListener('click',(e)=>{if(!panel.contains(e.target)&&e.target!==gear)panel.classList.remove('open');});

// decline / dismiss Claude's current proposal from the board banner
document.getElementById('bannerX').onclick=async()=>{
  if(await api('decline',{})){toast('declined');HILITE={version:-1,highlight:null};applyHighlight();}};

// approve = write Claude's staged proposal to Trello through the GUI button/shortcut.
// Only meaningful when something is staged (i.e. the banner is showing).
async function approve(){
  const r=await fetch('/api/action',{method:'POST',
    headers:{'Content-Type':'application/json'},body:JSON.stringify({op:'approve'})});
  const j=await r.json();
  if(j.ok){toast(j.message||'approved ✓');HILITE={version:-1,highlight:null};applyHighlight();load();pollWrite();}
  else toast(j.message||j.error||'nothing to approve',true);
}
function proposalStaged(){return !!(HILITE.highlight&&HILITE.highlight.uuids&&HILITE.highlight.uuids.length);}
document.getElementById('bannerOK').onclick=approve;

// --- configurable approve shortcut (a key combo or a non-left mouse button) --
const DEFAULT_BIND={type:'key',ctrl:true,meta:false,alt:false,shift:false,key:'Enter'};
let approveBind;
try{approveBind=JSON.parse(localStorage.getItem('kb_approvebind'))||DEFAULT_BIND;}
catch(e){approveBind=DEFAULT_BIND;}
let recording=false;
const hkBtn=document.getElementById('hotkeyBtn'),hkClear=document.getElementById('hotkeyClear');
function bindLabel(b){
  if(!b)return 'none';
  if(b.type==='mouse')return 'Mouse button '+b.button;
  const parts=[];if(b.ctrl)parts.push('Ctrl');if(b.meta)parts.push('Cmd');
  if(b.alt)parts.push('Alt');if(b.shift)parts.push('Shift');
  parts.push(b.key.length===1?b.key.toUpperCase():b.key);
  return parts.join('+');
}
function saveBind(b){approveBind=b;
  localStorage.setItem('kb_approvebind',JSON.stringify(b));hkBtn.textContent=bindLabel(b);}
hkBtn.textContent=bindLabel(approveBind);
hkBtn.onclick=(e)=>{e.stopPropagation();recording=true;hkBtn.classList.add('recording');
  hkBtn.textContent='press a key or mouse button…';};
hkClear.onclick=(e)=>{e.stopPropagation();recording=false;hkBtn.classList.remove('recording');saveBind(null);};
function isMod(k){return ['Control','Shift','Alt','Meta'].includes(k);}
function keyMatches(e,b){return b&&b.type==='key'&&!!e.ctrlKey===!!b.ctrl&&!!e.metaKey===!!b.meta
  &&!!e.altKey===!!b.alt&&!!e.shiftKey===!!b.shift&&e.key.toLowerCase()===b.key.toLowerCase();}

// record / trigger via keyboard
document.addEventListener('keydown',(e)=>{
  if(recording){
    if(isMod(e.key))return;                 // wait for the non-modifier key
    e.preventDefault();recording=false;hkBtn.classList.remove('recording');
    saveBind({type:'key',ctrl:e.ctrlKey,meta:e.metaKey,alt:e.altKey,shift:e.shiftKey,key:e.key});
    return;}
  if(isEditing())return;                     // don't hijack typing in a card
  if(keyMatches(e,approveBind)){e.preventDefault();if(proposalStaged())approve();}
});
// record / trigger via a non-left mouse button (middle/back/forward). Left click
// is never bindable, so normal clicking is untouched.
document.addEventListener('mousedown',(e)=>{
  if(recording&&e.button!==0){
    e.preventDefault();recording=false;hkBtn.classList.remove('recording');
    saveBind({type:'mouse',button:e.button});return;}
  if(approveBind&&approveBind.type==='mouse'&&e.button===approveBind.button){
    e.preventDefault();if(proposalStaged())approve();}
});
document.addEventListener('auxclick',(e)=>{
  if(approveBind&&approveBind.type==='mouse'&&e.button===approveBind.button)e.preventDefault();});

// poll highlight fast (~2s) for real-time proposals; full board slower (15s)
async function pollHighlight(){try{const r=await fetch('/api/highlight');const j=await r.json();
  if(j.version!==HILITE.version){HILITE=j;applyHighlight();}}catch(e){}}

function applyWriteStatus(s){
  const el=document.getElementById('sync');if(!el)return;
  const errs=s&&s.errors&&s.errors.length;
  el.className='sync'+(errs?' err':(s&&s.writing?' writing':''));
  if(errs)el.textContent='write error';
  else if(s&&s.writing)el.textContent='writing '+(s.queued||0);
  else el.textContent=(s&&s.last)?('synced · '+s.last):'synced';
  if(errs)el.title=s.errors.join('\n');else el.title=s&&s.last?s.last:'No queued Trello writes';
}
async function pollWrite(){try{applyWriteStatus(await(await fetch('/api/writestatus')).json());}catch(e){}}

// don't auto-refresh (which rebuilds the DOM and would wipe an in-progress
// edit + its undo history) while a card is being edited
function isEditing(){const a=document.activeElement;
  return a&&(a.isContentEditable||a.tagName==='INPUT'||a.tagName==='TEXTAREA');}

// Ctrl/Cmd+Z = undo the last card action (done, move, delete, edit, ...).
// While editing text in a card, let the browser's native text-undo run instead.
document.addEventListener('keydown',async(e)=>{
  if((e.ctrlKey||e.metaKey)&&!e.shiftKey&&e.key.toLowerCase()==='z'){
    if(isEditing())return;
    e.preventDefault();
    if(await api('undo',{})){toast('undone ↩');load();}
  }
});

let GOSEQ=0;
async function pollSpeak(){try{
  const s=await(await fetch('/api/speak')).json();
  document.getElementById('modeToggle').checked = s.mode==='manual';
  const g=document.getElementById('goBtn');
  g.classList.toggle('ready', s.mode==='manual' && s.has_pending);
  g.title = s.pending || 'Nothing staged';
}catch(e){}}
document.getElementById('modeToggle').onchange=e=>
  fetch('/api/mode',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({mode:e.target.checked?'manual':'auto'})});
document.getElementById('goBtn').onclick=()=>
  fetch('/api/speak_go',{method:'POST'});
document.getElementById('talkBtn').onclick=()=>
  fetch('/api/speak_talk',{method:'POST'});

load();
pollWrite();
setInterval(()=>{if(!isEditing())load();},15000);
setInterval(pollHighlight,2000);
setInterval(pollWrite,1000);
pollSpeak();setInterval(pollSpeak,1000);
</script>
  </body></html>"""

PROPOSAL_PAGE = r"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Claude · proposed changes</title>
<style>
  :root{--bg:#0f1117;--surface:#1a1d27;--card:#22252f;--border:#2e3140;
    --text:#e2e4e9;--dim:#8b8fa3;--faint:#5c5f73;
    --del:#ef4444;--add:#22c55e;--move:#f59e0b;--edit:#6c9eff;--proj:#a855f7}
  @media (prefers-color-scheme:light){:root{--bg:#f0f2f5;--surface:#fff;
    --card:#fff;--border:#e0e2e8;--text:#1a1d27;--dim:#6b7080;--faint:#9ca0b0}}
  *{margin:0;padding:0;box-sizing:border-box}
  body{font-family:'JetBrains Mono','SF Mono',monospace;background:var(--bg);
    color:var(--text);min-height:100vh}
  .head{padding:14px 20px;background:var(--surface);
    border-bottom:1px solid var(--border);position:sticky;top:0;z-index:2}
  .head h1{font-size:14px;font-weight:600;letter-spacing:.3px}
  .head .sub{font-size:11px;color:var(--faint);margin-top:3px}
  .head .note{font-size:11px;color:var(--dim);margin-top:6px}
  .nav{display:flex;gap:6px;align-items:center;margin-right:auto}
  .navlink{font-size:11px;color:var(--dim);text-decoration:none;border:1px solid var(--border);
    border-radius:14px;padding:3px 10px;white-space:nowrap}
  .navlink:hover{color:var(--text);border-color:var(--faint)}
  .navlink.active{color:var(--text);border-color:var(--edit);
    background:rgba(108,158,255,.12)}
  .wrap{padding:16px}
  .empty{text-align:center;color:var(--faint);font-size:13px;padding:80px 20px;line-height:1.7}
  @keyframes in{from{opacity:0;transform:translateY(4px)}to{opacity:1}}
  /* focused workspace: only the lists involved in the staged change */
  .pshell{display:flex;gap:14px;align-items:flex-start}
  .pshell .pboard{flex:1;min-width:0}
  .pshell .nstager{flex:1}
  .nstager{align-self:stretch;background:var(--surface);border:1px solid var(--proj);
    border-radius:8px;min-width:320px}
  .nstager-h{padding:10px 12px;font-size:11px;font-weight:600;text-transform:uppercase;
    letter-spacing:.3px;color:var(--proj);border-bottom:1px solid var(--border)}
  .nstager-b{padding:10px;display:flex;flex-direction:column;gap:10px}
  .nstage{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--proj);
    border-radius:6px;padding:10px 12px;animation:in .2s}
  .nsrc{font-size:10px;color:var(--faint);margin-bottom:6px}
  .nsrc span{color:var(--dim)}
  .nsubject{font-size:13px;font-weight:700;color:var(--text)}
  .ndest{font-size:11px;color:var(--proj);margin:3px 0 8px;font-weight:600}
  .nsnippet{font-size:12px;line-height:1.5;color:var(--dim);white-space:pre-wrap;
    border-top:1px dashed var(--border);padding-top:8px}
  .pboard{display:flex;gap:12px;overflow-x:auto;align-items:flex-start}
  .pcol{min-width:250px;max-width:300px;flex-shrink:0;background:var(--surface);
    border:1px solid var(--border);border-radius:8px}
  .pcol-h{padding:10px 12px;font-size:11px;font-weight:600;text-transform:uppercase;
    letter-spacing:.3px;border-bottom:1px solid var(--border)}
  .pcol-b{padding:8px;display:flex;flex-direction:column;gap:8px;min-height:30px}
  .pcard{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--border);
    border-radius:6px;padding:9px 10px;animation:in .2s}
  .pcard.delete{border-left-color:var(--del);box-shadow:0 0 0 1px var(--del)}
  .pcard.delete .pdesc{text-decoration:line-through;color:var(--dim)}
  .pcard.add,.pcard.done{border-left-color:var(--add);box-shadow:0 0 0 1px var(--add)}
  .pcard.arriving{border-left-color:var(--add);border-style:dashed;opacity:.85}
  .pcard.leaving{border-left-color:var(--move);box-shadow:0 0 0 1px var(--move)}
  .pcard.due{border-left-color:var(--edit);box-shadow:0 0 0 1px var(--edit)}
  .pcard.priority,.pcard.tag{border-left-color:var(--edit)}
  .pcard.project{border-left-color:var(--proj)}
  /* click a staged item to toggle it off before approving (stays visible, greyed) */
  .pcard,.nstage{cursor:pointer;transition:opacity .15s,filter .15s;position:relative}
  .pcard:hover,.nstage:hover{outline:1px solid var(--faint)}
  .pcard.off,.nstage.off{opacity:.38;filter:grayscale(1);
    box-shadow:none!important;border-left-color:var(--faint)!important}
  .pcard.off .pdesc,.pcard.off .diff{color:var(--faint)}
  .pcard.off::after,.nstage.off::after{content:'skipped';position:absolute;top:6px;right:8px;
    font-size:9px;font-weight:700;letter-spacing:.4px;color:var(--faint)}
  /* right-click override: archive-instead or a note telling Claude what to do */
  .pcard.ov-archive,.nstage.ov-archive{border-left-color:var(--del)!important;
    box-shadow:0 0 0 1px var(--del)!important}
  .pcard.ov-archive .pdesc{text-decoration:line-through;color:var(--dim)}
  .pcard.ov-note,.nstage.ov-note{border-left-color:var(--edit)!important;
    box-shadow:0 0 0 1px var(--edit)!important}
  .ovtag{position:absolute;top:6px;right:8px;font-size:9px;font-weight:700;
    letter-spacing:.4px;max-width:60%;text-align:right;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .pcard.ov-archive .ovtag,.nstage.ov-archive .ovtag{color:var(--del)}
  .pcard.ov-note .ovtag,.nstage.ov-note .ovtag{color:var(--edit)}
  #ovmenu{position:fixed;z-index:60;display:none;flex-direction:column;min-width:210px;
    background:var(--card);border:1px solid var(--border);border-radius:8px;padding:4px;
    box-shadow:0 10px 30px rgba(0,0,0,.45)}
  #ovmenu.open{display:flex}
  #ovmenu .ov-h{font-size:9px;color:var(--faint);padding:6px 10px 3px;
    text-transform:uppercase;letter-spacing:.4px}
  #ovmenu button{font-family:inherit;font-size:12px;text-align:left;background:none;
    border:none;color:var(--text);padding:7px 10px;border-radius:5px;cursor:pointer}
  #ovmenu button:hover{background:var(--bg)}
  .pcard-top{display:flex;align-items:center;gap:6px;margin-bottom:5px}
  .pbadge{font-size:9px;font-weight:700;text-transform:uppercase;letter-spacing:.4px;
    padding:2px 6px;border-radius:4px}
  .pbadge.delete{background:rgba(239,68,68,.15);color:var(--del)}
  .pbadge.add,.pbadge.arriving,.pbadge.done{background:rgba(34,197,94,.15);color:var(--add)}
  .pbadge.leaving{background:rgba(245,158,11,.15);color:var(--move)}
  .pbadge.due,.pbadge.priority,.pbadge.tag{background:rgba(108,158,255,.15);color:var(--edit)}
  .pbadge.project{background:rgba(168,85,247,.15);color:var(--proj)}
  .pid{font-size:10px;color:var(--faint)}
  .pdesc{font-size:12px;line-height:1.4}
  .change{font-size:11px;margin-top:6px;color:var(--dim);display:flex;
    align-items:center;gap:6px;flex-wrap:wrap}
  .change.ghost{color:var(--faint);font-style:italic}
  .from{color:var(--faint);text-decoration:line-through}
  .to{color:var(--text);font-weight:600}
  .to.date{color:var(--edit)}
  .to.proj{color:var(--proj)}
  .arrow{color:var(--move);font-weight:700}
  .chip{font-size:10px;background:var(--bg);border:1px solid var(--border);
    padding:1px 6px;border-radius:3px}
  .chip.date{color:var(--edit);border-color:var(--edit)}
  .chip.proj{color:var(--proj);border-color:var(--proj)}
  /* word-level diff for description edits */
  .diff{font-size:12px;line-height:1.5;margin-top:6px}
  .diff ins{background:rgba(34,197,94,.18);color:var(--add);text-decoration:none;border-radius:2px;padding:0 1px}
  .diff del{background:rgba(239,68,68,.15);color:var(--del);border-radius:2px;padding:0 1px}
  .actions{display:none;gap:8px;margin-top:10px}
  .actions.show{display:flex}
  .pbtn{font-family:inherit;font-size:12px;font-weight:600;border-radius:6px;
    padding:6px 14px;cursor:pointer;border:1px solid var(--border);background:var(--card);color:var(--text)}
  .pbtn.ok{border-color:var(--add);color:var(--add)}
  .pbtn.ok:hover{background:rgba(34,197,94,.12)}
  .pbtn.no{color:var(--dim)}
  .pbtn.no:hover{border-color:var(--del);color:var(--del)}
  .ptoast{position:fixed;bottom:16px;left:50%;transform:translateX(-50%);background:var(--card);
    border:1px solid var(--border);color:var(--text);padding:8px 14px;border-radius:6px;
    font-size:12px;opacity:0;transition:opacity .2s;pointer-events:none}
  .ptoast.show{opacity:1}
  /* inbox total + peek (always live, independent of what's staged) */
  .headrow{display:flex;align-items:center;gap:12px}
  .sync{font-size:11px;color:var(--faint);background:var(--card);border:1px solid var(--border);
    border-radius:14px;padding:3px 9px;white-space:nowrap}
  .sync.writing{color:var(--edit);border-color:var(--edit)}
  .sync.err{color:var(--del);border-color:var(--del)}
  .inbox-badge{display:flex;align-items:center;gap:7px;font-size:12px;
    color:var(--dim);background:var(--card);border:1px solid var(--border);
    border-radius:20px;padding:4px 12px;white-space:nowrap;cursor:pointer}
  .inbox-badge b{color:var(--text);font-size:13px}
  .inbox-badge.zero{opacity:.55}
  .inboxbar{padding:0 20px}
  .inboxbar.open{padding:12px 20px 4px}
  .inbox-list{display:flex;flex-direction:column;gap:6px}
  .ibx{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--faint);
    border-radius:6px;padding:8px 11px;font-size:12px;line-height:1.4;display:flex;gap:8px;align-items:baseline}
  .ibx .ibx-id{color:var(--faint);font-size:10px;flex-shrink:0}
  .ibx .ibx-empty{color:var(--faint);font-style:italic}
  /* voice orb — reacts while Claude is speaking (equaliser bars) */
  .voice{display:none;align-items:center;gap:10px;margin-top:10px;
    background:var(--card);border:1px solid var(--edit);border-radius:8px;padding:8px 14px}
  .voice.on{display:flex}
  .voice .bars{display:flex;align-items:center;gap:4px;height:26px}
  .voice .bar{width:5px;height:6px;border-radius:3px;background:var(--edit);
    transform-origin:center;opacity:.45;transition:opacity .2s}
  .voice.speaking .bar{opacity:1;animation:eq .7s ease-in-out infinite}
  .voice .bar:nth-child(2){animation-delay:.12s}
  .voice .bar:nth-child(3){animation-delay:.24s}
  .voice .bar:nth-child(4){animation-delay:.36s}
  .voice .bar:nth-child(5){animation-delay:.10s}
  .voice .bar:nth-child(6){animation-delay:.28s}
  .voice .bar:nth-child(7){animation-delay:.05s}
  @keyframes eq{0%,100%{transform:scaleY(.5)}50%{transform:scaleY(3.6)}}
  .voice .vlabel{font-size:11px;color:var(--edit);font-weight:600;letter-spacing:.3px}
  .voice.idle .vlabel{color:var(--dim)}
</style></head>
<body>
  <div class="head">
    <div class="headrow">
      <h1>Claude · proposed changes</h1>
      <nav class="nav" aria-label="Screens">
        <a class="navlink" href="/">Board</a>
        <a class="navlink" href="/plan">Plan</a>
        <a class="navlink active" href="/proposal">Proposals</a>
        <a class="navlink" href="/notes">Notes</a>
        <a class="navlink" href="/emails">Emails</a>
      </nav>
      <div class="sync" id="sync">sync…</div>
      <div class="inbox-badge zero" id="inboxBadge" title="Tasks in your inbox — click to peek">📥 Inbox · <b id="inboxCount">0</b></div>
    </div>
    <div class="sub" id="sub">nothing staged</div>
    <div class="note">Nothing here is done until you approve in the GUI: button or configured shortcut.</div>
    <div class="voice idle" id="voice">
      <div class="bars"><span class="bar"></span><span class="bar"></span><span class="bar"></span><span class="bar"></span><span class="bar"></span><span class="bar"></span><span class="bar"></span></div>
      <span class="vlabel" id="vlabel">voice mode</span>
    </div>
    <div class="actions" id="actions">
      <button class="pbtn ok" id="approveBtn">✓ Approve · write to Trello</button>
      <button class="pbtn no" id="declineBtn">Decline</button>
    </div>
  </div>
  <div class="inboxbar" id="inboxbar"></div>
  <div class="wrap" id="wrap"></div>
  <div class="ptoast" id="ptoast"></div>
<script>
let VER=-1;
let DESELECTED=new Set();   // op indices Alex has toggled OFF (client-side only)
let OVERRIDES={};           // oi -> {kind:'archive'|'note', text} redirects (client-side)
let CUR_OPS=0;
function esc(s){const d=document.createElement('div');d.textContent=s==null?'':s;return d.innerHTML;}
// repaint the element(s) for one op to reflect its current skip / override state
function paintOp(oi){
  const ov=OVERRIDES[oi];
  document.querySelectorAll('[data-oi]').forEach(el=>{
    if(+el.dataset.oi!==oi)return;
    el.classList.remove('off','ov-archive','ov-note');
    let tag=el.querySelector('.ovtag');
    if(ov){
      el.classList.add(ov.kind==='archive'?'ov-archive':'ov-note');
      if(!tag){tag=document.createElement('span');tag.className='ovtag';el.appendChild(tag);}
      tag.textContent=ov.kind==='archive'?'archive instead':('do: '+(ov.text||''));
    }else{
      if(tag)tag.remove();
      if(DESELECTED.has(oi))el.classList.add('off');
    }
  });
}
function toggleOp(oi){       // left-click: plain skip toggle (also clears any override)
  delete OVERRIDES[oi];
  if(DESELECTED.has(oi))DESELECTED.delete(oi);else DESELECTED.add(oi);
  paintOp(oi);updateSelCount();
}
function setOverride(oi,kind,text){
  if(kind==null)delete OVERRIDES[oi];
  else{OVERRIDES[oi]={kind,text:text||''};DESELECTED.delete(oi);}
  paintOp(oi);updateSelCount();
}
function updateSelCount(){
  const ovn=Object.keys(OVERRIDES).length;
  const sel=Math.max(0,CUR_OPS-DESELECTED.size-ovn);
  const bits=[];
  if(DESELECTED.size)bits.push(DESELECTED.size+' skipped');
  if(ovn)bits.push(ovn+' redirected');
  const ab=document.getElementById('approveBtn');
  if(ab&&ab.dataset.base)ab.textContent=ab.dataset.base+((DESELECTED.size||ovn)?(' · '+sel+' of '+CUR_OPS):'');
  const sub=document.getElementById('sub');
  if(sub&&sub.dataset.base)sub.textContent=sub.dataset.base+(bits.length?(' · '+bits.join(', ')):'');
}
// shared right-click menu for redirecting a single staged item
let OVMENU_OI=null;
const ovmenu=document.createElement('div');ovmenu.id='ovmenu';
ovmenu.innerHTML='<div class="ov-h">do this instead</div>'+
  '<button data-k="archive">🗑 Archive this card instead</button>'+
  '<button data-k="note">✎ Tell Claude what you want…</button>'+
  '<button data-k="skip">⤫ Skip · leave untouched</button>'+
  '<button data-k="clear">↺ Keep as staged</button>';
document.addEventListener('DOMContentLoaded',()=>document.body.appendChild(ovmenu));
function openOvMenu(oi,x,y){OVMENU_OI=oi;ovmenu.classList.add('open');
  ovmenu.style.left=Math.min(x,window.innerWidth-224)+'px';
  ovmenu.style.top=Math.min(y,window.innerHeight-170)+'px';}
function closeOvMenu(){ovmenu.classList.remove('open');OVMENU_OI=null;}
ovmenu.addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b)return;
  e.stopPropagation();const k=b.dataset.k,oi=OVMENU_OI;closeOvMenu();if(oi==null)return;
  if(k==='archive')setOverride(oi,'archive');
  else if(k==='note'){const t=prompt('What should Claude do with this instead?');
    if(t&&t.trim())setOverride(oi,'note',t.trim());}
  else if(k==='skip'){delete OVERRIDES[oi];DESELECTED.add(oi);paintOp(oi);updateSelCount();}
  else{delete OVERRIDES[oi];DESELECTED.delete(oi);paintOp(oi);updateSelCount();}
});
document.addEventListener('click',()=>closeOvMenu());
document.addEventListener('scroll',()=>closeOvMenu(),true);
function chips(arr){return (arr||[]).map(t=>'<span class="chip">'+esc(t)+'</span>').join(' ');}

// Humanise a YYYY-MM-DD date: relative within a week, else "3 October 2026".
function fmtDate(s){
  if(!s)return '';
  const m=String(s).match(/^(\d{4})-(\d{2})-(\d{2})/);if(!m)return s;
  const d=new Date(+m[1],+m[2]-1,+m[3]);if(isNaN(d))return s;
  const today=new Date();today.setHours(0,0,0,0);
  const delta=Math.round((d-today)/86400000);
  if(delta===0)return 'today';
  if(delta===1)return 'tomorrow';
  if(delta===-1)return 'yesterday';
  if(delta>1&&delta<=7){
    const wd=d.toLocaleDateString('en-GB',{weekday:'long'});
    const monday=x=>{const y=new Date(x);y.setDate(y.getDate()-((y.getDay()+6)%7));y.setHours(0,0,0,0);return y;};
    const weeks=Math.round((monday(d)-monday(today))/(7*86400000));
    return (weeks<=0?'this ':'next ')+wd+', '+d.getDate()+' '+d.toLocaleDateString('en-GB',{month:'long'});
  }
  return d.getDate()+' '+d.toLocaleDateString('en-GB',{month:'long'})+' '+d.getFullYear();
}

// word-level diff for description edits: returns HTML with <ins>/<del>.
function wordDiff(a,b){
  const A=String(a||'').split(/(\s+)/),B=String(b||'').split(/(\s+)/);
  const n=A.length,m=B.length,dp=Array.from({length:n+1},()=>new Array(m+1).fill(0));
  for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)
    dp[i][j]=A[i]===B[j]?dp[i+1][j+1]+1:Math.max(dp[i+1][j],dp[i][j+1]);
  let i=0,j=0,out='';
  while(i<n&&j<m){
    if(A[i]===B[j]){out+=esc(A[i]);i++;j++;}
    else if(dp[i+1][j]>=dp[i][j+1]){out+='<del>'+esc(A[i])+'</del>';i++;}
    else{out+='<ins>'+esc(B[j])+'</ins>';j++;}
  }
  while(i<n){out+='<del>'+esc(A[i++])+'</del>';}
  while(j<m){out+='<ins>'+esc(B[j++])+'</ins>';}
  return out;
}

function cardMap(board){const m={};(board.pending||[]).concat(board.done||[])
  .forEach(c=>m[c.uuid]=c);return m;}

// which column a staged new card lands in (mirrors the server: first tag that
// is a context, else the first column)
function addTargetCol(o,board){
  const ctxs=board.contexts||[];
  const t=(o.tags||[]).find(x=>ctxs.some(c=>c.toLowerCase()===String(x).toLowerCase()));
  return t||ctxs[0]||'Inbox';
}

// group ops into the lists they touch; a move seeds both its source and target
function plan(ops,board){
  const cmap=cardMap(board),cols={},notes=[];
  const push=(name,e)=>{name=name||'?';(cols[name]=cols[name]||[]).push(e);};
  ops.forEach((o,idx)=>{
    const c=cmap[o.uuid];
    if(o.action==='note'){notes.push({op:o,oi:idx});return;}   // note stager
    if(o.action==='move'){
      push(o.from||(c&&c.context),{role:'leaving',op:o,card:c,oi:idx});
      push(o.to,{role:'arriving',op:o,card:c,oi:idx});
    }else if(o.action==='add'){
      push(addTargetCol(o,board),{role:'add',op:o,card:null,oi:idx});
    }else{
      const col=(o.action==='delete'?(o.ctx||(c&&c.context)):(c&&c.context));
      push(col,{role:o.action,op:o,card:c,oi:idx});
    }
  });
  const order=[];
  (board.contexts||[]).forEach(n=>{if(cols[n])order.push(n);});
  Object.keys(cols).forEach(n=>{if(!order.includes(n))order.push(n);});
  return {cols,order,notes};
}

// the note stager: half the workspace, showing each inbox item -> Obsidian note
// as source card / subject / destination / snippet
function noteStager(notes){
  const p=document.createElement('div');p.className='nstager';
  p.innerHTML='<div class="nstager-h">→ Obsidian · '+notes.length+' note'+(notes.length===1?'':'s')+'</div>';
  const body=document.createElement('div');body.className='nstager-b';
  notes.forEach(n=>{
    const o=n.op;
    const el=document.createElement('div');el.className='nstage'+(DESELECTED.has(n.oi)?' off':'');
    el.dataset.oi=n.oi;el.onclick=()=>toggleOp(n.oi);
    el.oncontextmenu=ev=>{ev.preventDefault();openOvMenu(n.oi,ev.clientX,ev.clientY);};
    let h='';
    if(o.desc)h+='<div class="nsrc">inbox card → <span>'+esc(o.desc)+'</span></div>';
    h+='<div class="nsubject">'+esc(o.subject||'(subject)')+'</div>';
    h+='<div class="ndest">→ '+esc(o.dest||'(destination — needs your vault map)')+'</div>';
    h+='<div class="nsnippet">'+esc(o.snippet||'')+'</div>';
    el.innerHTML=h;body.appendChild(el);
  });
  p.appendChild(body);return p;
}

const BADGE={leaving:'move',arriving:'arriving',add:'new',done:'done',delete:'delete',
  due:'due',priority:'priority',project:'project',tag:'tag',edit:'edit'};

function entryEl(e){
  const o=e.op,c=e.card;
  const el=document.createElement('div');el.className='pcard '+e.role+(DESELECTED.has(e.oi)?' off':'');
  el.dataset.oi=e.oi;el.onclick=()=>toggleOp(e.oi);
  el.oncontextmenu=ev=>{ev.preventDefault();openOvMenu(e.oi,ev.clientX,ev.clientY);};
  const title=(c&&c.description)||o.desc||o.to||'(card)';
  let h='<div class="pcard-top"><span class="pbadge '+e.role+'">'+(BADGE[e.role]||e.role)+'</span>';
  if(c&&c.id)h+='<span class="pid">#'+esc(c.id)+'</span>';
  h+='</div>';
  if(e.role==='edit'){                 // description diff (from -> to)
    h+='<div class="diff">'+wordDiff(o.from,o.to)+'</div>';
  }else{
    h+='<div class="pdesc">'+esc(title)+'</div>';
  }
  if(e.role==='leaving'){
    h+='<div class="change"><span class="from">'+esc(o.from||(c&&c.context)||'')+
       '</span><span class="arrow">→</span><span class="to">'+esc(o.to)+'</span></div>';
  }else if(e.role==='arriving'){
    h+='<div class="change ghost">arriving from '+esc(o.from||'')+'</div>';
  }else if(e.role==='add'){
    let bits=[];
    if(o.tags&&o.tags.length)bits.push(chips(o.tags));
    if(o.project)bits.push('<span class="chip proj">project:'+esc(o.project)+'</span>');
    if(o.priority)bits.push('<span class="chip">!'+esc(o.priority)+'</span>');
    if(o.due)bits.push('<span class="chip date">due: '+esc(fmtDate(o.due))+'</span>');
    if(bits.length)h+='<div class="change">'+bits.join(' ')+'</div>';
  }else if(e.role==='due'){
    h+='<div class="change">due: <span class="from">'+esc(o.from?fmtDate(o.from):'(none)')+
       '</span><span class="arrow">→</span><span class="to date">'+esc(o.to?fmtDate(o.to):'(cleared)')+'</span></div>';
  }else if(e.role==='priority'){
    h+='<div class="change">priority: <span class="from">'+esc(o.from||'(none)')+
       '</span><span class="arrow">→</span><span class="to">'+esc(o.to||'(cleared)')+'</span></div>';
  }else if(e.role==='project'){
    h+='<div class="change">project: <span class="from">'+esc(o.from||'(none)')+
       '</span><span class="arrow">→</span><span class="to proj">'+esc(o.to||'(cleared)')+'</span></div>';
  }else if(e.role==='tag'){
    let bits=[];(o.add||[]).forEach(t=>bits.push('<span class="to">+'+esc(t)+'</span>'));
    (o.remove||[]).forEach(t=>bits.push('<span class="from">-'+esc(t)+'</span>'));
    h+='<div class="change">'+bits.join(' ')+'</div>';
  }
  el.innerHTML=h;return el;
}

let STAGED=false;
const actions=document.getElementById('actions');
function ptoast(msg){const t=document.getElementById('ptoast');t.textContent=msg;
  t.className='ptoast show';setTimeout(()=>t.className='ptoast',1800);}

function render(p,board){
  const wrap=document.getElementById('wrap'),sub=document.getElementById('sub');
  wrap.innerHTML='';
  const ops=(p&&p.ops)||[];
  CUR_OPS=ops.length;
  if(!ops.length){
    STAGED=false;actions.classList.remove('show');
    sub.dataset.base='';sub.textContent='nothing staged';
    wrap.innerHTML='<div class="empty">Nothing staged.<br>'+
      'When Claude proposes changes, this becomes a focused workspace<br>'+
      'showing only the lists involved, with each change marked up.<br>'+
      'Click any item to skip it; Approve writes only the ones still lit.</div>';
    return;}
  STAGED=true;actions.classList.add('show');
  sub.dataset.base=ops.length+' change'+(ops.length===1?'':'s')+' staged'+(p.note?' · '+p.note:'');
  sub.textContent=sub.dataset.base;
  // the approve button says what approving actually does: write to Trello, write
  // the note to .md, or both
  const kinds=new Set(ops.map(o=>o.action));
  const onlyNotes=[...kinds].every(k=>k==='note'),hasNotes=kinds.has('note');
  const ab=document.getElementById('approveBtn');
  ab.dataset.base=onlyNotes?'✓ Write to .md':hasNotes?'✓ Approve · Trello + .md':'✓ Approve · write to Trello';
  ab.textContent=ab.dataset.base;
  const {cols,order,notes}=plan(ops,board);
  const shell=document.createElement('div');shell.className='pshell';
  if(order.length){
    const bd=document.createElement('div');bd.className='pboard';
    order.forEach(name=>{
      const col=document.createElement('div');col.className='pcol';
      col.innerHTML='<div class="pcol-h">'+esc(name)+'</div>';
      const body=document.createElement('div');body.className='pcol-b';
      cols[name].forEach(e=>body.appendChild(entryEl(e)));
      col.appendChild(body);bd.appendChild(col);
    });
    shell.appendChild(bd);
  }
  if(notes.length)shell.appendChild(noteStager(notes));
  wrap.appendChild(shell);
  updateSelCount();
}

async function poll(){
  try{const j=await(await fetch('/api/proposal')).json();
    if(j.version===VER)return;VER=j.version;
    DESELECTED.clear();OVERRIDES={};   // a fresh proposal starts fully selected
    const board=await(await fetch('/api/board')).json();
    render(j.proposal,board);
  }catch(e){}
}

async function act(op,extra){
  const r=await fetch('/api/action',{method:'POST',
    headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.assign({op},extra||{}))});
  return r.json();
}
async function approve(){
  if(!STAGED)return;
  const overrides=Object.entries(OVERRIDES).map(([oi,v])=>({oi:+oi,kind:v.kind,text:v.text||''}));
  const j=await act('approve',{deselected:[...DESELECTED],overrides});
  ptoast(j.ok?(j.message||'approved ✓'):(j.message||j.error||'nothing to approve'));
  DESELECTED.clear();OVERRIDES={};
  poll();pollWrite();
}
document.getElementById('approveBtn').onclick=approve;
document.getElementById('declineBtn').onclick=async()=>{await act('decline');ptoast('declined');poll();};

// same approve shortcut as the board (shared via localStorage): key combo or
// a non-left mouse button. Recorded on the board's settings panel.
let approveBind;
try{approveBind=JSON.parse(localStorage.getItem('kb_approvebind'))
  ||{type:'key',ctrl:true,meta:false,alt:false,shift:false,key:'Enter'};}
catch(e){approveBind={type:'key',ctrl:true,meta:false,alt:false,shift:false,key:'Enter'};}
function keyMatches(e,b){return b&&b.type==='key'&&!!e.ctrlKey===!!b.ctrl&&!!e.metaKey===!!b.meta
  &&!!e.altKey===!!b.alt&&!!e.shiftKey===!!b.shift&&e.key.toLowerCase()===b.key.toLowerCase();}
document.addEventListener('keydown',(e)=>{if(keyMatches(e,approveBind)){e.preventDefault();approve();}});
document.addEventListener('mousedown',(e)=>{
  if(approveBind&&approveBind.type==='mouse'&&e.button===approveBind.button){e.preventDefault();approve();}});
document.addEventListener('auxclick',(e)=>{
  if(approveBind&&approveBind.type==='mouse'&&e.button===approveBind.button)e.preventDefault();});

// --- live inbox peek + voice orb (independent of what's staged) -------------
let INBOX_OPEN=false,LAST_INBOX={count:0,cards:[],list:null};
const inboxBadge=document.getElementById('inboxBadge'),
      inboxCount=document.getElementById('inboxCount'),
      inboxbar=document.getElementById('inboxbar'),
      voiceEl=document.getElementById('voice'),
      vlabel=document.getElementById('vlabel');
inboxBadge.onclick=()=>{INBOX_OPEN=!INBOX_OPEN;renderInbox(LAST_INBOX);};

function renderInbox(inb){
  LAST_INBOX=inb||LAST_INBOX;
  const n=LAST_INBOX.count||0;
  inboxCount.textContent=n;
  inboxBadge.classList.toggle('zero',n===0);
  inboxBadge.title=LAST_INBOX.list?('In '+LAST_INBOX.list+' — click to peek')
    :'No inbox list detected on this board';
  if(!INBOX_OPEN||!LAST_INBOX.list){inboxbar.className='inboxbar';inboxbar.innerHTML='';return;}
  inboxbar.className='inboxbar open';
  let h='<div class="inbox-list">';
  if(!LAST_INBOX.cards.length)h+='<div class="ibx"><span class="ibx-empty">Inbox zero. Nothing to process.</span></div>';
  else LAST_INBOX.cards.forEach(c=>{
    h+='<div class="ibx"><span class="ibx-id">#'+esc(c.id)+'</span><span>'+esc(c.description)+'</span></div>';});
  h+='</div>';inboxbar.innerHTML=h;
}
function applyVoice(v){
  if(v&&v.active){
    voiceEl.classList.add('on');
    voiceEl.classList.toggle('speaking',!!v.speaking);
    voiceEl.classList.toggle('idle',!v.speaking);
    vlabel.textContent=v.speaking?'🔊 speaking…':'🎙 voice mode · listening';
  }else voiceEl.classList.remove('on','speaking');
}
async function pollVoice(){try{applyVoice(await(await fetch('/api/voice')).json());}catch(e){}}
async function pollInbox(){try{renderInbox((await(await fetch('/api/board')).json()).inbox);}catch(e){}}
function applyWriteStatus(s){
  const el=document.getElementById('sync');if(!el)return;
  const errs=s&&s.errors&&s.errors.length;
  el.className='sync'+(errs?' err':(s&&s.writing?' writing':''));
  if(errs)el.textContent='write error';
  else if(s&&s.writing)el.textContent='writing '+(s.queued||0);
  else el.textContent=(s&&s.last)?('synced · '+s.last):'synced';
  if(errs)el.title=s.errors.join('\n');else el.title=s&&s.last?s.last:'No queued Trello writes';
}
async function pollWrite(){try{applyWriteStatus(await(await fetch('/api/writestatus')).json());}catch(e){}}

poll();setInterval(poll,1500);
pollInbox();setInterval(pollInbox,2500);
pollVoice();setInterval(pollVoice,600);
pollWrite();setInterval(pollWrite,1000);
</script>
</body></html>"""


PLAN_PAGE = r"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Claude · today's plan</title>
<style>
  :root{--bg:#0f1117;--surface:#1a1d27;--card:#22252f;--border:#2e3140;
    --text:#e2e4e9;--dim:#8b8fa3;--faint:#5c5f73;
    --del:#ef4444;--add:#22c55e;--move:#f59e0b;--edit:#6c9eff;--proj:#a855f7}
  @media (prefers-color-scheme:light){:root{--bg:#f0f2f5;--surface:#fff;
    --card:#fff;--border:#e0e2e8;--text:#1a1d27;--dim:#6b7080;--faint:#9ca0b0}}
  *{margin:0;padding:0;box-sizing:border-box}
  body{font-family:'JetBrains Mono','SF Mono',monospace;background:var(--bg);
    color:var(--text);min-height:100vh}
  .head{padding:14px 20px;background:var(--surface);
    border-bottom:1px solid var(--border);position:sticky;top:0;z-index:2}
  .headrow{display:flex;align-items:center;gap:12px}
  .head h1{font-size:14px;font-weight:600;letter-spacing:.3px}
  .head .sub{font-size:11px;color:var(--faint);margin-top:3px}
  .head .note{font-size:11px;color:var(--dim);margin-top:6px}
  .nav{display:flex;gap:6px;align-items:center}
  .navlink{font-size:11px;color:var(--dim);text-decoration:none;border:1px solid var(--border);
    border-radius:14px;padding:3px 10px;white-space:nowrap}
  .navlink:hover{color:var(--text);border-color:var(--faint)}
  .navlink.active{color:var(--text);border-color:var(--edit);
    background:rgba(108,158,255,.12)}
  .sync{font-size:11px;color:var(--faint);background:var(--card);border:1px solid var(--border);
    border-radius:14px;padding:3px 9px;white-space:nowrap;margin-left:auto}
  .sync.writing{color:var(--edit);border-color:var(--edit)}
  .actions{display:none;gap:8px;margin-top:10px}
  .actions.show{display:flex}
  .pbtn{font-family:inherit;font-size:12px;font-weight:600;border-radius:6px;
    padding:6px 14px;cursor:pointer;border:1px solid var(--border);background:var(--card);color:var(--text)}
  .pbtn.ok{border-color:var(--add);color:var(--add)}
  .pbtn.ok:hover{background:rgba(34,197,94,.12)}
  .pbtn.no{color:var(--dim)}
  .pbtn.no:hover{border-color:var(--del);color:var(--del)}
  .wrap{padding:16px 20px 40px}
  .empty{text-align:center;color:var(--faint);font-size:13px;padding:70px 20px;line-height:1.8}
  @keyframes in{from{opacity:0;transform:translateY(4px)}to{opacity:1}}
  .section{margin-bottom:22px}
  .section-h{font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.4px;
    color:var(--dim);margin-bottom:10px;display:flex;align-items:baseline;gap:8px}
  .section-h .lbl{color:var(--faint);font-weight:400;text-transform:none;letter-spacing:0}
  /* the day: a single time-blocked column */
  .daycol{max-width:560px;display:flex;flex-direction:column;gap:7px}
  .blk{display:flex;gap:12px;align-items:flex-start;background:var(--card);
    border:1px solid var(--border);border-left:3px solid var(--src,var(--border));
    border-radius:6px;padding:9px 12px;animation:in .18s;cursor:pointer;position:relative;
    transition:opacity .15s,filter .15s}
  .blk:hover{outline:1px solid var(--faint)}
  .blk .t{width:112px;flex-shrink:0;font-size:12px;color:var(--dim);font-weight:600}
  .blk .body{flex:1;min-width:0}
  .blk .a{font-size:13px;line-height:1.4;color:var(--text)}
  .blk .meta{display:flex;gap:6px;margin-top:5px;flex-wrap:wrap;align-items:center}
  .tagpill{font-size:9px;font-weight:700;text-transform:uppercase;letter-spacing:.3px;
    padding:2px 6px;border-radius:4px;background:var(--bg);color:var(--dim);border:1px solid var(--border)}
  .cid{font-size:10px;color:var(--faint)}
  .pri{font-size:10px;font-weight:700}
  .pri.H{color:var(--del)}.pri.M{color:var(--move)}.pri.L{color:var(--edit)}
  .blk.off{opacity:.34;filter:grayscale(1);border-left-color:var(--faint)!important}
  .blk.off::after{content:'skipped';position:absolute;top:7px;right:10px;font-size:9px;
    font-weight:700;letter-spacing:.4px;color:var(--faint)}
  /* the week: seven blocked day-columns */
  .weekboard{display:flex;gap:10px;overflow-x:auto;padding-bottom:6px;align-items:flex-start}
  .wcol{min-width:172px;max-width:210px;flex-shrink:0;background:var(--surface);
    border:1px solid var(--border);border-radius:8px}
  .wcol.today{border-color:var(--edit)}
  .wcol-h{padding:8px 10px;font-size:11px;font-weight:600;border-bottom:1px solid var(--border);
    display:flex;justify-content:space-between;align-items:baseline}
  .wcol-h .wd{font-size:10px;color:var(--faint);font-weight:400}
  .wcol-b{padding:8px;display:flex;flex-direction:column;gap:6px;min-height:34px}
  .wblk{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--src,var(--border));
    border-radius:6px;padding:7px 9px;animation:in .18s;cursor:pointer;position:relative;
    transition:opacity .15s,filter .15s}
  .wblk:hover{outline:1px solid var(--faint)}
  .wblk .wt{font-size:10px;color:var(--dim);font-weight:600;margin-bottom:2px}
  .wblk .wa{font-size:11px;line-height:1.35;color:var(--text)}
  .wblk.off{opacity:.34;filter:grayscale(1);border-left-color:var(--faint)!important}
  .wcol-b .none{font-size:10px;color:var(--faint);font-style:italic;padding:4px 2px}
  .ptoast{position:fixed;bottom:16px;left:50%;transform:translateX(-50%);background:var(--card);
    border:1px solid var(--border);color:var(--text);padding:8px 14px;border-radius:6px;
    font-size:12px;opacity:0;transition:opacity .2s;pointer-events:none}
  .ptoast.show{opacity:1}
  /* voice orb — reacts while Claude drafts out loud */
  .voice{display:none;align-items:center;gap:10px;margin-top:10px;
    background:var(--card);border:1px solid var(--edit);border-radius:8px;padding:8px 14px}
  .voice.on{display:flex}
  .voice .bars{display:flex;align-items:center;gap:4px;height:22px}
  .voice .bar{width:5px;height:6px;border-radius:3px;background:var(--edit);
    transform-origin:center;opacity:.45;transition:opacity .2s}
  .voice.speaking .bar{opacity:1;animation:eq .7s ease-in-out infinite}
  .voice .bar:nth-child(2){animation-delay:.12s}
  .voice .bar:nth-child(3){animation-delay:.24s}
  .voice .bar:nth-child(4){animation-delay:.36s}
  .voice .bar:nth-child(5){animation-delay:.10s}
  @keyframes eq{0%,100%{transform:scaleY(.5)}50%{transform:scaleY(3.2)}}
  .voice .vlabel{font-size:11px;color:var(--edit);font-weight:600;letter-spacing:.3px}
  .voice.idle .vlabel{color:var(--dim)}
</style></head>
<body>
  <div class="head">
    <div class="headrow">
      <h1>Claude · today's plan</h1>
      <nav class="nav" aria-label="Screens">
        <a class="navlink" href="/">Board</a>
        <a class="navlink active" href="/plan">Plan</a>
        <a class="navlink" href="/proposal">Proposals</a>
        <a class="navlink" href="/notes">Notes</a>
        <a class="navlink" href="/emails">Emails</a>
      </nav>
      <div class="sync" id="sync">sync…</div>
    </div>
    <div class="sub" id="sub">no plan drafted yet</div>
    <div class="note">Drafted with you out loud. Click any block to skip it; Approve keeps only the lit blocks, and Claude writes those to your daily/weekly notes.</div>
    <div class="voice idle" id="voice">
      <div class="bars"><span class="bar"></span><span class="bar"></span><span class="bar"></span><span class="bar"></span><span class="bar"></span></div>
      <span class="vlabel" id="vlabel">voice mode</span>
    </div>
    <div class="actions" id="actions">
      <button class="pbtn ok" id="approveBtn">✓ Approve · write the plan</button>
      <button class="pbtn no" id="declineBtn">Decline</button>
    </div>
  </div>
  <div class="wrap" id="wrap"></div>
  <div class="ptoast" id="ptoast"></div>
<script>
let VER=-1;
let DESELECTED=new Set();   // block indices (plan_flat order) Alex toggled OFF
let CUR_N=0;
const WEEKDAYS=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];
const SRC={fixed:'var(--faint)',calendar:'var(--faint)',trello:'var(--edit)',
  deep:'var(--proj)',science:'var(--proj)',admin:'var(--move)',email:'var(--add)',
  errand:'var(--move)','':'var(--border)'};
function esc(s){const d=document.createElement('div');d.textContent=s==null?'':s;return d.innerHTML;}
function srcColor(s){return SRC[(s||'').toLowerCase()]||'var(--border)';}
function todayName(){return WEEKDAYS[(new Date().getDay()+6)%7];}

function ptoast(msg){const t=document.getElementById('ptoast');t.textContent=msg;
  t.className='ptoast show';setTimeout(()=>t.className='ptoast',1800);}

function paintBlk(oi){document.querySelectorAll('[data-oi="'+oi+'"]').forEach(el=>{
  el.classList.toggle('off',DESELECTED.has(oi));});}
function toggleBlk(oi){if(DESELECTED.has(oi))DESELECTED.delete(oi);else DESELECTED.add(oi);
  paintBlk(oi);updateSel();}
function updateSel(){
  const sel=Math.max(0,CUR_N-DESELECTED.size);
  const ab=document.getElementById('approveBtn');
  if(ab&&ab.dataset.base)ab.textContent=ab.dataset.base+(DESELECTED.size?(' · '+sel+' of '+CUR_N):'');
  const sub=document.getElementById('sub');
  if(sub&&sub.dataset.base)sub.textContent=sub.dataset.base+(DESELECTED.size?(' · '+DESELECTED.size+' skipped'):'');
}

function metaBits(b){
  let h='';
  if(b.cardId)h+='<span class="cid">#'+esc(b.cardId)+'</span>';
  if(b.priority)h+='<span class="pri '+esc(b.priority)+'">!'+esc(b.priority)+'</span>';
  if(b.source)h+='<span class="tagpill">'+esc(b.source)+'</span>';
  return h;
}

function dayBlockEl(b,oi){
  const el=document.createElement('div');el.className='blk'+(DESELECTED.has(oi)?' off':'');
  el.dataset.oi=oi;el.style.setProperty('--src',srcColor(b.source));
  el.onclick=()=>toggleBlk(oi);
  const meta=metaBits(b);
  el.innerHTML='<div class="t">'+esc(b.time||'—')+'</div><div class="body">'+
    '<div class="a">'+esc(b.activity)+'</div>'+(meta?('<div class="meta">'+meta+'</div>'):'')+'</div>';
  return el;
}

function weekBlockEl(b,oi){
  const el=document.createElement('div');el.className='wblk'+(DESELECTED.has(oi)?' off':'');
  el.dataset.oi=oi;el.style.setProperty('--src',srcColor(b.source));
  el.onclick=()=>toggleBlk(oi);
  const meta=metaBits(b);
  el.innerHTML=(b.time?('<div class="wt">'+esc(b.time)+'</div>'):'')+
    '<div class="wa">'+esc(b.activity)+'</div>'+(meta?('<div class="meta">'+meta+'</div>'):'');
  return el;
}

function render(plan){
  const wrap=document.getElementById('wrap'),sub=document.getElementById('sub'),
    actions=document.getElementById('actions');
  wrap.innerHTML='';
  const day=(plan&&plan.day)||{blocks:[]},week=(plan&&plan.week)||{blocks:[]};
  const dayBlocks=day.blocks||[],weekBlocks=week.blocks||[];
  CUR_N=dayBlocks.length+weekBlocks.length;
  if(!CUR_N){
    actions.classList.remove('show');
    sub.dataset.base='';sub.textContent='no plan drafted yet';
    wrap.innerHTML='<div class="empty">No plan yet.<br>'+
      'When Claude drafts your day out loud, each time block appears here.<br>'+
      'Click a block to skip it; Approve writes the lit blocks to your notes.</div>';
    return;}
  actions.classList.add('show');
  sub.dataset.base=CUR_N+' block'+(CUR_N===1?'':'s')+' drafted';sub.textContent=sub.dataset.base;
  const ab=document.getElementById('approveBtn');
  ab.dataset.base='✓ Approve · write the plan';ab.textContent=ab.dataset.base;

  // day section (oi 0..D-1)
  if(dayBlocks.length){
    const sec=document.createElement('div');sec.className='section';
    sec.innerHTML='<div class="section-h">Today <span class="lbl">'+
      esc(day.label||day.date||'')+'</span></div>';
    const col=document.createElement('div');col.className='daycol';
    dayBlocks.forEach((b,i)=>col.appendChild(dayBlockEl(b,i)));
    sec.appendChild(col);wrap.appendChild(sec);
  }
  // week section (oi D..D+W-1), grouped into weekday columns
  if(weekBlocks.length){
    const base=dayBlocks.length;
    const sec=document.createElement('div');sec.className='section';
    sec.innerHTML='<div class="section-h">This week <span class="lbl">'+
      esc(week.label||'')+'</span></div>';
    const bd=document.createElement('div');bd.className='weekboard';
    const buckets={};WEEKDAYS.forEach(d=>buckets[d]=[]);const extra=[];
    weekBlocks.forEach((b,j)=>{const oi=base+j;const d=(b.day||'').slice(0,3);
      const key=WEEKDAYS.find(w=>w.toLowerCase()===d.toLowerCase());
      if(key)buckets[key].push([b,oi]);else extra.push([b,oi]);});
    const tday=todayName();
    WEEKDAYS.forEach(d=>{
      const col=document.createElement('div');col.className='wcol'+(d===tday?' today':'');
      const items=buckets[d];const first=items[0]&&items[0][0];
      col.innerHTML='<div class="wcol-h"><span>'+d+'</span><span class="wd">'+
        esc(first&&first.date?first.date.slice(5):'')+'</span></div>';
      const body=document.createElement('div');body.className='wcol-b';
      if(!items.length)body.innerHTML='<div class="none">—</div>';
      else items.forEach(([b,oi])=>body.appendChild(weekBlockEl(b,oi)));
      col.appendChild(body);bd.appendChild(col);
    });
    if(extra.length){
      const col=document.createElement('div');col.className='wcol';
      col.innerHTML='<div class="wcol-h"><span>Unscheduled</span></div>';
      const body=document.createElement('div');body.className='wcol-b';
      extra.forEach(([b,oi])=>body.appendChild(weekBlockEl(b,oi)));
      col.appendChild(body);bd.appendChild(col);
    }
    sec.appendChild(bd);wrap.appendChild(sec);
  }
  updateSel();
}

async function act(op,extra){
  const r=await fetch('/api/action',{method:'POST',
    headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.assign({op},extra||{}))});
  return r.json();
}
async function approve(){
  if(!CUR_N)return;
  const j=await act('plan_approve',{deselected:[...DESELECTED]});
  ptoast(j.ok?(j.message||'plan approved ✓'):(j.message||j.error||'nothing to approve'));
}
document.getElementById('approveBtn').onclick=approve;
document.getElementById('declineBtn').onclick=async()=>{await act('plan_decline');ptoast('declined');poll();};

async function poll(){
  try{const j=await(await fetch('/api/plan')).json();
    if(j.version===VER)return;VER=j.version;
    DESELECTED.clear();
    render(j.plan);
  }catch(e){}
}

// same approve shortcut as the board/proposal (shared via localStorage)
let approveBind;
try{approveBind=JSON.parse(localStorage.getItem('kb_approvebind'))
  ||{type:'key',ctrl:true,meta:false,alt:false,shift:false,key:'Enter'};}
catch(e){approveBind={type:'key',ctrl:true,meta:false,alt:false,shift:false,key:'Enter'};}
function keyMatches(e,b){return b&&b.type==='key'&&!!e.ctrlKey===!!b.ctrl&&!!e.metaKey===!!b.meta
  &&!!e.altKey===!!b.alt&&!!e.shiftKey===!!b.shift&&e.key.toLowerCase()===b.key.toLowerCase();}
document.addEventListener('keydown',(e)=>{if(keyMatches(e,approveBind)){e.preventDefault();approve();}});
document.addEventListener('mousedown',(e)=>{
  if(approveBind&&approveBind.type==='mouse'&&e.button===approveBind.button){e.preventDefault();approve();}});
document.addEventListener('auxclick',(e)=>{
  if(approveBind&&approveBind.type==='mouse'&&e.button===approveBind.button)e.preventDefault();});

const voiceEl=document.getElementById('voice'),vlabel=document.getElementById('vlabel');
function applyVoice(v){
  if(v&&v.active){voiceEl.classList.add('on');
    voiceEl.classList.toggle('speaking',!!v.speaking);voiceEl.classList.toggle('idle',!v.speaking);
    vlabel.textContent=v.speaking?'🔊 speaking…':'🎙 voice mode · listening';}
  else voiceEl.classList.remove('on','speaking');}
async function pollVoice(){try{applyVoice(await(await fetch('/api/voice')).json());}catch(e){}}
function applyWriteStatus(s){
  const el=document.getElementById('sync');if(!el)return;
  const errs=s&&s.errors&&s.errors.length;
  el.className='sync'+(errs?' err':(s&&s.writing?' writing':''));
  if(errs)el.textContent='write error';
  else if(s&&s.writing)el.textContent='writing '+(s.queued||0);
  else el.textContent=(s&&s.last)?('synced · '+s.last):'synced';}
async function pollWrite(){try{applyWriteStatus(await(await fetch('/api/writestatus')).json());}catch(e){}}

poll();setInterval(poll,1200);
pollVoice();setInterval(pollVoice,600);
pollWrite();setInterval(pollWrite,1000);
</script>
</body></html>"""


NOTES_PAGE = r"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Obsidian staging</title>
<style>
  :root{--bg:#0f1117;--surface:#1a1d27;--card:#22252f;--border:#2e3140;
    --text:#e2e4e9;--dim:#8b8fa3;--faint:#5c5f73;--accent:#a855f7;--ok:#22c55e}
  *{margin:0;padding:0;box-sizing:border-box}
  body{font-family:'JetBrains Mono','SF Mono',monospace;background:var(--bg);
    color:var(--text);height:100vh;display:flex;flex-direction:column}
  .head{padding:12px 18px;background:var(--surface);border-bottom:1px solid var(--border);
    display:flex;align-items:center;gap:12px}
  .head h1{font-size:13px;font-weight:600;text-transform:uppercase;letter-spacing:.5px;color:var(--dim)}
  .nav{display:flex;gap:6px;align-items:center}
  .navlink{font-size:11px;color:var(--dim);text-decoration:none;border:1px solid var(--border);
    border-radius:14px;padding:3px 10px;white-space:nowrap}
  .navlink:hover{color:var(--text);border-color:var(--faint)}
  .navlink.active{color:var(--text);border-color:var(--accent);
    background:rgba(168,85,247,.12)}
  .head .hint{font-size:11px;color:var(--faint);margin-left:4px}
  .head .sync{font-size:11px;color:var(--faint);background:var(--card);
    border:1px solid var(--border);border-radius:14px;padding:3px 9px;margin-left:auto;white-space:nowrap}
  .head .sync.writing{color:#6c9eff;border-color:#6c9eff}
  .head .sync.err{color:#ef4444;border-color:#ef4444}
  .head .save{margin-left:0;background:none;border:1px solid var(--border);color:var(--ok);
    border-radius:6px;padding:6px 14px;font-family:inherit;font-size:12px;font-weight:600;cursor:pointer}
  .head .save:hover{background:rgba(34,197,94,.12)}
  .head .state{font-size:11px;color:var(--faint)}
  .main{flex:1;display:flex;overflow:hidden}
  .side{width:240px;flex-shrink:0;background:var(--surface);border-right:1px solid var(--border);
    overflow-y:auto;padding:8px}
  .fitem{padding:8px 10px;border-radius:6px;cursor:pointer;margin-bottom:4px}
  .fitem:hover{background:var(--card)}
  .fitem.sel{background:var(--card);border-left:2px solid var(--accent)}
  .fitem .fn{font-size:12px;word-break:break-all}
  .fitem .fm{font-size:10px;color:var(--faint);margin-top:2px}
  .side .empty{color:var(--faint);font-size:12px;padding:14px 10px;line-height:1.6}
  .editor{flex:1;display:flex;flex-direction:column}
  textarea{flex:1;width:100%;background:var(--bg);color:var(--text);border:none;outline:none;
    resize:none;padding:20px 26px;font-family:inherit;font-size:13px;line-height:1.7}
  .toast{position:fixed;bottom:16px;left:50%;transform:translateX(-50%);background:var(--card);
    border:1px solid var(--border);color:var(--text);padding:8px 14px;border-radius:6px;
    font-size:12px;opacity:0;transition:opacity .2s;pointer-events:none}
  .toast.show{opacity:1}
</style></head>
<body>
  <div class="head">
    <h1>Obsidian staging</h1>
    <nav class="nav" aria-label="Screens">
      <a class="navlink" href="/">Board</a>
      <a class="navlink" href="/plan">Plan</a>
      <a class="navlink" href="/proposal">Proposals</a>
      <a class="navlink active" href="/notes">Notes</a>
      <a class="navlink" href="/emails">Emails</a>
    </nav>
    <span class="hint">edit freely, then paste each section into your vault · nothing is filed automatically</span>
    <span class="sync" id="sync">sync…</span>
    <span class="state" id="state"></span>
    <button class="save" id="saveBtn">Save file</button>
  </div>
  <div class="main">
    <div class="side" id="side"></div>
    <div class="editor"><textarea id="ed" spellcheck="true" placeholder="No staging notes yet. When Claude processes something for your vault, it appears here."></textarea></div>
  </div>
  <div class="toast" id="toast"></div>
<script>
let FILES=[],CUR=null,DIRTY=false;
function toast(m){const t=document.getElementById('toast');t.textContent=m;
  t.className='toast show';setTimeout(()=>t.className='toast',1600);}
function esc(s){const d=document.createElement('div');d.textContent=s==null?'':s;return d.innerHTML;}
const ed=document.getElementById('ed'),side=document.getElementById('side'),state=document.getElementById('state');

function renderList(){
  side.innerHTML='';
  if(!FILES.length){side.innerHTML='<div class="empty">No staging notes yet.<br>Ask Claude to process a note for your vault.</div>';return;}
  FILES.forEach(f=>{
    const el=document.createElement('div');el.className='fitem'+(f.name===CUR?' sel':'');
    el.innerHTML='<div class="fn">'+esc(f.name)+'</div><div class="fm">'+esc(f.modified)+'</div>';
    el.onclick=()=>{if(DIRTY&&!confirm('Discard unsaved edits?'))return;select(f.name);};
    side.appendChild(el);
  });
}
function select(name){CUR=name;const f=FILES.find(x=>x.name===name);
  ed.value=f?f.content:'';DIRTY=false;state.textContent='';renderList();}

async function load(keep){
  const j=await(await fetch('/api/notes')).json();
  FILES=j.files||[];
  if(keep&&FILES.find(x=>x.name===CUR)){/* keep current selection */}
  else if(!CUR&&FILES.length)CUR=FILES[0].name;
  if(!DIRTY)select(CUR);else renderList();
}
ed.addEventListener('input',()=>{DIRTY=true;state.textContent='● unsaved';});

async function save(){
  if(!CUR){toast('no file selected');return;}
  const r=await fetch('/api/notes/save',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({name:CUR,content:ed.value})});
  const j=await r.json();
  if(j.ok){DIRTY=false;state.textContent='✓ saved';toast('saved '+CUR);load(true);}
  else toast(j.error||'save failed');
}
document.getElementById('saveBtn').onclick=save;
document.addEventListener('keydown',(e)=>{
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='s'){e.preventDefault();save();}});

function applyWriteStatus(s){
  const el=document.getElementById('sync');if(!el)return;
  const errs=s&&s.errors&&s.errors.length;
  el.className='sync'+(errs?' err':(s&&s.writing?' writing':''));
  if(errs)el.textContent='write error';
  else if(s&&s.writing)el.textContent='writing '+(s.queued||0);
  else el.textContent=(s&&s.last)?('synced · '+s.last):'synced';
  if(errs)el.title=s.errors.join('\n');else el.title=s&&s.last?s.last:'No queued Trello writes';
}
async function pollWrite(){try{applyWriteStatus(await(await fetch('/api/writestatus')).json());}catch(e){}}

load();
pollWrite();setInterval(pollWrite,1000);
// refresh the file list periodically so new notes from Claude appear (without
// clobbering an in-progress edit)
setInterval(()=>load(true),5000);
</script>
</body></html>"""


EMAILS_PAGE = (NOTES_PAGE
    .replace("<title>Obsidian staging</title>", "<title>Email drafts</title>")
    .replace("<h1>Obsidian staging</h1>", "<h1>Email drafts</h1>")
    .replace('<a class="navlink active" href="/notes">Notes</a>',
             '<a class="navlink" href="/notes">Notes</a>')
    .replace('<a class="navlink" href="/emails">Emails</a>',
             '<a class="navlink active" href="/emails">Emails</a>')
    .replace("edit freely, then paste each section into your vault · nothing is filed automatically",
             "quick email drafts from reviews · edit freely before sending")
    .replace("No staging notes yet.<br>Ask Claude to process a note for your vault.",
             "No email drafts yet.<br>Ask Claude to draft quick emails during a review.")
    .replace("No staging notes yet. When Claude processes something for your vault, it appears here.",
             "No email drafts yet. Quick emails from reviews appear here.")
    .replace("/api/notes/save", "/api/emails/save")
    .replace("/api/notes", "/api/emails")
)
