"""data/foods.json -> site/ (정적 웹사이트 생성)

실행: python scripts/build.py
환경변수:
  BASE_URL  사이트 주소 (예: https://jhw-dotcom.github.io). sitemap.xml에 쓰임
  COUPANG   "1"이면 쿠팡 파트너스 대가성 문구를 페이지 맨 위에 표시
"""
import gzip, json, os, re, html, shutil, datetime, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import home as homepage
import product as prod
import best as topicpages

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "foods.json")
OUT = os.path.join(ROOT, "site")
BASE_URL = os.environ.get("BASE_URL", "").rstrip("/")
COUPANG = (os.environ.get("COUPANG") or "1") != "0"   # 링크가 있으면 대가성 문구 필수라 기본으로 켬 (변수가 비어 있어도 켜짐)

# 쿠팡 파트너스 간편 링크 (카테고리별 쿠팡 검색 결과로 연결, 2026-12-04 생성)
COUPANG_LINKS = {
    "icecream": "https://link.coupang.com/a/jcXylqVxim",
    "snack": "https://link.coupang.com/a/jcXBjPgNKS",
    "tteokbokki": "https://link.coupang.com/a/jcXF9wmOB2",
    "ramen": "https://link.coupang.com/a/jcXGHxAbTw",
    "bakery": "https://link.coupang.com/a/jcXHs0hHmm",
    "drinks": "https://link.coupang.com/a/jcXIcMVkrs",
    "chicken-breast": "https://link.coupang.com/a/jcXIUAhovk",
    "chicken-sausage": "https://link.coupang.com/a/jcXJnXsvgy",
    "salad": "https://link.coupang.com/a/jcXJTXhXhs",
    "konjac": "https://link.coupang.com/a/jcXKyxmmfk",
    "greek-yogurt": "https://link.coupang.com/a/jcXK5vW192",
    "shake": "https://link.coupang.com/a/jcXLJzWLqC",
    "protein-drink": "https://link.coupang.com/a/jcXMqXLZQG",
    "protein-bar": "https://link.coupang.com/a/jcXM3VDZTM",
    "protein-snack": "https://link.coupang.com/a/jw0rOCuDzE",   # 2026-12-16 추가 (쿠팡 "프로틴칩" 검색)
} if COUPANG else {}

def cp_box(cid, label):
    u = COUPANG_LINKS.get(cid)
    if not u: return ""
    return (f'<a class="cp" href="{u}" target="_blank" rel="sponsored nofollow noopener">'
            f'<span class="cpt"><b>{E(label)}, 쿠팡에서 가격 보기</b><small>쿠팡 파트너스 링크 · link.coupang.com</small></span><span class="cpa" aria-hidden="true">→</span></a>')
SITE_NAME = "한 봉지 다 먹으면?"

NUM = {"kcal": "에너지(kcal)", "p": "단백질(g)", "fat": "지방(g)", "carb": "탄수화물(g)", "sugar": "당류(g)", "na": "나트륨(mg)"}
# "제로·저당" 표시: 이름에 당을 줄였다는 말이 있을 때만 (프로틴·곤약 같은 건 표시 안 함)
ZERO = re.compile(r"저당|무설탕|슈가프리|무가당|로우\s?슈가|제로\s?(슈가|슈거|칼로리|칼로리)|zero\s?(sugar|kcal)|당\s?제로", re.I)
ZERO_DRINK = re.compile(r"제로|zero", re.I)   # 음료는 "콜라 제로"처럼 제로만 써도 무설탕 제품
NOT_ZERO = re.compile(r"기름\s?제로|오일\s?제로|하이트\s?제로|알코올|알콜|트랜스", re.I)
LIGHT = re.compile(r"저당|제로|ZERO|곤약|프로틴|단백질|라이트|LIGHT|무설탕|저칼로리|슈가프리|키토|두부면", re.I)
# 많이 알려진 식품 회사 (제조사 이름에 들어 있으면 "익숙한 브랜드"로 봄. 판매량 데이터가 아님)
FAMOUS = re.compile(r"롯데|농심|오리온|해태|크라운|빙그레|삼양식품|오뚜기|팔도|동서식품|씨제이|CJ|풀무원|대상\(주\)|대상주식회사|대상웰라이프|대상라이프|청정원|동원|하림|매일유업|서울우유|"
                    r"남양유업|일동후디스|샤니|삼립|파리크라상|신세계푸드|웅진|코카콜라|동아오츠카|광동|일화|하겐다즈|비알코리아|한국야쿠르트|에치와이|"
                    r"\(주\)정식품|정식품\(주\)|아워홈|사조대림|사조해표|사조씨푸드|사조산업|마니커|허스델리|아임닭|지앤푸드|뉴트리원|대상웰라이프|서주|이마트|GS리테일|비지에프|BGF|코리아세븐|오리온농협|정관장|빙그레", re.I)
