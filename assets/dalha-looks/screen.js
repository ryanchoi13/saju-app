/** 오늘의 코디 화면(2026-12-20). daily_fortune.codi_looks 를 받아 카드 안을 그린다.
 * 평일: 캐주얼·오피스 캐주얼·정장 중 선택(처음 오피스 캐주얼, 마지막 선택 기억). 주말·공휴일: 캐주얼 하나.
 * 값이 없으면 화면은 예전처럼 행운 색 두 개만 보여 준다(index.html renderOutfitTrack). */
import {painterFor,coloursFor} from './renderer.js?v=20261231-30';
const VERSION='20261231-30';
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
// 12/25: 화면의 canvas 는 앱이 뒤로 갔다 오면 폰이 내용을 비울 수 있고, 그러면 오류 없이 빈칸으로 남는다.
// 그래서 메모리에서 그린 뒤 보통 이미지(img)로 넣는다. 가속을 끈 canvas(willReadFrequently)라 그리는 동안에도 비지 않는다.
const sheet=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d',{willReadFrequently:true});x.imageSmoothingEnabled=true;x.imageSmoothingQuality='high';return [c,x];};
export const isBlank=data=>{for(let i=3;i<data.length;i+=4)if(data[i])return false;return true;};
export async function draw(img,look,base=DEFAULT_BASE){
 const [list,art,mask]=await Promise.all([getRegistry(base),pixels(base+look.drawing+'.webp?v='+VERSION),pixels(base+look.drawing+'-layers.png?v='+VERSION)]);
 const out=painterFor(look,list)(art.data,mask.data,coloursFor(look,list));
 // 12/22 정오님(PC에서 선이 우둘투둘): 768 그림을 화면 크기로 브라우저가 대충 줄이면 가는 선이 계단처럼 보인다.
 // 화면에 보일 크기(기기 화소 비율 포함)로 직접 반씩 줄여 그린다.
 const [full,fx]=sheet(art.width,art.height);fx.putImageData(new ImageData(out,art.width,art.height),0,0);
 const want=Math.round((img.clientWidth||0)*(window.devicePixelRatio||1));
 const size=want>0&&want<art.width?want:art.width,ratio=art.height/art.width;   // 12/23 세로 그림(500×768)
 let src=full,w=art.width;
 while(w/2>=size*(w>=1000?1:1.5)){const [half,hx]=sheet(Math.round(w/2),Math.round(w/2*ratio));hx.drawImage(src,0,0,half.width,half.height);src=half;w=half.width;}
 const [last,cx]=sheet(size,Math.round(size*ratio));cx.drawImage(src,0,0,last.width,last.height);
 if(isBlank(cx.getImageData(0,0,last.width,last.height).data))throw new Error('blank picture '+look.drawing);
 await new Promise((ok,no)=>{img.onload=ok;img.onerror=()=>no(new Error('picture '+look.drawing));img.src=last.toDataURL('image/png');});
}
/** 행운 색이 들어간 옷 이름. 정장 재킷·바지는 '정장'으로 묶는다. */
export function usedIn(look,role){
 const labels=look.items.filter(i=>i.lucky===role).map(i=>i.label.replace(/^정장 (재킷|바지)$/,'정장'));
 return [...new Set(labels)].join(', ');
}
export function describe(look){return look.items.map(i=>`${i.color} ${i.label}`).join(', ');}
/** 받침 조사: pair = '은/는' | '을/를' | '과/와' | '이/가' | '으로/로' */
const jo=(w,pair)=>{const c=String(w||'').trim().slice(-1).charCodeAt(0)-0xAC00,has=c>=0&&c<11172&&c%28,[x,y]=pair.split('/');
 if(pair==='으로/로')return w+(has&&c%28!==8?x:y);return w+(has?x:y);};
const ORDER=['over','outer','suit','top','bottom','scarf','scarf_stripe','cap','tie','bag','shoes'];
/** 행운 색이 실제로 들어간 옷의 색 이름·색값(12/22 정오님: '러스트'보다 옷에 쓴 '브릭 브라운'이 낫다). 안 쓰였으면 행운 색 그대로 */
export function worn(payload,look,role){
 const c=payload.lucky.find(x=>x.role===role)||{};
 const hit=(look.items||[]).filter(i=>i.lucky===role).sort((a,b)=>ORDER.indexOf(a.slot)-ORDER.indexOf(b.slot))[0];
 return hit?{name:hit.color,hex:hit.hex||c.hex,used:true}:{name:c.name,hex:c.hex,used:false};
}
const SUIT=/^정장 (재킷|바지|치마)$/,TAKE_OFF=/코트|패딩|무스탕|플리스|바람막이/;
/** 행운 색 이름 아래 작은 글씨: 어느 옷에 있는지와 오행. 예) 넥타이 · 토(土) */
export function whereNote(look,role,reason=''){
 const labels=[...new Set((look.items||[]).filter(i=>i.lucky===role).map(i=>i.slot==='scarf_stripe'?'머플러':i.label.replace(SUIT,'정장')))].slice(0,2);
 const element=/의 기운$/.test(reason)?reason.replace(/의 기운$/,''):'';
 return [labels.join(', ')||'이 차림엔 없어요',element].filter(Boolean).join(' · ');
}
/** 한마디(12/31 정오님: 글이 너무 길다, 뻔한 얘기 말고 실속 있게). 그림에 보이는 것은 다시 말하지 않는다.
 * 그 차림에 실제로 맞는 말만 후보로 두고 하나를 고른다. 같은 차림이면 늘 같은 말이 나온다. */
