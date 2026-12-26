const $=id=>document.getElementById(id);let current=null,filter='all',cell=null;const opened=new Set();
const words=s=>s.replaceAll('_',' '),cap=s=>s[0].toUpperCase()+s.slice(1);
const cover={evidenced:'evidenced',unclear:'unclear',not_evidenced:'not found in these documents'};
const LEVELS={low:1,medium:2,high:3},GOODS=['product_liability','stock_deterioration','marine_cargo'];
const AREA={people:'People (HSE)',goods:'Goods and products',operations:'Sites and operations'};
const area=f=>f.module==='workforce'?'people':GOODS.includes(f.cover)?'goods':'operations';
function el(tag,props={},...kids){const n=Object.assign(document.createElement(tag),props);n.append(...kids.filter(k=>k!=null));return n}
async function api(path,options={}){
  if(window.demo)return demo.api(path,options);  // static copy on GitHub Pages
  const r=await fetch(path,options);
  if(!r.ok){const b=await r.json().catch(()=>({}));throw Error(typeof b.detail==='string'?b.detail:'The request failed')}
  return r.status===204?null:r.json()}
async function act(button,label,work){
  const old=button?.textContent;$('message').textContent='';
  if(button){button.disabled=true;button.textContent=label}
  try{await work()}catch(e){$('message').textContent=e.message;scrollTo(0,0)}
  finally{if(button?.isConnected){button.disabled=false;button.textContent=old}}
  if(current)syncHeader()}
function syncHeader(){
  const all=current?.analysis.findings??[],pending=all.filter(f=>f.decision==='pending').length;
  $('home').hidden=!current;$('report').hidden=!current?.approved_at;
  $('approve').hidden=!current||!!current.approved_at;
  $('approve').disabled=pending>0;$('approve').textContent=pending?`${pending} left to review`:'Sign off';
  $('reviewed').textContent=`${all.length-pending} of ${all.length} reviewed`}
async function home(){
  current=null;$('case').hidden=true;$('start').hidden=false;syncHeader();
  const cases=await api('/api/cases');$('saved').hidden=!cases.length;
  $('cases').replaceChildren(...cases.map(c=>{
    const del=el('button',{textContent:'Delete',onclick:async()=>{if(confirm(`Delete ${c.company}?`)){await api('/api/cases/'+c.id,{method:'DELETE'});home()}}});
    del.setAttribute('aria-label','Delete '+c.company);
    return el('div',{className:'case'},el('button',{textContent:`${c.company}: ${c.findings} findings${c.approved?', signed off':''}`,onclick:async()=>show(await api('/api/cases/'+c.id))}),del)}))}
