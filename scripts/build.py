"""data/foods.json -> site/ (정적 웹사이트 생성)

실행: python scripts/build.py
환경변수:
  BASE_URL  사이트 주소 (예: https://gabyeopge.com). sitemap.xml에 쓰임
  COUPANG   "1"이면 쿠팡 파트너스 대가성 문구를 페이지 맨 위에 표시
"""
import gzip, json, os, re, html, shutil, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "foods.json")
OUT = os.path.join(ROOT, "site")
BASE_URL = os.environ.get("BASE_URL", "").rstrip("/")
COUPANG = os.environ.get("COUPANG") == "1"
SITE_NAME = "가볍게 고르기"

NUM = {"kcal": "에너지(kcal)", "p": "단백질(g)", "fat": "지방(g)", "carb": "탄수화물(g)", "sugar": "당류(g)", "na": "나트륨(mg)"}
LIGHT = re.compile(r"저당|제로|ZERO|곤약|프로틴|단백질|라이트|LIGHT|무설탕|저칼로리|슈가프리|키토|두부면", re.I)
BULK = re.compile(r"\d+(\.\d+)?\s*[Ll]\b|\(B2B\)|업소용")

# ---- 카테고리 정의: (id, 코너, 탭 이름, 페이지 제목, 설명, 기본정렬, 최소kcal, 조건) ----
def has(name, pat): return re.search(pat, name) is not None
CATS = [
 ("icecream","snack","아이스크림","아이스크림 칼로리 낮은 순위","아이스크림·샤베트·빙과의 칼로리와 탄수화물·단백질·지방을 비교해요.","kcal",20,
   lambda r: r["식품대분류명"]=="빙과류"),
 ("snack","snack","과자","과자 칼로리 비교 순위","과자·쿠키·스낵의 칼로리와 영양성분을 한눈에 비교해요.","kcal",50,
   lambda r: r["대표식품명"] in ("스낵과자","비스킷/쿠키/크래커","일반과자")),
 ("tteokbokki","snack","떡볶이","떡볶이 칼로리 비교","떡볶이 제품의 칼로리와 탄수화물을 비교해요.","kcal",40,
   lambda r: "떡볶이" in r["식품명"] and r["대표식품명"] in ("떡","떡볶이","기타면")),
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
   lambda r: has(r["식품명"],"프로틴바|단백질바|프로틴 바|단백질 바") and r["영양성분함량기준량"]=="100g" and "바닐라" not in r["식품명"] and "웨이프로틴" not in r["식품명"].replace(" ","")),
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

def pick(rows, cat):
    cid, corner, _, _, _, _, mink, cond = cat
    seen, out = set(), []
    for r in rows:
        name = r["식품명"]
        if not name or name in seen or not cond(r) or BULK.search(name): continue
        x = {k: num(r.get(src)) for k, src in NUM.items()}
        if not x["kcal"] or x["kcal"] < max(mink, 0.1) or x["p"] is None: continue
        w = weight(r)
        if w: x["w"] = w
        if not plausible(x, name): continue
        # 과자·빵인데 100g당 200kcal 미만이면 1회분 숫자를 100g 칸에 잘못 넣은 경우가 많음
        # (가벼운 버전, 젤리·푸딩·양갱처럼 원래 가벼운 제품은 예외)
        if cid in ("snack", "bakery"):
            if r["영양성분함량기준량"] != "100g": continue
            if x["kcal"] < 200 and not LIGHT.search(name) and not has(name, "젤리|푸딩|양갱|곤약"): continue
        seen.add(name)
        x.update(name=name, maker=re.sub(r"\s*(제?\d*공장|기업도시점|부산센터)$", "", r["제조사명"]), u=r["영양성분함량기준량"])
        x["p100"] = round(x["p"] / x["kcal"] * 100, 1)
        if corner == "snack" and LIGHT.search(name): x["light"] = 1
        out.append(x)
    return out

E = html.escape
def f1(v): return "-" if v is None else f"{v:,.1f}".rstrip("0").rstrip(".")

CSS = open(os.path.join(ROOT, "scripts", "style.css"), encoding="utf-8").read()

