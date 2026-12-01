import csv,io,json,collections
H={}  # (date,stn,line) -> 24 vector boardings (all passenger types)
cols=None
for f in ['서울교통공사_1_8호선 역별 일별 시간대별 승객유형별 승하차인원_20250630.csv','서울교통공사_1_8호선 역별 일별 시간대별 승객유형별 승하차인원_20251231.csv']:
    raw=open('data/'+f,'rb').read()
    try: t=raw.decode('utf-8-sig')
    except: t=raw.decode('cp949')
    r=csv.reader(io.StringIO(t)); hdr=next(r)
    for row in r:
        if len(row)<10: continue
        stn=row[4]
        if not (stn.startswith('올림픽공원') or stn.startswith('몽촌토성')): continue
        if row[5]!='승차': continue
        k=(row[1],'op' if stn.startswith('올림픽공원') else 'mt')
        v=[int(float(x or 0)) for x in row[7:27]]
        H.setdefault(k,[0]*20)
        H[k]=[a+b for a,b in zip(H[k],v)]
print(hdr[7:27]); print(len(H))
json.dump({f'{d}|{s}':v for (d,s),v in H.items()},open('h25.json','w'))
D9=collections.defaultdict(lambda: collections.Counter())
for f in ['서울교통공사_9호선 역별 일별 승객유형별 승하차인원_250101-251231.csv','서울교통공사_9호선 역별 일별 승객유형별 승하차인원_20260131.csv']:
    raw=open('data/'+f,'rb').read()
    try: t=raw.decode('utf-8-sig')
    except: t=raw.decode('cp949')
    r=csv.reader(io.StringIO(t)); next(r)
    for row in r:
        if len(row)<8 or row[5]!='승차': continue
        nm=row[4]
        k='op9' if nm.startswith('올림픽공원') else ('hb' if nm.startswith('한성백제') else None)
        if k: D9[row[1]][k]+=int(float(row[7].strip() or 0))
json.dump(D9,open('d9.json','w'))
print(len(D9), list(D9.items())[:2])
ks=sorted(H)[:2]; print(ks, H[ks[0]])
