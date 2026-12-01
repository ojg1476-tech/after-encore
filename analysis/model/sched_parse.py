import json,re,datetime as dt,collections
ev=json.load(open('sched_all.json'))
def vcat(p):
    p=(p or '').replace(' ','')
    if '잔디' in p and 'DOME' not in p.upper(): return 'lawn'
    if 'KSPO' in p.upper() or '체조' in p: return 'kspo'
    if '핸드볼' in p or '티켓링크' in p: return 'tla'
    if '올림픽홀' in p: return 'oh'
    if '아트홀' in p or '뮤즈' in p: return 'small'
    return 'other'
WD='월화수목금토일'
def nights(e):
    b=dt.date.fromisoformat(e['beginDt']); z=dt.date.fromisoformat(e['endDt']); tm=e['tm'] or ''
    out={}
    wdt={}
    for m in re.finditer(r'(?<![0-9(])([월화수목금토일])(?:요일)?\)?\s*([^/|,~]*)',tm):
        t=times(m.group(2))
        if t: wdt.setdefault(WD.index(m.group(1)),t)
    if wdt and (z-b).days<=10 and not re.search(r'\d+월\s*\d+일\s*\([월화수목금토일]\)\s*(오전|오후|\d)',tm):
        d=b
        while d<=z:
            if d.weekday() in wdt: out[d]=wdt[d.weekday()]
            d+=dt.timedelta(days=1)
        return out
    # explicit dates like 2025년 1월 17일 ... 오후 8시 / 19:00
    for m in re.finditer(r'(?:(\d{4})년\s*)?(\d{1,2})월\s*(\d{1,2})일[^0-9]*?(?:\((.)\))?([^년월]*)',tm):
        y=int(m.group(1)) if m.group(1) else b.year
        try: d=dt.date(y,int(m.group(2)),int(m.group(3)))
        except: continue
        if d<b-dt.timedelta(days=1) or d>z+dt.timedelta(days=1):
            try: d=dt.date(z.year,int(m.group(2)),int(m.group(3)))
            except: continue
        t=times(m.group(5))
        out[d]=t or out.get(d) or []
    if not out and (z-b).days<=6:
        # weekday pattern e.g. 금 18시 30분 / 토 18시
        wdt={}
        for m in re.finditer(r'([월화수목금토일])\s*(?:요일)?\s*([^/|,]*)',tm):
            t=times(m.group(2))
            if t: wdt[WD.index(m.group(1))]=t
        d=b
        while d<=z:
            if wdt: 
                if d.weekday() in wdt: out[d]=wdt[d.weekday()]
            else: out[d]=times(tm)
            d+=dt.timedelta(days=1)
    return out
def times(s):
    r=[]
    for m in re.finditer(r'(오전|오후|PM|AM)?\s*(\d{1,2})(?::(\d{2})(?::\d{2})?|\s*시(?:\s*(\d{1,2})\s*분|\s*반)?)\s*(PM|AM)?',s or ''):
        h=int(m.group(2)); mi=int(m.group(3) or m.group(4) or (30 if '반' in m.group(0) else 0))
        if h>24: continue
        ap=(m.group(1) or '')+(m.group(5) or '')
        if '오후' in ap or 'PM' in ap: h=h%12+12
        if h<10 and not ap: h+=12
        if 10<=h<=23: r.append(h*60+mi)
    return sorted(set(r))
cal=collections.defaultdict(list)
for e in ev:
    v=vcat(e['plc'])
    if v in ('small','other'): continue
    for d,t in nights(e).items():
        cal[d.isoformat()].append({'v':v,'t':t,'title':e['title'],'seq':e['evtSeq'],'dur':e['ndTm']})
cal=dict(sorted(cal.items()))
json.dump(cal,open('cal.json','w'),ensure_ascii=False)
print(len(cal))
for k in list(cal)[:12]: print(k,[(x['v'],[f'{m//60}:{m%60:02d}' for m in x['t']],x['title'][:20]) for x in cal[k]])
print(sum(1 for k,v in cal.items() if any(not x['t'] for x in v)),'nights without time')
