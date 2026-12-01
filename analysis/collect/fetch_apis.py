# -*- coding: utf-8 -*-
"""
올림픽공원 공연 당일 가이드 - API 스냅샷 수집 스크립트
실행: 이 파일이 있는 폴더에서  python fetch_apis.py
- 인증키는 실행할 때 직접 붙여넣습니다. 키는 어떤 파일에도 저장되지 않습니다.
- 결과는 같은 폴더의 api 폴더에 저장됩니다.
- 키가 없는 항목은 그냥 Enter 를 누르면 건너뜁니다.
"""
import json, os, sys, time, datetime, getpass
import urllib.request, urllib.parse, urllib.error
try:
    # Windows 인증서 저장소로 HTTPS를 검증(검증은 그대로 켜 둠). 체육공단 사이트처럼 중간 인증서가 빠진 경우에도 통과됨.
    import truststore; truststore.inject_into_ssl()
except ImportError:
    pass

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'api')
os.makedirs(OUT, exist_ok=True)
log = []

def get(url, timeout=30):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (OlympicParkGuide prototype)'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    for enc in ('utf-8', 'cp949'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode('utf-8', 'replace')

def save(name, text):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f:
        f.write(text)

def run(label, fn):
    print(f'\n[{label}]')
    try:
        n = fn()
        log.append(f'OK   {label} {n or ""}')
        print('  완료', n or '')
    except urllib.error.HTTPError as e:
        log.append(f'FAIL {label} HTTP {e.code}')
        print('  실패 HTTP', e.code)
    except Exception as e:
        log.append(f'FAIL {label} {type(e).__name__}: {str(e)[:200]}')
        print('  실패', type(e).__name__, str(e)[:200])

def ask(prompt):
    k = input(prompt + ' (붙여넣고 Enter, 없으면 그냥 Enter): ').strip()
    return urllib.parse.unquote(k) if k else ''   # Encoding 키를 넣어도 동작하도록

KEYFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'keys.txt')
if not os.path.exists(KEYFILE):
    with open(KEYFILE, 'w', encoding='utf-8') as f:
        f.write('DATA_KEY=\nSEOUL_KEY=\nCULT_KEY_LINKED=\nCULT_KEY_SHOWS=\nCULT_SHOW_ID=\n')
    print('keys.txt 파일을 만들었어요. 메모장으로 열어 = 뒤에 키를 붙여넣고 저장한 뒤 다시 실행하세요.')
    os.startfile(KEYFILE) if hasattr(os, 'startfile') else None
    sys.exit()
K = {}
for line in open(KEYFILE, encoding='utf-8-sig'):
    if '=' in line:
        a, b = line.split('=', 1); K[a.strip()] = b.strip()
uq = lambda v: urllib.parse.unquote(v) if v else ''
DATA_KEY, SEOUL_KEY = uq(K.get('DATA_KEY')), uq(K.get('SEOUL_KEY'))
CULT_KEY = uq(K.get('CULT_KEY_LINKED') or K.get('CULT_KEY'))
CULT_KEY2 = uq(K.get('CULT_KEY_SHOWS')) or CULT_KEY
CULT_SHOW_ID = K.get('CULT_SHOW_ID', '').split()[0] if K.get('CULT_SHOW_ID', '').strip() else ''
print('키 확인:', {k: ('있음' if v else '없음') for k, v in [('공공데이터포털', DATA_KEY), ('서울', SEOUL_KEY), ('문화데이터광장 연계', CULT_KEY), ('문화데이터광장 공연정보', CULT_KEY2), ('공연정보 API 번호', CULT_SHOW_ID)]})

now = datetime.datetime.now()

# ---------- 1. 기상청 단기예보 (올림픽공원 격자 nx=62, ny=126) ----------
def kma():
    # 발표시각 02,05,08,11,14,17,20,23시 (발표 후 약 10분 뒤 제공)
    t = now - datetime.timedelta(minutes=15)
    hours = [2, 5, 8, 11, 14, 17, 20, 23]
    past = [h for h in hours if h <= t.hour]
    if past:
        bd, bt = t.strftime('%Y%m%d'), f'{past[-1]:02d}00'
    else:
        y = t - datetime.timedelta(days=1)
        bd, bt = y.strftime('%Y%m%d'), '2300'
    q = urllib.parse.urlencode({'serviceKey': DATA_KEY, 'pageNo': 1, 'numOfRows': 1000, 'dataType': 'JSON',
                                'base_date': bd, 'base_time': bt, 'nx': 62, 'ny': 126})
    txt = get('https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst?' + q)
    save('kma_vilage_fcst.json', txt)
    return f'{bd} {bt}'

# ---------- 2. 한국관광공사 영문 관광정보 (공원 반경 3km) ----------
def kto():
    out = []
    for page in (1, 2):
        q = urllib.parse.urlencode({'serviceKey': DATA_KEY, 'numOfRows': 100, 'pageNo': page, 'MobileOS': 'ETC',
                                    'MobileApp': 'OlympicParkGuide', '_type': 'json', 'arrange': 'E',
                                    'mapX': '127.1213', 'mapY': '37.5205', 'radius': '3000'})
        txt = get('https://apis.data.go.kr/B551011/EngService2/locationBasedList2?' + q)
        save(f'kto_eng_nearby_p{page}.json', txt)
        out.append(len(txt))
        time.sleep(1)
    return out