# 누구나 아는 대표 제품 이름 (익숙한 브랜드 제품 중에서도 맨 앞에 보여줌)
# 다이어트 식품 브랜드 (제품 이름에 들어 있음. 실제 제조는 작은 위탁 공장인 경우가 많아 FAMOUS로는 안 잡힘. 판매량 데이터 아님)
DIET_BRAND = re.compile(r"랭킹닭|아임닭|허닭|맛있닭|한끼통살|닭신|미트리|오쿡|잇메이트|프레시지|굽네|교촌|bhc|하림|잇츠온|하이뮨|랩노쉬|얼티브|더단백|셀렉스|닥터유|단백하니|테이크핏|그릭데이|오트리|포베리|룩트", re.I)
ICONIC = re.compile(r"새우깡|포카칩|꼬북칩|허니버터칩|초코파이|빼빼로|홈런볼|오징어땅콩|꼬깔콘|감자깡|양파링|칸쵸|포스틱|썬칩|오감자|스윙칩|맛동산|"
                    r"에이스|다이제|버터링|쿠크다스|몽쉘|오예스|마가렛트|칙촉|자갈치|고래밥|프링글스|"
                    r"메로나|월드콘|싸만코|비비빅|바밤바|죠스바|수박바|스크류바|구구콘|부라보콘|빵빠레|투게더|엑설런트|설레임|폴라포|빠삐코|"
                    r"누가바|돼지바|쌍쌍바|탱크보이|더위사냥|찰떡아이스|옥동자|캔디바|와일드바디|"
                    r"신라면|진라면|안성탕면|너구리|짜파게티|불닭|삼양라면|비빔면|육개장|컵누들|열라면|참깨라면|오징어짬뽕|사리곰탕|왕뚜껑|튀김우동|새우탕|진짬뽕|짜왕|"
                    r"코카콜라|칠성사이다|펩시|환타|밀키스|웰치스|데미소다|게토레이|포카리|파워에이드|맥콜|실론티|옥수수수염차|트레비|핫식스|레쓰비|칸타타|바나나맛우유|"
                    r"보름달|크림빵|단팥빵|카스테라|소보로|포켓몬빵|땅콩샌드|떡볶이")
BULK = re.compile(r"\d+(\.\d+)?\s*[Ll]\b|\(B2B\)|업소용")

# ---- 카테고리 정의: (id, 코너, 탭 이름, 페이지 제목, 설명, 기본정렬, 최소kcal, 조건) ----
def has(name, pat): return re.search(pat, name) is not None
CATS = [
 ("icecream","snack","아이스크림","아이스크림 칼로리 낮은 순위","아이스크림·샤베트·빙과의 칼로리와 탄수화물·단백질·지방을 비교해요.","kcal",20,
   lambda r: r["식품대분류명"]=="빙과류"),
 ("snack","snack","과자","과자 칼로리 비교 순위","과자·쿠키·스낵의 칼로리와 영양성분을 한눈에 비교해요.","kcal",50,
   lambda r: r["대표식품명"] in ("스낵과자","비스킷/쿠키/크래커","일반과자")),
 ("tteokbokki","snack","떡볶이","떡볶이 칼로리 비교","떡볶이 제품의 칼로리와 탄수화물을 비교해요.","kcal",40,
   lambda r: "떡볶이" in r["식품명"] and r["대표식품명"] in ("떡","떡볶이","기타면") and not has(r["식품명"], "떡볶이맛|김밥|주먹밥|참치마요")),
 ("ramen","snack","라면·면","라면 칼로리 비교 (곤약면·두부면 포함)","라면과 가벼운 대체 면의 칼로리를 비교해요.","kcal",5,
   lambda r: r["대표식품명"] in ("라면","볶음/비빔라면","자장라면","기타 라면") or has(r["식품명"],"곤약면|두부면|곤약누들|곤약국수")),
 ("bakery","snack","빵·디저트","빵·케이크·디저트 칼로리 비교","빵·케이크·도넛·마카롱의 칼로리를 비교해요.","kcal",50,
   lambda r: r["대표식품명"] in ("케이크","도넛","마카롱/다쿠아즈","기타 빵")),
 ("drinks","snack","음료","음료 칼로리 비교 (제로 음료 포함)","탄산·커피·음료의 100ml당 칼로리와 당류를 비교해요.","kcal",0,
   lambda r: r["대표식품명"] in ("탄산음료","액상음료","액상커피") and r["영양성분함량기준량"]=="100ml"),
 ("chicken-breast","diet","닭가슴살","닭가슴살 단백질 순위","닭가슴살 제품의 단백질·칼로리·나트륨을 비교해요.","p",0,
   lambda r: "닭가슴살" in r["식품명"] and r["영양성분함량기준량"]=="100g" and not has(r["식품명"],"소시지|소세지|샐러드|도시락|볶음밥|김밥|칩|파우더|가루|분말|스낵|과자") and (num(r.get("단백질(g)")) or 0) <= 35),
 ("chicken-sausage","diet","닭가슴살 소시지","닭가슴살 소시지 단백질 비교","닭가슴살 소시지의 단백질·지방·나트륨을 비교해요.","p",0,
   lambda r: "닭가슴살" in r["식품명"] and has(r["식품명"],"소시지|소세지") and r["대표식품명"]=="소시지"),
 ("salad","diet","샐러드","샐러드 칼로리·단백질 비교","시판 샐러드의 칼로리와 단백질을 비교해요.","p",0,
   lambda r: "샐러드" in r["식품명"] and r["대표식품명"]=="샐러드"),
 ("konjac","diet","곤약밥·곤약면","곤약밥·곤약면 칼로리 비교","곤약밥과 곤약면의 칼로리·탄수화물을 비교해요.","p",0,
   lambda r: "곤약" in r["식품명"] and (r["대표식품명"] in ("밥류","즉석 면요리") or (r["대표식품명"] in ("묵","기타 묵 가공품") and has(r["식품명"],"면|국수|누들|파스타")))),
 ("greek-yogurt","diet","그릭요거트","그릭요거트 단백질·당류 비교","그릭요거트의 단백질과 당류를 비교해요.","p",0,
   lambda r: "그릭" in r["식품명"] and r["대표식품명"] in ("농후발효유","발효유","크림발효유")),
 ("shake","diet","다이어트 쉐이크","단백질 쉐이크 영양성분 비교","쉐이크 제품의 단백질·칼로리를 비교해요. 분말은 가루 100g 기준이에요.","p",0,
   lambda r: has(r["식품명"],"쉐이크|셰이크") and r["대표식품명"] in ("체중조절용 조제식품","기타가공품","미숫가루/선식","기타 농산가공품")),
 ("protein-drink","diet","프로틴 음료","프로틴 음료 단백질 순위","프로틴 음료의 100ml당 단백질과 당류를 비교해요.","p",0,
   lambda r: has(r["식품명"],"프로틴|단백질") and r["영양성분함량기준량"]=="100ml"),
 ("protein-bar","diet","단백질바","단백질바 단백질 비교","단백질바의 단백질·당류·칼로리를 비교해요.","p",0,
   lambda r: has(r["식품명"],"프로틴바|프로테인바|단백질바|프로틴 바|프로테인 바|단백질 바") and r["영양성분함량기준량"]=="100g" and "바닐라" not in r["식품명"] and "웨이프로틴" not in r["식품명"].replace(" ","")),
 ("protein-snack","diet","단백질 과자","단백질 과자 순위 (프로틴칩·고단백 쿠키)","프로틴칩·고단백 쿠키·프로틴볼의 단백질·칼로리·당류를 비교해요.","p",0,
   lambda r: has(r["식품명"],"프로틴|프로테인|단백질|protein") and r["영양성분함량기준량"]=="100g"
     and r["대표식품명"] in ("스낵과자","비스킷/쿠키/크래커","일반과자","초콜릿과자","기타가공품")
     and not has(r["식품명"],"(프로틴|프로테인|단백질|에너지|그래놀라|시리얼)\\s?바|쉐이크|셰이크|파우더|분말|가루|음료|드링크|육포|소시지|웨이|쿠키\\s?(앤|&|and)\\s?(크림|밀크)")
     and has(r["식품명"],"칩|쿠키|볼|크런치|스낵|과자|크래커|퍼프|크리스프|팝|비스킷|그래놀라|누룽지|뻥튀기|chip|cookie|crisp")   # 가루 보충제는 빼고 과자 모양만
     and (num(r.get("단백질(g)")) or 0) >= 12),
]
CORNERS = {"snack": "칼로리 낮은 간식", "diet": "다이어트 식품"}
NOTES = {"icecream":"100ml 또는 100g 기준이 섞여 있어요. 제품마다 기준을 적어 뒀어요.","tteokbokki":"떡만 있는 제품은 소스 칼로리가 빠져 있어요.",
         "shake":"분말 제품은 가루 100g 기준이라 실제 1회 먹는 양보다 숫자가 커요.","greek-yogurt":"일부 마시는 제품은 100ml 기준이에요.","salad":"드레싱을 뿌리기 전 기준인 제품이 많아요."}

