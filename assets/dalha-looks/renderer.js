/** 코디 그림 칠하기(assets/dalha-looks). 그림을 새로 그리거나 좌표를 바꾸지 않고 칸마다 색만 입힌다.
 * 칸 지도 빨강 값: 0 = 그대로, n = n번 칸, 100+n = 접힌 밑단, 200+n = 청바지 박음질, 230+n = n번 칸 운동화 밑창(어두운 운동화만 칠함), 99 = 구두 안쪽 가죽, 98 = 구두 안쪽 바닥(12/21), 97 = 짙은 코트 단추(12/23). */
export const LINING='#C6A27A',INSOLE='#E4D3B4',BUTTON='#2F2620';
const WHITE=[246,243,236],THREAD=[226,214,190];
const rgb=hex=>{if(!/^#[0-9a-f]{6}$/i.test(hex||''))throw new Error('Invalid colour');return [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16));};
const mix=(a,b,t)=>a.map((v,c)=>v+(b[c]-v)*t);
// 연한 옷일수록 그림자와 안쪽 주름을 약하게(12/23 정오님). 밝기 120 이하는 그대로, 185 이상은 절반쯤
const pens=t=>{const L=t[0]*.2126+t[1]*.7152+t[2]*.0722,k=Math.min(1,Math.max(0,(L-120)/65));return {shade:.13-.07*k,edge:t.map(v=>L>=100?v*.67:Math.max(v*.5,13)),detail:t.map(v=>L>=100?v*(.77+.08*k):Math.max(v*.63,18))};};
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