function openSource(fact){
  const doc=current.documents.find(d=>d.id===fact.doc_id),text=doc.pages.find(p=>p.number===fact.page)?.text;
  $('srcTitle').textContent=`${doc.name}, page ${fact.page}`;$('srcText').className='page';
  if(text===undefined)$('srcText').replaceChildren(el('mark',{textContent:fact.quote}),'\n\n',el('a',{href:`${doc.source_url}#page=${fact.page}`,target:'_blank',rel:'noopener',textContent:`Open page ${fact.page} of the published PDF`}));
  else{
    const pattern=fact.quote.trim().split(/\s+/).map(w=>w.replace(/[.*+?^${}()|[\]\\]/g,'\\$&').replace(/['\u2018\u2019]/g,"['\u2018\u2019]")).join('\\s+');
    const hit=text.match(new RegExp(pattern,'i'));
    if(hit)$('srcText').replaceChildren(text.slice(0,hit.index),el('mark',{textContent:hit[0]}),text.slice(hit.index+hit[0].length));
    else $('srcText').textContent=text}
  const pane=$('srcTitle').parentElement;
  if(matchMedia('(max-width:820px)').matches)pane.scrollIntoView();else pane.scrollTop=Math.max(0,($('srcText').querySelector('mark')?.offsetTop??0)-80)}
function gaugeRow(name,g){
  const fill=el('div',{className:'fill'});fill.style.width=(g.index??0)+'%';
  return el('div',{className:'gauge'},el('div',{className:'row between small'},el('span',{textContent:name}),
    el('span',{className:'num'},g.index==null?(g.findings?'Not scored':'No findings'):el('strong',{textContent:g.index+'%'}),g.index==null?'':` ${g.caution}`)),el('div',{className:'track'},fill))}
function tip(target,text){
  const on=()=>{const b=target.getBoundingClientRect();$('tip').textContent=text;$('tip').hidden=false;
    const w=$('tip').offsetWidth,h=$('tip').offsetHeight;
    $('tip').style.left=Math.max(8,Math.min(innerWidth-w-8,b.left+b.width/2-w/2))+'px';$('tip').style.top=(b.top-h-8<8?b.bottom+8:b.top-h-8)+'px'};
  target.onmouseenter=target.onfocus=on;target.onmouseleave=target.onblur=()=>$('tip').hidden=true}
function renderRisk(){
  const r=current.risk,o=r.overall;
  $('gauges').replaceChildren(el('h3',{textContent:'Risk index'}),el('div',{className:'row'},el('span',{className:'big num',textContent:o.index==null?'-':o.index+'%'}),
    el('span',{className:'small',textContent:cap(o.caution)+' overall'})),
    ...r.areas.map(g=>gaugeRow(AREA[g.name],g)),el('p',{className:'small soft',textContent:'A ranking aid. Not the probability of an accident.'}));
  const live=current.analysis.findings.filter(f=>f.decision!=='rejected'),table=el('table',{className:'matrix'});
  const names=['low','medium','high'];
  table.append(el('thead',{},el('tr',{},el('th',{scope:'col',textContent:'Severity'}),...names.map(n=>el('th',{scope:'col',textContent:cap(n)})))));
  table.append(el('tbody',{},...[...names].reverse().map(s=>el('tr',{},el('th',{scope:'row',textContent:cap(s)}),...names.map(l=>{
    const here=live.filter(f=>f.severity===s&&f.likelihood===l),td=el('td',{className:'c'+LEVELS[s]*LEVELS[l]});
    if(here.length){const key=s+l,b=el('button',{textContent:here.length,onclick:()=>{cell=cell===key?null:key;$('tip').hidden=true;render()}});
      b.setAttribute('aria-pressed',cell===key);b.setAttribute('aria-label',`${here.length} findings, severity ${s}, likelihood ${l}. Filter the list`);
      tip(b,here.map(f=>f.title).slice(0,5).join('; ')+(here.length>5?`; and ${here.length-5} more`:''));td.append(b)}
    return td})))));
  $('matrix').replaceChildren(table,el('p',{className:'small soft',style:'text-align:center',textContent:'Likelihood across. Select a number to filter the findings.'}),
    ...(r.unscored?[el('p',{className:'small soft',textContent:`${r.unscored} not placed, because a level is unknown.`})]:[]));
  $('groups').replaceChildren(el('h3',{textContent:'Care needed by job group'}),
    ...(r.job_groups.length?r.job_groups.slice(0,6).map(g=>gaugeRow(g.name,g)):[el('p',{className:'soft',textContent:'No workforce findings.'})]),
    ...(r.job_groups.length>6?[el('p',{className:'small soft',textContent:`${r.job_groups.length-6} more in the findings below.`})]:[]))}
function card(f){
  const facts=Object.fromEntries(current.analysis.facts.map(x=>[x.id,x]));
  const cites=[['Weak point',f.risk_fact_ids],['Control',f.control_fact_ids],['Policy',f.cover_fact_ids]].flatMap(([k,ids])=>ids.filter((id,i)=>ids.findIndex(o=>facts[o].quote===facts[id].quote&&facts[o].page===facts[id].page)===i).map(id=>{
    const x=facts[id];return el('button',{className:'cite',onclick:()=>openSource(x)},el('span',{textContent:`${k}, page ${x.page}: `}),x.quote)}));
  const note=el('textarea',{value:f.broker_note,maxLength:2000,rows:2});
  const save=decision=>act(null,'',async()=>{current=await api(`/api/cases/${current.id}/findings/${f.id}`,{method:'PATCH',headers:{'content-type':'application/json'},body:JSON.stringify({decision,broker_note:note.value})});render()});
  const choice=(d,t)=>{const b=el('button',{textContent:t,onclick:()=>save(d)});b.setAttribute('aria-pressed',f.decision===d);return b};
  note.onchange=()=>{if(note.value!==f.broker_note)save(f.decision)};
  const evidence=el('details',{open:opened.has(f.id),ontoggle:e=>e.target.open?opened.add(f.id):opened.delete(f.id)},el('summary',{textContent:`Evidence: ${cites.length} ${cites.length===1?'quote':'quotes'}`}),...cites);
  return el('article',{className:'panel finding '+({accepted:'done',rejected:'no'}[f.decision]??''),id:f.id},el('h3',{textContent:f.title}),
    el('div',{className:'tags'},el('span',{className:'tag '+f.cover_status,textContent:`${cap(words(f.cover))}: ${cover[f.cover_status]}`}),
      el('span',{className:'tag',textContent:`Severity ${f.severity}, likelihood ${f.likelihood}`}),f.job_group?el('span',{className:'tag',textContent:f.job_group}):null),
    el('p',{textContent:f.rationale}),el('p',{},el('strong',{textContent:'Possible loss: '}),f.potential_loss),
    f.broker_angle?el('p',{},el('strong',{textContent:'Why raise it: '}),f.broker_angle):null,
    f.question?el('div',{className:'ask'},el('strong',{textContent:'Ask the client: '}),f.question):null,
    f.note?el('p',{className:'small soft',textContent:f.note}):null,
    ...f.warnings.map(w=>el('p',{className:'small soft',textContent:'Check: '+w})),evidence,
    el('div',{className:'actions'},el('div',{className:'row'},choice('accepted','Accept'),choice('rejected','Reject')),el('label',{className:'small'},'Broker note (optional)',note)))}
function render(){
  const a=current.analysis;$('stub').hidden=!a.engine.startsWith('stub');$('public').hidden=!current.documents.some(d=>d.source_url);$('company').textContent=current.company;
  $('summary').textContent=`${a.findings.length} findings from ${a.facts.length} verified facts. ${a.rejected_facts.length} ${a.rejected_facts.length===1?'quote':'quotes'} failed the evidence check. Engine: ${a.engine}.`;
  renderRisk();
  const top=a.findings.filter(f=>f.broker_angle&&f.decision!=='rejected').slice(0,3);
  $('top').replaceChildren(...(top.length?[el('h2',{textContent:'Start the conversation here'}),el('ol',{className:'panel',style:'padding-left:44px;margin:0'},
    ...top.map(f=>el('li',{},el('a',{href:'#'+f.id,textContent:f.title,onclick:()=>{filter='all';cell=null;render()}}),el('div',{className:'small',textContent:f.broker_angle}))))]:[]));
  const pick=(key,label)=>{const n=key==='all'?a.findings.length:a.findings.filter(f=>area(f)===key).length;
    const b=el('button',{textContent:`${label} (${n})`,onclick:()=>{filter=key;cell=null;render()}});b.setAttribute('aria-pressed',filter===key&&!cell);return b};
  $('filters').replaceChildren(pick('all','All'),...Object.entries(AREA).map(([k,l])=>pick(k,l)));
  const shown=a.findings.filter(f=>cell?f.decision!=='rejected'&&f.severity+f.likelihood===cell:filter==='all'||area(f)===filter);
  const list=(t,items)=>items.length?[el('details',{className:'panel',style:'margin-bottom:12px;padding-block:6px'},el('summary',{textContent:`${t} (${items.length})`}),el('ul',{},...items.map(i=>el('li',{textContent:i}))))]:[];
  $('findings').replaceChildren(...shown.map(card),...(shown.length?[]:[el('p',{className:'soft',textContent:'No findings here.'})]),
    ...list('Missing information',a.missing_information),
    ...list('Workforce facts that no finding uses',(a.unused_workforce_fact_ids||[]).map(id=>a.facts.find(f=>f.id===id)).filter(Boolean).map(x=>`${x.statement} (page ${x.page})`)),
    ...list('Rejected by the evidence check',[...a.rejected_facts.map(r=>`"${r.fact.quote}": ${r.reason}`),...a.dropped_findings]),
    ...list('Pages without readable text',current.documents.flatMap(d=>d.pages.filter(p=>p.text.trim().length<20).map(p=>`${d.name}, page ${p.number}`))));
  syncHeader()}
function show(c){current=c;filter='all';cell=null;opened.clear();$('start').hidden=true;$('case').hidden=false;$('srcTitle').textContent='Source';
  $('srcText').className='page soft';$('srcText').textContent='Select a quote to see it on its page.';render();scrollTo(0,0)}
const clock=s=>`${Math.floor(s/60)}:${String(s%60).padStart(2,'0')}`;
const stages={reading:p=>`Reading the documents: ${p.done} of ${p.total} parts done`,repairing:()=>'Checking quotes that did not match',
  assessing:()=>'Linking weak points to insurance cover',reviewing:()=>'Checking for missed job groups'};
function draw(p){
  $('stage').textContent=p.total?stages[p.stage](p):'Opening the files';
  $('pct').textContent=`${p.percent}%`;$('bar').value=p.percent;$('elapsed').textContent=`${clock(p.elapsed)} elapsed`;
  $('left').textContent=`${100-p.percent}% to go. `+(p.late?'Taking longer than expected, still working':
    p.remaining<60?`About ${Math.max(10,Math.ceil(p.remaining/10)*10)} seconds left`:`About ${Math.ceil(p.remaining/60)} ${p.remaining>60?'minutes':'minute'} left`)}
let watching=false;
async function watch(uploading){  // follows the running analysis, also after a reload
  if(watching)return;watching=true;const button=document.querySelector('#upload button');let seen=false;
  if(uploading){draw({percent:0,elapsed:0,remaining:1e9,total:0});$('left').textContent='Estimating the time';$('progress').hidden=false}
  try{
    while(true){
      const p=await api('/api/progress').catch(()=>null);
      if(p?.running){seen=true;draw(p);$('progress').hidden=false;button.disabled=true}
      else if(p&&(seen||!uploading?.active)){
        if(seen&&!uploading){button.disabled=false;if(p.error)$('message').textContent=p.error;if(!current)await home()}
        break}
      if(uploading&&!uploading.active)break;
      await new Promise(r=>setTimeout(r,1000))}
  }finally{watching=false;$('progress').hidden=true}}
$('home').onclick=()=>act(null,'',home);
$('sample').onclick=e=>act(e.target,'Opening',async()=>show(await api('/api/sample',{method:'POST'})));
$('real').onclick=e=>act(e.target,'Opening',async()=>show(await api('/api/sample/real',{method:'POST'})));
$('upload').onsubmit=e=>{e.preventDefault();act(e.submitter,'Analysing',async()=>{
  const job={active:true},body=new FormData(e.target);watch(job);
  try{show(await api('/api/cases',{method:'POST',body}))}finally{job.active=false;$('progress').hidden=true}})};
$('approve').onclick=()=>act(null,'',async()=>{current=await api(`/api/cases/${current.id}/approve`,{method:'POST'});render()});
$('report').onclick=()=>window.demo?demo.report(current.id):open(`/api/cases/${current.id}/report.md`,'_blank','noopener');
home().then(()=>watch()).catch(e=>$('message').textContent=e.message);