def shell(title, desc, path, body, script=""):
    canon = f'<link rel="canonical" href="{BASE_URL}{path}">' if BASE_URL else ""
    ad = '<div class="disc">이 사이트의 일부 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</div>' if COUPANG else ""
    nav = "".join(f'<a href="/#{c}">{E(l)}</a>' for c, l in CORNERS.items())
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">{canon}<style>{CSS}</style></head><body>
{ad}<header class="bar"><div class="in top"><a class="logo" href="/">가볍게<b>고르기</b></a><nav class="cn">{nav}</nav></div></header>
<main class="in">{body}</main>
<footer class="in foot">출처: 식품의약품안전처, 「전국통합식품영양성분정보(가공식품) 표준데이터」, <a href="https://www.data.go.kr/data/15100066/standard.do">공공데이터포털</a> (저작자표시 CC BY). 원본 데이터를 걸러내고 정렬해서 보여줘요. 데이터 기준일 {E(DATE)}.<br>
실제 포장 표시와 다를 수 있으니 구매 전 제품 정보를 확인하세요. 일반 정보이며 의학적 조언이 아니에요. · <a href="/about/">사이트 소개·오류 신고</a></footer>
{script}</body></html>"""

SORTS = [("p","단백질 많은 순"),("p100","칼로리 대비 단백질 높은 순"),("kcal","칼로리 낮은 순"),("carb","탄수화물 적은 순"),("fat","지방 적은 순"),("sugar","당류 적은 순"),("na","나트륨 적은 순")]

def row(i, x, col, base_u):
    c, p, f = (x["carb"] or 0) * 4, x["p"] * 4, (x["fat"] or 0) * 9
    t = c + p + f or 1
    pc = lambda v: f"{v / t * 100:.1f}"
    unit = x["u"].replace("100", "")
    whole = f'<div class="whole">포장 그대로({f1(x["w"])}{unit}) 다 먹으면 <b>{f1(x["kcal"] * x["w"] / 100)}kcal</b></div>' if x.get("w") else ""
    badge = '<span class="badge">가벼운 버전</span>' if x.get("light") else ""
    ub = f' · {E(x["u"])} 기준' if x["u"] != base_u else ""
    cell = lambda k, u, l: f'<div class="n{" on" if k == col else ""}"><small>{l}</small>{f1(x[k])}{u}</div>'
    return (f'<div class="it"><div class="rk">{i}</div><div class="pd"><div class="nm">{E(x["name"])}{badge}</div><div class="mk">{E(x["maker"])}{ub}</div>{whole}'
            f'<div class="mac" role="img" aria-label="열량 구성 탄수화물 {round(c/t*100)}%, 단백질 {round(p/t*100)}%, 지방 {round(f/t*100)}%"><i style="width:{pc(c)}%;background:var(--c)"></i><i style="width:{pc(p)}%;background:var(--p)"></i><i style="width:{pc(f)}%;background:var(--f)"></i></div></div>'
            f'{cell("kcal","","열량 kcal")}{cell("carb","g","탄수화물")}{cell("p","g","단백질")}{cell("fat","g","지방")}</div>')

def sort_items(items, s):
    if s in ("p", "p100"): return sorted(items, key=lambda x: -x[s])
    return sorted(items, key=lambda x: (x[s] is None, x[s] if x[s] is not None else 0))

def cat_page(cat, items, all_cats):
    cid, corner, label, title, desc, dsort = cat[:6]
    base_u = max(set(x["u"] for x in items), key=[x["u"] for x in items].count)
    tabs = "".join(f'<a href="/{c[0]}/"{" aria-current=page" if c[0]==cid else ""}>{E(c[2])}</a>' for c in all_cats if c[1] == corner)
    col = {"p": "p", "p100": "p", "kcal": "kcal", "carb": "carb", "fat": "fat"}.get(dsort)
    first = sort_items(items, dsort)[:30]
    opts = "".join(f'<option value="{k}"{" selected" if k==dsort else ""}>{l}</option>' for k, l in SORTS)
    note = f' · {NOTES[cid]}' if cid in NOTES else ""
    body = f"""<div class="crumb">{E(CORNERS[corner])}</div><h1>{E(title)}</h1><p class="lead">{E(desc)} 제품 {len(items)}개, {E(base_u)}당 기준.{E(note)}</p>
