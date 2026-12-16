"""홈 화면 만들기 (build.py에서 불러 씀)

구성 (쇼핑·랭킹 앱에서 흔히 쓰는 패턴만 가져옴, 특정 회사 디자인은 쓰지 않음)
1. 노란 히어로: 큰 검색창 + 많이 찾는 제품 바로가기
2. 카테고리 아이콘 줄
3. "다 먹으면 이만큼": 누구나 아는 제품의 한 봉지 칼로리
4. 카테고리별 TOP 5 가로 스크롤 (익숙한 브랜드 먼저)
"""
import html, json, re

E = html.escape

def f1(v):
    return "-" if v is None else f"{v:,.1f}".rstrip("0").rstrip(".")

# 카테고리 아이콘 (단순한 도형, 직접 그림)
ICON = {
 "icecream": '<path d="M16 22h16l-8 20z" fill="#e8a45a"/><circle cx="24" cy="17" r="9" fill="#ff8fb0"/><circle cx="19" cy="14" r="2" fill="#fff" opacity=".6"/>',
 "snack": '<path d="M13 8h22l2 32H11z" fill="var(--hot)"/><path d="M13 8l2-3 2 3 2-3 2 3 2-3 2 3 2-3 2 3 2-3 2 3" fill="none" stroke="var(--hot)" stroke-width="2"/><ellipse cx="24" cy="24" rx="7" ry="5" fill="var(--sun)"/>',
 "tteokbokki": '<path d="M8 22h32a16 14 0 0 1-32 0z" fill="#e2e2e2"/><rect x="14" y="14" width="6" height="12" rx="3" fill="#ff5a3c" transform="rotate(-20 17 20)"/><rect x="22" y="12" width="6" height="13" rx="3" fill="#ff5a3c"/><rect x="29" y="14" width="6" height="12" rx="3" fill="#ff5a3c" transform="rotate(20 32 20)"/>',
 "ramen": '<path d="M8 20h32a16 16 0 0 1-32 0z" fill="#e85d3a"/><path d="M14 20c2-6 4 0 6-6s4 0 6-6M22 20c2-6 4 0 6-6" stroke="#f6d27a" stroke-width="2.4" fill="none"/><path d="M32 4l-6 16M37 6l-8 14" stroke="#7a5230" stroke-width="2"/>',
 "bakery": '<path d="M8 28c0-10 7-16 16-16s16 6 16 16v6H8z" fill="#d9954a"/><path d="M16 18l4 6M24 15v7M32 18l-4 6" stroke="#b06e2a" stroke-width="2.4"/>',
 "drinks": '<path d="M16 10h16l-2 32H18z" fill="#4fb3ff"/><rect x="15" y="8" width="18" height="4" rx="1" fill="#2b2b2b"/><path d="M27 2l-2 10" stroke="#fff" stroke-width="2"/><circle cx="21" cy="28" r="2" fill="#fff" opacity=".7"/>',
 "chicken-breast": '<path d="M12 30c-4-8 2-18 12-18 9 0 14 6 12 14-2 9-20 14-24 4z" fill="#f3c08a"/><path d="M18 22c4 2 8 2 12 0" stroke="#d99a5b" stroke-width="2" fill="none"/>',
 "chicken-sausage": '<rect x="6" y="18" width="36" height="12" rx="6" fill="#d8704a"/><path d="M14 20l2 8M22 20l2 8M30 20l2 8" stroke="#b5532f" stroke-width="2"/>',
 "salad": '<path d="M6 24h36a18 14 0 0 1-36 0z" fill="#fff" stroke="#ddd"/><circle cx="17" cy="21" r="6" fill="#7ccf5c"/><circle cx="27" cy="19" r="6" fill="#5bb547"/><circle cx="33" cy="23" r="3" fill="#ff6b5a"/>',
 "konjac": '<rect x="10" y="12" width="28" height="24" rx="5" fill="#cfc6bb"/><circle cx="18" cy="20" r="1.6" fill="#8d8378"/><circle cx="28" cy="26" r="1.6" fill="#8d8378"/><circle cx="22" cy="30" r="1.6" fill="#8d8378"/>',
 "greek-yogurt": '<path d="M12 16h24l-3 24H15z" fill="#fff" stroke="#ddd"/><rect x="11" y="12" width="26" height="5" rx="2" fill="#6aa8ff"/><circle cx="24" cy="27" r="4" fill="#c65bff"/>',
 "shake": '<path d="M15 14h18l-3 28H18z" fill="#c9a27e"/><rect x="13" y="10" width="22" height="5" rx="2" fill="#555"/><path d="M28 2l-3 10" stroke="#555" stroke-width="2"/>',
 "protein-drink": '<rect x="17" y="12" width="14" height="30" rx="4" fill="#2f6bff"/><rect x="19" y="6" width="10" height="7" rx="2" fill="#1a3f99"/><rect x="19" y="22" width="10" height="8" fill="#fff" opacity=".8"/>',
 "protein-bar": '<rect x="6" y="18" width="36" height="12" rx="3" fill="#7a4a2a"/><rect x="6" y="18" width="14" height="12" rx="3" fill="#ffd23f"/>',
}