def num(v):
    try:
        f = float(str(v).replace(",", ""))
        return round(f, 1)
    except ValueError:
        return None

def weight(r):
    m = re.fullmatch(r"\s*([\d.]+)\s*(g|ml|mL)\s*", str(r.get("식품중량", "")))
    if not m: return None
    unit = "ml" if m.group(2).lower() == "ml" else "g"
    v = float(m.group(1))
    if "100" + unit != r["영양성분함량기준량"] or v <= 0 or v > 600: return None
    return v

def plausible(x, name):
    """원본 데이터 오류를 거르는 규칙"""
    k = x["kcal"]
    macro = (x["carb"] or 0) * 4 + x["p"] * 4 + (x["fat"] or 0) * 9
    if k >= 20 and macro > 0 and not (0.4 <= macro / k <= 2.5):
        return False
    m = re.search(r"(\d{2,4})\s*(kcal|칼로리)", name, re.I)   # 이름에 칼로리가 적힌 제품: 숫자 대조
    if m:
        named = float(m.group(1))
        cands = [k] + ([k * x["w"] / 100] if x.get("w") else [])
        if not any(abs(c - named) / named <= 0.35 for c in cands):
            return False
    return True

def load():
    gz = DATA + ".gz"
    rows = json.load(gzip.open(gz, "rt", encoding="utf-8")) if os.path.exists(gz) else json.load(open(DATA, encoding="utf-8"))
    for r in rows:
        for c in ("식품명", "대표식품명", "식품대분류명", "영양성분함량기준량", "제조사명"):
            r[c] = str(r.get(c, "") or "").strip()
    return rows

# 카테고리별 "한 개" 최대 무게. 넘으면 여러 개 묶음(예: 너구리컵 62g×6=372g)일 가능성이 커서 한 봉지 기준에서 뺌
MAXW = {"ramen": 200, "snack": 300, "icecream": 500, "protein-bar": 100, "protein-drink": 500, "greek-yogurt": 500}