export function codiTip(payload,look){
 const items=look.items||[],used=items.filter(i=>i.lucky),slot=s=>used.find(i=>i.slot===s),tips=[];
 const cold=items.some(i=>/^(코트|숏패딩|롱패딩|미들 패딩|무스탕|머플러)$/.test(i.label));
 const missing=payload.lucky.find(c=>!used.some(i=>i.lucky===c.role));
 if(missing)return `${jo(missing.name,'은/는')} 양말이나 작은 소품으로 더해 보세요.`;
 const coat=items.find(i=>['over','outer'].includes(i.slot)&&TAKE_OFF.test(i.label));
 const inside=used.find(i=>i!==coat&&['tie','top','outer','bottom'].includes(i.slot)),name=i=>i.label.replace(SUIT,'정장');
 if(coat&&coat.lucky&&inside)tips.push(`실내에서 ${jo(coat.label,'을/를')} 벗어도 ${name(inside)}에 행운 색이 남아요.`);
 if(coat&&coat.lucky&&!inside)tips.push(`${jo(coat.label,'을/를')} 벗는 자리라면 같은 색 소품을 하나 챙겨 보세요.`);
 if(slot('tie')&&!(coat&&coat.lucky))tips.push('재킷 단추를 열면 넥타이 색이 더 잘 보여요.');
 const over=items.find(i=>i.slot==='over')||items.find(i=>i.slot==='outer');
 if(slot('top')&&over&&!over.lucky)tips.push(`${over.label} 앞을 열면 ${name(slot('top'))} 색이 더 잘 보여요.`);
 if(slot('bag'))tips.push('가방에 행운 색이 있으니 옷은 다르게 입어도 괜찮아요.');
 const big=['over','outer','bottom','top'].map(slot).find(Boolean);
 if(big){const has=l=>items.some(i=>i.slot===l),same=SUIT.test(big.label)&&has('tie')&&!slot('tie')?'넥타이':cold?(has('scarf')?'장갑':'머플러'):'양말';
  tips.push(`${big.color} ${jo(name(big),'이/가')} 없으면 같은 색 ${jo(same,'으로/로')} 대신해도 돼요.`);}
 if(!tips.length)return '';
 let n=0;for(const c of describe(look))n=(n*31+c.charCodeAt(0))>>>0;
 return tips[n%tips.length];
}
function lookHtml(payload,look,reasons=[]){
 const colours=payload.lucky.map((c,n)=>{const w=worn(payload,look,c.role);return `<li><i style="background:${hex(w.hex)}"></i><span><strong>${esc(w.name)}</strong><small>${esc(whereNote(look,c.role,reasons[n]))}</small></span></li>`;}).join('');
 const tip=codiTip(payload,look);
 // 12/31 정오님: 제목은 다른 카드처럼 왼쪽 위(index.html .dh-head). 왼쪽에 행운 색상과 한마디, 오른쪽에 그림
 return `<div class="codi-card"><div class="codi-panel"><p class="codi-label">오늘의 행운 색상</p><ul class="codi-lucky" aria-label="오늘의 행운 색">${colours}</ul>${tip?`<p class="codi-desc">${esc(tip)}</p>`:''}</div>
 <figure class="codi-figure"><img class="codi-picture" alt="${esc(look.tpo_label)} 코디. ${esc(describe(look))}" width="500" height="768"><p class="codi-status" role="status">그림을 불러오고 있어요</p></figure></div>`;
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
  const img=body.querySelector('.codi-picture'),status=body.querySelector('.codi-status');
  status.hidden=false;status.textContent='그림을 불러오고 있어요';
  try{await draw(img,look,base);if(mine!==turn)return;img.classList.add('ready');status.hidden=true;}
  catch(error){if(mine!==turn)return;console.warn('DALHA codi:',error.message);status.textContent='그림을 불러오지 못했어요. ';const again=document.createElement('button');again.type='button';again.textContent='다시 불러오기';again.onclick=()=>picture(look,mine);status.appendChild(again);}
 }
 function show(){
  const look=payload.looks[choice];
  tabs.forEach(b=>{const on=b.dataset.tpo===choice;b.setAttribute('aria-checked',String(on));b.tabIndex=on?0:-1;});
  body.innerHTML=lookHtml(payload,look,reasons);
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
