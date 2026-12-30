/** 코디 그림 칠하기(assets/dalha-looks). 그림을 새로 그리거나 좌표를 바꾸지 않고 칸마다 색만 입힌다.
 * 칸 지도 빨강 값: 0 = 그대로, n = n번 칸, 100+n = 접힌 밑단, 200+n = 청바지 박음질, 230+n = n번 칸 운동화 밑창(어두운 운동화만 칠함), 99 = 구두 안쪽 가죽, 98 = 구두 안쪽 바닥(12/21), 97 = 짙은 코트 단추(12/23). */
export const LINING='#C6A27A',INSOLE='#E4D3B4',BUTTON='#2F2620';
const WHITE=[246,243,236],THREAD=[226,214,190];
const rgb=hex=>{if(!/^#[0-9a-f]{6}$/i.test(hex||''))throw new Error('Invalid colour');return [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16));};
const mix=(a,b,t)=>a.map((v,c)=>v+(b[c]-v)*t);
// 연한 옷일수록 그림자와 안쪽 주름을 약하게(12/23 정오님). 밝기 120 이하는 그대로, 185 이상은 절반쯤
const pens=t=>{const L=t[0]*.2126+t[1]*.7152+t[2]*.0722,k=Math.min(1,Math.max(0,(L-120)/65));return {shade:.13-.07*k,edge:t.map(v=>L>=100?v*.67:Math.max(v*.5,13)),detail:t.map(v=>L>=100?v*(.77+.08*k):Math.max(v*.63,18))};};
/** 겨울 1차 새 그림(12/28 정오님 확정, looks.json 의 tone:'ratio').
 * 칸 지도 초록 = 원래 그림에서 그 천의 바탕보다 얼마나 밝은지(0~1.35 를 0~255 로), 파랑 = 1 이면 원래 어두운 천.
 * 선·주름·그늘이 그린 그대로 옷 색에 얹힌다. 짙은 옷은 그늘을 덜 어둡게, 밝은 옷은 조금 또렷하게. */
const ramp=(x,a,b,c)=>x<=25?a:x<90?a+(b-a)*(x-25)/65:x<200?b+(c-b)*(x-90)/110:c;
export function paintRatio(original,layers,colours,shoes=0){
 if(original.length!==layers.length||original.length%4)throw new Error('RGBA buffers must have matching lengths');
 const pens=colours.map((hex,i)=>{const t=rgb(hex),L=t[0]*.299+t[1]*.587+t[2]*.114;
  const F=L<=40?.12:L<90?.12+.3*(L-40)/50:L<200?.42+.1*(L-90)/110:.52;   // 12/30 정오님(검정 테두리가 오려 붙인 것 같다): 선을 검정이 아니라 그 옷의 진한 색으로. 밝은 옷일수록 더 부드럽게
  const soft=i+1===shoes?Math.min(1,Math.max(0,(L-110)/70)):0;   // 12/30 정오님(신발 선이 너무 강하다): 밝은 신발은 선을 더 연하고 가늘게
  return [ramp(L,.72,1,1.12),ramp(L,.8,.8,.75)].map(k=>Array.from({length:256},(_,g)=>{const r=g/255*1.35,n=r<1?r**k:1+(r-1)*.55;let m=n<.64?.64-(.64-n)*(.64-F)/.54:n;if(soft&&n<1){const s=.58+.42*Math.min(1,Math.max(0,(n-.1)/.9))**.72;m+=(s-m)*soft;}return t.map(v=>Math.min(255,Math.round(v*m)));}));});
 // 12/30 정오님(선이 까칠까칠): 옷과 옷의 경계는 옆 칸 색을 조금 섞는다. 파랑 = 어두운 천 1비트 + 섞는 정도 3비트 + 옆 칸 번호 4비트(0 = 그린 색 그대로)
 const out=new Uint8ClampedArray(original),dark=[];
 for(let p=0;p<out.length;p+=4)if(layers[p])dark[layers[p]]=layers[p+2]&1;
 const pick=(id,p)=>{if(!id)return [original[p],original[p+1],original[p+2]];const pen=pens[id-1];if(!pen)throw new Error('Missing region colour');return pen[dark[id]?1:0][layers[p+1]];};
 for(let p=0;p<out.length;p+=4){const id=layers[p],mix=(layers[p+2]>>1&7)/14;if(!id&&!mix)continue;
  const c=pick(id,p),d=mix?pick(layers[p+2]>>4,p):c;for(let i=0;i<3;i++)out[p+i]=Math.round(c[i]*(1-mix)+d[i]*mix);}
 return out;
}
export const painterFor=(look,registry)=>{const e=registry.find(e=>e.id===look.drawing);return e?.tone==='ratio'?(o,l,c)=>paintRatio(o,l,c,e.slots.indexOf('shoes')+1):paint;};
export function paint(original,layers,colours){
 if(original.length!==layers.length||original.length%4)throw new Error('RGBA buffers must have matching lengths');
 const table=new Map([[99,rgb(LINING)],[98,rgb(INSOLE)],[97,rgb(BUTTON)]]);
 colours.forEach((hex,i)=>{const t=rgb(hex),n=i+1;table.set(n,t);table.set(100+n,mix(t,WHITE,.6));table.set(200+n,mix(t,THREAD,.55));});
 // 230+n: n번 칸(운동화)의 고무 밑창. 운동화가 어두우면(검정) 밑창도 검정, 아니면 원래 흰 밑창 그대로(12/21)
 colours.forEach((hex,i)=>{const t=rgb(hex),L=t[0]*.2126+t[1]*.7152+t[2]*.0722;if(L<80)table.set(230+i+1,mix(t,[24,25,28],.35));});
 const pen=new Map([...table].map(([k,t])=>[k,pens(t)])),out=new Uint8ClampedArray(original);
 for(let p=0;p<out.length;p+=4){const id=layers[p];if(!id)continue;if(id>=230&&!table.has(id))continue;const t=table.get(id);if(!t)throw new Error('Missing region colour');
  const line=layers[p+1]/255,shade=(layers[p+2]%128)/127,ink=layers[p+2]>=128?pen.get(id).edge:pen.get(id).detail;
  for(let c=0;c<3;c++)out[p+c]=Math.round(t[c]*(1-pen.get(id).shade*shade)*(1-line)+ink[c]*line);}
 return out;
}
/** look = daily_fortune.codi_looks.looks[차림], registry = looks.json */
export function coloursFor(look,registry){
 const entry=registry.find(e=>e.id===look.drawing);if(!entry)throw new Error('Unknown drawing '+look.drawing);
 return entry.slots.map(slot=>look.colors[slot]);
}
