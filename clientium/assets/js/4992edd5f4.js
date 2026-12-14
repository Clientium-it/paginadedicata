
/* motion + video: a slide gets .seen the first time it opens; numbers count up; a case card plays its video in place */
(()=>{const secs=[...document.querySelectorAll('.slides>section')];
const fmt=(n,dec)=>n.toLocaleString('it-IT',{minimumFractionDigits:dec,maximumFractionDigits:dec,useGrouping:'always'});
const count=el=>{const m=el.textContent.match(/^(\D*)([\d.]+(?:,\d+)?)(.*)$/);if(!m)return;const dec=(m[2].split(',')[1]||'').length,end=parseFloat(m[2].replace(/\./g,'').replace(',','.'));
  if(!(end>9))return;const t0=performance.now(),d=1100;const f=t=>{const k=Math.min(1,(t-t0)/d),e=1-Math.pow(1-k,3);el.textContent=m[1]+fmt(end*e,dec)+m[3];if(k<1)requestAnimationFrame(f)};requestAnimationFrame(f)};
const seen=i=>{const s=secs[i-1];if(!s||s.classList.contains('seen'))return;s.classList.add('seen');if(!matchMedia('(prefers-reduced-motion:reduce)').matches)s.querySelectorAll('.cu').forEach(count)};
document.addEventListener('slide',e=>seen(e.detail));setTimeout(()=>seen(window.__slide||1),60);
document.addEventListener('click',e=>{const v=e.target.closest('.vis[data-v]');if(!v||v.querySelector('iframe,video'))return;e.preventDefault();
  const src=v.dataset.v,card=v.closest('.vc');card.classList.add('playing');
  v.insertAdjacentHTML('beforeend',/\.mp4$/.test(src)?'<video src="'+src+'" autoplay controls playsinline></video>':'<iframe src="https://www.youtube-nocookie.com/embed/'+src+'?autoplay=1&rel=0&playsinline=1" allow="autoplay; encrypted-media; fullscreen" allowfullscreen></iframe>')});
})();