# "다 먹으면 이만큼"에 보여줄 대표 제품 (데이터에 있을 때만)
FACT_KEYS = ["새우깡", "포카칩", "꼬북칩", "허니버터칩", "초코파이", "빼빼로", "홈런볼", "오징어땅콩", "꼬깔콘", "감자깡", "양파링", "칸쵸",
             "포스틱", "썬칩", "오감자", "스윙칩", "맛동산", "에이스", "다이제", "버터링", "쿠크다스", "몽쉘", "오예스", "마가렛트", "칙촉",
             "자갈치", "고래밥", "메로나", "월드콘", "싸만코", "비비빅", "바밤바", "죠스바", "수박바", "스크류바", "구구콘", "부라보콘",
             "빵빠레", "투게더", "엑설런트", "설레임", "폴라포", "빠삐코", "누가바", "돼지바", "쌍쌍바", "탱크보이", "더위사냥", "찰떡아이스",
             "신라면", "진라면", "안성탕면", "너구리", "짜파게티", "불닭", "삼양라면", "비빔면", "육개장", "열라면", "오징어짬뽕", "사리곰탕",
             "왕뚜껑", "튀김우동", "새우탕", "진짬뽕", "짜왕", "칠성사이다", "펩시", "밀키스", "웰치스", "데미소다", "게토레이", "포카리",
             "파워에이드", "맥콜", "실론티", "핫식스", "레쓰비", "칸타타", "바나나맛우유", "보름달", "크림빵", "단팥빵", "카스테라", "포켓몬빵"]
SHOW = 8   # 한 번에 보여줄 개수

def facts(all_items, rice):
    """대표 간식마다 이름이 가장 짧은(=기본 맛) 제품 1개씩. 새로고침할 때 이 중에서 무작위로 8개를 보여줌"""
    out = []
    for key in FACT_KEYS:
        cands = [(x, c) for c, items in all_items.items() for x in items
                 if key in x["name"] and x.get("fam") == 2 and x.get("w") and x["w"] >= 20]
        if not cands: continue
        # 이름이 그 간식 이름으로 시작하는 것 > 짧은 이름 순 (예: "빼빼로"는 "꼬깔콘빼빼로"보다 "빼빼로"가 먼저)
        x, c = min(cands, key=lambda t: (not t[0]["name"].replace(" ", "").startswith(key), len(t[0]["name"])))
        if any(o[0]["name"] == x["name"] for o in out): continue
        kw = x["kcal"] * x["w"] / 100
        out.append((x, c, kw, kw / rice))
    return out

def run_t(kw, per):
    m = round(kw / per)
    if m < 1: return "1분 미만"
    return f"{m // 60}시간 {m % 60}분" if m >= 60 and m % 60 else (f"{m // 60}시간" if m >= 60 else f"{m}분")

