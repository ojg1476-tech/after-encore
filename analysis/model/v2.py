import json,collections,statistics as st,datetime as dt,random,math
rows=json.load(open('linked_rows.json'))
days=collections.defaultdict(dict)
for r in rows: days[r['dt'][:10]][int(r['dt'][11:13])]=r
full=[d for d,v in days.items() if all(h in v for h in range(8,24))]
def dtype(d):
    w=dt.date.fromisoformat(d).weekday(); h=any(x['hol'] for x in days[d].values())
    return 'we' if (w>=5 or h) else 'wd'
def season(d): m=int(d[5:7]); return 'w' if m in (12,1,2) else ('s' if m in (6,7,8) else 'm')
A={d:max(x['aud'] for x in days[d].values()) for d in full}
start={}
for d in full:
    hs=[h for h,x in days[d].items() if x['aud']>0]
    if hs: start[d]=min(hs)
show=[d for d in full if A[d]>0 and d in start]
non=[d for d in full if A[d]==0]
H=range(8,24)
def base_prof(ds):
    out={}
    for key in set((dtype(d),season(d)) for d in ds):
        g=[d for d in ds if (dtype(d),season(d))==key]
        out[key]={h:st.median(days[d][h]['vis'] for d in g) for h in H}
    return out
B=base_prof(non)
def base(d):
    k=(dtype(d),season(d))
    if k in B: return B[k]
    k2=[x for x in B if x[0]==dtype(d)][0]; return B[k2]
def fitg(ds):
    acc=collections.defaultdict(list)
    for d in ds:
        b=base(d)
        for h in H:
            rel=h-start[d]
            if -8<=rel<=5: acc[rel].append((days[d][h]['vis']-b[h])/A[d])
    return {k:st.median(v) for k,v in acc.items()}
def pred(d,g): b=base(d); return {h:b[h]+A[d]*g.get(h-start[d],0) for h in H}
random.seed(7); sd=show[:]; random.shuffle(sd); K=5
res=[];resb=[]
for k in range(K):
    test=sd[k::K]; train=[d for d in sd if d not in test]; g=fitg(train)
    for d in test:
        p=pred(d,g); b=base(d); act={h:days[d][h]['vis'] for h in H}
        win=[h for h in H if -4<=h-start[d]<=1]
        ape=[abs(p[h]-act[h])/act[h] for h in win if act[h]>0]
        apb=[abs(b[h]-act[h])/act[h] for h in win if act[h]>0]
        pk_a=max(win,key=lambda h:act[h]); pk_p=max(win,key=lambda h:p[h])
        res.append(dict(d=d,mape=st.mean(ape),mapeb=st.mean(apb),peak_act=act[pk_a],peak_pred=p[pk_p],pkh_err=abs(pk_a-pk_p),A=A[d]))
mape=st.median(r['mape'] for r in res); mapeb=st.median(r['mapeb'] for r in res)
pkerr=st.median(abs(r['peak_pred']-r['peak_act'])/r['peak_act'] for r in res)
hit=sum(r['pkh_err']<=1 for r in res)/len(res)
# correlation peak
xs=[r['peak_pred'] for r in res]; ys=[r['peak_act'] for r in res]
mx,my=st.mean(xs),st.mean(ys); r_=sum((a-mx)*(b-my) for a,b in zip(xs,ys))/math.sqrt(sum((a-mx)**2 for a in xs)*sum((b-my)**2 for b in ys))
print(len(show),len(non),'MAPE',round(mape,3),'baseline',round(mapeb,3),'peak err',round(pkerr,3),'peak hour ±1h',round(hit,3),'r',round(r_,3))
g=fitg(show); print({k:round(v,3) for k,v in sorted(g.items())})
json.dump(dict(n=len(show),nb=len(non),mape=mape,mapeb=mapeb,pkerr=pkerr,hit=hit,r=r_,pts=[[round(a),round(b)] for a,b in zip(xs,ys)],g={k:round(v,4) for k,v in g.items()}),open('v2_res.json','w'))
