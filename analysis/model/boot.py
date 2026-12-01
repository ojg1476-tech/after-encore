import numpy as np,json
src=open('bt5.py').read().split("for cols,lab in")[0]
exec(src)
r,pts=evaluate([0],'A only')
print(r)
# constant-uplift baseline (show day flag only), rolling origin
cu=[]
for m in months:
    tr=[d for d in dates if d<m+'01' and d in show and base_past(d,'op')]
    up=np.median([card[d]['op']-base_past(d,'op') for d in tr])
    for d in [d for d in dates if d[:6]==m and d in show and base_past(d,'op')]:
        cu.append(base_past(d,'op')+up)
P=np.array([x[1] for x in pts]);A=np.array([x[2] for x in pts]);B=np.array([x[3] for x in pts]);C=np.array(cu)
e=lambda Q: np.abs(Q-A)/A
print('n',len(A),'model %.3f naive %.3f showflag %.3f'%(np.median(e(P)),np.median(e(B)),np.median(e(C))))
rng=np.random.default_rng(1); n=len(A); dB=[];dC=[]
for _ in range(10000):
    i=rng.integers(0,n,n); dB.append(np.median(e(B)[i])-np.median(e(P)[i])); dC.append(np.median(e(C)[i])-np.median(e(P)[i]))
print('vs naive diff %.3f CI'%(np.median(e(B))-np.median(e(P))),np.percentile(dB,[2.5,97.5]).round(3),'P(>0)=%.3f'%np.mean(np.array(dB)>0))
print('vs showflag diff %.3f CI'%(np.median(e(C))-np.median(e(P))),np.percentile(dC,[2.5,97.5]).round(3),'P(>0)=%.3f'%np.mean(np.array(dC)>0))
# alerts
act=A>=1.5*B; prd=P>=1.5*B; prdC=C>=1.5*B
tp=(act&prd).sum(); fp=(~act&prd).sum(); fn=(act&~prd).sum()
print('alert TP %d FP %d FN %d recall %.2f precision %.2f'%(tp,fp,fn,tp/(tp+fn),tp/(tp+fp)))
tp2=(act&prdC).sum(); fp2=(~act&prdC).sum(); fn2=(act&~prdC).sum(); print('showflag alert recall %.2f precision %.2f'%(tp2/(tp2+fn2),tp2/max(1,tp2+fp2)))
# wilcoxon-style sign test on abs errors
from math import comb
w=(e(P)<e(B)).sum(); print('model better than naive on %d/%d days'%(w,n))
w2=(e(P)<e(C)).sum(); print('model better than showflag on %d/%d days'%(w2,n))
json.dump(dict(n=int(n),mape=float(np.median(e(P))),naive=float(np.median(e(B))),flag=float(np.median(e(C))),ciB=list(np.percentile(dB,[2.5,97.5])),ciC=list(np.percentile(dC,[2.5,97.5])),rec=float(tp/(tp+fn)),prec=float(tp/(tp+fp)),recC=float(tp2/(tp2+fn2)),precC=float(tp2/max(1,tp2+fp2)),winB=int(w),winC=int(w2)),open('boot_res.json','w'))
print('w20: model %.2f naive %.2f flag %.2f'%(np.mean(e(P)<=.2),np.mean(e(B)<=.2),np.mean(e(C)<=.2)))
r_=json.load(open('boot_res.json')); r_['w20C']=float(np.mean(e(C)<=.2)); json.dump(r_,open('boot_res.json','w'))