# ---------- 3. 서울교통공사 역별 열차 시간표 ----------
STATIONS = {'2556': '올림픽공원_5', '4136': '올림픽공원_9', '2814': '몽촌토성_8', '4135': '한성백제_9'}
def seoul_tt():
    n = 0
    for code, nm in STATIONS.items():
        for week in ('1', '2', '3'):          # 1 평일, 2 토요일, 3 휴일
            for inout in ('1', '2'):          # 1 상행/내선, 2 하행/외선
                url = f'http://openAPI.seoul.go.kr:8088/{urllib.parse.quote(SEOUL_KEY)}/json/SearchSTNTimeTableByIDService/1/500/{code}/{week}/{inout}/'
                txt = get(url)
                save(f'seoul_tt_{nm}_w{week}_d{inout}.json', txt)
                n += 1
                time.sleep(0.3)
    return f'{n}개 파일'

# ---------- 4. 문화공공데이터광장: 차량입출차·공연·날씨 연계 데이터 (API_CPM_009) ----------
def kcisa(api_id, prefix, rows=1000, max_pages=20, key=None):
    n = 0
    for page in range(1, max_pages + 1):
        q = urllib.parse.urlencode({'serviceKey': key or CULT_KEY, 'numOfRows': rows, 'pageNo': page})
        base = api_id if api_id.startswith('http') else f'https://api.kcisa.kr/openapi/{api_id}/request'
        for attempt in range(6):
            try:
                txt = get(base.split('?')[0] + '?' + q, timeout=60); break
            except urllib.error.HTTPError as e:
                if e.code != 429 or attempt == 5: raise
                print(f'  호출 제한(429), 60초 기다렸다 다시 시도해요 (페이지 {page})'); time.sleep(60)
        save(f'{prefix}_p{page:02d}.xml', txt)
        n += 1
        if txt.count('<item>') < rows and txt.count('"item"') == 0:
            break
        time.sleep(12)   # 호출 간격 제한 대비
    return f'{n}페이지'

ONLY_LINKED = 'linked' in sys.argv or 'citydata' in sys.argv or 'images' in sys.argv or 'media' in sys.argv

# ---------- media: real map geometry (OpenStreetMap) + more KTO photos ----------
def osm_map():
    q = """[out:json][timeout:90];
(
 nwr["leisure"](37.506,127.103,37.528,127.137);
 nwr["natural"](37.506,127.103,37.528,127.137);
 nwr["landuse"](37.506,127.103,37.528,127.137);
 way["building"](37.506,127.103,37.528,127.137);
 way["highway"](37.506,127.103,37.528,127.137);
 way["railway"](37.506,127.103,37.528,127.137);
 node["railway"="subway_entrance"](37.506,127.103,37.528,127.137);
 nwr["public_transport"="station"](37.506,127.103,37.528,127.137);
 nwr["historic"](37.506,127.103,37.528,127.137);
 nwr["tourism"](37.506,127.103,37.528,127.137);
 node["amenity"="toilets"](37.506,127.103,37.528,127.137);
 way["barrier"](37.506,127.103,37.528,127.137);
);
out geom;"""
    data = urllib.parse.urlencode({'data': q}).encode()
    for host in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'):
        try:
            req = urllib.request.Request(host, data=data, headers={'User-Agent': 'OlympicParkGuide/1.0 (contest prototype)'})
            with urllib.request.urlopen(req, timeout=120) as r:
                txt = r.read().decode('utf-8')
            save('osm_park.json', txt)
            return f'{len(txt) // 1024}KB'
        except Exception as e:
            print('  재시도', host, str(e)[:80])
    raise RuntimeError('OSM 서버 응답 없음')

