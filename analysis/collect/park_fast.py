# 입출차(API_CPM_008) 병렬 다운로드 — keys.txt 의 CULT_KEY_PARKING 사용 (키는 화면에 출력하지 않음)
# 1단계: 4페이지마다 1개(전 기간 고르게 표본) → 2단계: 나머지. 이미 받은 파일은 건너뜀.
import os, re, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "api")
K = {}
for line in open(os.path.join(HERE, "keys.txt"), encoding="utf-8-sig"):
    if "=" in line: a, b = line.split("=", 1); K[a.strip()] = b.strip()
KEY = urllib.parse.unquote(K.get("CULT_KEY_PARKING", ""))
URL = "https://api.kcisa.kr/openapi/API_CPM_008/request"; ROWS = 1000; PAGES = 2412; W = 6
def fn(p): return os.path.join(OUT, f"kcisa_parking_p{p:04d}.xml")
def job(p):
    if os.path.exists(fn(p)) and os.path.getsize(fn(p)) > 500: return p, "skip"
    q = urllib.parse.urlencode({"serviceKey": KEY, "numOfRows": ROWS, "pageNo": p})
    for a in range(5):
        try:
            d = urllib.request.urlopen(urllib.request.Request(URL + "?" + q, headers={"Accept": "application/xml"}), timeout=90).read()
            if b"<item>" not in d: raise ValueError("empty")
            open(fn(p) + ".tmp", "wb").write(d); os.replace(fn(p) + ".tmp", fn(p)); return p, "ok"
        except Exception as e:
            time.sleep(3 + a * 4)
    return p, "fail"
order = [p for p in range(1, PAGES + 1) if p % 4 == 1] + [p for p in range(1, PAGES + 1) if p % 4 != 1]
t0 = time.time(); n = 0; fails = []
with ThreadPoolExecutor(W) as ex:
    futs = [ex.submit(job, p) for p in order]
    for f in as_completed(futs):
        p, s = f.result(); n += 1
        if s == "fail": fails.append(p)
        if n % 50 == 0: print(f"  {n}/{PAGES}  {int(time.time()-t0)}s  실패 {len(fails)}")
print("done. 실패 페이지:", fails[:50])
