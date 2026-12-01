import re,glob,json,collections,numpy as np,datetime as dt,sys
B=''
cal=json.load(open(B+'cal.json'))
# 1) parse all staged pages
ex=collections.defaultdict(lambda:np.zeros(144)); seen=set()
for f in sorted(glob.glob('data/kcisa_parking_p*.xml')):
    s=open(f,encoding='utf-8').read()
    for lid,d in re.findall(r'<LOCAL_ID>([^<]*)</LOCAL_ID>.*?<DESCRIPTION>([^<]*)</DESCRIPTION>',s,re.S):
        if lid in seen: continue
        seen.add(lid)
        m=re.search(r'출차시간:(\d{4}-\d\d-\d\d) (\d\d):(\d\d)',d)
        if not m: continue
        ex[m.group(1)][(int(m.group(2))*60+int(m.group(3)))//10]+=1
print('rows',len(seen),'days',len(ex))
# per-day sampling fraction is unknown -> normalise by the day's 09-18h exits
def norm(a): s=a[54:108].sum(); return a/s if s>50 else None
wk=lambda d: dt.date.fromisoformat(d).weekday()>=5
showdays={d for d,v in cal.items() if any(x['t'] for x in v)}
base={0:[],1:[]}
for d,a in ex.items():
    n=norm(a)
    if n is not None and d not in showdays and d.startswith('2025'): base[wk(d)].append(n)
allb=base[0]+base[1]; med={k:np.median(allb,axis=0) for k in (0,1)}
print('base days',{k:len(v) for k,v in base.items()})
def runtime(x):
    m=re.search(r'(\d+)\s*분',x.get('dur') or ''); return int(m.group(1)) if m else None
out=[]
for d,v in sorted(cal.items()):
    if d not in ex or not d.startswith('2025'): continue
    n=norm(ex[d]); b=med[wk(d)]
    if n is None or b is None: continue
    shows=[x for x in v if x['t']]
    if not shows: continue
    last=max(shows,key=lambda x:x['t'][-1]); st=last['t'][-1]
    exc=np.convolve(n-b,[1,1,1],'same')
    lo=(st+60)//10; hi=min(143,(st+330)//10)
    if lo>=hi: continue
    j=lo+int(np.argmax(exc[lo:hi])); pk=j*10+5
    strength=exc[j]/max(1e-9,np.std((n-b)[54:108])*3)
    rt=runtime(last)
    sd=np.std((n-b)[54:108]); on=None
    for jj in range(lo,hi):
        if (n-b)[jj]>3*sd and (n-b)[jj+1]>3*sd: on=jj*10; break
    out.append(dict(d=d,v=last['v'],st=st,rt=rt,pk=pk,on=on,z=float(strength),n=int(ex[d].sum()),title=last['title'][:30]))
for o in out: print(o['d'],o['v'],f"{o['st']//60}:{o['st']%60:02d}",o['rt'],f"peak {o['pk']//60}:{o['pk']%60:02d}",'off',o['pk']-o['st'],'z%.1f'%o['z'],o['n'],o['title'])
json.dump(out,open('endfit.json','w'),ensure_ascii=False)
