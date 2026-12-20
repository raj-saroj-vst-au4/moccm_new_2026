/* MOCCM shared navigation, tabs, date handling and local-asset fallback. */
(() => {
  'use strict';
  const nav = document.querySelector('#site-nav');
  const toggle = document.querySelector('.nav-toggle');
  function closeDropdown(item) {
    const btn = item.querySelector(':scope > .dropdown-trigger');
    const menu = item.querySelector(':scope > .dropdown-menu');
    if (btn && menu) {btn.setAttribute('aria-expanded','false'); menu.hidden = true;}
    item.classList.remove('dropdown-open');
    item.querySelectorAll('.has-dropdown').forEach(child => {const b=child.querySelector(':scope > .dropdown-trigger'),m=child.querySelector(':scope > .dropdown-menu');if(b&&m){b.setAttribute('aria-expanded','false');m.hidden=true;}child.classList.remove('dropdown-open');});
  }
  function setMobile(open) {if(!nav || !toggle)return;nav.classList.toggle('open',open);toggle.setAttribute('aria-expanded',String(open));if(!open)nav.querySelectorAll('.has-dropdown').forEach(closeDropdown);}
  if(nav && toggle){
    toggle.addEventListener('click',()=>setMobile(!nav.classList.contains('open')));
    nav.querySelectorAll('.has-dropdown').forEach(item=>{
      const btn=item.querySelector(':scope > .dropdown-trigger'),menu=item.querySelector(':scope > .dropdown-menu');if(!btn||!menu)return;
      function open(){Array.from(item.parentElement.children).filter(x=>x!==item&&x.classList.contains('has-dropdown')).forEach(closeDropdown);menu.hidden=false;btn.setAttribute('aria-expanded','true');item.classList.add('dropdown-open');}
      btn.addEventListener('click',()=>{menu.hidden?open():closeDropdown(item)});
      item.addEventListener('mouseenter',()=>{if(matchMedia('(min-width:1101px) and (hover:hover) and (pointer:fine)').matches)open()});
      item.addEventListener('mouseleave',()=>{if(matchMedia('(min-width:1101px) and (hover:hover) and (pointer:fine)').matches&&!item.contains(document.activeElement))closeDropdown(item)});
      item.addEventListener('focusout',e=>{if(!item.contains(e.relatedTarget)&&matchMedia('(min-width:1101px)').matches)closeDropdown(item)});
    });
    nav.addEventListener('click',e=>{if(e.target.closest('a')&&matchMedia('(max-width:1100px)').matches)setMobile(false)});
    document.addEventListener('click',e=>{if(!nav.contains(e.target)&&!toggle.contains(e.target))setMobile(false)});
    document.addEventListener('keydown',e=>{if(e.key==='Escape'){const opened=Array.from(nav.querySelectorAll('.dropdown-open')).pop();if(opened){closeDropdown(opened);opened.querySelector(':scope > .dropdown-trigger').focus()}else if(nav.classList.contains('open')){setMobile(false);toggle.focus()}}});
  }
  document.querySelectorAll('[data-tabs]').forEach(group=>{
    const list=group.querySelector('[role=tablist]'),tabs=Array.from(group.querySelectorAll('[role=tab]'));if(!list||!tabs.length)return;
    function activate(i,focus=false){tabs.forEach((t,j)=>{t.setAttribute('aria-selected',String(i===j));t.tabIndex=i===j?0:-1;const p=document.getElementById(t.getAttribute('aria-controls'));if(p)p.hidden=i!==j;});if(focus)tabs[i].focus();}
    list.hidden=false;group.classList.add('tabs-on');activate(0);
    tabs.forEach((t,i)=>{t.addEventListener('click',()=>activate(i));t.addEventListener('keydown',e=>{let n=i;if(e.key==='ArrowRight')n=(i+1)%tabs.length;else if(e.key==='ArrowLeft')n=(i+tabs.length-1)%tabs.length;else if(e.key==='Home')n=0;else if(e.key==='End')n=tabs.length-1;else return;e.preventDefault();activate(n,true);});});
  });
  const up=document.getElementById('home-upcoming'),past=document.getElementById('home-past');
  if(up&&past){const now=new Date();const today=[now.getFullYear(),String(now.getMonth()+1).padStart(2,'0'),String(now.getDate()).padStart(2,'0')].join('-');const cards=[...up.querySelectorAll('.event-card'),...past.querySelectorAll('.event-card')];cards.filter(c=>c.dataset.eventDate>=today).sort((a,b)=>a.dataset.eventDate.localeCompare(b.dataset.eventDate)).forEach(c=>up.append(c));cards.filter(c=>c.dataset.eventDate<today).sort((a,b)=>b.dataset.eventDate.localeCompare(a.dataset.eventDate)).forEach(c=>past.append(c));document.getElementById('home-no-upcoming').hidden=!!up.children.length;}
  function fallback(img){
    if(img.dataset.fallbackDone)return;img.dataset.fallbackDone='1';
    const brand=img.closest('.brand');if(brand){img.hidden=true;brand.classList.add('has-missing');return;}
    const portrait=img.closest('.person,.pic-profile');const replacement=document.createElement('div');replacement.className='asset-fallback'+(portrait?' portrait':'');replacement.setAttribute('role','img');replacement.setAttribute('aria-label',img.alt?img.alt+' — image unavailable':'Image unavailable');
    if(portrait){const name=(portrait.querySelector('h3,h4')?.textContent||'MOCCM').trim().replace(/^(Prof\.|Dr\.|Mr\.|Ms\.)\s*/,'');const initials=name.split(/\s+/).filter(Boolean).slice(0,2).map(p=>p[0]).join('');const strong=document.createElement('strong');strong.textContent=initials;const small=document.createElement('small');small.textContent='Photo unavailable';replacement.append(strong,small);}else{replacement.textContent='MOCCM / IMAGE UNAVAILABLE';}
    img.replaceWith(replacement);
  }
  document.querySelectorAll('[data-expires]').forEach(el=>{const d=new Date();const today=[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');if(today>el.dataset.expires)el.hidden=true;});
  document.querySelectorAll('img').forEach(img=>{img.addEventListener('error',()=>fallback(img),{once:true});if(img.complete&&img.naturalWidth===0)fallback(img);});
})();

/* Accessible carousel. Pauses while hovered/focused, or when tab is hidden. */
(() => {
 const root=document.querySelector('[data-carousel]');if(!root)return;
 const slides=[...root.querySelectorAll('[data-slide]')], dots=[...root.querySelectorAll('[data-go]')], controls=root.querySelector('.carousel-controls'), pause=root.querySelector('[data-pause]');
 let index=0,timer,stopped=matchMedia('(prefers-reduced-motion: reduce)').matches,hovered=false,focused=false;
 function schedule(){clearTimeout(timer);if(!stopped&&!hovered&&!focused&&!document.hidden)timer=setTimeout(()=>show(index+1),8500);}
 function show(i){index=(i+slides.length)%slides.length;slides.forEach((s,j)=>{s.hidden=j!==index;s.classList.remove('is-entering');});slides[index].classList.add('is-entering');dots.forEach((b,j)=>{if(j===index)b.setAttribute('aria-current','true');else b.removeAttribute('aria-current');});schedule();}
 function updatePause(){pause.textContent=stopped?'▶':'Ⅱ';pause.setAttribute('aria-label',stopped?'Start automatic rotation':'Pause automatic rotation');}
 controls.hidden=false;dots.forEach((b,i)=>b.addEventListener('click',()=>show(i)));root.querySelector('[data-prev]').addEventListener('click',()=>show(index-1));root.querySelector('[data-next]').addEventListener('click',()=>show(index+1));pause.addEventListener('click',()=>{stopped=!stopped;updatePause();schedule();});root.addEventListener('mouseenter',()=>{hovered=true;schedule();});root.addEventListener('mouseleave',()=>{hovered=false;schedule();});root.addEventListener('focusin',()=>{focused=true;schedule();});root.addEventListener('focusout',e=>{if(!root.contains(e.relatedTarget)){focused=false;schedule();}});document.addEventListener('visibilitychange',schedule);updatePause();schedule();
})();

/* Market feed adapter. No vendor data, key or fake quotes included. */
(() => {
 const root=document.querySelector('[data-market-pulse]');if(!root)return;
 const status=root.querySelector('#market-status'), tiles=[...root.querySelectorAll('[data-quote]')];
 const labels=tiles.map(t=>t.querySelector('[data-change]').textContent);
 const fmt=new Intl.NumberFormat('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2});
 function reset(message){status.textContent=message;tiles.forEach((t,i)=>{t.querySelector('[data-value]').textContent='View quote';const c=t.querySelector('[data-change]');c.textContent=labels[i];c.className='';t.querySelector('[data-time]').hidden=true;});}
 async function refresh(){try{const res=await fetch('assets/market-quotes.json',{cache:'no-store'});if(!res.ok)throw Error('Feed unavailable');const data=await res.json();if(data.enabled!==true){reset('Official market links · quote feed not connected');return;}if(typeof data.source!=='string'||!data.source.trim()||!Array.isArray(data.quotes))throw Error('Invalid data');let count=0;reset('Official market links');for(const t of tiles){const q=data.quotes.find(q=>q.id===t.dataset.quote);if(!q||!Number.isFinite(q.value)||!Number.isFinite(q.changePercent)||!['Realtime','Delayed','Closing'].includes(q.type)||typeof q.asOf!=='string'||!/(Z|[+-]\d{2}:\d{2})$/.test(q.asOf))continue;const date=new Date(q.asOf);if(!Number.isFinite(date.getTime())||date.getTime()>Date.now()+60000)continue;let stale=q.type==='Realtime'&&Date.now()-date.getTime()>120000;t.querySelector('[data-value]').textContent=fmt.format(q.value);const c=t.querySelector('[data-change]');c.textContent=(q.changePercent>0?'+':'')+q.changePercent.toFixed(2)+'% · '+(stale?'Last available':q.type);c.className=q.changePercent>0?'up':q.changePercent<0?'down':'';const time=t.querySelector('[data-time]');time.textContent=new Intl.DateTimeFormat('en-IN',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',hour12:false}).format(date)+' IST';time.hidden=false;count++;}status.textContent=count?'Source: '+data.source+' · '+count+'/'+tiles.length+' quotes':'Quotes unavailable · official links';}catch{reset('Quote feed unavailable · official market links');}}
 if(location.protocol==='http:'||location.protocol==='https:'){refresh();setInterval(refresh,60000);}
})();
