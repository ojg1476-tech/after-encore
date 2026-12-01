import json,statistics as S,collections
r=json.load(open('rows.json')); fc=json.load(open('/home/claude/build/fc.json'))
v0={d:a for d,a,b,c in fc['val']['pts']}; test=[x for x in r if x['d'] in v0]
def fit(prior, sat_ratio=None, perv=False, hol=True):
    ns=collections.defaultdict(list)
    for x in prior:
        if not x['show']: ns[x['t']].append(x['op'])
    w=S.median(ns['w']); base={'w':w,'f':S.median(ns['f']) if len(ns['f'])>=3 else w*1.1,'h':S.median(ns['h']) if len(ns['h'])>=3 else w*.8}
    base['s']= w*sat_ratio if sat_ratio else (S.median(ns['s']) if len(ns['s'])>=2 else w*1.1)
    ks=collections.defaultdict(list)
    for x in prior:
        if x['show'] and x['A']>0:
            g=('kspo' if 'kspo' in x['v'] else 'other') if perv else 'all'
            ks[g].append((x['op']-base[x['t']])/x['A'])
    k={g:S.median(v) for g,v in ks.items()}
    return base,k
def pred(x,base,k,perv=False):
    g=('kspo' if 'kspo' in x['v'] else 'other') if perv else 'all'
    return base[x['t']]+k.get(g,k.get('all',.5))*x['A']
def ev(name,**kw):
    perv=kw.get('perv',False); P={}
    for x in test:
        prior=[y for y in r if y['d'][:6]<x['d'][:6]]
        b,k=fit(prior,**kw); P[x['d']]=pred(x,b,k,perv)
    e=[abs(x['op']-P[x['d']])/x['op'] for x in test]
    w20=sum(1 for v in e if v<=.2)/len(e)
    print(f"{name:28s} MAPE {S.median(e):.3f} mean {S.mean(e):.3f} within20 {w20:.2f}")
    return P
e0=[abs(x['op']-v0[x['d']])/x['op'] for x in test]; print(f"{'V0 current':28s} MAPE {S.median(e0):.3f} mean {S.mean(e0):.3f} within20 {sum(v<=.2 for v in e0)/len(e0):.2f}")
ev('V1 refit medians')
ev('V2 sat=1.10w',sat_ratio=1.10)
ev('V3 sat=1.10w + venue k',sat_ratio=1.10,perv=True)
ev('V4 venue k',perv=True)
for sr in (1.2,1.3,1.4,1.5): ev(f'sat={sr}',sat_ratio=sr)
import json,statistics as S,collections
exec(open('a3.py').read().split("e0=")[0])
# rolling V2 preds & residual ratios
P={};U={}
for x in test:
    prior=[y for y in r if y['d'][:6]<x['d'][:6]]; b,k=fit(prior,sat_ratio=1.10); P[x['d']]=pred(x,b,k); U[x['d']]=b[x['t']]
rat=sorted(x['op']/P[x['d']] for x in test); n=len(rat)
q=lambda p: rat[min(n-1,int(p*n))]
print('ratio q10 q50 q90',q(.1),q(.5),q(.9))
# calibrated: 80% interval coverage leave-one-out style
cov=0
for i,x in enumerate(test):
    o=sorted(y['op']/P[y['d']] for j,y in enumerate(test) if j!=i); m=len(o)
    lo,hi=o[int(.1*m)],o[int(.9*m)]; cov+= lo<=x['op']/P[x['d']]<=hi
print('LOO coverage',cov/n)
# bias-corrected median?
e=[abs(x['op']-P[x['d']]*q(.5))/x['op'] for x in test]; print('median-bias-corrected MAPE (in-sample q50)',S.median(e))
# alerts: busy = actual>=1.5*usual(type base)
tp=fp=fn=0
for x in test:
    a=x['op']>=1.5*U[x['d']]; p=P[x['d']]>=1.5*U[x['d']]
    tp+=a and p; fp+=p and not a; fn+=a and not p
print('alert rec',tp/(tp+fn),'prec',tp/(tp+fp) if tp+fp else None, tp,fp,fn)
# prob-based alert: P(ratio>=1.5U/pred) from residual dist
def pb(pr,u): t=1.5*u/pr; return sum(1 for v in rat if v>=t)/n
tp=fp=fn=0
for x in test:
    a=x['op']>=1.5*U[x['d']]; p=pb(P[x['d']],U[x['d']])>=.5
    tp+=a and p; fp+=p and not a; fn+=a and not p
print('prob alert rec',tp/(tp+fn),'prec',tp/(tp+fp) if tp+fp else None)
b,k=fit(r,sat_ratio=1.10); print('final base',{a:round(v) for a,v in b.items()},'k',k)
json.dump({'P':P,'rat':rat},open('v2_cv.json','w'))
import json,math
exec(open('a3.py').read().split("e0=")[0])
fc=json.load(open('/home/claude/build/fc.json')); cv=json.load(open('v2_cv.json')); rat=sorted(cv['rat']); n=len(rat)
b,k=fit(r,sat_ratio=1.10); k=k['all']
q10,q90=rat[int(.1*n)],rat[int(.9*n)]
P=fc['prof']
def peak(nt):
    ex={}
    for s in nt['shows']:
        e=s['t']+s['run']+P['lag']; tot=fc['kap']['op']*s['A']
        w=[(m+1)/P['pk'] if m<P['pk'] else (P['L']-m)/(P['L']-P['pk']) for m in range(P['L'])]; ws=sum(w)
        for m,v in enumerate(w):
            h=min(24,(e+m)//60); ex[h]=ex.get(h,0)+tot*v/ws
    best=max(ex, key=lambda h: fc['base']['op'][nt['dt']]*fc['hshare'].get(str(h),.002)+ex[h]); return best
out=[]
for nt in fc['nights']:
    if nt['d']>='2027-01-01': continue
    t=nt['dt']; sea=0.875 if nt['d'][5:]=='12-31' else 0.953
    usual=b[t]*sea; pr=usual+k*nt['A']
    pb=sum(1 for v in rat if v>=1.5*usual/pr)/n
    out.append(dict(d=nt['d'],dt=t,A=nt['A'],shows=[(s['v'],s['title'],s['A'],s['src'],s['t'],s['t']+s['run']) for s in nt['shows']],
      usual=round(usual,-2),pred=round(pr,-2),lo=round(pr*q10,-2),hi=round(pr*q90,-2),ratio=round(pr/usual,2),pbusy=round(pb,2),peak=peak(nt)))
for o in out: print(o['d'],o['dt'],o['A'],o['usual'],o['pred'],o['lo'],o['hi'],o['ratio'],o['pbusy'],o['peak'],[(s[0],s[3]) for s in o['shows']])
json.dump({'model':{'base':b,'k':k,'dec_factor':0.953,'nye_factor':0.875,'q10':q10,'q90':q90},'nights':out},open('prereg.json','w'),ensure_ascii=False,indent=1)