def pick(rows, cat):
    cid, corner, _, _, _, _, mink, cond = cat
    seen, out = {}, []   # 같은 이름이 여러 번 나오면(낱개·묶음) 가장 가벼운 포장 하나만 남김
    for r in rows:
        name = r["식품명"]
        if not name or not cond(r) or BULK.search(name): continue
        if name in seen:
            old, w0 = seen[name], weight(r)
            if w0 and w0 <= MAXW.get(cid, 600) and (not old.get("w") or w0 < old["w"]) and r["영양성분함량기준량"] == old["u"]:
                kc = num(r.get(NUM["kcal"]))
                if kc and old["kcal"] and abs(kc - old["kcal"]) / old["kcal"] < 0.15: old["w"] = w0   # 같은 제품(100g당 열량 비슷)일 때만
            continue
        x = {k: num(r.get(src)) for k, src in NUM.items()}
        if x["kcal"] is None or x["p"] is None: continue
        # 진짜 제로 제품: 이름에 제로 + 당류 1g 이하. 알룰로스·에리스리톨은 탄수화물로 잡혀도 칼로리가 거의 0이라
        # 아래 "칼로리가 너무 낮음"·"성분과 칼로리가 안 맞음" 오류 규칙에서 빼줌 (예: 라라스윗 제로바 0kcal, 코카-콜라 제로)
        zname = (ZERO.search(name) or (cid in ("drinks", "icecream") and ZERO_DRINK.search(name))) and not NOT_ZERO.search(name)
        zero = bool(zname) and x["sugar"] is not None and x["sugar"] <= 1
        if x["kcal"] < max(mink, 0.1) and not zero: continue
        w = weight(r)
        if w and w <= MAXW.get(cid, 600): x["w"] = w
        if not zero and not plausible(x, name): continue
        # 간식인데 100g당 탄수화물이 8g 미만이면 대부분 입력 오류 (예: 크림치즈약과쿠키 0g, 치즈콘 4g). 음료·저당·저탄수 제품은 예외
        if corner == "snack" and cid != "drinks" and x["carb"] is not None and x["carb"] < 8 \
                and not LIGHT.search(name) and not has(name, "키토|keto|프로틴|단백질|곤약|두부|견과|아몬드|땅콩|호두|육포|어포|쥐포|저당|로우|슈가|무설탕"): continue
        # 과자·빵인데 100g당 200kcal 미만이면 1회분 숫자를 100g 칸에 잘못 넣은 경우가 많음
        # (가벼운 버전, 젤리·푸딩·양갱처럼 원래 가벼운 제품은 예외)
        if cid in ("snack", "bakery"):
            if r["영양성분함량기준량"] != "100g": continue
            if x["kcal"] < 200 and not LIGHT.search(name) and not has(name, "젤리|푸딩|양갱|곤약"): continue
        seen[name] = x
        x.update(name=name, maker=re.sub(r"\s*(제?\d*공장|기업도시점|부산센터)$", "", r["제조사명"]), u=r["영양성분함량기준량"])
        x["p100"] = round(x["p"] / x["kcal"] * 100, 1) if x["kcal"] else 0
        if corner == "snack" and (zero or ((ZERO.search(name) or (cid == "drinks" and ZERO_DRINK.search(name))) and not NOT_ZERO.search(name))): x["light"] = 1
        if FAMOUS.search(r["제조사명"]): x["fam"] = 2 if ICONIC.search(name) else 1
        elif corner == "diet" and DIET_BRAND.search(name): x["fam"] = 1   # 다이어트 식품은 제조사(위탁 공장)보다 제품 이름 속 브랜드가 유명
        out.append(x)
    return out

E = html.escape
# JS가 바뀌면 주소 뒤 ?v= 가 바뀌어서 브라우저가 옛날 파일을 쓰지 않게 함
import hashlib
VER = hashlib.md5(b"".join(open(os.path.join(ROOT, "scripts", f), "rb").read() for f in ("app.js", "home.js", "style.css"))).hexdigest()[:8]
def f1(v): return "-" if v is None else f"{v:,.1f}".rstrip("0").rstrip(".")

CSS = open(os.path.join(ROOT, "scripts", "style.css"), encoding="utf-8").read()
RICE = 8.7   # 러닝 1분 약 8.7kcal (체중 60kg, 시속 8km 가볍게 달리기, MET 8.3 기준 어림값). 변수 이름은 예전(밥) 그대로
MINW = 20    # 한 봉지 순위에서는 20g(ml) 미만 시식용·낱개 포장은 빼기

# 기본 보기: 간식 코너는 "한 봉지 기준", 다이어트 코너는 "100g 기준"
MODE = {"snack": "bag", "diet": "g100"}
SORTS = [("fam", "익숙한 브랜드 먼저"), ("kcal", "칼로리 낮은 순"), ("p", "단백질 많은 순"), ("p100", "칼로리 대비 단백질 높은 순"),
         ("carb", "탄수화물 적은 순"), ("fat", "지방 적은 순"), ("sugar", "당류 적은 순"), ("na", "나트륨 적은 순")]

BAG_SVG = """<svg viewBox="0 0 40 48" aria-hidden="true"><path d="M7 6 L33 6 L36 42 L4 42 Z" fill="var(--hot)"/><path d="M7 6 l2.6 -3 2.6 3 2.6 -3 2.6 3 2.6 -3 2.6 3 2.6 -3 2.6 3 2.6 -3 2.6 3" fill="none" stroke="var(--hot)" stroke-width="2.4" stroke-linejoin="round"/><path d="M4 42 l2.6 3 2.6 -3 2.6 3 2.6 -3 2.6 3 2.6 -3 2.6 3 2.6 -3 2.6 3 2.6 -3 2.6 3 2.6 -3" fill="none" stroke="var(--hot)" stroke-width="2.4" stroke-linejoin="round"/><ellipse cx="20" cy="24" rx="9" ry="7" fill="var(--sun)"/><text x="20" y="28" text-anchor="middle" font-size="11" font-weight="900" fill="var(--hot)">?</text></svg>"""

