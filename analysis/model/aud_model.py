import json,re,collections,numpy as np,datetime as dt
exec(open('bt2.py').read().split("R=[]")[0])
cal=json.load(open('cal.json'))
VEN=['kspo','tla','oh','lawn']
# run length per show seq
runs=collections.defaultdict(list)
for d,xs in cal.items():
    for x in xs: runs[x['seq']].append(d)
KW={'fan':r'팬미팅|FAN ?MEET|FANMEET|FAN-CON|FANCON|팬콘','mus':r'뮤지컬|MUSICAL','fest':r'페스티벌|FESTIVAL|축제','tour':r'TOUR|투어','kid':r'어린이|키즈|KIDS|패밀리','trot':r'트로트|미스터트롯|미스트롯|현역가왕|불후','ann':r'ANNIVERSARY|주년'}
def dfeat(d):
    xs=[x for x in cal.get(d,[]) if x['v'] in VEN]
    if not xs: return None
    f=[]
    for v in VEN: f.append(sum(1 for x in xs if x['v']==v))
    f.append(sum(max(1,len(x['t'])) for x in xs))
    w=dt.date.fromisoformat(d).weekday(); f.append(1 if w>=5 else 0)
    rl=[len(runs[x['seq']]) for x in xs]; f.append(np.log(max(rl)))
    last=[1 if d==max(runs[x['seq']]) else 0 for x in xs]; f.append(max(last))
    first=[1 if d==min(runs[x['seq']]) else 0 for x in xs]; f.append(max(first))
    st0=[x['t'][-1] for x in xs if x['t']]; f.append((min(st0)/60-18) if st0 else 0)
    T=' '.join(x['title'].upper() for x in xs)
    for k,p in KW.items(): f.append(1 if re.search(p,T) else 0)
    m=int(d[5:7]); f.append(np.sin(2*np.pi*m/12)); f.append(np.cos(2*np.pi*m/12))
    return np.array(f,float), xs
NAMES=VEN+['nperf','wkend','logrun','lastday','firstday','start_h']+list(KW)+['msin','mcos']
def venue_base(xs): return sum(VA[x['v']]*(1 if len(x['t'])<=1 else 1.6) for x in xs)
rows=[]
for d in sorted(cal):
    if not d.startswith('2025') or A25.get(d,0)<=0: continue
    r=dfeat(d)
    if r is None: continue
    f,xs=r; rows.append(dict(d=d,f=f,y=np.log(A25[d]),A=A25[d],g=xs[0]['seq'],vb=venue_base(xs)))
print('days',len(rows))
X=np.array([r['f'] for r in rows]); y=np.array([r['y'] for r in rows])
def fit(X,y,lam):
    mu=X.mean(0); sd=X.std(0)+1e-9; Z=(X-mu)/sd; Z1=np.c_[np.ones(len(Z)),Z]
    I=np.eye(Z1.shape[1]); I[0,0]=0
    w=np.linalg.solve(Z1.T@Z1+lam*I,Z1.T@y); return mu,sd,w
def pred(m,X): mu,sd,w=m; return np.c_[np.ones(len(X)),(X-mu)/sd]@w
groups=sorted(set(r['g'] for r in rows)); rng=np.random.default_rng(0); gi={g:i%5 for i,g in enumerate(rng.permutation(groups))}
fold=np.array([gi[r['g']] for r in rows])
for lam in [1,3,10,30]:
    P=np.zeros(len(rows))
    for k in range(5):
        tr=fold!=k; m=fit(X[tr],y[tr],lam); P[~tr]=pred(m,X[~tr])
    A=np.array([r['A'] for r in rows]); vb=np.array([r['vb'] for r in rows])
    ape=np.abs(np.exp(P)-A)/A; apeb=np.abs(vb-A)/A
    print(lam,'model MAPE %.3f'%np.median(ape),'venue-avg %.3f'%np.median(apeb),'r %.2f vs %.2f'%(np.corrcoef(np.exp(P),A)[0,1],np.corrcoef(vb,A)[0,1]),'w20 %.2f vs %.2f'%(np.mean(ape<=.2),np.mean(apeb<=.2)))
m=fit(X,y,10); print({n:round(float(c),3) for n,c in zip(['b']+NAMES,m[2])})
print('--- residual on venue base')
yb=np.log(np.array([r['vb'] for r in rows])); yr=y-yb
A=np.array([r['A'] for r in rows]); vb=np.exp(yb)
for cols_name in [NAMES, ['nperf','wkend','logrun','lastday','firstday','start_h'], ['wkend','logrun','tour','fan','trot','fest'],['wkend'],['logrun'],['tour'],['fan'],['trot'],['start_h'],['lastday']]:
    ci=[NAMES.index(n) for n in cols_name]; Xs=X[:,ci]
    for lam in [3,30]:
        P=np.zeros(len(rows))
        for k in range(5):
            tr=fold!=k; m=fit(Xs[tr],yr[tr],lam); P[~tr]=pred(m,Xs[~tr])
        pa=np.exp(yb+P); ape=np.abs(pa-A)/A
        print(cols_name[:6],lam,'MAPE %.3f'%np.median(ape),'(venue %.3f)'%np.median(np.abs(vb-A)/A),'r %.3f'%np.corrcoef(pa,A)[0,1],'w20 %.2f'%np.mean(ape<=.2))
