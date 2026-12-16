"""주제별 순위 페이지 (/best/<slug>/)

사람들이 실제로 검색하는 문장("칼로리 낮은 아이스크림", "라면 칼로리 순위", "단백질 많은 닭가슴살")에 맞춘 페이지.
매달 데이터가 바뀌면 순위도 자동으로 다시 계산된다. 효능("살 빠지는") 표현은 쓰지 않고 숫자만 비교한다.
"""
import html, re, statistics

E = html.escape

def f1(v):
    return "-" if v is None else f"{v:,.1f}".rstrip("0").rstrip(".")

def run_t(kw, per):
    m = round(kw / per)
    if m < 1: return "1분 미만"
    return f"{m // 60}시간 {m % 60}분" if m >= 60 and m % 60 else (f"{m // 60}시간" if m >= 60 else f"{m}분")

def bag(x, k):
    return x[k] * x["w"] / 100 if x.get(k) is not None and x.get("w") else None

RAMEN = re.compile(r"라면|면|누들|우동|짬뽕|짜장|국수|탕면|볶음면")
NOT_RAMEN = re.compile(r"곤약|두부|샐러드|소스|스프만|사리")   # 사리: 수프 없는 면만 들어 있어 칼로리가 낮게 나옴
U = lambda x: x["u"].replace("100", "")   # g 또는 ml