KTO_WORDS = ['Olympic Park', 'Mongchontoseong', 'Seoul Baekje Museum', 'SOMA', 'Bangi-dong', 'Seokchon', 'Songnidan', 'Lotte World Tower', 'Peace Gate', 'Olympic Hall', 'KSPO DOME']
def kto_media():
    d = os.path.join(OUT, 'img'); os.makedirs(d, exist_ok=True)
    jobs, n = [], 0
    def api(op, extra):
        p = {'serviceKey': DATA_KEY, 'MobileOS': 'ETC', 'MobileApp': 'OlympicParkGuide', '_type': 'json', 'numOfRows': 20, 'pageNo': 1}
        p.update(extra)
        return get(f'https://apis.data.go.kr/B551011/EngService2/{op}?' + urllib.parse.urlencode(p))
    for w in KTO_WORDS:
        try:
            txt = api('searchKeyword2', {'keyword': w, 'arrange': 'A'})
            save('kto_kw_' + w.replace(' ', '_') + '.json', txt)
            items = (json.loads(txt).get('response', {}).get('body', {}).get('items') or {})
            items = items.get('item', []) if isinstance(items, dict) else []
            for x in items[:6]:
                if x.get('firstimage'): jobs.append(('kto_' + x['contentid'], x['firstimage']))
        except Exception as e:
            print('  검색 실패', w, str(e)[:60])
        time.sleep(0.4)
    for cid in ('789703',):
        try:
            txt = api('detailImage2', {'contentId': cid, 'imageYN': 'Y'})
            save(f'kto_images_{cid}.json', txt)
            items = (json.loads(txt).get('response', {}).get('body', {}).get('items') or {})
            items = items.get('item', []) if isinstance(items, dict) else []
            for i, x in enumerate(items):
                if x.get('originimgurl'): jobs.append((f'kto_{cid}_{i:02d}', x['originimgurl']))
        except Exception as e:
            print('  사진목록 실패', cid, str(e)[:60])
    have = {f.rsplit('.', 1)[0] for f in os.listdir(d)}
    for name, url in jobs:
        if name in have: continue
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            if len(data) > 2000:
                open(os.path.join(d, name + '.jpg'), 'wb').write(data); n += 1; have.add(name)
            time.sleep(0.2)
        except Exception as e:
            print('  실패', name, str(e)[:60])
    return f'사진 {n}장'
if 'media' in sys.argv:
    run('실제 지도 데이터 (OpenStreetMap)', osm_map)
    if DATA_KEY: run('관광공사 사진 더 받기', kto_media)
# ---------- images: show posters (Olympic Park English show data) + KTO photos ----------
def images():
    import csv, re as _re
    d = os.path.join(OUT, 'img'); os.makedirs(d, exist_ok=True)
    base = os.path.dirname(os.path.abspath(__file__))
    jobs = []
    for fn in os.listdir(base):
        if fn.startswith('한국체육산업개발주식회사_영문 공연정보') and fn.endswith('.csv'):
            for enc in ('cp949', 'utf-8-sig'):
                try:
                    rows = list(csv.DictReader(open(os.path.join(base, fn), encoding=enc))); break
                except UnicodeDecodeError: rows = []
            for r in rows:
                if r.get('공연일자', '') >= '2026-06-01' and r.get('공연이미지'):
                    jobs.append(('poster_' + r['일련번호'].split('-')[-1], r['공연이미지']))
    try:
        k = json.load(open(os.path.join(OUT, 'kto_eng_nearby_p1.json'), encoding='utf-8'))['response']['body']['items']['item']
        for x in k:
            for key in ('firstimage', 'firstimage2'):
                if x.get(key): jobs.append(('kto_' + x['contentid'] + ('' if key == 'firstimage' else '_s'), x[key])); 
    except Exception as e:
        print('  관광공사 파일 없음', e)
    n = 0
    have = {f.rsplit('.', 1)[0] for f in os.listdir(d)}
    jobs = [j for j in jobs if j[0] not in have]
    for name, url in jobs:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.ksponco.or.kr/'})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read(); ct = r.headers.get('Content-Type', '')
            ext = '.png' if 'png' in ct else '.gif' if 'gif' in ct else '.webp' if 'webp' in ct else '.jpg'
            if len(data) < 2000: continue
            open(os.path.join(d, name + ext), 'wb').write(data); n += 1
            time.sleep(0.3)
        except Exception as e:
            print('  실패', name, str(e)[:80])
    return f'{n}/{len(jobs)}장'
if 'images' in sys.argv:
    run('공연 포스터·관광 사진 내려받기', images)

def citydata():
    n = 0
    for svc in ('citydata_ppltn', 'citydata'):
        url = f'http://openAPI.seoul.go.kr:8088/{urllib.parse.quote(SEOUL_KEY)}/json/{svc}/1/5/' + urllib.parse.quote('올림픽공원')
        txt = get(url, timeout=60)
        save(f'seoul_{svc}_{now.strftime("%H%M")}.json', txt); n += 1
        time.sleep(1)
    return f'{n}개 파일'
if SEOUL_KEY and 'citydata' in sys.argv:
    run('서울 실시간 도시데이터 (올림픽공원)', citydata)
if DATA_KEY and not ONLY_LINKED:
    run('기상청 단기예보', kma)
    run('관광공사 영문 관광정보', kto)
if SEOUL_KEY and not ONLY_LINKED:
    run('서울 열차 시간표', seoul_tt)
if CULT_KEY and 'citydata' not in sys.argv and 'images' not in sys.argv:
    LINKED = K.get('CULT_LINKED_URL', '').strip() or 'API_CPM_009'
    run(f'연계 데이터 {LINKED}', lambda: kcisa(LINKED, 'kcisa_linked'))
if CULT_KEY2 and CULT_SHOW_ID and not ONLY_LINKED:
    run(f'올림픽공원 공연정보 {CULT_SHOW_ID}', lambda: kcisa(CULT_SHOW_ID, 'kcisa_shows', rows=500, key=CULT_KEY2))

save('_log.txt', '\n'.join(log))
print('\n=== 끝 ===')
print('\n'.join(log))
print(f'\n결과 폴더: {OUT}')
print('keys.txt 는 다 쓰고 나면 지워도 돼요.')
