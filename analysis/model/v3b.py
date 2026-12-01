import json,re,collections,statistics as st,datetime as dt,numpy as np,random
H=json.load(open('h25.json')); D9=json.load(open('d9.json')); cal=json.load(open('cal.json'))
link=json.load(open('linked_rows.json'))
A=collections.defaultdict(int)
for r in link: A[r['dt'][:10]]=max(A[r['dt'][:10]],r['aud'])
HOL={'2025-01-01','2025-01-27','2025-01-28','2025-01-29','2025-01-30','2025-03-01','2025-03-03','2025-05-05','2025-05-06','2025-06-03','2025-06-06','2025-08-15','2025-10-03','2025-10-06','2025-10-07','2025-10-08','2025-10-09','2025-12-25'}
D=lambda s: dt.date.fromisoformat(s)
def dtype(d): w=D(d).weekday(); return 'h' if d in HOL or w==6 else ('s' if w==5 else ('f' if w==4 else 'w'))
days=sorted({k.split('|')[0] for k in H if k.startswith('2025')})
VEN={'kspo','tla','oh','lawn'}
def evshows(d): return [x for x in cal.get(d,[]) if x['v'] in VEN]
show={d for d in days if evshows(d) or A.get(d,0)>0}
def hv(d,s): return np.array(H.get(f'{d}|{s}',[0]*20),float)
def base(d,s):
    c=[hv(x,s) for x in days if x not in show and dtype(x)==dtype(d) and abs((D(x)-D(d)).days)<=42]
    return np.median(np.array(c),axis=0) if len(c)>=2 else None
def base9(d,k):
    c=[D9[x][k] for x in days if x in D9 and x not in show and dtype(x)==dtype(d) and abs((D(x)-D(d)).days)<=42]
    return st.median(c) if len(c)>=2 else None
def endmin(d):
    es=[]
    for x in evshows(d):
        if x['t']:
            mm=x['t'][-1]; m2=re.search(r'(\d+)\s*분',x.get('dur') or ''); es.append(mm+(int(m2.group(1)) if m2 else 120)+15)
    return max(es) if es else None
rows=[]
for d in sorted(show):
    a=A.get(d,0); e=endmin(d)
    if a<=0 or e is None: continue
    b5=base(d,'op'); bm=base(d,'mt'); b9=base9(d,'op9'); bh=base9(d,'hb')
    if b5 is None or b9 is None: continue
    x5=hv(d,'op')-b5; xm=hv(d,'mt')-bm
    rows.append(dict(d=d,A=a,e=e,x5=x5.tolist(),xm=xm.tolist(),ex9=D9[d]['op9']-b9 if d in D9 else None,exh=D9[d]['hb']-bh if d in D9 else None,b5=b5.tolist()))
print('show days with audience+end',len(rows))
X=np.array([r['A'] for r in rows]); y5=np.array([sum(r['x5']) for r in rows]); y9=np.array([r['ex9'] for r in rows]); ym=np.array([sum(r['xm']) for r in rows]); yh=np.array([r['exh'] for r in rows])
k5=X@y5/(X@X); k9=X@y9/(X@X); km=X@ym/(X@X); kh=X@yh/(X@X)
print('kappa line5',k5,'line9',k9,'op total',k5+k9,'mt',km,'hb',kh)
print('corr A vs op excess', np.corrcoef(X,y5+y9)[0,1], 'mt', np.corrcoef(X,ym)[0,1])
# relative-hour profile for line 5 excess
prof=collections.defaultdict(list)
for r in rows:
    eh=r['e']//60
    for idx in range(1,20):
        h=5+idx; rel=h-eh
        if -6<=rel<=3: prof[rel].append(r['x5'][idx]/r['A'])
P={k:float(np.median(v)) for k,v in sorted(prof.items())}
print('profile per audience by hour rel to end hour', {k:round(v,4) for k,v in P.items()})
tot=sum(max(0,v) for v in P.values()); print('share in end hour and next', (max(0,P[0])+max(0,P[1]))/tot)
json.dump(dict(rows=rows,k5=k5,k9=k9,km=km,kh=kh,P=P),open('v3b_rows.json','w'))