def val(x, k, mode):
    v = x.get(k)
    if v is None: return None
    return v * x["w"] / 100 if mode == "bag" and k != "p100" else v

def sort_items(items, s, mode, base="kcal"):
    pool = [x for x in items if x.get("w", 0) >= MINW] if mode == "bag" else list(items)
    fam = (lambda x: -x.get("fam", 0)) if s == "fam" else (lambda x: 0)
    k = base if s == "fam" else s
    if k in ("p", "p100"): return sorted(pool, key=lambda x: (fam(x), -val(x, k, mode)))
    return sorted(pool, key=lambda x: (fam(x), val(x, k, mode) is None, val(x, k, mode) or 0))

def card(i, x, s, mode, base="kcal"):
    if s == "fam": s = base
    c, p, f = (x["carb"] or 0) * 4, x["p"] * 4, (x["fat"] or 0) * 9
    t = c + p + f or 1
    pc = lambda v: f"{v / t * 100:.1f}"
    unit = x["u"].replace("100", "")
    bag = ""
    if x.get("w"):
        kw = x["kcal"] * x["w"] / 100
        bag = f'<p class="bag">한 봉지({f1(x["w"])}{unit}) 다 먹으면 <b>{f1(kw)}kcal</b><span>러닝 {run_t(kw, RICE)}</span></p>'
    basis = f'한 봉지({f1(x["w"])}{unit})' if mode == "bag" else x["u"]
    lab = {"kcal": "kcal", "p": "단백질 g", "p100": "100kcal당 단백질 g", "carb": "탄수화물 g", "fat": "지방 g", "sugar": "당류 g", "na": "나트륨 mg"}[s]
    st = " · ".join(f"{l} {f1(val(x, k, mode))}{u}" for k, l, u in (("kcal", "열량", "kcal"), ("carb", "탄수", "g"), ("p", "단백질", "g"), ("fat", "지방", "g"), ("sugar", "당류", "g"), ("na", "나트륨", "mg")))
    badge = '<span class="badge">제로·저당</span>' if x.get("light") else ""
    nm = f'<a href="/p/{x["pid"]}/">{E(x["name"])}</a>' if x.get("pid") else E(x["name"])
    return (f'<article class="it{" top" if i <= 3 else ""}"><div class="rk">{i}</div><div class="bd">'
            f'<h3 class="nm">{nm}{badge}</h3><p class="mk">{E(x["maker"])}</p>{bag}'
            f'<div class="mac" role="img" aria-label="열량 구성 탄수화물 {round(c/t*100)}%, 단백질 {round(p/t*100)}%, 지방 {round(f/t*100)}%"><i style="width:{pc(c)}%;background:var(--c)"></i><i style="width:{pc(p)}%;background:var(--p)"></i><i style="width:{pc(f)}%;background:var(--f)"></i></div>'
            f'<p class="st">{E(basis)} 기준 · {st}</p></div>'
            f'<div class="big"><b>{f1(val(x, s, mode))}</b><small>{lab}</small></div></article>')

def run_t(kw, per):
    m = round(kw / per)
    if m < 1: return "1분 미만"
    return f"{m // 60}시간 {m % 60}분" if m >= 60 and m % 60 else (f"{m // 60}시간" if m >= 60 else f"{m}분")

def shell(title, desc, path, body, script="", current=None):
    canon = f'<link rel="canonical" href="{BASE_URL}{path}">' if BASE_URL else ""
    og = f'<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="website">'
    ad = '<div class="disc">이 사이트의 일부 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</div>' if COUPANG else ""
    chips = ""
    for cn, cl in CORNERS.items():
        chips += f'<span class="cl">{E(cl)}</span>' + "".join(f'<a href="/{c[0]}/"{" aria-current=page" if c[0] == current else ""}>{E(c[2])}</a>' for c in CATS if c[1] == cn)
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">{canon}{og}
<meta name="naver-site-verification" content="e0012b8513b29e3419c58d19d5e2b290ecfb1e18">
<meta name="google-adsense-account" content="ca-pub-9019870412571079">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Black+Han+Sans&family=Noto+Sans+KR:wght@400;500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css?v={VER}"></head><body>
{ad}<header class="bar"><div class="in hdr"><a class="logo" href="/">{BAG_SVG}<span>한 봉지 다 먹으면?</span></a><a class="ab" href="/about/">소개</a></div>
<nav class="chips in" aria-label="카테고리">{chips}</nav></header>
<main>{body}</main>
<footer class="foot"><div class="in">출처: 식품의약품안전처, 「전국통합식품영양성분정보(가공식품) 표준데이터」, <a href="https://www.data.go.kr/data/15100066/standard.do">공공데이터포털</a> (저작자표시 CC BY). 원본 데이터를 걸러내고 정렬해서 보여줘요. 데이터 기준일 {E(DATE)}.<br>
러닝 시간은 체중 60kg인 사람이 시속 8km로 가볍게 달릴 때(1분에 약 {RICE}kcal)로 어림한 값이에요. 몸무게·속도에 따라 달라요. 실제 포장 표시와 다를 수 있으니 구매 전 제품 정보를 확인하세요. 일반 정보이며 의학적 조언이 아니에요. <br><a href="/best/">주제별 순위</a> · <a href="/about/">사이트 소개</a> · <a href="/about/#contact">문의·오류 신고</a> · <a href="/privacy/">개인정보처리방침</a></div></footer>
{script}</body></html>"""

def side_nav(current):
    out = '<aside class="side" aria-label="카테고리">'
    for cn, cl in CORNERS.items():
        out += f'<p class="sl">{E(cl)}</p>' + "".join(f'<a href="/{c[0]}/"{" aria-current=page" if c[0] == current else ""}>{E(c[2])}</a>' for c in CATS if c[1] == cn)
    return out + "</aside>"

def cat_page(cat, items, all_cats):
    cid, corner, label, title, desc, dsort = cat[:6]
    mode = MODE[corner]
    base_u = max(set(x["u"] for x in items), key=[x["u"] for x in items].count)
    # 간식: 처음엔 익숙한 브랜드 먼저(그 안에서 칼로리 낮은 순). 다이어트 식품: 브랜드 상관없이 숫자 순 (사용자 결정 2026-12-04)
    base = dsort
    if corner == "snack": dsort = "fam"
    first = sort_items(items, dsort, mode, base)
    opts = "".join(f'<option value="{k}"{" selected" if k == dsort else ""}>{l}</option>' for k, l in SORTS if corner == "snack" or k != "fam")
    note = NOTES.get(cid, "")
    nbag = sum(1 for x in items if x.get("w", 0) >= MINW)
    ask = f"{label}, 한 봉지 다 먹으면?" if corner == "snack" else f"{label}, 숫자로 고르기"
    body = f"""<section class="hero sm"><div class="in"><p class="crumb">{E(CORNERS[corner])}</p><h1>{E(title)}</h1><p class="ask">{E(ask)}</p>
