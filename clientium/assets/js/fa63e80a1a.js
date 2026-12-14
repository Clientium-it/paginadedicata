
/* tracking beacon: open, slide, video, book, ping, leave. Not for automation browsers, not for your own browsers after ?int=1 once. */
(()=>{const H='',BH='leadconnectorhq.com/widget/booking',slug=(location.pathname.split('/').filter(Boolean)[0]||'').toLowerCase(),page=(location.pathname.split('/').filter(Boolean)[1]||'').toLowerCase();
let q=new URLSearchParams(location.search),int=false;try{if(q.get('int')==='1')localStorage.deck_int='1';if(q.get('int')==='0')localStorage.removeItem('deck_int');int=localStorage.deck_int==='1'}catch(e){}
const sid=Math.random().toString(36).slice(2,10)+Date.now().toString(36);
document.querySelectorAll('a[href*="'+BH+'"]').forEach(a=>{try{const u=new URL(a.href);u.searchParams.set('utm_source','deck');u.searchParams.set('utm_campaign',slug);u.searchParams.set('utm_content',int?'internal':sid);u.searchParams.set('utm_term',page);a.href=u.toString()}catch(e){}});
const cf=document.getElementById('calf');if(cf&&cf.dataset.w){const u=new URL('https://api.leadconnectorhq.com/widget/booking/'+cf.dataset.w);u.searchParams.set('utm_source','deck');u.searchParams.set('utm_campaign',slug);u.searchParams.set('utm_content',int?'internal':sid);u.searchParams.set('utm_term',page);const n=document.querySelectorAll('.slides>section').length,L=i=>{if(i>=n-1&&!cf.getAttribute('src'))cf.src=u.toString()};document.addEventListener('slide',e=>L(e.detail));L(window.__slide||1)}
if(!slug||!H||H.indexOf('YOUR-PROJECT')>-1||navigator.webdriver||int)return;
const send=(ev,x)=>{const b=JSON.stringify(Object.assign({slug,sid,ev,t:Date.now()},x||{}));try{if(navigator.sendBeacon&&navigator.sendBeacon(H,new Blob([b],{type:'text/plain'})))return}catch(e){}try{fetch(H,{method:'POST',body:b,keepalive:true,mode:'no-cors'})}catch(e){}};
const tot=document.querySelectorAll('.slides>section').length;let max=1,act=0,last=Date.now();
send('open',{ref:document.referrer||'',ua:navigator.userAgent,w:innerWidth,tz:(Intl.DateTimeFormat().resolvedOptions().timeZone||''),lang:navigator.language||'',total:tot,phone:innerWidth<700});
document.addEventListener('slide',e=>{const i=e.detail;if(i>max){max=i;send('slide',{max,total:tot})}});
setInterval(()=>{const n=Date.now();if(document.visibilityState==='visible')act+=n-last;last=n},1000);
document.addEventListener('click',e=>{const v=e.target.closest('[data-v]');if(v)send('video',{v:v.dataset.v});if(e.target.closest('a[href*="'+BH+'"]'))send('book',{max})},true);
let gone=0;const bye=()=>{if(gone)return;gone=1;send('leave',{secs:Math.round(act/1000),max})};
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='hidden')bye();else gone=0});addEventListener('pagehide',bye);
setInterval(()=>{if(document.visibilityState==='visible')send('ping',{secs:Math.round(act/1000),max})},30000);
})();
