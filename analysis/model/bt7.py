import numpy as np
exec(open('bt5.py').read().split("for cols,lab in")[0])
def ev(fx,label):
    pts=[]
    for m in months:
        tr=[d for d in dates if d<m+'01' and d in show and base_past(d,'op')]
        te=[d for d in dates if d[:6]==m and d in show and base_past(d,'op')]
        X=np.array([fx(d) for d in tr]); y=np.array([card[d]['op']-base_past(d,'op') for d in tr])
        c,*_=np.linalg.lstsq(X,y,rcond=None)
        for d in te: b=base_past(d,'op'); pts.append((b+fx(d)@c,card[d]['op'],b))
    P,A,B=map(np.array,zip(*pts)); e=np.abs(P-A)/A
    act=A>=1.5*B; prd=P>=1.5*B; tp=(act&prd).sum()
    print(label,'MAPE %.3f w20 %.2f r %.2f rec %.2f prec %.2f'%(np.median(e),np.mean(e<=.2),np.corrcoef(P,A)[0,1],tp/act.sum(),tp/max(1,prd.sum())))
    return P,A,B
lA=lambda d: F[d][0]
ev(lambda d: np.array([lA(d)]),'A')
ev(lambda d: np.array([1.0]),'flag')
ev(lambda d: np.array([1.0,lA(d)]),'flag+A')
ev(lambda d: np.array([1.0,np.log1p(lA(d))]),'flag+logA')
ev(lambda d: np.array([1.0,lA(d),F[d][1]]),'flag+A+wkA')
ev(lambda d: np.array([1.0,float(feat(d)[1]>=22*60)]),'flag+late')
ev(lambda d: np.array([1.0,lA(d),float(feat(d)[1]>=22*60)]),'flag+A+late')
ev(lambda d: np.array([1.0,lA(d),float(D(d).weekday()>=5 or d in HOL)]),'flag+A+wkend')
