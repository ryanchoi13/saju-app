import json,os,collections
H=os.path.dirname(os.path.abspath(__file__))
S=json.load(open(os.path.join(H,'illus.json'))); W=json.load(open(os.path.join(H,'week.json')))
def mo(i):
    if '롱패딩' in i: return '롱패딩'
    if any(w in i for w in ('패딩','다운')): return '패딩'
    if '플리스' in i: return '플리스'
    if '코트' in i: return '코트'
    if '블루종' in i or 'MA-1' in i: return '블루종'
    if any(w in i for w in ('재킷',)) and not any(w in i for w in ('셔츠 재킷','워크','밀리터리')): return '블레이저'
    return None  # 트러커·셔츠 재킷·워크·밀리터리
def mt(i):
    if '니트' in i or '카디건' in i: return '니트'
    if '스웨트' in i: return '맨투맨'
    if '후드' in i: return '후드티'
    if '셔츠' in i: return '긴팔 캐주얼 셔츠'
    if i=='티': return '긴팔 티셔츠'
    return None
def mb(i):
    if '스커트' in i:
        return '미디 스커트' if '미디' in i else None
    if '데님' in i: return '데님 바지'
    if '정장' in i: return '수트 바지'
    if any(w in i for w in ('슬랙스','트라우저','와이드 바지')) and '갈색' not in i: return '슬랙스'
    if any(w in i for w in ('치노','코듀로이','아이보리 와이드','갈색 와이드')) or (i=='와이드 카고'): return '면바지'
    return None  # 나일론 카고·트랙·스웨트 팬츠·부츠컷 바지·미니
def ms(i,g):
    if '운동화' in i or '러닝화' in i: return '운동화'
    if '롱부츠' in i or '털 부츠' in i or '양털' in i or '방한' in i: return None
    if '부츠' in i: return '앵클부츠' if g=='f' else '부츠'
    if '로퍼' in i: return '로퍼'
    if '더비' in i: return '더비 구두'
    if '구두' in i: return '더비 구두' if g=='m' else '로퍼'
    return None
have=collections.defaultdict(set); combos=set()
for s in S:
    g='m' if s['gender']=='male' else 'f'
    for k in ('outer','top','bottom','shoe'): have[(g,k)].add(s[k] or '-')
    combos.add((g,s['outer'] or '-',s['top'],s['bottom'],s['shoe']))
tot=collections.Counter(); miss=collections.Counter(); exact=collections.Counter(); part=collections.Counter()
for g in 'mf':
  for st,v in W[g]['styles'].items():
    for d in v['days']:
      for b,x in d['bands'].items():
        by={r['slot']:r['item'] for r in x['rows']}
        o,t,bo,sh=mo(by.get('아우터','')),mt(by.get('상의','')),mb(by.get('하의','')),ms(by.get('신발',''),g)
        tot[g]+=1
        comp={'아우터':o,'상의':t,'하의':bo,'신발':sh}
        bad=[k for k,vv in comp.items() if vv is None or vv not in have[(g,{'아우터':'outer','상의':'top','하의':'bottom','신발':'shoe'}[k])]]
        for k in bad: miss[(g,k,by.get(k,''))]+=1
        if not bad:
            part[g]+=1
            if (g,o,t,bo,sh) in combos: exact[g]+=1
        extra=[r['item'] for r in x['rows'] if r['slot'] in ('머플러','모자','다리')]
        for e in extra: miss[(g,'소품',e)]+=1
print('total',dict(tot),'all parts exist',dict(part),'exact combo',dict(exact))
for k,v in miss.most_common(40): print(v,k)
