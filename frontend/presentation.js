document.body.classList.add('js');
const slides=[...document.querySelectorAll('.slide')];
const prev=document.getElementById('prev'),next=document.getElementById('next');
let current=Math.min(slides.length-1,Math.max(0,Number(location.hash.slice(1))-1||0));
function show(index){current=Math.min(slides.length-1,Math.max(0,index));slides.forEach((s,i)=>s.classList.toggle('active',i===current));document.getElementById('count').textContent=`${current+1} / ${slides.length}`;prev.disabled=current===0;next.disabled=current===slides.length-1;history.replaceState(null,'','#'+(current+1));}
prev.onclick=()=>show(current-1);next.onclick=()=>show(current+1);
document.getElementById('print').onclick=()=>window.print();
document.addEventListener('keydown',e=>{if(e.key==='ArrowRight'||e.key==='PageDown'){e.preventDefault();show(current+1)}if(e.key==='ArrowLeft'||e.key==='PageUp'){e.preventDefault();show(current-1)}});show(current);
