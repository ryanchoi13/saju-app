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
const fresh=registry.filter(e=>e.tone==='ratio');assert.equal(fresh.length, 93);assert.ok(fresh.every(e=>/^(winter[123]|spring1)\//.test(e.source)));
{const e=fresh.find(e=>e.slots.includes('shoes')),n=e.slots.indexOf('shoes')+1,cs=e.slots.map(()=>'#F2EFE8'),px=new Uint8ClampedArray([n,20,0,255]),o=painterFor({drawing:e.id},registry)(new Uint8ClampedArray(4),px,cs),plain=paintRatio(new Uint8ClampedArray(4),px,cs);assert.ok(o[0]>plain[0]);   // 밝은 신발 선은 더 연하게(12/30)
 const dark=e.slots.map(()=>'#22252B');assert.deepEqual([...painterFor({drawing:e.id},registry)(new Uint8ClampedArray(4),px,dark)],[...paintRatio(new Uint8ClampedArray(4),px,dark)]);}assert.equal(painterFor({drawing:registry.find(e=>!e.tone).id},registry),paint);
assert.deepEqual(coloursFor({drawing:registry[0].id,colors:Object.fromEntries(registry[0].slots.map((s,i)=>[s,'#00000'+i]))},registry),registry[0].slots.map((s,i)=>'#00000'+i));
assert.throws(()=>coloursFor({drawing:'none',colors:{}},registry),/Unknown drawing/);
// 화면: 마지막 선택 기억, 행운 색이 쓰인 자리 안내
const store={};globalThis.localStorage={getItem:k=>store[k]??null,setItem:(k,v)=>{store[k]=v;}};
const url='data:text/javascript;base64,'+Buffer.from(code).toString('base64');
const screenCode=fs.readFileSync(new URL('screen.js',dir),'utf8').replace(/from '\.\/renderer\.js[^']*'/,`from '${url}'`).replace("new URL('./',import.meta.url).href","'/'");
const {savedChoice,storageKey,usedIn,describe,whereNote,codiTip,worn,isBlank,greySneaker,cover}=await import('data:text/javascript;base64,'+Buffer.from(screenCode).toString('base64'));
const payload={options:['casual','business_casual','business_formal'],default:'business_casual'};
assert.equal(savedChoice(payload,'me'),'business_casual');store[storageKey('me')]='business_formal';
assert.equal(savedChoice(payload,'me'),'business_formal');assert.equal(savedChoice(payload,'other'),'business_casual');
store[storageKey('me')]='swim';assert.equal(savedChoice(payload,'me'),'business_casual');
const look={items:[{label:'정장 재킷',color:'그레이',lucky:'B'},{label:'정장 바지',color:'그레이',lucky:'B'},{label:'셔츠',color:'화이트',lucky:null}]};
assert.equal(usedIn(look,'B'),'정장');assert.equal(usedIn(look,'A'),'');assert.equal(describe(look),'그레이 정장 재킷, 그레이 정장 바지, 화이트 셔츠');
// 12/31 정오님: 색 이름 아래에 옷과 오행, 글은 써먹을 수 있는 한마디만
{const it=(slot,label,color,lucky=null)=>({slot,label,color,lucky,hex:'#111111'}),pay={lucky:[{name:'다크 브라운',role:'A'},{name:'그레이',role:'B'}]};
 const suit=[it('over','코트','그레이','B'),it('outer','정장 재킷','네이비'),it('bottom','정장 바지','네이비'),it('tie','넥타이','다크 브라운','A'),it('scarf','머플러','와인')],lk={items:suit};
 assert.equal(worn(pay,lk,'A').name,'다크 브라운');assert.equal(worn(pay,{items:[]},'B').name,'그레이');
 assert.equal(whereNote(lk,'A','토(土)의 기운'),'넥타이 · 토(土)');assert.equal(whereNote(lk,'B'),'코트');assert.equal(whereNote({items:[]},'A','토(土)의 기운'),'이 차림엔 없어요 · 토(土)');
 assert.equal(whereNote({items:[it('scarf_stripe','머플러 무늬','와인','A')]},'A'),'머플러');assert.equal(whereNote(look,'B'),'정장');
 const say=(items,tpo)=>codiTip(pay,{items,tpo}),shoe=(l,c,h)=>({...it('shoes',l,c),hex:h}),brown=suit.map(i=>i.slot==='tie'?{...i,hex:'#54443A'}:i);
 assert.match(say([...brown,shoe('구두','다크 브라운','#5E3F2D')],'business_formal'),/^브라운 넥타이에 구두 색을 맞춰 보세요\. 네이비 정장에 그레이 코트를 걸치면 (깔끔하고 따뜻한|단정하고 포근한) 하루가 될 거예요\.$/);
 assert.match(say([...suit,shoe('구두','블랙','#22252B')],'business_formal'),/^브라운 넥타이로 포인트를 주세요\. 네이비 정장에 그레이 코트를 걸치면/);
 assert.equal(say(suit.map(i=>i.lucky==='B'?{...i,lucky:null}:i),'business_formal'),'브라운 넥타이로 포인트를 주세요. 그레이는 양말이나 소품으로 더해도 좋아요.');
 assert.match(say([...suit.map(i=>i.slot==='tie'?{...i,color:'딥 레드',hex:'#7E3036'}:i),shoe('구두','다크 브라운','#5E3F2D')],'business_formal'),/^레드 넥타이로 포인트를/);
 assert.match(say([it('top','반팔 티셔츠','다크 브라운','A'),it('bottom','반바지','그레이','B'),it('shoes','샌들','블랙')],'casual'),/^브라운 반팔 티셔츠에 그레이 반바지를 맞춰 입어 보세요\. 블랙 샌들을 신으면 시원하고 .+ 하루가 될 거예요\.$/);}
// 12/25 빈칸: 그림은 폰이 비울 수 있는 canvas 가 아니라 img 로 넣고, 다 투명하면 실패로 본다
assert.equal(isBlank(new Uint8ClampedArray(8)),true);assert.equal(isBlank(new Uint8ClampedArray([0,0,0,0,9,9,9,255])),false);
assert.match(screenCode,/<img class="codi-picture"/);assert.doesNotMatch(screenCode,/<canvas/);
console.log('codi looks renderer ok',registry.length);
// 2027-01-02 회색 운동화: 회색이고 맑은 날에만, 원본은 그대로 두고 덮는다
{const e=registry.find(e=>e.id==='m-puffer-cardigan-denim'),lk=(color,label='운동화',more={})=>({drawing:e.id,items:[{slot:'shoes',label,color}],...more});
 assert.ok(greySneaker(lk('그레이'),e));assert.ok(!greySneaker(lk('화이트'),e));assert.ok(!greySneaker(lk('그레이','로퍼'),e));assert.ok(!greySneaker(lk('그레이','운동화',{wet:true}),e));assert.ok(!greySneaker(lk('그레이'),{id:'x'}));
 const under={data:new Uint8ClampedArray(3*2*4),width:3,height:2},made=cover(under,{data:new Uint8ClampedArray(4).fill(9),width:1,height:1},[2,1]);assert.equal(made.data[20],9);assert.equal(made.data[16],0);assert.equal(under.data[20],0);
 const grey=registry.filter(e=>e.grey_shoes);assert.equal(grey.length,22);for(const e of grey)for(const end of ['.webp','-layers.png'])assert.ok(fs.existsSync(new URL(e.id+'-grey-shoes'+end,dir)),e.id+end);}
