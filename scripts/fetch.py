"""공공데이터포털 API에서 가공식품 영양성분 전체를 받아 data/foods.json으로 저장

실행: DATA_GO_KR_KEY=인증키 python scripts/fetch.py
- 실패하면 기존 data/foods.json을 그대로 두고 끝나요 (사이트는 기존 데이터로 계속 만들어짐).
- 첫 응답 1건을 data/api_sample.json에 저장해요. 항목 이름이 바뀌면 여기서 확인하고 FIELDS를 고치면 돼요.
"""
import gzip, json, os, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "foods.json.gz")   # 압축 저장 (GitHub 파일 한도 100MB)
ENDPOINT = os.environ.get("API_URL", "https://api.data.go.kr/openapi/tn_pubr_public_nutri_process_info_api")
KEY = os.environ.get("DATA_GO_KR_KEY", "")
ROWS = 1000

# 엑셀 칸 이름 : API 항목 이름 후보 (앞에서부터 먼저 찾은 것을 사용)
FIELDS = {
    "식품코드": ["foodCd"], "식품명": ["foodNm"], "대표식품명": ["foodLv4Nm", "rprsntvFoodNm"],
    "식품대분류명": ["foodLv3Nm", "foodLclasNm"], "영양성분함량기준량": ["nutConSrtrQua"],
    "에너지(kcal)": ["enerc"], "단백질(g)": ["prot", "protein"], "지방(g)": ["fatce", "fat"],
    "탄수화물(g)": ["chocdf", "chocdfQua"], "당류(g)": ["sugar", "sugarQua"], "나트륨(mg)": ["nat", "na"],
    "식품중량": ["foodSize", "foodWt"], "제조사명": ["mfrNm", "mnfctrNm", "makerNm"],
    "데이터기준일자": ["crtrYmd", "referenceDate"],
}
# 이 칸들이 없으면 사이트를 만들 수 없음 (나머지는 없어도 진행)
REQUIRED = ["식품명", "대표식품명", "식품대분류명", "영양성분함량기준량", "에너지(kcal)", "단백질(g)"]

def get(page):
    q = urllib.parse.urlencode({"serviceKey": KEY, "pageNo": page, "numOfRows": ROWS, "type": "json"}, safe="%")
    for attempt in range(6):
        try:
            with urllib.request.urlopen(f"{ENDPOINT}?{q}", timeout=60) as r:
                return json.load(r)
        except Exception as e:
            print(f"page {page} 실패 ({e}), 재시도", file=sys.stderr)
            time.sleep(min(60, 5 * (attempt + 1)))
    raise RuntimeError(f"page {page} 계속 실패")

def pick(item, names):
    for n in names:
        if n in item and item[n] not in (None, ""):
            return item[n]
    return ""

def main():
    if not KEY:
        print("DATA_GO_KR_KEY 없음: 기존 데이터를 그대로 씁니다."); return
    first = get(1)
    body = (first.get("response") or first).get("body", {})
    total = int(body.get("totalCount", 0))
    print(f"전체 {total}건, {-(-total // ROWS)}페이지 받을 예정")
    items = body.get("items", [])
    if isinstance(items, dict): items = items.get("item", [])
    if not items:
        print("응답에 데이터가 없어요:", json.dumps(first, ensure_ascii=False)[:500]); return
    json.dump(items[0], open(os.path.join(ROOT, "data", "api_sample.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("받은 항목 이름:", list(items[0].keys()))
    missing = [k for k, v in FIELDS.items() if not any(n in items[0] for n in v)]
    if missing: print("못 찾은 칸 (data/api_sample.json 보고 FIELDS 수정):", missing)
    if any(k in missing for k in REQUIRED):
        print("꼭 필요한 칸이 없어서 기존 데이터를 유지해요."); return
    rows, page = [], 1
    while True:
        rows += [{k: pick(it, v) for k, v in FIELDS.items()} for it in items]
        if page * ROWS >= total: break
        page += 1
        nxt = get(page)
        b = (nxt.get("response") or nxt).get("body", {})
        items = b.get("items", [])
        if isinstance(items, dict): items = items.get("item", [])
        if not items: break
    if len(rows) < 1000:
        print(f"받은 데이터가 너무 적어요({len(rows)}건). 기존 데이터를 유지해요."); return
    with gzip.open(OUT, "wt", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, separators=(",", ":"))
    old = os.path.join(ROOT, "data", "foods.json")   # 예전 엑셀 데이터는 더 이상 필요 없음
    if os.path.exists(old): os.remove(old)
    print(f"완료: {len(rows)}건 / 전체 {total}건")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:   # 정부 서버 문제로 실패해도 사이트는 기존 데이터로 계속 만들기
        print(f"데이터 받기 실패: {e}. 기존 데이터를 유지해요.")
