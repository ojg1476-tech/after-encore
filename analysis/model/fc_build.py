import json,statistics as st,datetime as dt,collections
exec(open('bt2.py').read().split("R=[]")[0])
vs=json.load(open('val_station.json')); v2=json.load(open('v2_res.json'))
kap=vs['kappa']
# baselines from latest 3 months, non-show
basel={}
for k in STN:
    basel[k]={t:round(st.median([card[x][k] for x in dates if x>='20260901' and x not in show and dtype(x)==t])) for t in 'wfsh'}
HOL2={'2026-12-25','2027-01-01','2027-02-16','2027-02-17','2027-02-18'}
nights=[]
for d,xs in cal.items():
    if d<'2026-12-01': continue
    xs=[x for x in xs if x['v'] in VA]
    if not xs: continue
    dd=dt.date.fromisoformat(d); t='h' if d in HOL2 or dd.weekday()==6 else ('s' if dd.weekday()==5 else ('f' if dd.weekday()==4 else 'w'))
    shows=[]
    for x in xs:
        a,s=prior(x); n=max(1,len(x['t']))
        shows.append(dict(seq=x['seq'],v=x['v'],t=x['t'][-1] if x['t'] else None,A=round(a*(1 if n==1 else 1.6)),src=s,title=x['title'],dur=x['dur']))
    nights.append(dict(d=d,dt=t,shows=shows,A=sum(s['A'] for s in shows)))
print(len(nights)); 
for n in nights[:40]: print(n['d'],n['dt'],n['A'],[(s['v'],s['t'],s['A'],s['src'],s['title'][:18]) for s in n['shows']])
FC=dict(kap={k:round(v,3) for k,v in kap.items()},VA=VA,base=basel,nights=nights,
  val=dict(st=vs['res'],pts=[[p['d'],p['p'],p['a'],p['b']] for p in vs['pts']]),
  val2=dict(n=v2['n'],nb=v2['nb'],mape=round(v2['mape'],3),mapeb=round(v2['mapeb'],3),hit=round(v2['hit'],3),pkerr=round(v2['pkerr'],3)),
  span=dict(card=f"{dates[0]}~{dates[-1]}",days=len(dates),showdays=len(show)))
json.dump(FC,open('fc.json','w'),ensure_ascii=False)
print(FC['base'], FC['span'], FC['kap'])
