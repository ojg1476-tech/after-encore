import pandas as pd, json, glob, numpy as np
fs=sorted(glob.glob('/home/claude/fx/TEMP_FOREIGNER_DONG_*.csv'))
df=pd.concat([pd.read_csv(f,encoding='utf-8-sig',dtype={'기준일ID':str,'시간대구분':int,'행정동코드':str},usecols=range(6)) for f in fs])
df.columns=['d','h','dong','tot','cn','ncn']
df=df[df.dong.str.startswith('11710')]
for c in ['tot','cn','ncn']: df[c]=pd.to_numeric(df[c].astype(str).str.replace('*','0'),errors='coerce').fillna(0)
cal=json.load(open('/home/claude/build/cal.json'))
df['date']=pd.to_datetime(df.d)
df['ds']=df.date.dt.strftime('%Y-%m-%d')
big=lambda v: any(x['v'] in('kspo','tla','oh','lawn') for x in v)
show={k for k,v in cal.items() if big(v)}
df['show']=df.ds.isin(show)
df['wk']=df.date.dt.weekday>=5
ev=df[df.h.isin([19,20,21])].groupby(['dong','ds','show','wk']).tot.mean().reset_index()
r=ev.groupby(['dong','show']).tot.mean().unstack()
r['diff']=r[True]-r[False]; r['ratio']=r[True]/r[False]
print(r.sort_values('diff',ascending=False).head(8))
print('show days in data:',df[df.show].ds.nunique(),'nonshow',df[~df.show].ds.nunique())
df.to_pickle('/home/claude/fx/sp.pkl')
import pandas as pd, json, numpy as np
df=pd.read_pickle('sp.pkl'); x=df[df.dong=='11710566'].copy()
base=x[~x.show].groupby(['wk','h']).tot.median()
x['ex']=x.tot-x.set_index(['wk','h']).index.map(base)
pk=x[x.h.between(16,23)].groupby(['ds','show']).agg(ex=('ex','max'),hpk=('ex','idxmax')).reset_index()
pk['hpk']=x.loc[pk.hpk,'h'].values if False else pk.hpk
hh=x[x.h.between(16,23)]
idx=hh.groupby('ds').ex.idxmax(); pk['hpk']=pk.ds.map(dict(zip(hh.loc[idx,'ds'],hh.loc[idx,'h'])))
s=pk[pk.show]; n=pk[~pk.show]
print('show nights',len(s),'excess median',s.ex.median(),'mean',s.ex.mean(),'nonshow excess median',n.ex.median(),'p90',n.ex.quantile(.9))
print('share of show nights with excess>500:',(s.ex>500).mean(), 'nonshow>500:',(n.ex>500).mean())
# audience 2025-10 from linked
L=pd.read_csv('/home/claude/data/linked.csv'); L['ds']=L.ts.str[:10]
A=L.groupby('ds').aud.max()
cal=json.load(open('/home/claude/build/cal.json'))
s=s.assign(A=s.ds.map(A), v=s.ds.map(lambda d:'+'.join(sorted({e['v'] for e in cal[d]}))), t=s.ds.map(lambda d:min([m for e in cal[d] for m in e['t']] or [0])))
print(s.sort_values('ds').to_string())
x.to_pickle('ol.pkl')
