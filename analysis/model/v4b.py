# hourly re-validation: end time from parking-derived venue offsets (out-of-fold) vs old rule
import json,numpy as np,random,re,collections,sys
B=''
R=json.load(open(B+'v3b_rows.json')); rows=R['rows']; cal=json.load(open(B+'cal.json'))
EF={o['d']:o for o in json.load(open('endfit.json'))}
ZMIN=float(sys.argv[1]) if len(sys.argv)>1 else 2.5
def last(d):
    s=[x for x in cal.get(d,[]) if x['t']]; return max(s,key=lambda x:x['t'][-1]) if s else None
import re as _re
for r in rows:
    l=last(r['d']); r['st']=l['t'][-1] if l else r['e']-135; r['v']=l['v'] if l else 'kspo'
    m_=_re.search(r'(\d+)\s*분',(l or {}).get('dur') or ''); r['rt']=int(m_.group(1)) if m_ else 120
def hour_share(e,pk,L):
    m=np.arange(0,L); w=np.where(m<pk,(m+1)/pk,(L-m)/(L-pk)); w=w/w.sum(); sh=np.zeros(20)
    for mm,ww in zip(m,w):
        h=int((e+mm)//60); sh[19 if h>=24 else (h-5 if h>=6 else 0)]+=ww
    return sh
def fit(tr,E):
    best=None
    for pk in [5,10,15,20,30,45]:
        for L in [40,60,90,120,150]:
            if pk>=L: continue
            X=[];Y=[]
            for r in tr:
                sh=hour_share(E(r),pk,L); eh=E(r)//60
                for j in range(1,20):
                    if -1<=5+j-eh<=3: X.append(r['A']*sh[j]); Y.append(r['x5'][j])
            X=np.array(X);Y=np.array(Y);k=X@Y/(X@X);sse=((Y-k*X)**2).sum()
            if best is None or sse<best[0]: best=(sse,pk,L,k)
    return best[1:]
def offsets2(train_days):
    g=collections.defaultdict(list)
    for d in train_days:
        o=EF.get(d)
        if o and o['z']>=ZMIN: g[o['v']].append(o['pk']-o['st']-(o['rt'] if o['rt'] and o['rt']<300 else 120))
    return {v:float(np.median(x)) for v,x in g.items() if len(x)>=3}
def offsets(train_days):
    g=collections.defaultdict(list)
    for d in train_days:
        o=EF.get(d)
        if o and o['z']>=ZMIN: g[o['v']].append(o['pk']-o['st'])
    allv=[x for v in g.values() for x in v]
    return {v:float(np.median(x)) for v,x in g.items() if len(x)>=3}, (float(np.median(allv)) if allv else None)
def run(mode):
    random.seed(3); idx=list(range(len(rows))); random.shuffle(idx); K=5; res=[]; info=[]
    # only evaluate on days that have parking coverage, so all modes use the same days
    for f in range(K):
        te=[rows[i] for i in idx[f::K]]; tr=[rows[i] for i in idx if i not in idx[f::K]]
        O,Oall=offsets([r['d'] for r in tr]+[d for d in EF if d not in {x['d'] for x in rows}])
        O2=offsets2([r['d'] for r in tr]+[d for d in EF if d not in {x['d'] for x in rows}])
        def E(r):
            if mode=='venue_rt': return r['st']+r['rt']+O2.get(r['v'],60)-40
            if mode=='old': return r['e']
            if mode=='oracle' and r['d'] in EF and EF[r['d']]['z']>=ZMIN: return EF[r['d']]['pk']-40
            if mode=='onset' and r['d'] in EF and EF[r['d']].get('on'): return EF[r['d']]['on']+OFF
            o=O.get(r['v'],Oall); return r['st']+o-40 if o is not None else r['e']
        pk,L,k=fit(tr,E); info.append((pk,L,round(k,3),{a:round(b) for a,b in O.items()}))
        for r in te:
            e=E(r); eh=e//60; win=[j for j in range(1,20) if 0<=5+j-eh<=2]
            eh0=r['e']//60; win=[j for j in range(1,20) if 0<=5+j-eh0<=2]
            if not win: continue
            b=np.array(r['b5']); act=b+np.array(r['x5']); pred=b+k*r['A']*hour_share(e,pk,L)
            aw=act[win].sum(); pw=pred[win].sum(); bw=b[win].sum()
            res.append(dict(d=r['d'],ape=abs(pw-aw)/aw,apen=abs(bw-aw)/aw,hit=int(np.argmax(act[win]))==int(np.argmax(pred[win])),pw=pw,aw=aw,
                            hape=float(np.mean(np.abs(pred[win]-act[win])/np.maximum(act[win],1))),ae=float(np.abs(pred[win]-act[win]).sum()),asum=float(act[win].sum()),pke=float(abs(pred[win].max()-act[win].max())/act[win].max()),nae=float(np.abs(b[win]-act[win]).sum())))
    return res,info
cov={d for d in EF if EF[d]['z']>=ZMIN}
OFF=-25
for mode in ['venue_rt']:
    res,info=run(mode)
    for sub,name in [(res,'all'),([x for x in res if x['d'] in cov],'parking-covered')]:
        if not sub: continue
        m=lambda k: float(np.median([x[k] for x in sub]))
        print(mode,name,len(sub),'WAPE %.3f'%(sum(x['ae'] for x in sub)/sum(x['asum'] for x in sub)),'WAPEnaive %.3f'%(sum(x['nae'] for x in sub)/sum(x['asum'] for x in sub)),'peakErr %.3f'%m('pke'),'MAPE(3h sum) %.3f'%m('ape'),'hourMAPE %.3f'%m('hape'),'naive %.3f'%m('apen'),'peakhit %.2f'%np.mean([x['hit'] for x in sub]),'w20 %.2f'%np.mean([x['ape']<=.2 for x in sub]))
    print('  params',info[0]); print('r %.3f'%np.corrcoef([x['pw'] for x in res],[x['aw'] for x in res])[0,1])
