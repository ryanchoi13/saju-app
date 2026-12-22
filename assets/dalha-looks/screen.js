/** 오늘의 코디 화면(2026-12-20). daily_fortune.codi_looks 를 받아 카드 안을 그린다.
 * 평일: 캐주얼·오피스 캐주얼·정장 중 선택(처음 오피스 캐주얼, 마지막 선택 기억). 주말·공휴일: 캐주얼 하나.
 * 값이 없으면 화면은 예전처럼 행운 색 두 개만 보여 준다(index.html renderOutfitTrack). */
import {paint,coloursFor} from './renderer.js?v=20261222-2';
const VERSION='20261222-2';
const DEFAULT_BASE=new URL('./',import.meta.url).href;
const pictures=new Map();let registry=null;
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const hex=v=>/^#[0-9a-f]{6}$/i.test(v||'')?v:'#D9D5CB';
const memory=new Map();
export const storageKey=owner=>'dalha_codi_tpo:'+(owner||'guest');
export function savedChoice(payload,owner){
 let value=memory.get(storageKey(owner));
 try{value=localStorage.getItem(storageKey(owner))||value;}catch(_){}
 return payload.options.includes(value)?value:payload.default;
}
function remember(owner,value){memory.set(storageKey(owner),value);try{localStorage.setItem(storageKey(owner),value);}catch(_){}}
async function getRegistry(base){
 if(!registry)registry=fetch(base+'looks.json?v='+VERSION).then(r=>{if(!r.ok)throw new Error('looks.json '+r.status);return r.json();}).catch(e=>{registry=null;throw e;});
 return registry;
}
function pixels(src){
 if(!pictures.has(src))pictures.set(src,new Promise((ok,no)=>{const im=new Image();im.onload=()=>{const c=document.createElement('canvas');c.width=im.naturalWidth;c.height=im.naturalHeight;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(im,0,0);ok(x.getImageData(0,0,c.width,c.height));};im.onerror=()=>{pictures.delete(src);no(new Error('image '+src));};im.src=src;}));
 return pictures.get(src);
}
export async function draw(canvas,look,base=DEFAULT_BASE){
 const [list,art,mask]=await Promise.all([getRegistry(base),pixels(base+look.drawing+'.webp?v='+VERSION),pixels(base+look.drawing+'-layers.png?v='+VERSION)]);
 const out=paint(art.data,mask.data,coloursFor(look,list));
 // 12/22 정오님(PC에서 선이 우둘투둘): 768 그림을 화면 크기로 브라우저가 대충 줄이면 가는 선이 계단처럼 보인다.
 // 화면에 보일 크기(기기 화소 비율 포함)로 직접 반씩 줄여 그린다.
 const full=document.createElement('canvas');full.width=art.width;full.height=art.height;full.getContext('2d').putImageData(new ImageData(out,art.width,art.height),0,0);
 const want=Math.round((canvas.clientWidth||0)*(window.devicePixelRatio||1));
 const size=want>0&&want<art.width?want:art.width;
 let src=full,w=art.width;
 while(w/2>=size*1.5){const half=document.createElement('canvas');half.width=half.height=Math.round(w/2);const hx=half.getContext('2d');hx.imageSmoothingEnabled=true;hx.imageSmoothingQuality='high';hx.drawImage(src,0,0,half.width,half.height);src=half;w=half.width;}
 canvas.width=canvas.height=size;const cx=canvas.getContext('2d');cx.imageSmoothingEnabled=true;cx.imageSmoothingQuality='high';cx.drawImage(src,0,0,size,size);
}
/** 행운 색이 들어간 옷 이름. 정장 재킷·바지는 '정장'으로 묶는다. */
export function usedIn(look,role){
 const labels=look.items.filter(i=>i.lucky===role).map(i=>i.label.replace(/^정장 (재킷|바지)$/,'정장'));
 return [...new Set(labels)].join(', ');
}
export function describe(look){return look.items.map(i=>`${i.color} ${i.label}`).join(', ');}
/** 받침 따라 은/는 */
const eunNeun=w=>{const c=String(w||'').trim().slice(-1).charCodeAt(0)-0xAC00;return w+(c>=0&&c<11172&&c%28?'은':'는');};
/** 패널 설명(2026-12-22 레이아웃 기준): 행운 색을 어디에 썼는지 한두 문장 */
export function colourNote(payload,look){
 const used=[],unused=[];
 payload.lucky.forEach(c=>{const where=usedIn(look,c.role);if(where)used.push(`${eunNeun(c.name)} ${where}에`);else unused.push(c.name);});
 const out=[];
 if(used.length)out.push(used.join(', ')+' 넣었어요.');
 if(unused.length)out.push(eunNeun(unused.join('·'))+' 이 차림에는 넣지 않았어요.');
 return out.join(' ');
}
function lookHtml(payload,look,reasons=[]){
 const colours=payload.lucky.map(c=>`<li><i style="background:${hex(c.hex)}"></i><strong>${esc(c.name)}</strong></li>`).join('');
 const items=look.items.map(i=>`<li><i style="background:${hex(i.hex)}"></i><span>${esc(i.label)}</span><b>${esc(i.color)}</b></li>`).join('');
 const why=reasons.filter(Boolean).map(r=>`<li class="codi-why">${esc(r)}</li>`).join('');
 // 12/22 정오님 레이아웃 기준(dalha-research outbox/2026-12-22-13): 그림 왼쪽 약 55%, 오른쪽 패널(제목·행운 색·설명)
 return `<div class="codi-card"><figure class="codi-figure"><canvas role="img" aria-label="${esc(look.tpo_label)} 코디. ${esc(describe(look))}" width="768" height="768"></canvas><p class="codi-status" role="status">그림을 불러오고 있어요</p></figure>
 <div class="codi-panel"><h4 class="codi-title">오늘의 추천 코디<small>${esc(look.tpo_label)}</small></h4>
 <p class="codi-label">오늘의 행운 색상</p><ul class="codi-lucky" aria-label="오늘의 행운 색">${colours}</ul>
 <p class="codi-desc">${esc(colourNote(payload,look))}</p></div></div>
 <details class="codi-items"><summary><span>옷과 색 자세히 보기</span><i class="fold-caret" aria-hidden="true"></i></summary><ul>${items}${why}</ul></details>`;
}
export function mount(root,payload,{owner=null,reasons=[],base=DEFAULT_BASE}={}){
 if(!root)return;
 const usable=payload&&payload.options?.length&&payload.options.every(t=>payload.looks?.[t]);
 root.hidden=!usable;if(!usable){root.replaceChildren();return;}
 const off=payload.day_kind==='day_off';let choice=off?payload.options[0]:savedChoice(payload,owner),turn=0;
 // 날씨 안내 문장은 빼 둔다(2026-12-20 정오님). 온도 값 payload.apparent_high 는 그대로 온다.
 root.innerHTML=`${off?'<p class="codi-note">쉬는 날 코디예요</p>':`<div class="codi-tabs" role="radiogroup" aria-label="오늘의 차림">${payload.options.map(t=>`<button type="button" role="radio" data-tpo="${esc(t)}">${esc(payload.looks[t].tpo_label)}</button>`).join('')}</div>`}<div class="codi-body"></div>`;
 const body=root.querySelector('.codi-body'),tabs=[...root.querySelectorAll('[data-tpo]')];
 async function picture(look,mine){
  const canvas=body.querySelector('canvas'),status=body.querySelector('.codi-status');
  status.hidden=false;status.textContent='그림을 불러오고 있어요';
  try{await draw(canvas,look,base);if(mine!==turn)return;canvas.classList.add('ready');status.hidden=true;}
  catch(error){if(mine!==turn)return;console.warn('DALHA codi:',error.message);status.textContent='그림을 불러오지 못했어요. ';const again=document.createElement('button');again.type='button';again.textContent='다시 불러오기';again.onclick=()=>picture(look,mine);status.appendChild(again);}
 }
 function show(){
  const open=body.querySelector('details')?.open,look=payload.looks[choice];
  tabs.forEach(b=>{const on=b.dataset.tpo===choice;b.setAttribute('aria-checked',String(on));b.tabIndex=on?0:-1;});
  body.innerHTML=lookHtml(payload,look,reasons);if(open)body.querySelector('details').open=true;
  picture(look,++turn);
 }
 function pick(value,focus){choice=value;remember(owner,value);show();if(focus)tabs.find(b=>b.dataset.tpo===value)?.focus();}
 tabs.forEach((b,i)=>{b.onclick=()=>pick(b.dataset.tpo);b.onkeydown=e=>{const step={ArrowRight:1,ArrowDown:1,ArrowLeft:-1,ArrowUp:-1}[e.key];if(!step)return;e.preventDefault();pick(tabs[(i+step+tabs.length)%tabs.length].dataset.tpo,true);};});
 show();
}
if(typeof window!=='undefined'){
 window.DalhaCodi={mount};
 const wait=window.dalhaCodiPending;if(wait){window.dalhaCodiPending=null;mount(...wait);}
}