<p class="lead">{E(desc)} 제품 {len(items):,}개 중 포장 무게가 있는 {nbag:,}개는 한 봉지 기준으로도 볼 수 있어요.{(" " + E(note)) if note else ""}</p></div></section>
<div class="in wrap">{side_nav(cid)}<div class="content"><div class="tool">
<div class="seg" role="group" aria-label="기준"><button type="button" data-m="bag" aria-pressed="{str(mode == 'bag').lower()}">한 봉지 기준</button><button type="button" data-m="g100" aria-pressed="{str(mode == 'g100').lower()}">{E(base_u)} 기준</button></div>
<select id="sort" aria-label="정렬">{opts}</select>{'<button type="button" id="zero" class="zt" aria-pressed="false">제로·저당만</button>' if corner == "snack" else ""}<input type="search" id="q" placeholder="제품명, 제조사 검색" aria-label="제품명 또는 제조사 검색"></div>
<div class="meta"><span id="cnt">{len(first):,}개 · 상위 {min(30, len(first))}개 표시</span><span class="lg"><span style="--k:var(--c)">탄수화물</span><span style="--k:var(--p)">단백질</span><span style="--k:var(--f)">지방</span></span></div>
{cp_box(cid, label)}<div id="list" class="list">{"".join(card(i + 1, x, dsort, mode, base) for i, x in enumerate(first[:30]))}</div>
<button class="more" id="more"{" hidden" if len(first) <= 30 else ""}>더 보기</button>{cp_box(cid, label)}
<p class="note">{'"익숙한 브랜드 먼저"는 많이 알려진 식품 회사 제품을 앞에 보여주는 정렬이에요(판매량 순위가 아니에요). ' if corner == "snack" else ""}막대는 열량 중 탄수화물·단백질·지방의 비율이에요(1g당 4·4·9kcal).{" '제로·저당'은 제품 이름에 제로·저당·무설탕 등이 들어간 제품이에요. 이름 기준이라 칼로리가 낮다는 뜻은 아니에요." if corner == "snack" else ""}</p></div></div>"""
    script = f'<script>window.CAT={json.dumps({"id": cid, "u": base_u, "sort": dsort, "base": base, "mode": mode, "rice": RICE, "minw": MINW}, ensure_ascii=False)}</script><script src="/app.js?v={VER}" defer></script>'
    return shell(f"{title} | {SITE_NAME}", desc, f"/{cid}/", body, script, current=cid)

def home(all_cats, tops):
    hero = f"""<section class="hero"><div class="in hgrid"><div><h1>한 봉지<br>다 먹으면?</h1>
