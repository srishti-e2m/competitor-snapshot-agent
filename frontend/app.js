const app=document.getElementById('app');
let controller, generation=0;
const sections=[['offer','Offer'],['pricing','Pricing'],['audience','Audience'],['news','Recent news']];
function el(tag,text,kids=[],attrs={}){const e=document.createElement(tag);if(text!=null)e.textContent=text;for(const k in attrs)e.setAttribute(k,attrs[k]);e.append(...kids);return e}
function link(text,url){let valid=false;try{valid=/^https?:$/.test(new URL(url).protocol)}catch{}return el('a',text,[],valid?{href:url,target:'_blank',rel:'noopener',class:'source'}:{href:url.startsWith('#')?url:'#'})}
function button(label,fn,cls=''){const b=el('button',label,[],{type:'button',class:cls});b.onclick=fn;return b}
function getCode(){try{return sessionStorage.getItem('code')||''}catch{return window.sessionCode||''}}
function save(c){window.sessionCode=c;try{sessionStorage.setItem('code',c)}catch{}}
async function call(path,opts={}){const r=await fetch(API_URL+path,{...opts,headers:{...opts.headers,'X-Access-Code':getCode()}});if(r.status===401){save('');login()}if(!r.ok)throw Error((await r.json().catch(()=>({}))).detail||r.status);return r}
async function api(path,opts){return (await call(path,opts)).json()}
function fail(e){if(e.name!=='AbortError')app.prepend(el('p','Could not load: '+e.message,[],{class:'note',role:'alert'}))}
function login(){const i=el('input',null,[],{type:'password',placeholder:'Access code',required:'','aria-label':'Access code'});const f=el('form',null,[i,el('button','Sign in')],{class:'form-row'});f.onsubmit=e=>{e.preventDefault();save(i.value);route()};app.replaceChildren(el('section',null,[el('h1','Workspace access'),el('p','Enter your access code to open research runs.'),f],{class:'panel'}))}
async function start(company){const r=await api('/runs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({company})});if(location.hash==='#'+r.id)route();else location.hash=r.id}
function step(s){return el('details',null,[el('summary',`${s.tool} · ${Object.values(s.input||{}).join(' ')} · ${s.tokens_in+s.tokens_out} tokens`),el('pre',s.output)])}
function section(data,k,title){const claims=data[k]||[];return el('article',null,[el('h3',title),claims.length?el('ul',null,claims.map(c=>el('li',c.text+' ',[link('Source ↗',c.source)],{title:c.evidence||''}))):el('p','No verified information found.',[],{class:'muted'})],{class:'card'})}
function metric(label,value){return el('div',null,[el('span',label,[],{class:'muted'}),el('strong',String(value))],{class:'metric'})}
async function home(ticket){
 const runs=await api('/runs');if(ticket!==generation)return;
 const input=el('input',null,[],{placeholder:'Company name or website',required:'',minlength:2,maxlength:200,'aria-label':'Company name or website'});
 const form=el('form',null,[input,el('button','Start research')],{class:'form-row'});
 form.onsubmit=e=>{e.preventDefault();start(input.value).catch(fail)};
 const hero=el('section',null,[el('div','Research workspace',[],{class:'eyebrow'}),el('h1','Know the competitor.'),el('p','Research an offer, pricing, audience and recent news. Follow the agent live and open the evidence behind each claim.'),form],{class:'hero'});
 const picked=new Set();const compare=button('Compare selected',()=>{if(picked.size>=2&&picked.size<=3)location.hash='compare='+[...picked].join(',')},'secondary');compare.disabled=true;
 const rows=runs.map(r=>{const box=el('input',null,[],{type:'checkbox','aria-label':'Select '+r.company});box.disabled=r.status!=='done';box.onchange=()=>{box.checked?picked.add(r.id):picked.delete(r.id);compare.disabled=picked.size<2||picked.size>3};return el('div',null,[box,el('div',null,[link(r.company,'#'+r.id),el('div',new Date(r.created_at).toLocaleString(),[],{class:'muted'})],{class:'run-info'}),el('span',r.status,[],{class:'badge '+r.status})],{class:'run-row'})});
 app.replaceChildren(hero,el('section',null,[el('div',null,[el('h2','Saved research'),compare],{class:'section-head'}),...(rows.length?rows:[el('p','No saved runs yet.',[],{class:'empty'})])],{class:'panel'}))
}
async function watch(id,log,ticket){controller=new AbortController();const r=await call('/runs/'+id+'/stream',{signal:controller.signal});const reader=r.body.getReader(),dec=new TextDecoder();let buf='';for(;;){const {value,done}=await reader.read();if(done)return;buf+=dec.decode(value,{stream:true});const parts=buf.split('\n\n');buf=parts.pop();for(const p of parts){if(ticket!==generation)return;if(p.startsWith('event: end'))return show(id,ticket);if(p.startsWith('data: '))log.append(step(JSON.parse(p.slice(6))))}}}
async function show(id,ticket){
 const {run,steps,snapshot}=await api('/runs/'+id);if(ticket!==generation)return;
 const log=el('section',null,[el('h2','Agent step log'),...steps.map(step)],{class:'panel',id:'log'});
 const active=['queued','running'].includes(run.status);
 const actions=el('div',null,[link('← Workspace','#')],{class:'actions'});
 if(!active)actions.append(button('Run again',()=>start(run.company).catch(fail),'secondary'));
 app.replaceChildren(actions,el('div','Competitor snapshot',[],{class:'eyebrow'}),el('h1',run.company),el('span',run.status,[],{class:'badge '+run.status}),el('div',null,[metric('Input tokens',run.tokens_in),metric('Output tokens',run.tokens_out),metric('Estimated model cost','$'+Number(run.cost_usd).toFixed(4))],{class:'metrics'}));
 if(run.error)app.append(el('p',run.error,[],{class:'note'}));
 if(snapshot){if(snapshot.changes!==null){const changes=snapshot.changes||[];app.append(el('section',null,[el('h2','Changes since previous run'),changes.length?el('ul',null,changes.map(c=>el('li',c.section+' · '+c.type+' · '+[c.before,c.after].filter(Boolean).join(' → ')))):el('p','No changes detected.')],{class:'panel'}))}
 app.append(el('div',null,sections.map(([k,t])=>section(snapshot.data,k,t)),{class:'grid report'}),el('section',null,[el('h2','What we could not find'),...(snapshot.data.gaps?.length?[el('ul',null,snapshot.data.gaps.map(g=>el('li',g)))]:[el('p','No gaps reported.')])],{class:'note'}))}
 app.append(log);
 if(active){log.replaceChildren(el('h2','Agent step log · live'));watch(id,log,ticket).catch(fail)}
}
async function compare(ids,ticket){const runs=await Promise.all(ids.slice(0,3).map(id=>api('/runs/'+id)));if(ticket!==generation)return;app.replaceChildren(link('← Workspace','#'),el('h1','Compare competitors'),el('div',null,runs.map(r=>el('section',null,[el('h2',r.run.company),...(r.snapshot?sections.map(([k,t])=>section(r.snapshot.data,k,t)):[el('p','No snapshot')])],{class:'panel'})),{class:'grid'}))}
function route(){generation++;controller?.abort();const ticket=generation,h=location.hash.slice(1);if(!getCode())return login();(h.startsWith('compare=')?compare(h.slice(8).split(','),ticket):h?show(h,ticket):home(ticket)).catch(fail)}
window.addEventListener('hashchange',route);route();