def fact_card(x, c, kw, r):
    href = f'/p/{x["pid"]}/' if x.get("pid") else f'/{c}/?q={E(x["name"])}'
    return (f'<a class="fact" href="{href}"><p class="fn">{E(x["name"])}</p><p class="fv">{f1(kw)}<small>kcal</small></p>'
            f'<p class="fb">한 봉지 {f1(x["w"])}{x["u"].replace("100", "")} · 러닝 {run_t(r, 1)}</p></a>')

def mini(i, x, metric, mode):
    unit = x["u"].replace("100", "")
    if metric == "kcal" and mode == "bag":
        main, sub = f'{f1(x["kcal"] * x["w"] / 100)}<small>kcal</small>', f'한 봉지 {f1(x["w"])}{unit}'
    else:
        main, sub = f'{f1(x["p"])}<small>g</small>', f'{x["u"]}당 단백질'
    href = f'/p/{x["pid"]}/' if x.get("pid") else ""
    if href:
        return (f'<a class="mini" href="{href}"><span class="mr{" t" if i <= 3 else ""}">{i}</span><p class="mn">{E(x["name"])}</p>'
                f'<p class="mm">{E(x["maker"])}</p><p class="mv">{main}</p><p class="ms">{E(sub)}</p></a>')
    return (f'<div class="mini"><span class="mr{" t" if i <= 3 else ""}">{i}</span><p class="mn">{E(x["name"])}</p>'
            f'<p class="mm">{E(x["maker"])}</p><p class="mv">{main}</p><p class="ms">{E(sub)}</p></div>')

LINKS = {}
TOPICS = []
VER = ""

def cpl(cid):
    u = LINKS.get(cid)
    return f'<a class="cpl" href="{u}" target="_blank" rel="sponsored nofollow noopener">쿠팡에서 보기</a>' if u else ""

