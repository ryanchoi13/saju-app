import assert from 'node:assert/strict';
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
const dir=new URL('../assets/dalha-looks/',import.meta.url);
const code=fs.readFileSync(new URL('renderer.js',dir),'utf8');
const {paint,paintRatio,painterFor,coloursFor,LINING}=await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
const registry=JSON.parse(fs.readFileSync(new URL('looks.json',dir),'utf8'));
const px=(...ids)=>new Uint8ClampedArray(ids.flatMap(id=>[id,0,0,255]));
const src=new Uint8ClampedArray(px(0,0,0,0,0)).fill(200);
const out=paint(src,px(0,1,99,101,201),['#3B3C42']);
assert.deepEqual([...out.slice(0,3)],[200,200,200]);                       // 배경은 그대로
assert.deepEqual([...out.slice(4,7)],[0x3B,0x3C,0x42]);                    // 칸 색
assert.deepEqual([...out.slice(8,11)],[0xC6,0xA2,0x7A]);assert.equal(LINING,'#C6A27A');
assert.ok(out[12]>out[4]&&out[16]>out[4]);                                 // 접힌 밑단·박음질은 더 밝다
assert.throws(()=>paint(src,px(0,2,0,0,0),['#3B3C42']),/Missing region/);
// 12/28 겨울 1차 새 그림: 초록 = 천 바탕 대비 밝기. 1 이면 옷 색 그대로, 어두우면 어둡게, 0번 칸은 그대로
const one=Math.round(255/1.35),ratio=paintRatio(new Uint8ClampedArray(12).fill(200),new Uint8ClampedArray([0,0,0,255,1,one,0,255,1,60,0,255]),['#3B6C42']);
assert.deepEqual([...ratio.slice(0,3)],[200,200,200]);assert.ok(Math.abs(ratio[4]-0x3B)<=1&&Math.abs(ratio[5]-0x6C)<=1);assert.ok(ratio[9]<ratio[5]*.6);
// 선은 검정이 아니라 그 옷의 진한 색(12/30 정오님): 밝은 옷은 바탕의 절반쯤, 아주 짙은 옷은 여전히 바탕보다 어둡게
{const line=h=>{const o=paintRatio(new Uint8ClampedArray(8).fill(200),new Uint8ClampedArray([1,one,0,255,1,20,0,255]),[h]);return o[4]/o[0];};assert.ok(line('#EFE8D9')>.45&&line('#EFE8D9')<.62);assert.ok(line('#22252B')<.6);}
assert.throws(()=>paintRatio(new Uint8ClampedArray(4),new Uint8ClampedArray([2,one,0,255]),['#3B3C42']),/Missing region/);
// 12/30 경계 섞기: 파랑의 3비트가 섞는 정도(7 = 절반), 위 4비트가 옆 칸 번호(0 = 그린 색)
{const o=paintRatio(new Uint8ClampedArray(8).fill(200),new Uint8ClampedArray([1,one,7*2+2*16,255,1,one,7*2,255]),['#000000','#646464']);assert.ok(Math.abs(o[0]-50)<=1);assert.ok(Math.abs(o[4]-100)<=1);}
const fresh=registry.filter(e=>e.tone==='ratio');assert.equal(fresh.length, 92);assert.ok(fresh.every(e=>/^(winter[123]|spring1)\//.test(e.source)));
{const e=fresh.find(e=>e.slots.includes('shoes')),n=e.slots.indexOf('shoes')+1,cs=e.slots.map(()=>'#F2EFE8'),px=new Uint8ClampedArray([n,20,0,255]),o=painterFor({drawing:e.id},registry)(new Uint8ClampedArray(4),px,cs),plain=paintRatio(new Uint8ClampedArray(4),px,cs);assert.ok(o[0]>plain[0]);   // 밝은 신발 선은 더 연하게(12/30)
 const dark=e.slots.map(()=>'#22252B');assert.deepEqual([...painterFor({drawing:e.id},registry)(new Uint8ClampedArray(4),px,dark)],[...paintRatio(new Uint8ClampedArray(4),px,dark)]);}assert.equal(painterFor({drawing:registry.find(e=>!e.tone).id},registry),paint);
assert.deepEqual(coloursFor({drawing:registry[0].id,colors:Object.fromEntries(registry[0].slots.map((s,i)=>[s,'#00000'+i]))},registry),registry[0].slots.map((s,i)=>'#00000'+i));
assert.throws(()=>coloursFor({drawing:'none',colors:{}},registry),/Unknown drawing/);
// 화면: 마지막 선택 기억, 행운 색이 쓰인 자리 안내
const store={};globalThis.localStorage={getItem:k=>store[k]??null,setItem:(k,v)=>{store[k]=v;}};
const url='data:text/javascript;base64,'+Buffer.from(code).toString('base64');
const screenCode=fs.readFileSync(new URL('screen.js',dir),'utf8').replace(/from '\.\/renderer\.js[^']*'/,`from '${url}'`).replace("new URL('./',import.meta.url).href","'/'");
const {savedChoice,storageKey,usedIn,describe,colourNote,worn,isBlank}=await import('data:text/javascript;base64,'+Buffer.from(screenCode).toString('base64'));
const payload={options:['casual','business_casual','business_formal'],default:'business_casual'};
assert.equal(savedChoice(payload,'me'),'business_casual');store[storageKey('me')]='business_formal';
assert.equal(savedChoice(payload,'me'),'business_formal');assert.equal(savedChoice(payload,'other'),'business_casual');
store[storageKey('me')]='swim';assert.equal(savedChoice(payload,'me'),'business_casual');
const look={items:[{label:'정장 재킷',color:'그레이',lucky:'B'},{label:'정장 바지',color:'그레이',lucky:'B'},{label:'셔츠',color:'화이트',lucky:null}]};
assert.equal(usedIn(look,'B'),'정장');assert.equal(usedIn(look,'A'),'');assert.equal(describe(look),'그레이 정장 재킷, 그레이 정장 바지, 화이트 셔츠');
// 12/23 설명: 행운 색 옷 → 바지·신발 → 오행 한 줄(예전 길이의 절반쯤)
const pay={apparent_high:-1,lucky:[{name:'네이비',role:'A'},{name:'러스트',role:'B'}]};
const lk={items:[{slot:'over',label:'숏패딩',color:'네이비',lucky:'A'},{slot:'top',label:'니트',color:'브릭 브라운',lucky:'B'},{slot:'bottom',label:'바지',color:'차콜',lucky:null},{slot:'shoes',label:'앵클부츠',color:'블랙',lucky:null}]};
assert.equal(colourNote(pay,lk,'business_casual'),'네이비 숏패딩에 브릭 브라운 니트를 받쳐 입어 보세요. 차콜 바지와 블랙 앵클부츠로 맞추면 그 색이 깔끔하게 살아나요.');
assert.equal(colourNote(pay,lk,'casual',['수(水)의 기운','화(火)의 기운']).endsWith('네이비는 수(水), 브릭 브라운은 화(火)의 기운을 채워 줘요.'),true);
assert.equal(worn(pay,lk,'B').name,'브릭 브라운');assert.equal(worn(pay,{items:[]},'B').name,'러스트');
assert.equal(colourNote({...pay,apparent_high:null},{items:lk.items.map(i=>i.lucky==='B'?{...i,lucky:null}:i)},'casual'),'네이비 숏패딩을 걸쳐 보세요. 차콜 바지와 블랙 앵클부츠로 맞추면 그 색이 깔끔하게 살아나요. 러스트는 이 차림에는 넣지 않았어요.');
// 12/29 정오님: 행운 색이 없는 겉옷도 말한다. 색이 같은 정장은 한 번만
{const it=(slot,label,color,lucky=null)=>({slot,label,color,lucky,hex:'#111111'}),say=items=>colourNote(pay,{items},'casual');
 assert.ok(say([it('outer','코트','차콜'),it('top','터틀넥 니트','와인','A'),it('bottom','면바지','베이지','B'),it('shoes','운동화','화이트')]).startsWith('와인 터틀넥 니트에 베이지 면바지를 맞춰 입어 보세요. 차콜 코트와 화이트 운동화로 맞추면 그 색이 깔끔하게 살아나요.'));
 assert.match(say([it('outer','퀼팅 재킷','차콜'),it('top','니트','와인','A'),it('bottom','청바지','블랙'),it('shoes','첼시부츠','블랙')]),/차콜 퀼팅 재킷, 블랙 청바지와 블랙 첼시부츠로 맞추면/);
 assert.match(say([it('over','코트','샌드 베이지','B'),it('outer','정장 재킷','그레이'),it('top','셔츠','화이트'),it('tie','넥타이','와인','A'),it('bottom','정장 바지','그레이'),it('shoes','구두','블랙')]),/보세요\. 그레이 정장과 블랙 구두로 맞추면/);
 assert.match(say([it('over','코트','블랙'),it('outer','정장 재킷','네이비'),it('tie','넥타이','와인','A'),it('bottom','정장 바지','네이비'),it('shoes','구두','블랙')]),/블랙 코트, 네이비 정장과 블랙 구두로 맞추면/);}
{const it=(slot,label,color,lucky=null)=>({slot,label,color,lucky,hex:'#111111'}),suit=[it('over','코트','차콜'),it('outer','정장 재킷','그레이'),it('bottom','정장 바지','그레이'),it('shoes','구두','블랙')],say=x=>colourNote(pay,{drawing:'m-suit-coat-scarf',items:[...suit,...x]},'business_formal');
 assert.equal(say([it('scarf','머플러','딥 틸','A'),it('scarf_stripe','머플러 무늬','회색빛 세이지','B')]),'딥 틸과 회색빛 세이지가 섞인 헤링본 머플러를 길게 늘어뜨려 보세요. 차콜 코트, 그레이 정장과 블랙 구두로 맞추면 그 색이 깔끔하게 살아나요.');
 assert.ok(say([it('tie','넥타이','와인','A'),it('scarf','머플러','딥 틸','B')]).startsWith('와인 넥타이에 딥 틸 헤링본 머플러를 길게 늘어뜨려 보세요.'));
 assert.match(say([it('tie','넥타이','와인','A'),it('scarf','머플러','그레이')]),/^와인 넥타이를 매 보세요\. .*살아나요\. 추우니 그레이 헤링본 머플러도 길게 늘어뜨려 보세요\./);}
// 안 쓴 색은 '기운을 채워 줘요'라고 하지 않는다 · 옷 색 이름이 같으면 한 번만 말한다
assert.equal(colourNote(pay,{items:lk.items.map(i=>i.lucky==='B'?{...i,lucky:null}:i)},'casual',['수(水)의 기운','화(火)의 기운']).endsWith('러스트는 이 차림에는 넣지 않았어요. 네이비는 수(水)의 기운을 채워 줘요.'),true);
assert.equal(colourNote(pay,{items:lk.items.map(i=>i.lucky?{...i,color:'그레이'}:i)},'casual',['목(木)의 기운','화(火)의 기운']).endsWith('그레이가 목(木)과 화(火)의 기운을 채워 줘요.'),true);
// 12/25 빈칸: 그림은 폰이 비울 수 있는 canvas 가 아니라 img 로 넣고, 다 투명하면 실패로 본다
assert.equal(isBlank(new Uint8ClampedArray(8)),true);assert.equal(isBlank(new Uint8ClampedArray([0,0,0,0,9,9,9,255])),false);
assert.match(screenCode,/<img class="codi-picture"/);assert.doesNotMatch(screenCode,/<canvas/);
console.log('codi looks renderer ok',registry.length);
