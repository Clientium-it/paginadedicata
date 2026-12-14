
/* navigation: desktop = one section at a time, keys and the pill; phone = snap scroll with bar; the pill names the next slide */
(()=>{
const ph=document.documentElement.classList.contains('phone');
const secs=[...document.querySelectorAll('.slides>section')],n=secs.length;
document.querySelectorAll('.pnt').forEach(e=>e.textContent=n);
const names=secs.map(s=>s.getAttribute('aria-label')||'');
const nb=document.getElementById('nxt'),nt=document.getElementById('nxtt'),box=document.querySelector('.slides');
let cur=0;
const paint=i=>{cur=i;if(i+1<n){nt.textContent=names[i+1];nb.classList.remove('off')}else nb.classList.add('off');
  const c=document.querySelector('.pc b');if(c)c.textContent=i+1;const d=document.querySelector('.pd');if(d)d.innerHTML=secs.map((_,j)=>'<i class="'+(j===i?'on':'')+'"></i>').join('');
  document.querySelectorAll('.pb').forEach(b=>b.disabled=(+b.dataset.d<0&&i===0)||(+b.dataset.d>0&&i===n-1));
  window.__slide=i+1;document.dispatchEvent(new CustomEvent('slide',{detail:i+1}))};
const go=i=>{i=Math.max(0,Math.min(n-1,i));if(ph){secs[i].scrollIntoView({behavior:'smooth',block:'start'})}else{secs.forEach((s,j)=>s.classList.toggle('on',j===i));paint(i)}};
nb.addEventListener('click',e=>{e.preventDefault();go(cur+1)});
document.querySelectorAll('.pb').forEach(b=>b.addEventListener('click',()=>go(cur+(+b.dataset.d))));
if(ph){secs.forEach(s=>new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)paint(secs.indexOf(e.target))}),{root:box,threshold:.6}).observe(s));paint(0)}
else{
  const fit=()=>{const k=Math.min(innerWidth/1280,innerHeight/720);box.style.setProperty('--k',k)};fit();addEventListener('resize',fit);
  addEventListener('keydown',e=>{if(['ArrowRight','ArrowDown','PageDown',' '].includes(e.key)){e.preventDefault();go(cur+1)}if(['ArrowLeft','ArrowUp','PageUp'].includes(e.key)){e.preventDefault();go(cur-1)}});
  let wl=0;addEventListener('wheel',e=>{const t=Date.now();if(t-wl<700||Math.abs(e.deltaY)<20)return;wl=t;go(cur+(e.deltaY>0?1:-1))},{passive:true});
  let ty=null;addEventListener('touchstart',e=>ty=e.touches[0].clientY,{passive:true});addEventListener('touchend',e=>{if(ty===null)return;const d=ty-e.changedTouches[0].clientY;if(Math.abs(d)>50)go(cur+(d>0?1:-1));ty=null},{passive:true});
  paint(0)}
})();
