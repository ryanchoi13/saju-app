/** 오늘의 코디 화면(2026-12-20). daily_fortune.codi_looks 를 받아 카드 안을 그린다.
 * 평일: 캐주얼·오피스 캐주얼·정장 중 선택(처음 오피스 캐주얼, 마지막 선택 기억). 주말·공휴일: 캐주얼 하나.
 * 값이 없으면 화면은 예전처럼 행운 색 두 개만 보여 준다(index.html renderOutfitTrack). */
import {painterFor,coloursFor} from './renderer.js?v=20261228-1';
const VERSION='20261229-2';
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
 while(w/2>=size*1.5){const [half,hx]=sheet(Math.round(w/2),Math.round(w/2*ratio));hx.drawImage(src,0,0,half.width,half.height);src=half;w=half.width;}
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
const eunNeun=w=>jo(w,'은/는');
// 행운 색을 넣은 옷 한 벌일 때 끝맺는 꼴 / 두 번째 옷일 때(앞의 옷에 ○○을 ~)
const WEAR_AS={over:'걸쳐 보세요',outer:'걸쳐 보세요',suit:'갖춰 입어 보세요',top:'받쳐 입어 보세요',bottom:'맞춰 입어 보세요',
 scarf:'둘러 보세요',cap:'써 보세요',bag:'들어 보세요',shoes:'신어 보세요',tie:'매 보세요'};
