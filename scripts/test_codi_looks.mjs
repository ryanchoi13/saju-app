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
console.log('codi looks renderer ok',registry.length);
