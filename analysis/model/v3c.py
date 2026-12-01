import json,numpy as np,random
R=json.load(open('v3b_rows.json')); rows=R['rows']
HRS=np.arange(20)  # idx -> hour 5+idx ; idx0 = before 6
def hour_share(e,pk,L):
    # minute arrivals triangular from e to e+L, peak at e+pk ; return share per idx
    m=np.arange(0,L); w=np.where(m<pk,(m+1)/pk,(L-m)/(L-pk)); w=w/w.sum()
    sh=np.zeros(20)
    for mm,ww in zip(m,w):
        t=e+mm; h=int(t//60)
        idx=19 if h>=24 else (h-5 if h>=6 else 0)
        sh[idx]+=ww
    return sh
def fit(tr):
    best=None
    for pk in [5,10,15,20,30]:
        for L in [40,60,90,120]:
            if pk>=L: continue
            X=[];Y=[]
            for r in tr:
                sh=hour_share(r['e'],pk,L); eh=r['e']//60
                for j in range(1,20):
                    if -1<=5+j-eh<=3: X.append(r['A']*sh[j]); Y.append(r['x5'][j])
            X=np.array(X);Y=np.array(Y); k=X@Y/(X@X); sse=((Y-k*X)**2).sum()
            if best is None or sse<best[0]: best=(sse,pk,L,k)
    return best[1:]
random.seed(3); idx=list(range(len(rows))); random.shuffle(idx); K=5; res=[]; params=[]
for f in range(K):
    te=[rows[i] for i in idx[f::K]]; tr=[rows[i] for i in idx if i not in idx[f::K]]
    pk,L,k=fit(tr); params.append((pk,L,round(k,3)))
    for r in te:
        eh=r['e']//60; win=[j for j in range(1,20) if 0<=5+j-eh<=2]
        if not win: continue
        b=np.array(r['b5']); act=b+np.array(r['x5']); pred=b+k*r['A']*hour_share(r['e'],pk,L)
        aw=act[win].sum(); pw=pred[win].sum(); bw=b[win].sum()
        res.append(dict(ape=abs(pw-aw)/aw,apen=abs(bw-aw)/aw,hit=int(np.argmax(act[win]))==int(np.argmax(pred[win])),pw=pw,aw=aw))
m=lambda k: float(np.median([x[k] for x in res]))
out=dict(n=len(res),mape=m('ape'),naive=m('apen'),hit=float(np.mean([x['hit'] for x in res])),w20=float(np.mean([x['ape']<=.2 for x in res])),r=float(np.corrcoef([x['pw'] for x in res],[x['aw'] for x in res])[0,1]))
print(out, params)
json.dump(dict(out=out,params=params),open('v3c_res.json','w'))