<p class="lead">과자 한 봉지, 아이스크림 하나, 라면 한 개. 다 먹으면 몇 kcal인지 식약처 데이터로 바로 보여드려요.</p>
<div class="go"><a class="btn" href="/snack/">과자부터 보기</a><a class="btn ghost" href="/icecream/">아이스크림 보기</a></div></div>
<div class="pic" aria-hidden="true"><svg viewBox="0 0 320 300"><defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="var(--hot)"/><stop offset="1" stop-color="var(--hot2)"/></linearGradient></defs>
<ellipse cx="160" cy="278" rx="110" ry="12" fill="var(--shadow)"/>
<g class="wob"><path d="M78 40 L242 40 L262 258 L58 258 Z" fill="url(#g)"/>
<path d="M78 40 l8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10" fill="none" stroke="var(--hot)" stroke-width="7" stroke-linejoin="round"/>
<path d="M58 258 l8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10" fill="none" stroke="var(--hot2)" stroke-width="7" stroke-linejoin="round"/>
<path d="M96 52 L112 52 L104 240 L84 240 Z" fill="#fff" opacity=".18"/>
<ellipse cx="160" cy="150" rx="70" ry="54" fill="var(--sun)"/><text x="160" y="140" text-anchor="middle" font-family="Black Han Sans" font-size="22" fill="var(--hot)">다 먹으면</text>
<text x="160" y="178" text-anchor="middle" font-family="Black Han Sans" font-size="40" fill="var(--hot)">???kcal</text></g>
<circle cx="276" cy="222" r="7" fill="var(--sun)"/><circle cx="292" cy="246" r="4" fill="var(--sun)"/><circle cx="40" cy="236" r="5" fill="var(--sun)"/></svg></div></div></section>"""
    secs = ""
    for cn, cl in CORNERS.items():
        cards = ""
        for c in all_cats:
            if c[1] != cn: continue
            t = tops.get(c[0])
            pick_ = ""
            if t:
                x, k, lab = t[:3]
                pick_ = f'<span class="pk">{E(lab)}</span><span class="pn">{E(x["name"])}</span><span class="pv">{E(k)}</span>'
            cards += f'<a class="card" href="/{c[0]}/"><b>{E(c[2])}</b>{pick_}<span class="cnt">제품 {t[3] if t else 0:,}개 보기</span></a>'
        lead = "먹고 싶은 건 먹되, 그중 가벼운 걸로." if cn == "snack" else "단백질은 많이, 나머지는 숫자로 비교해요."
        secs += f'<section class="in sec" id="{cn}"><h2>{E(cl)}</h2><p class="lead">{lead}</p><div class="cards">{cards}</div></section>'
    return shell(f"{SITE_NAME} - 간식 한 봉지 칼로리 비교", "과자, 아이스크림, 라면 한 봉지 다 먹으면 몇 kcal? 식약처 데이터로 간식과 다이어트 식품의 칼로리·탄단지를 비교해요.", "/", hero + secs)

MAIL = os.environ.get("CONTACT_EMAIL") or "bongcal.help@gmail.com"

def about():
    m = E(MAIL)
    body = f"""<section class="hero sm"><div class="in"><h1>사이트 소개</h1><p class="lead">한 봉지 다 먹으면?은 식품의약품안전처가 공개한 가공식품 영양성분 데이터를 걸러내고 정렬해서, 과자·아이스크림·라면 같은 간식과 닭가슴살·단백질바 같은 다이어트 식품을 숫자로 비교해 보여주는 사이트예요.</p></div></section>
<div class="in doc"><h2>무엇을 보여주나요</h2><ul><li>포장 하나를 다 먹었을 때의 열량과 탄수화물·단백질·지방·당류·나트륨</li><li>같은 종류끼리 칼로리 낮은 순, 단백질 많은 순 비교</li><li>그 열량을 쓰려면 러닝을 몇 분 해야 하는지 (체중 60kg, 시속 8km 기준 어림값)</li></ul>
<h2>데이터는 어디서 오나요</h2><p>식품의약품안전처 「전국통합식품영양성분정보(가공식품) 표준데이터」(공공데이터포털, 저작자표시 CC BY)를 매달 새로 받아 자동으로 업데이트해요. 원본에 있는 명백한 오류(열량과 성분이 맞지 않는 값, 여러 개 묶음 무게 등)는 규칙을 정해 걸러내지만, 모든 오류를 잡지는 못해요. 구매 전에는 제품 포장의 영양정보를 확인해 주세요.</p>
<h2>주의할 점</h2><p>이 사이트는 일반 정보를 제공하며 의학적·영양학적 조언이 아니에요. 특정 제품의 효능이나 체중 감량 효과를 보장하지 않아요. "익숙한 브랜드 먼저" 정렬은 판매량 순위가 아니에요.</p>
<h2>수익과 광고</h2><p>이 사이트의 일부 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. 광고가 게재될 수 있어요. 수수료나 광고는 순위와 숫자에 영향을 주지 않아요.</p>
<h2 id="contact">문의·오류 신고</h2><p>숫자가 이상하거나 제품 정보가 틀린 것을 발견하면 <a href="mailto:{m}">{m}</a>으로 제품 이름과 함께 알려 주세요. 확인 후 고칠게요.</p>
<p><a href="/privacy/">개인정보처리방침</a></p></div>"""
    return shell(f"사이트 소개 | {SITE_NAME}", "한 봉지 다 먹으면? 사이트 소개, 데이터 출처, 문의", "/about/", body)

def privacy():
    m = E(MAIL)
    body = f"""<section class="hero sm"><div class="in"><h1>개인정보처리방침</h1><p class="lead">시행일: 2026년 12월 4일</p></div></section>
