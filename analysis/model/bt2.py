import json,datetime as dt,statistics as st,collections,numpy as np,re
cal=json.load(open('cal.json')); raw=json.load(open('data/card_daily_3st.json'))
STN={'op':'올림픽공원','mt':'몽촌토성','hb':'한성백제'}
card={}
for d,rows in raw.items():
    if not d.isdigit() or d<'20260301': continue
    c=collections.Counter()
    for ln,nm,on,off in rows:
        for k,v in STN.items():
            if nm.startswith(v): c[k]+=on
    card[d]=c
dates=sorted(card)
D=lambda s: dt.date(int(s[:4]),int(s[4:6]),int(s[6:]))
iso=lambda s: f'{s[:4]}-{s[4:6]}-{s[6:]}'
# holidays 2026 (Korea) for baseline type
HOL={'20260301','20260302','20260505','20260524','20260525','20260603','20260606','20260815','20260817','20260924','20260925','20260926','20260928','20261003','20261005','20261009'}
def dtype(d):
    w=D(d).weekday()
    return 'h' if d in HOL or w==6 else ('s' if w==5 else ('f' if w==4 else 'w'))
# audience priors
VA={'kspo':9213,'tla':5453,'oh':4350,'lawn':7441}
link=json.load(open('linked_rows.json'))
A25=collections.defaultdict(int); S25=collections.defaultdict(set)
for r in link:
    dd=r['dt'][:10]; A25[dd]=max(A25[dd],r['aud'])
    if r['show']: S25[dd].update(x.strip() for x in r['show'].split('\n'))
def key(t):
    t=re.sub(r'[\[\]〈〉<>‘’\'"“”()（）:：\-–—,]',' ',t).upper()
    toks=[w for w in t.split() if len(w)>=2 and not re.match(r'^\d{4}$',w) and w not in ('CONCERT','TOUR','WORLD','IN','SEOUL','THE','콘서트','서울','LIVE','FAN','SOLO','ENCORE','앵콜','전국투어','단독','투어','FINALE','2025','2026','팬미팅','FANMEETING','공연','OF','&LT;','&GT;')]
    return toks[:2]
def prior(x):
    k=key(x['title'])
    if k:
        vals=[A25[d] for d,ss in S25.items() if len(cal.get(d,[]))==1 and any(all(w in s.upper() for w in k[:1]) for s in ss) and A25[d]>0]
        if vals: return st.median(vals),'artist'
    return VA[x['v']],'venue'
def feats(d):
    xs=[x for x in cal.get(iso(d),[]) if x['v'] in VA]
    A=0; src=[]
    for x in xs:
        a,s=prior(x); n=max(1,len(x['t']))
        A+=a*(1 if n==1 else 1.6); src.append(s)
    return A,xs,src
show={d for d in dates if feats(d)[0]>0}
def baseline(d,k):
    c=[card[x][k] for x in dates if x not in show and dtype(x)==dtype(d) and abs((D(x)-D(d)).days)<=42]
    return st.median(c) if len(c)>=2 else st.median([card[x][k] for x in dates if x not in show and dtype(x)==dtype(d)])
R=[]
for d in dates:
    A,xs,src=feats(d)
    r={'d':d,'A':A,'n':len(xs),'v':[x['v'] for x in xs],'src':src,'show':d in show}
    for k in STN: r[k]=card[d][k]; r[k+'b']=baseline(d,k)
    R.append(r)
json.dump(R,open('bt_rows.json','w'))
tr=[r for r in R if r['d']<'20260901']; te=[r for r in R if r['d']>='20260901']
def kap(rows,k):
    s=[r for r in rows if r['show']]
    x=np.array([r['A'] for r in s]); y=np.array([r[k]-r[k+'b'] for r in s])
    return float((x@y)/(x@x))
K={k:kap(tr,k) for k in STN}; print('kappa',K)
def ev(rows,k,kap):
    s=[r for r in rows if r['show']]
    a=np.array([r[k] for r in s]); b=np.array([r[k+'b'] for r in s]); p=b+kap*np.array([r['A'] for r in s])
    return dict(n=len(s),mape=float(np.median(np.abs(p-a)/a)),mape_naive=float(np.median(np.abs(b-a)/a)),r=float(np.corrcoef(p-b,a-b)[0,1]),
                wape=float(np.abs(p-a).sum()/a.sum()),wape_naive=float(np.abs(b-a).sum()/a.sum()))
for k in STN: print(k,'test',ev(te,k,K[k]))
# busy-day alerts op: actual >= 1.5x baseline
s=[r for r in te]
act=[r['op']>=1.5*r['opb'] for r in s]; pred=[r['opb']+K['op']*r['A']>=1.5*r['opb'] for r in s]
tp=sum(a and p for a,p in zip(act,pred)); fp=sum(p and not a for a,p in zip(act,pred)); fn=sum(a and not p for a,p in zip(act,pred)); tn=sum((not a) and (not p) for a,p in zip(act,pred))
print('alerts tp fp fn tn',tp,fp,fn,tn)
print('test show days',sum(r['show'] for r in te),'train',sum(r['show'] for r in tr))
print('src',collections.Counter(s for r in R for s in r['src']))