# (주소, 제목, 짧은 이름, 설명, 카테고리들, 걸러내기, 정렬 기준(작은 값이 위), 큰 숫자, 개수, 기준 설명)
TOPICS = [
    ("low-calorie-snacks", "한 봉지 칼로리 낮은 과자 순위 TOP 20", "칼로리 낮은 과자",
     "익숙한 브랜드 과자를 한 봉지 다 먹었을 때 칼로리가 낮은 순으로 줄 세웠어요. 러닝 몇 분인지도 같이 보여드려요.",
     # 100g당 330kcal 미만 과자는 원본 입력 오류(1회 제공량 기준 등)가 많아서 뺌
     ["snack"], lambda x: x.get("pid") and x.get("w") and x["kcal"] >= 330, lambda x: bag(x, "kcal"), "kbag", 20, "익숙한 브랜드 과자, 한 봉지 칼로리 낮은 순"),
    ("low-calorie-icecream", "칼로리 낮은 아이스크림 순위 (한 개 200kcal 이하)", "칼로리 낮은 아이스크림",
     "아이스크림 하나를 다 먹었을 때 200kcal가 안 되는 익숙한 브랜드 제품을 칼로리 낮은 순으로 모았어요.",
     ["icecream"], lambda x: x.get("pid") and bag(x, "kcal") is not None and bag(x, "kcal") <= 200, lambda x: bag(x, "kcal"), "kbag", 20, "익숙한 브랜드, 한 개 기준 칼로리 낮은 순"),
    ("ramen-calories", "라면 칼로리 순위 TOP 20 (한 봉지·한 컵 기준)", "라면 칼로리 순위",
     "봉지라면과 컵라면을 한 개 다 먹었을 때 칼로리가 낮은 순으로 비교했어요. 크기가 작은 컵라면이 위쪽에 많아요.",
     ["ramen"], lambda x: x.get("pid") and x.get("w") and RAMEN.search(x["name"]) and not NOT_RAMEN.search(x["name"]), lambda x: bag(x, "kcal"), "kbag", 20, "익숙한 브랜드, 한 개 기준 칼로리 낮은 순"),
    ("tteokbokki-calories", "떡볶이 칼로리 순위 (한 봉지 기준)", "떡볶이 칼로리",
     "포장 떡볶이·컵떡볶이를 한 봉지 다 먹었을 때 칼로리가 낮은 순으로 모았어요.",
     ["tteokbokki"], lambda x: x.get("w", 0) >= 80 and "떡볶이" in x["name"] and not x["name"].endswith("떡"), lambda x: bag(x, "kcal"), "kbag", 20, "한 봉지 기준 칼로리 낮은 순"),
    ("snacks-under-100kcal", "한 봉지 100kcal 이하 간식 모음", "100kcal 이하 간식",
     "과자·아이스크림·빵 중에서 한 봉지를 다 먹어도 100kcal가 안 되는 익숙한 브랜드 제품만 모았어요.",
     ["snack", "icecream", "bakery"], lambda x: x.get("pid") and bag(x, "kcal") is not None and bag(x, "kcal") <= 100, lambda x: bag(x, "kcal"), "kbag", 30, "익숙한 브랜드, 한 봉지 100kcal 이하, 칼로리 낮은 순"),
    ("zero-sugar-snacks", "제로·저당 간식 칼로리 비교", "제로·저당 간식",
     "이름에 제로·저당·무설탕이 들어간 과자·아이스크림·빵을 한 봉지 칼로리 낮은 순으로 비교했어요. 제로라도 칼로리가 0은 아니에요.",
     ["snack", "icecream", "bakery"], lambda x: x.get("light") and x.get("w"), lambda x: bag(x, "kcal"), "kbag", 30, "이름에 제로·저당 표시, 한 봉지 칼로리 낮은 순"),
    ("zero-drinks", "제로 음료 칼로리 비교", "제로 음료",
     "제로 콜라·제로 사이다처럼 이름에 제로·무설탕이 들어간 음료를 한 병(캔) 칼로리 낮은 순으로 비교했어요.",
     ["drinks"], lambda x: x.get("pid") and x.get("light") and x.get("w"), lambda x: bag(x, "kcal"), "kbag", 30, "익숙한 브랜드, 이름에 제로 표시, 한 병 칼로리 낮은 순"),
    ("high-protein-snacks", "단백질 많은 간식 순위 (100g 기준)", "단백질 많은 간식",
     "과자·빵·아이스크림 중에서 100g당 단백질이 많은 익숙한 브랜드 제품 순위예요.",
     ["snack", "bakery", "icecream"], lambda x: x.get("pid") and x.get("p"), lambda x: -x["p"], "p100", 20, "익숙한 브랜드, 100g당 단백질 많은 순"),
    ("high-protein-chicken-breast", "단백질 많은 닭가슴살 순위 (100g 기준)", "단백질 많은 닭가슴살",
     "닭가슴살 제품을 100g당 단백질이 많은 순으로 줄 세웠어요. 칼로리와 나트륨도 같이 비교해 보세요.",
     ["chicken-breast"], lambda x: x.get("pid") and x.get("p"), lambda x: -x["p"], "p100", 20, "익숙한 브랜드, 100g당 단백질 많은 순"),
    ("protein-bar-ranking", "단백질바 단백질 순위 (100g 기준)", "단백질바 순위",
     "단백질바를 100g당 단백질이 많은 순으로 비교했어요. 제품마다 한 개 무게가 달라서 같은 무게로 맞춰 비교해요.",
     ["protein-bar"], lambda x: x.get("p"), lambda x: -x["p"], "p100", 20, "100g당 단백질 많은 순"),
    ("protein-drink-ranking", "프로틴 음료 단백질 순위 (한 병 기준)", "프로틴 음료 순위",
     "프로틴 음료를 한 병 다 마셨을 때 단백질이 많은 순으로 비교했어요.",
     ["protein-drink"], lambda x: x.get("w") and x.get("p") and x["p"] <= 12 and x["kcal"] <= 150, lambda x: -bag(x, "p"), "pbag", 20, "한 병 기준 단백질 많은 순"),
]