<div class="in doc"><p>한 봉지 다 먹으면?(bongcal.com, 이하 "사이트")은 이용자의 개인정보를 소중히 여기며 「개인정보 보호법」 등 관련 법령을 지킵니다.</p>
<h2>1. 수집하는 개인정보</h2><p>사이트에는 회원가입이나 입력 양식이 없어 이름·전화번호 같은 개인정보를 직접 수집하지 않아요. 이용자가 이메일로 문의하는 경우에만 보낸 사람의 이메일 주소와 문의 내용을 받게 돼요.</p>
<h2>2. 이용 목적과 보유 기간</h2><p>문의 메일은 답변과 오류 수정에만 사용하고, 처리가 끝나면 지체 없이, 늦어도 1년 안에 삭제해요. 법령에 따로 보관 의무가 있으면 그 기간 동안 보관해요.</p>
<h2>3. 자동으로 수집될 수 있는 정보</h2><ul><li><b>호스팅:</b> 사이트는 GitHub Pages(GitHub, Inc.)에서 운영되며, GitHub는 보안과 서비스 운영을 위해 접속 IP 주소 등을 기록할 수 있어요.</li><li><b>글꼴:</b> 화면 글꼴을 Google Fonts에서 불러오기 때문에 Google에 접속 IP 주소 등이 전달될 수 있어요.</li><li><b>쿠팡 파트너스:</b> 쿠팡 링크를 누르면 쿠팡이 수수료 정산을 위해 쿠키를 사용해요. 이 정보는 쿠팡의 개인정보처리방침에 따라 처리돼요.</li></ul>
<h2>4. 광고와 쿠키</h2><p>사이트에 광고(Google 애드센스)가 게재되는 경우, Google을 포함한 제3자 공급업체는 쿠키를 사용해 이용자의 이전 방문 기록을 바탕으로 광고를 게재해요. Google은 광고 쿠키를 사용해 이용자가 이 사이트나 다른 사이트를 방문한 기록을 바탕으로 광고를 보여줄 수 있어요. 이용자는 <a href="https://adssettings.google.com" rel="nofollow">Google 광고 설정</a>에서 맞춤 광고를 끌 수 있고, 자세한 내용은 <a href="https://policies.google.com/technologies/ads" rel="nofollow">Google 광고 정책</a>에서 볼 수 있어요. 브라우저 설정에서 쿠키 저장을 거부할 수도 있어요.</p>
<h2>5. 제3자 제공</h2><p>이용자의 개인정보를 다른 사람이나 회사에 제공하지 않아요. 다만 법령에 따라 요청이 있는 경우는 예외예요.</p>
<h2>6. 이용자의 권리</h2><p>이용자는 언제든지 자신의 문의 메일 등 개인정보의 열람·정정·삭제를 요청할 수 있어요. 아래 이메일로 요청하면 지체 없이 처리할게요.</p>
<h2>7. 개인정보 보호 담당</h2><p>사이트 운영자 · 이메일 <a href="mailto:{m}">{m}</a></p>
<h2>8. 방침 변경</h2><p>이 방침이 바뀌면 이 페이지에 시행일과 함께 알려 드려요.</p></div>"""
    return shell(f"개인정보처리방침 | {SITE_NAME}", "한 봉지 다 먹으면? 개인정보처리방침", "/privacy/", body)

def write(path, text):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(text)

if __name__ == "__main__":
    rows = load()
    DATE = max((str(r.get("데이터기준일자", "")) for r in rows), default="")
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    tops, urls, all_items, ranks = {}, ["/", "/about/", "/privacy/"], {}, {}
    for cat in CATS:
        all_items[cat[0]] = pick(rows, cat)
    prod.select(all_items, CATS, MINW)   # 익숙한 브랜드 제품마다 제품 페이지 주소(pid)를 붙임
    npages = 0
    for cat in CATS:
        items = all_items[cat[0]]
        m, base = MODE[cat[1]], cat[5]
        ctx = prod.context(items, cat[1], MINW)
        for x in items:
            if x.get("pid"):
                write(f"p/{x['pid']}/index.html", prod.render(x, cat, ctx, RICE, shell, cp_box, CORNERS))
                urls.append(f"/p/{x['pid']}/")
                npages += 1
        top = [x for x in sort_items(items, "fam", m, base) if x.get("fam")] if cat[1] == "snack" else sort_items(items, base, m)
        ranks[cat[0]] = (top[:5], base, m)
        write(f"{cat[0]}/index.html", cat_page(cat, items, CATS))
        write(f"{cat[0]}/data.json", json.dumps(items, ensure_ascii=False, separators=(",", ":")))
        urls.append(f"/{cat[0]}/")
        if items:
            if cat[1] == "snack":
                best = sort_items(items, "kcal", "bag")[:1] or sort_items(items, "kcal", "g100")[:1]
                x = best[0]
                k = f'한 봉지 {f1(x["kcal"] * x["w"] / 100)}kcal' if x.get("w") else f'{x["u"]}당 {f1(x["kcal"])}kcal'
                tops[cat[0]] = (x, k, "가장 가벼운 한 봉지", len(items))
            else:
                x = sort_items(items, "p", "g100")[0]
                tops[cat[0]] = (x, f'{x["u"]}당 단백질 {f1(x["p"])}g', "단백질 1위", len(items))
        print(f"{cat[0]:16s} {len(items):6d}")
    homepage.LINKS = COUPANG_LINKS
    made = topicpages.build(all_items, CATS, RICE, shell, cp_box, write)   # 주제별 순위 페이지
    urls += ["/best/"] + [f"/best/{m[0]}/" for m in made]
    homepage.TOPICS = made
    homepage.VER = VER
    write("index.html", homepage.render(SITE_NAME, CATS, CORNERS, all_items, ranks, RICE, shell))
    write("search.json", homepage.search_index(all_items))
    shutil.copy(os.path.join(ROOT, "scripts", "home.js"), os.path.join(OUT, "home.js"))
    write("about/index.html", about())
    write("privacy/index.html", privacy())
    shutil.copy(os.path.join(ROOT, "scripts", "app.js"), os.path.join(OUT, "app.js"))
    shutil.copy(os.path.join(ROOT, "scripts", "style.css"), os.path.join(OUT, "style.css"))
    today = datetime.date.today().isoformat()
    if BASE_URL:
        write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{BASE_URL}{u}</loc><lastmod>{today}</lastmod></url>" for u in urls) + "</urlset>")
        write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")
    write("ads.txt", "google.com, pub-9019870412571079, DIRECT, f08c47fec0942fa0\n")   # 구글 애드센스 판매자 확인
    write(".nojekyll", "")
    print("done", sum(t[3] for t in tops.values()), "items,", npages, "product pages")