const ORDER=['over','outer','suit','top','bottom','scarf','scarf_stripe','cap','tie','bag','shoes'];
/** 행운 색이 실제로 들어간 옷의 색 이름·색값(12/22 정오님: '러스트'보다 옷에 쓴 '브릭 브라운'이 낫다). 안 쓰였으면 행운 색 그대로 */
export function worn(payload,look,role){
 const c=payload.lucky.find(x=>x.role===role)||{};
 const hit=(look.items||[]).filter(i=>i.lucky===role).sort((a,b)=>ORDER.indexOf(a.slot)-ORDER.indexOf(b.slot))[0];
 return hit?{name:hit.color,hex:hit.hex||c.hex,used:true}:{name:c.name,hex:c.hex,used:false};
}
/** 설명(12/23 정오님: 절반으로 줄이고 되풀이 없이). 색을 어디에 쓰는지 → 왜 어울리는지 → 오행 한 줄 */
export function colourNote(payload,look,tpo,reasons=[]){
 const stripe=(look.items||[]).find(i=>i.slot==='scarf_stripe'),items=(look.items||[]).filter(i=>i!==stripe),drape=/^m-suit-.*-scarf$/.test(look.drawing||'');const suit=items.filter(i=>/^정장 (재킷|바지)$/.test(i.label));
 const lucky=[];const seen=new Set();
 for(const i of items){if(!i.lucky)continue;
  let slot=i.slot,label=i.label;
  if(suit.length===2&&suit.includes(i)&&suit.every(x=>x.lucky===i.lucky)){slot='suit';label='정장';}
  const key=i.lucky+label;if(seen.has(key))continue;seen.add(key);
  lucky.push({slot:WEAR_AS[slot]?slot:'top',text:`${i.color} ${label}`});}
 lucky.sort((a,b)=>ORDER.indexOf(a.slot)-ORDER.indexOf(b.slot));
 const out=[],[first,second]=lucky;
 const muffler=drape&&items.find(i=>i.slot==='scarf'),worn2=lucky.find(x=>x.slot!=='scarf'),long='헤링본 머플러를 길게 늘어뜨려 보세요.',mixed=w=>jo(w,'이/가')+' 섞인';
 // 12/29 정오님: 정장 머플러는 말지 않고 길게 늘어뜨린다. 헤링본 빗살(stripe)은 행운 색일 때만 온다
 if(muffler&&stripe&&!worn2)out.push(`${jo(muffler.color,'과/와')} ${mixed(stripe.color)} ${long}`);
 else if(muffler&&stripe)out.push(`${worn2.text}에 ${mixed(stripe.color)} ${muffler.color} ${long}`);
 else if(muffler&&muffler.lucky)out.push(`${worn2?worn2.text+'에 ':''}${muffler.color} ${long}`);
 else if(second)out.push(`${first.text}에 ${jo(second.text,'을/를')} ${second.slot==='outer'||second.slot==='suit'?'받쳐 입어 보세요':WEAR_AS[second.slot]}.`);
 else if(first)out.push(`${jo(first.text,'을/를')} ${WEAR_AS[first.slot]}.`);
 // 행운 색이 없는 옷: 맨 겉옷(12/29 정오님) → 바지 → 신발. 위아래가 같은 색 정장은 '정장'으로 묶는다
 const plain=s=>items.find(i=>i.slot===s&&!i.lucky),name=i=>`${i.color} ${i.label}`;
 const whole=suit.length===2&&suit.every(i=>!i.lucky)&&suit[0].color===suit[1].color;
 const coat=whole?plain('over'):plain('over')||plain('outer');
 const rest=[coat&&name(coat),whole?`${suit[0].color} 정장`:plain('bottom')&&name(plain('bottom')),plain('shoes')&&name(plain('shoes'))].filter(Boolean);
 if(rest.length){const last=jo(rest.pop(),'으로/로');if(rest.length)rest.push(jo(rest.pop(),'과/와'));
  out.push(`${rest.length?rest.join(', ')+' ':''}${last} 맞추면 ${lucky.length?'그 색이 깔끔하게 살아나요':'깔끔해요'}.`);}
 if(muffler&&!muffler.lucky&&!stripe)out.push(`추우니 ${muffler.color} 헤링본 머플러도 길게 늘어뜨려 보세요.`);
 const unused=payload.lucky.filter(c=>!(look.items||[]).some(i=>i.lucky===c.role)).map(c=>c.name);
 if(unused.length)out.push(`${eunNeun(unused.join('·'))} 이 차림에는 넣지 않았어요.`);
 const why=payload.lucky.map((c,n)=>reasons[n]&&!unused.includes(c.name)?[eunNeun(worn(payload,look,c.role).name),reasons[n]]:null).filter(Boolean);
 if(why.length===2&&why[0][0]===why[1][0]&&why[0][1]!==why[1][1]&&why.every(w=>/의 기운$/.test(w[1])))out.push(`${jo(worn(payload,look,'A').name,'이/가')} ${jo(why[0][1].replace(/의 기운$/,'').replace(/\(.*/,''),'과/와').slice(-1)==='과'?why[0][1].replace(/의 기운$/,'')+'과':why[0][1].replace(/의 기운$/,'')+'와'} ${why[1][1]}을 채워 줘요.`);
 else if(why.length===2&&why.every(w=>/의 기운$/.test(w[1])))out.push(why[0][1]===why[1][1]?`두 색 모두 ${why[0][1]}을 채워 줘요.`:`${why[0][0]} ${why[0][1].replace(/의 기운$/,'')}, ${why[1][0]} ${why[1][1]}을 채워 줘요.`);
 else if(why.length)out.push(why.map(w=>`${w[0]} ${jo(w[1],'을/를')}`).join(', ')+' 채워 줘요.');
 return out.join(' ');
}
function lookHtml(payload,look,reasons=[],tpo=''){
 const colours=payload.lucky.map(c=>{const w=worn(payload,look,c.role);return `<li><i style="background:${hex(w.hex)}"></i><strong>${esc(w.name)}</strong></li>`;}).join('');
 // 12/22 정오님 레이아웃 기준(dalha-research outbox/2026-12-22-13): 그림 왼쪽 약 55%, 오른쪽 패널(제목·행운 색). 설명은 길어서 그림 아래 전체 폭.
 // '옷과 색 자세히 보기'는 설명과 겹쳐 뺐다(12/22 정오님)
 return `<div class="codi-card"><figure class="codi-figure"><img class="codi-picture" alt="${esc(look.tpo_label)} 코디. ${esc(describe(look))}" width="500" height="768"><p class="codi-status" role="status">그림을 불러오고 있어요</p></figure>
 <div class="codi-panel"><h4 class="codi-label codi-title">오늘의 추천 코디</h4><p class="codi-value">${esc(look.tpo_label)}</p>
 <p class="codi-label">오늘의 행운 색상</p><ul class="codi-lucky" aria-label="오늘의 행운 색">${colours}</ul></div><p class="codi-desc codi-desc-wide">${esc(colourNote(payload,look,tpo,reasons))}</p></div>`;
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
  body.innerHTML=lookHtml(payload,look,reasons,choice);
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
