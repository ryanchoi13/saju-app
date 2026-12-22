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
const {savedChoice,storageKey,usedIn,describe,colourNote}=await import('data:text/javascript;base64,'+Buffer.from(screenCode).toString('base64'));
const payload={options:['casual','business_casual','business_formal'],default:'business_casual'};
assert.equal(savedChoice(payload,'me'),'business_casual');store[storageKey('me')]='business_formal';
assert.equal(savedChoice(payload,'me'),'business_formal');assert.equal(savedChoice(payload,'other'),'business_casual');
store[storageKey('me')]='swim';assert.equal(savedChoice(payload,'me'),'business_casual');
const look={items:[{label:'정장 재킷',color:'그레이',lucky:'B'},{label:'정장 바지',color:'그레이',lucky:'B'},{label:'셔츠',color:'화이트',lucky:null}]};
assert.equal(usedIn(look,'B'),'정장');assert.equal(usedIn(look,'A'),'');assert.equal(describe(look),'그레이 정장 재킷, 그레이 정장 바지, 화이트 셔츠');
// 12/22 패널 설명: 색을 어디에 썼는지
const lucky={lucky:[{name:'그레이',role:'B'},{name:'네이비',role:'A'}]};
assert.equal(colourNote(lucky,look),'그레이는 정장에 넣었어요. 네이비는 이 차림에는 넣지 않았어요.');
console.log('codi looks renderer ok',registry.length);
