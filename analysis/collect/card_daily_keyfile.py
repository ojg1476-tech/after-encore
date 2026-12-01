# 서울시 지하철 역별 일별 승하차(CardSubwayStatsNew) 2025-01-01 ~ 어제까지, 올림픽공원 주변 3개 역만 저장해요.
# 인증키는 같은 폴더 keys.txt 의 SEOUL_KEY 를 그대로 써요.
import json, os, time, datetime as dt, urllib.request, urllib.parse
K = {}
for line in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "keys.txt"), encoding="utf-8-sig"):
    if "=" in line: a, b = line.split("=", 1); K[a.strip()] = b.strip()
KEY = urllib.parse.quote(urllib.parse.unquote(K.get("SEOUL_KEY", "")))
if not KEY: print("keys.txt 에 SEOUL_KEY 가 없어요."); raise SystemExit
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "api", "card_daily_3st.json")
want = ("올림픽공원", "몽촌토성", "한성백제")
def get(ds):
    url = f"http://openapi.seoul.go.kr:8088/{KEY}/json/CardSubwayStatsNew/1/1000/{ds}"
    return json.loads(urllib.request.urlopen(url, timeout=30).read().decode("utf-8"))
# 먼저 하루치로 응답 모양을 확인
test = (dt.date.today() - dt.timedelta(days=5)).strftime("%Y%m%d")
try:
    j = get(test)
except Exception as e:
    print("연결 실패:", repr(e)); raise SystemExit
body = j.get("CardSubwayStatsNew") or {}
rows = body.get("row") or []
print("테스트", test, "결과:", (body.get("RESULT") or j.get("RESULT")), "행 수:", len(rows))
if not rows:
    print("응답 앞부분:", str(j)[:300]); raise SystemExit
keys = list(rows[0].keys()); print("필드:", keys)
nmk = next(k for k in keys if "NM" in k and "STA" in k or k in ("SBWY_STNS_NM", "SUB_STA_NM"))
onk = next(k for k in keys if k in ("GTON_TNOPE", "RIDE_PASGR_NUM"))
offk = next(k for k in keys if k in ("GTOFF_TNOPE", "ALIGHT_PASGR_NUM"))
lnk = next(k for k in keys if "LINE" in k or k == "SBWY_ROUT_LN_NM")
res = {}
if os.path.exists(OUT):
    try: res = json.load(open(OUT, encoding="utf-8"))
    except Exception: res = {}
res.pop("_keys", None)
d = dt.date(2025, 1, 1); end = dt.date.today() - dt.timedelta(days=1); n = 0; miss = 0
while d <= end:
    ds = d.strftime("%Y%m%d")
    if not res.get(ds):
        for attempt in range(3):
            try:
                rr = (get(ds).get("CardSubwayStatsNew") or {}).get("row") or []
                if rr: res[ds] = [[r[lnk], r[nmk], int(float(r[onk])), int(float(r[offk]))] for r in rr if any(str(r[nmk]).startswith(w) for w in want)]
                else: miss += 1
                break
            except Exception as e:
                time.sleep(1.5)
        n += 1
        if n % 30 == 0:
            json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False); print("…", ds, len(res), "일 저장 / 자료 없음", miss)
        time.sleep(0.1)
    d += dt.timedelta(days=1)
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print("done", len(res), "일 ->", OUT)
