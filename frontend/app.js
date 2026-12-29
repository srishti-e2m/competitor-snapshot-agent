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
function socialSection(data){const s=data.social;if(!s)return null;const items=[];for(const p of s.profiles||[])items.push(el('li',p.platform+' · ',[link('Official profile ↗',p.url),document.createTextNode(' · '),link('Company website ↗',p.source)]));for(const p of s.posts||[])items.push(el('li',p.platform+' · '+p.text+' ',[link('Public post ↗',p.source)]));return el('article',null,[el('h3','Official social channels'),items.length?el('ul',null,items):el('p','No linked official social profiles found.',[],{class:'muted'}),...((s.profiles||[]).length&&!(s.posts||[]).length?[el('p','No public post could be verified within this run.',[],{class:'muted'})]:[])],{class:'card'})}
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
 const social=socialSection(snapshot.data);app.append(el('div',null,[...sections.map(([k,t])=>section(snapshot.data,k,t)),...(social?[social]:[])],{class:'grid report'}),el('section',null,[el('h2','What we could not find'),...(snapshot.data.gaps?.length?[el('ul',null,snapshot.data.gaps.map(g=>el('li',g)))]:[el('p','No gaps reported.')])],{class:'note'}))}
 app.append(log);
 if(active){log.replaceChildren(el('h2','Agent step log · live'));watch(id,log,ticket).catch(fail)}
}
function claimList(claims){return claims?.length?el('ul',null,claims.map(c=>el('li',c.text+' ',[link('Source ↗',c.source)]))):el('p','No verified information found.',[],{class:'muted'})}
function priceExamples(runs){
 const groups=new Map();const symbols={'$':'$','£':'£','€':'€'};
 for(const r of runs){let count=0;for(const c of r.snapshot?.data?.pricing||[]){const m=c.text.match(/([$£€])\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)(?:\s*(?:–|—|-|to)\s*([$£€])?\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?))?/i);if(!m||count>=2||m[3]&&m[3]!==m[1])continue;const lo=Number(m[2].replaceAll(',','')),hi=m[4]?Number(m[4].replaceAll(',','')):lo;if(!Number.isFinite(hi)||hi<lo||hi<=0)continue;const currency=symbols[m[1]];if(!groups.has(currency))groups.set(currency,[]);groups.get(currency).push({company:r.run.company,claim:c,lo,hi});count++}}
 if(!groups.size)return null;
 const charts=[];for(const [currency,items] of groups){const max=Math.max(...items.map(i=>i.hi));const rows=items.map(i=>{const money=n=>currency+n.toLocaleString('en-US',{maximumFractionDigits:2});const label=i.lo===i.hi?money(i.lo):money(i.lo)+'–'+money(i.hi);const bar=el('div',null,[],{class:'price-bar'});bar.style.width=(100*i.hi/max)+'%';const low=el('div',null,[],{class:'price-low'});low.style.width=(100*i.lo/max)+'%';return el('div',null,[el('strong',i.company+' · '+label),el('div',null,[bar,low],{class:'price-track','aria-hidden':'true'}),el('p',i.claim.text+' ',[link('Source ↗',i.claim.source)],{class:'muted'})],{class:'price-row'})});charts.push(el('div',null,[el('h3','Examples in '+currency),...rows]))}
 return el('section',null,[el('h2','Public price examples'),el('p','Examples may cover different products, sizes and locations. Compare the source details before treating prices as equivalent.',[],{class:'muted'}),...charts],{class:'panel'})
}
async function compare(ids,ticket){
 const runs=await Promise.all(ids.slice(0,3).map(id=>api('/runs/'+id)));if(ticket!==generation)return;
 const social=runs.some(r=>r.snapshot?.data?.social);
 const rows=sections.map(([k,t])=>el('tr',null,[el('th',t,[],{scope:'row'}),...runs.map(r=>el('td',null,[claimList(r.snapshot?.data?.[k])]))]));
 if(social)rows.push(el('tr',null,[el('th','Official social channels',[],{scope:'row'}),...runs.map(r=>el('td',null,[socialSection(r.snapshot?.data||{})||el('p','Not checked in this snapshot.',[],{class:'muted'})]))]));
 const table=el('table',null,[el('thead',null,[el('tr',null,[el('th','Category',[],{scope:'col'}),...runs.map(r=>el('th',null,[link(r.run.company,'#'+r.run.id)],{scope:'col'}))])]),el('tbody',null,rows)],{class:'compare-table'});
 const chart=priceExamples(runs);app.replaceChildren(link('← Workspace','#'),el('h1','Compare competitors'),el('p','Read each category across companies. Open a source to check the evidence.',[],{class:'muted'}),...(chart?[chart]:[]),el('div',null,[table],{class:'compare-scroll',tabindex:'0','aria-label':'Competitor comparison table'}))
}
function route(){generation++;controller?.abort();const ticket=generation,h=location.hash.slice(1);if(!getCode())return login();(h.startsWith('compare=')?compare(h.slice(8).split(','),ticket):h?show(h,ticket):home(ticket)).catch(fail)}
window.addEventListener('hashchange',route);route();