def _row(i, x, cid, mode, rice):
    u = U(x)
    kb, pb = bag(x, "kcal"), bag(x, "p")
    if mode == "k100":
        big, small = f'{f1(x["kcal"])}<small>kcal/100{u}</small>', (f'한 봉지 {f1(x["w"])}{u} = {f1(kb)}kcal · 러닝 {run_t(kb, rice)}' if kb else "")
    elif mode == "kbag":
        big, small = f'{f1(kb)}<small>kcal</small>', f'한 개 {f1(x["w"])}{u} · 러닝 {run_t(kb, rice)}' + (f' · 당류 {f1(bag(x, "sugar"))}g' if x.get("sugar") is not None else "")
    elif mode == "pbag":
        if pb is not None:
            big, small = f'{f1(pb)}<small>g</small>', f'한 개 {f1(x["w"])}{u} · {f1(kb)}kcal · 단백질'
        else:
            big, small = f'{f1(x["p"])}<small>g</small>', f'100{u}당 단백질 · {f1(x["kcal"])}kcal'
    elif mode == "p100":
        big, small = f'{f1(x["p"])}<small>g</small>', f'100{u}당 단백질 · {f1(x["kcal"])}kcal · 나트륨 {f1(x.get("na"))}mg'
    else:  # s100
        big, small = f'{f1(x["sugar"])}<small>g</small>', f'100{u}당 당류 · 단백질 {f1(x.get("p"))}g · {f1(x["kcal"])}kcal'
    href = f'/p/{x["pid"]}/' if x.get("pid") else f'/{cid}/?q={html.escape(x["name"], quote=True)}'
    return (f'<li class="br"><span class="bn{" t" if i <= 3 else ""}">{i}</span><a class="bm" href="{href}"><b>{E(x["name"])}</b>'
            f'<small>{E(x["maker"])}</small></a><span class="bv">{big}<small class="bs">{E(small)}</small></span></li>')

def build(all_items, cats, rice, shell, cp_box, write):
    labels = {c[0]: c[2] for c in cats}
    made = []
    for slug, title, short, intro, cids, keep, key, mode, n, crit in TOPICS:
        pool = [(cid, x) for cid in cids for x in all_items[cid] if keep(x)]
        if len(pool) < 5: continue
        seen, top = set(), []
        for cid, x in sorted(pool, key=lambda t: key(t[1])):
            if x["name"] in seen: continue
            seen.add(x["name"]); top.append((cid, x))
            if len(top) == n: break
        rows = "".join(_row(i + 1, x, cid, mode, rice) for i, (cid, x) in enumerate(top))
        first = top[0][1]
        cat_links = " · ".join(f'<a href="/{c}/">{E(labels[c])} 전체 비교</a>' for c in cids)
        body = f"""<section class="hero sm"><div class="in"><p class="crumb"><a href="/best/">주제별 순위</a></p>
<h1 class="ph">{E(title)}</h1><p class="lead">{E(intro)}</p></div></section>
<div class="in pwrap"><p class="small">기준: {E(crit)} · 후보 {len(pool):,}개 중 상위 {len(top)}개 · 같은 이름은 한 번만</p>
<ol class="blist">{rows}</ol>
<section class="psec"><h2>알아두면 좋은 점</h2><ul class="tips">
<li>순위는 식품의약품안전처 영양성분 데이터 숫자로만 매겼어요. 맛이나 판매량 순위가 아니에요.</li>
<li>같은 제품이라도 포장 크기에 따라 한 봉지 칼로리가 달라요. 구매 전 포장의 영양정보를 확인하세요.</li>
<li>러닝 시간은 체중 60kg, 시속 8km 기준 어림값이에요.</li></ul>
<p>{cat_links}</p></section>{cp_box(cids[0], labels[cids[0]])}</div>"""
        desc = f"{intro} 1위는 {first['name']}. 매달 식약처 데이터로 자동 업데이트돼요."
        write(f"best/{slug}/index.html", shell(f"{title} | 한 봉지 다 먹으면?", desc, f"/best/{slug}/", body))
        made.append((slug, title, short, len(top)))
    items = "".join(f'<li><a href="/best/{s}/"><b>{E(t)}</b><small>{c}개 순위</small></a></li>' for s, t, _, c in made)
    hub = f"""<section class="hero sm"><div class="in"><h1>주제별 순위</h1><p class="lead">자주 찾는 질문을 숫자로 답했어요. 매달 데이터가 바뀌면 순위도 자동으로 바뀌어요.</p></div></section>
<div class="in pwrap"><ul class="hub">{items}</ul></div>"""
    write("best/index.html", shell("주제별 순위 | 한 봉지 다 먹으면?", "칼로리 낮은 과자·아이스크림, 라면 칼로리, 단백질 많은 닭가슴살 등 주제별 순위 모음", "/best/", hub))
    return made