def render(site_name, cats, corners, all_items, ranks, rice, shell):
    # 1. 히어로: 검색창 + 많이 찾는 제품
    keys = [k for k in ["새우깡", "메로나", "신라면", "포카칩", "칠성사이다", "닭가슴살", "그릭요거트", "곤약"]]
    kw = "".join(f'<button type="button" class="kw" data-q="{E(k)}">{E(k)}</button>' for k in keys)
    hero = f"""<section class="hero home"><div class="in hgrid"><div>
<h1>한 봉지<br>다 먹으면?</h1>
<p class="lead">먹고 싶은 간식, 다 먹으면 몇 kcal인지 식약처 데이터로 바로 보여드려요.</p>
<form class="sbox" id="sform" role="search"><input id="gq" type="search" placeholder="제품 검색 (예: 새우깡)" aria-label="제품 검색" autocomplete="off"><button type="submit">검색</button></form>
<div class="kws" aria-label="많이 찾는 제품">{kw}</div>
<div id="gres" class="gres" hidden></div>
</div><div class="pic" aria-hidden="true"><svg viewBox="0 0 320 300"><defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="var(--hot)"/><stop offset="1" stop-color="var(--hot2)"/></linearGradient></defs>
<ellipse cx="160" cy="278" rx="110" ry="12" fill="var(--shadow)"/>
<g class="wob"><path d="M78 40 L242 40 L262 258 L58 258 Z" fill="url(#g)"/>
<path d="M78 40 l8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10" fill="none" stroke="var(--hot)" stroke-width="7" stroke-linejoin="round"/>
<path d="M58 258 l8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10 8 -10 8 10" fill="none" stroke="var(--hot2)" stroke-width="7" stroke-linejoin="round"/>
<path d="M96 52 L112 52 L104 240 L84 240 Z" fill="#fff" opacity=".18"/>
<ellipse cx="160" cy="150" rx="70" ry="54" fill="var(--sun)"/><text x="160" y="140" text-anchor="middle" font-family="Black Han Sans" font-size="22" fill="var(--hot)">다 먹으면</text>
<text x="160" y="178" text-anchor="middle" font-family="Black Han Sans" font-size="40" fill="var(--hot)">???kcal</text></g></svg></div></div></section>"""

    # 2. 카테고리 아이콘
    groups = ""
    for cn, cl in corners.items():
        btns = "".join(f'<a class="ic" href="/{c[0]}/"><svg viewBox="0 0 48 48" aria-hidden="true">{ICON.get(c[0], "")}</svg><span>{E(c[2])}</span></a>' for c in cats if c[1] == cn)
        groups += f'<div class="icg"><p class="icl">{E(cl)}</p><div class="ics">{btns}</div></div>'
    icons = f'<section class="in sec"><h2 class="vh">카테고리</h2>{groups}</section>'

    # 3. 다 먹으면 이만큼
    fs = facts(all_items, rice)
    fact_html = ""
    if fs:
        cards = "".join(fact_card(*f) for f in fs[:SHOW])
        pool = json.dumps([[x["name"], c, round(kw, 1), x["w"], x["u"].replace("100", ""), round(r, 1), x.get("pid", "")] for x, c, kw, r in fs], ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        fact_html = (f'<section class="in sec"><div class="fh"><h2>다 먹으면 이만큼</h2><button type="button" class="rf" id="refresh" aria-label="다른 간식 보기">'
                     f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>다른 간식</button></div>'
                     f'<p class="lead">누구나 아는 그 간식, 한 봉지 다 먹으면 이 정도예요.</p><div class="facts" id="facts">{cards}</div>'
                     f'<script>window.FACTS={pool};window.SHOW={SHOW}</script></section>')

    # 4. 카테고리별 TOP 5
    shelves = ""
    for cn, cl in corners.items():
        rows = ""
        for c in cats:
            if c[1] != cn or c[0] not in ranks: continue
            items, metric, mode = ranks[c[0]]
            if not items: continue
            minis = "".join(mini(i + 1, x, metric, mode) for i, x in enumerate(items[:5]))
            what = "한 봉지 칼로리 낮은 순" if metric == "kcal" else "단백질 많은 순"
            rows += (f'<div class="shelf"><div class="sh"><h3>{E(c[2])} <span>{what}</span></h3><span class="sl2">{cpl(c[0])}<a href="/{c[0]}/">전체 보기</a></span></div>'
                     f'<div class="row">{minis}</div></div>')
        lead = "익숙한 브랜드 제품 중에서 가벼운 순서로 골랐어요." if cn == "snack" else "브랜드 상관없이 단백질이 많은 순서예요."
        shelves += f'<section class="in sec" id="{cn}"><h2>{E(cl)} TOP 5</h2><p class="lead">{lead}</p>{rows}</section>'

    topics = ""
    if TOPICS:
        topics = ('<section class="in sec"><h2>주제별 순위</h2><p class="lead">자주 찾는 질문을 숫자로 답했어요.</p><div class="tchips">'
                  + "".join(f'<a href="/best/{s}/">{E(short)}</a>' for s, _, short, _ in TOPICS) + '<a href="/best/" class="all">전체 보기 →</a></div></section>')
    script = f'<script src="/home.js?v={VER}" defer></script>'
    return shell(f"{site_name} - 간식 한 봉지 칼로리 비교",
                 "과자, 아이스크림, 라면 한 봉지 다 먹으면 몇 kcal? 식약처 데이터로 간식과 다이어트 식품의 칼로리·탄단지를 비교해요.",
                 "/", hero + icons + topics + fact_html + shelves, script)

def search_index(all_items):
    """홈 검색용: [이름, 카테고리, 한 봉지 kcal, 100g kcal, 기준, 익숙한 브랜드]"""
    rows = []
    for c, items in all_items.items():
        for x in items:
            rows.append([x["name"], c, round(x["kcal"] * x["w"] / 100) if x.get("w") else None, x["kcal"], x["u"], x.get("fam", 0), x.get("pid", "")])
    return json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
