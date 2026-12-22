import assert from 'node:assert/strict';
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
const dir=new URL('../assets/dalha-looks/',import.meta.url);
const code=fs.readFileSync(new URL('renderer.js',dir),'utf8');
const {paint,coloursFor,LINING}=await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
const registry=JSON.parse(fs.readFileSync(new URL('looks.json',dir),'utf8'));
const px=(...ids)=>new Uint8ClampedArray(ids.flatMap(id=>[id,0,0,255]));
const src=new Uint8ClampedArray(px(0,0,0,0,0)).fill(200);
const out=paint(src,px(0,1,99,101,201),['#3B3C42']);
assert.deepEqual([...out.slice(0,3)],[200,200,200]);                       // 배경은 그대로
assert.deepEqual([...out.slice(4,7)],[0x3B,0x3C,0x42]);                    // 칸 색
assert.deepEqual([...out.slice(8,11)],[0xC6,0xA2,0x7A]);assert.equal(LINING,'#C6A27A');
assert.ok(out[12]>out[4]&&out[16]>out[4]);                                 // 접힌 밑단·박음질은 더 밝다
assert.throws(()=>paint(src,px(0,2,0,0,0),['#3B3C42']),/Missing region/);
assert.deepEqual(coloursFor({drawing:registry[0].id,colors:Object.fromEntries(registry[0].slots.map((s,i)=>[s,'#00000'+i]))},registry),registry[0].slots.map((s,i)=>'#00000'+i));
assert.throws(()=>coloursFor({drawing:'none',colors:{}},registry),/Unknown drawing/);
// 화면: 마지막 선택 기억, 행운 색이 쓰인 자리 안내
const store={};globalThis.localStorage={getItem:k=>store[k]??null,setItem:(k,v)=>{store[k]=v;}};
const url='data:text/javascript;base64,'+Buffer.from(code).toString('base64');
const screenCode=fs.readFileSync(new URL('screen.js',dir),'utf8').replace(/from '\.\/renderer\.js[^']*'/,`from '${url}'`).replace("new URL('./',import.meta.url).href","'/'");
const {savedChoice,storageKey,usedIn,describe,colourNote,worn}=await import('data:text/javascript;base64,'+Buffer.from(screenCode).toString('base64'));
const payload={options:['casual','business_casual','business_formal'],default:'business_casual'};
assert.equal(savedChoice(payload,'me'),'business_casual');store[storageKey('me')]='business_formal';
assert.equal(savedChoice(payload,'me'),'business_formal');assert.equal(savedChoice(payload,'other'),'business_casual');
store[storageKey('me')]='swim';assert.equal(savedChoice(payload,'me'),'business_casual');
const look={items:[{label:'정장 재킷',color:'그레이',lucky:'B'},{label:'정장 바지',color:'그레이',lucky:'B'},{label:'셔츠',color:'화이트',lucky:null}]};
assert.equal(usedIn(look,'B'),'정장');assert.equal(usedIn(look,'A'),'');assert.equal(describe(look),'그레이 정장 재킷, 그레이 정장 바지, 화이트 셔츠');
// 12/22 패널 설명: 날씨 → 행운 색 옷 → 바지·신발 → 차림 성격
const pay={apparent_high:-1,lucky:[{name:'네이비',role:'A'},{name:'러스트',role:'B'}]};
const lk={items:[{slot:'over',label:'숏패딩',color:'네이비',lucky:'A'},{slot:'top',label:'니트',color:'브릭 브라운',lucky:'B'},{slot:'bottom',label:'바지',color:'차콜',lucky:null},{slot:'shoes',label:'앵클부츠',color:'블랙',lucky:null}]};
assert.equal(colourNote(pay,lk,'business_casual'),'오늘처럼 차가운 날에는 네이비 숏패딩으로 따뜻하게 감싸고, 브릭 브라운 니트를 안에 받쳐 입어 보세요. 차콜 바지에 블랙 앵클부츠를 맞추면 깔끔해요. 출근길에도 무난한 차림이에요.');
assert.equal(colourNote(pay,lk,'casual',['수(水)의 기운','화(火)의 기운']).endsWith('네이비는 수(水)의 기운을, 브릭 브라운은 화(火)의 기운을 채워 줘요.'),true);
assert.equal(worn(pay,lk,'B').name,'브릭 브라운');assert.equal(worn(pay,{items:[]},'B').name,'러스트');
assert.equal(colourNote({...pay,apparent_high:null},{items:lk.items.map(i=>i.lucky==='B'?{...i,lucky:null}:i)},'casual'),'이런 겨울에는 네이비 숏패딩으로 따뜻하게 감싸 보세요. 차콜 바지에 블랙 앵클부츠를 맞추면 깔끔해요. 러스트는 이 차림에는 넣지 않았어요. 편하게 움직이기 좋은 차림이에요.');
console.log('codi looks renderer ok',registry.length);
