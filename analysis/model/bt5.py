import json,numpy as np,collections,datetime as dt,statistics as st,re
exec(open('bt2.py').read().split("R=[]")[0])
def run_of(x):
    m=re.search(r'(\d+)\s*분',x.get('dur') or ''); return int(m.group(1)) if m else 120
def feat(d):
    xs=[x for x in cal.get(iso(d),[]) if x['v'] in VA]
    A=0; late=0; ends=[]
    for x in xs:
        a,s=prior(x); n=max(1,len(x['t'])); A+=a*(1 if n==1 else 1.6)
        if x['t']: ends.append(x['t'][-1]+run_of(x)+15)
    e=max(ends) if ends else 21*60+30
    wk=D(d).weekday()>=5 or d in HOL
    return np.array([A, A*wk, A*(e>=22*60), A*(len(xs)>=2)]), e
def base_past(d,k):
    c=[card[x][k] for x in dates if x<d and x not in show and dtype(x)==dtype(d) and (D(d)-D(x)).days<=42]
    if len(c)<2: c=[card[x][k] for x in dates if x<d and x not in show and dtype(x)==dtype(d)]
    return st.median(c) if c else None
F={d:feat(d)[0] for d in dates}
months=['202605','202606','202607','202608','202609','202610','202611']
def evaluate(cols,label):
    pts=[]; resid_hist=[]
    for m in months:
        tr=[d for d in dates if d<m+'01' and d in show and base_past(d,'op')]
        te=[d for d in dates if d[:6]==m and d in show and base_past(d,'op')]
        X=np.array([F[d][cols] for d in tr]); y=np.array([card[d]['op']-base_past(d,'op') for d in tr])
        c,*_=np.linalg.lstsq(X,y,rcond=None)
        # residual ratios on train for intervals
        rr=[(card[d]['op'])/(base_past(d,'op')+F[d][cols]@c) for d in tr]
        lo,hi=np.quantile(rr,.1),np.quantile(rr,.9)
        for d in te:
            b=base_past(d,'op'); p=b+F[d][cols]@c; a=card[d]['op']
            pts.append((d,p,a,b,p*lo,p*hi))
    P=np.array([x[1] for x in pts]);A_=np.array([x[2] for x in pts]);B=np.array([x[3] for x in pts]);L=np.array([x[4] for x in pts]);H=np.array([x[5] for x in pts])
    r=dict(label=label,n=len(pts),mape=float(np.median(abs(P-A_)/A_)),naive=float(np.median(abs(B-A_)/A_)),w20=float(np.mean(abs(P-A_)/A_<=.2)),cover=float(np.mean((A_>=L)&(A_<=H))),width=float(np.median((H-L)/P)),r=float(np.corrcoef(P,A_)[0,1]))
    return r,pts
for cols,lab in [([0],'A only'),([0,1],'A+weekend'),([0,2],'A+late'),([0,3],'A+multi'),([0,1,2,3],'all')]:
    print(evaluate(cols,lab)[0])