<nav class="tabs">{tabs}</nav>
<div class="tool"><select id="sort" aria-label="정렬">{opts}</select><input type="search" id="q" placeholder="제품명, 제조사 검색" aria-label="제품명 또는 제조사 검색"></div>
<div class="meta"><span id="cnt">상위 {len(first)}개 표시</span><span class="lg"><span style="--k:var(--c)">탄수화물</span><span style="--k:var(--p)">단백질</span><span style="--k:var(--f)">지방</span></span></div>
<div class="list"><div class="hd"><span>#</span><span>제품 · 칼로리 구성</span><span>열량</span><span>탄수화물</span><span>단백질</span><span>지방</span></div><div id="list">{"".join(row(i+1, x, col, base_u) for i, x in enumerate(first))}</div></div>
<button class="more" id="more"{" hidden" if len(items)<=30 else ""}>더 보기</button>
<p class="note">막대는 열량 중 탄수화물·단백질·지방이 차지하는 비율이에요(1g당 4·4·9kcal로 계산).{" '가벼운 버전'은 이름에 저당·제로·곤약 등이 들어간 제품이에요. 맛 평가는 아니에요." if corner=="snack" else ""}</p>"""
    script = f'<script>window.CAT={json.dumps({"id": cid, "u": base_u, "sort": dsort}, ensure_ascii=False)}</script><script src="/app.js" defer></script>'
    return shell(f"{title} | {SITE_NAME}", desc, f"/{cid}/", body, script)

def home(all_cats, counts):
    secs = ""
    for c, l in CORNERS.items():
        cards = "".join(f'<a class="card" href="/{x[0]}/"><b>{E(x[2])}</b><span>{counts[x[0]]}개 제품</span></a>' for x in all_cats if x[1] == c)
        secs += f'<section id="{c}"><h2>{E(l)}</h2><div class="cards">{cards}</div></section>'
    body = f'<h1>먹고 싶은 건 먹되, 숫자로 가볍게 고르기</h1><p class="lead">식약처 공공데이터로 간식과 다이어트 식품의 칼로리·탄수화물·단백질·지방을 비교해요.</p>{secs}'
    return shell(f"{SITE_NAME} - 간식·다이어트 식품 칼로리 비교", "아이스크림, 과자, 라면부터 닭가슴살, 단백질바까지 칼로리와 탄단지를 한눈에 비교해요.", "/", body)

def about():
    mail = os.environ.get("CONTACT_EMAIL", "")
    contact = f'오류를 발견하면 <a href="mailto:{E(mail)}">{E(mail)}</a>으로 알려 주세요.' if mail else "오류 신고 창구는 준비 중이에요."
    body = f'<h1>사이트 소개</h1><p class="lead">가볍게 고르기는 식품의약품안전처가 공개한 영양성분 데이터를 걸러내고 정렬해서 보여주는 비교 사이트예요. 매달 데이터를 새로 받아 자동으로 업데이트해요.</p><p>제품 판매나 효능을 보장하지 않으며, 숫자는 원본 데이터 기준이에요. {contact}</p>'
    return shell(f"사이트 소개 | {SITE_NAME}", "가볍게 고르기 사이트 소개와 데이터 출처", "/about/", body)

def write(path, text):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(text)

if __name__ == "__main__":
    rows = load()
    DATE = max((str(r.get("데이터기준일자", "")) for r in rows), default="")
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    counts, urls = {}, ["/", "/about/"]
    for cat in CATS:
        items = pick(rows, cat)
        counts[cat[0]] = len(items)
        write(f"{cat[0]}/index.html", cat_page(cat, items, CATS))
        write(f"{cat[0]}/data.json", json.dumps(items, ensure_ascii=False, separators=(",", ":")))
        urls.append(f"/{cat[0]}/")
        print(f"{cat[0]:16s} {len(items):5d}")
    write("index.html", home(CATS, counts))
    write("about/index.html", about())
    shutil.copy(os.path.join(ROOT, "scripts", "app.js"), os.path.join(OUT, "app.js"))
    today = datetime.date.today().isoformat()
    if BASE_URL:
        write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{BASE_URL}{u}</loc><lastmod>{today}</lastmod></url>" for u in urls) + "</urlset>")
        write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")
    write(".nojekyll", "")
    print("done", sum(counts.values()), "items")
