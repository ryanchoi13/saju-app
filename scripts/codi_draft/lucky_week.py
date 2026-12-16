import sys, os, json, datetime
sys.path.insert(0, '/home/claude/saju-app/backend'); sys.path.insert(0, '/home/claude/saju-app')
from datetime import date, time
from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import build_daily_fortune
from fashion_v2.daily_colors import todays_lucky_tones
def run(name, gender, y, m, d, clock):
    bi = BirthInput(name=name, gender=gender, birth_date=date(y,m,d), calendar_type='solar', is_leap_month=False,
                    birth_time=clock, time_unknown=clock is None)
    out=[]
    for i in range(7):
        t = date(2026,12,14)+datetime.timedelta(days=i)
        core = calculate_myeongri_core(bi, target_date=t)
        tf = build_daily_fortune(core, name, t, current_hour=8, account_key=None, include_menu=False)
        L = todays_lucky_tones(core, tf, t.toordinal(), y*372+m*31+d)
        out.append({'date':t.isoformat(),'ganji':core.timing.daily['pillar']['ganji'],
                    'a':L['tone_a'], 'b':L['tone_b'], 'ea':L.get('element_a'), 'tongguan':L.get('tongguan')})
    return out
res={'m':run('정오','male',1978,3,13,time(10,30)),'f':run('표본','female',1999,11,1,None)}
print(json.dumps(res,ensure_ascii=False,default=str)[:3000])
json.dump(res,open(os.path.join(os.path.dirname(__file__),'lucky.json'),'w'),ensure_ascii=False,default=str)
