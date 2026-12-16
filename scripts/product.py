"""제품별 페이지 (/p/<id>/)

검색하는 사람은 "새우깡 칼로리"처럼 제품 이름으로 찾기 때문에, 익숙한 브랜드 제품마다 페이지를 하나씩 만든다.
각 페이지에는 그 제품만의 숫자(한 봉지·100g 영양성분, 러닝 시간, 같은 종류 안에서의 순위, 더 가벼운 대안)가 들어간다.
"""
import hashlib, html, statistics

E = html.escape

def f1(v):
    return "-" if v is None else f"{v:,.1f}".rstrip("0").rstrip(".")

def run_t(kw, per):
    m = round(kw / per)
    if m < 1: return "1분 미만"
    return f"{m // 60}시간 {m % 60}분" if m >= 60 and m % 60 else (f"{m // 60}시간" if m >= 60 else f"{m}분")

def pid(cid, x):
    """제품 페이지 주소. 카테고리·이름·제조사가 같으면 매달 업데이트해도 주소가 바뀌지 않음"""
    return hashlib.md5(f'{cid}|{x["name"]}|{x["maker"]}'.encode()).hexdigest()[:8]

def select(all_items, cats, minw):
    """페이지를 만들 제품: 익숙한 브랜드 제품만. 간식은 한 봉지 무게가 있는 것만. 같은 이름은 한 번만"""
    seen = set()
    for cat in cats:
        cid, corner = cat[0], cat[1]
        for x in all_items[cid]:
            if not x.get("fam") or x["name"] in seen: continue
            if corner == "snack" and x.get("w", 0) < minw: continue
            seen.add(x["name"])
            x["pid"] = pid(cid, x)

def _pct_text(v, mid, word_lo, word_hi):
    if not mid: return ""
    d = (v - mid) / mid * 100
    if abs(d) < 5: return "중간쯤이에요"
    return f"중간값보다 {abs(d):.0f}% {word_lo if d < 0 else word_hi}"

def context(items, corner, minw):
    """카테고리 안에서 순위·중간값을 계산해 두기"""
    if corner == "snack":
        pool = [x for x in items if x.get("w", 0) >= minw]
        bag = sorted(pool, key=lambda x: x["kcal"] * x["w"] / 100)
        rank = {id(x): i + 1 for i, x in enumerate(bag)}
        mid = statistics.median([x["kcal"] * x["w"] / 100 for x in bag]) if bag else 0
        return {"rank": rank, "n": len(bag), "mid": mid, "pool": pool}
    pool = [x for x in items if x.get("p") is not None]
    by_p = sorted(pool, key=lambda x: -x["p"])
    rank = {id(x): i + 1 for i, x in enumerate(by_p)}
    mid = statistics.median([x["p"] for x in by_p]) if by_p else 0
    return {"rank": rank, "n": len(by_p), "mid": mid, "pool": pool}

def alternatives(x, ctx, corner, k=4):
    """더 가벼운(간식) / 단백질 더 많은(다이어트) 익숙한 브랜드 제품"""
    if corner == "snack":
        kw = x["kcal"] * x["w"] / 100
        cands = [y for y in ctx["pool"] if y.get("pid") and y is not x and y["kcal"] * y["w"] / 100 < kw * 0.9
                 and 0.5 <= y["w"] / x["w"] <= 2]
        cands.sort(key=lambda y: -(y["kcal"] * y["w"] / 100))   # 지금 제품과 가장 가까운(조금 더 가벼운) 것부터
        return cands[:k]
    cands = [y for y in ctx["pool"] if y.get("pid") and y is not x and y["p"] > x["p"] * 1.05]
    cands.sort(key=lambda y: y["p"])
    return cands[:k]

def _alt_card(y, corner):
    unit = y["u"].replace("100", "")
    if corner == "snack":
        v, s = f'{f1(y["kcal"] * y["w"] / 100)}<small>kcal</small>', f'한 봉지 {f1(y["w"])}{unit}'
    else:
        v, s = f'{f1(y["p"])}<small>g</small>', f'{y["u"]}당 단백질'
    return (f'<a class="alt" href="/p/{y["pid"]}/"><p class="an">{E(y["name"])}</p><p class="am">{E(y["maker"])}</p>'
            f'<p class="av">{v}</p><p class="as">{E(s)}</p></a>')

def render(x, cat, ctx, rice, shell, cp_box, corners):
    cid, corner, label = cat[0], cat[1], cat[2]
    name, maker, unit, u = x["name"], x["maker"], x["u"].replace("100", ""), x["u"]
    has_w = bool(x.get("w"))
    w = x.get("w") or 0
    bag = lambda k: None if x.get(k) is None or not has_w else x[k] * w / 100
    kw = bag("kcal")
    c, p, f = (x["carb"] or 0) * 4, x["p"] * 4, (x["fat"] or 0) * 9
    t = c + p + f or 1
    badge = '<span class="badge">제로·저당</span>' if x.get("light") else ""
    maker_txt = "" if maker in ("", "해당없음") else maker

    # 한눈에 보기
    if has_w:
        big = (f'<p class="pk">한 봉지({f1(w)}{unit}) 다 먹으면</p><p class="pv"><b>{f1(kw)}</b>kcal</p>'
               f'<p class="pr">러닝 <b>{run_t(kw, rice)}</b> 정도</p>')
    else:
        big = f'<p class="pk">{E(u)}당</p><p class="pv"><b>{f1(x["kcal"])}</b>kcal</p>'
    if corner == "diet":
        big += f'<p class="pr">{E(u)}당 단백질 <b>{f1(x["p"])}g</b></p>'

    # 순위 문장
    r, n, mid = ctx["rank"].get(id(x)), ctx["n"], ctx["mid"]
    rank_txt = ""
    if r and corner == "snack":
        rank_txt = (f'<p>포장 무게가 있는 {E(label)} {n:,}개를 한 봉지 칼로리가 낮은 순으로 줄 세우면 <b>{r:,}등</b>이에요. '
                    f'{E(label)} 한 봉지 중간값({f1(mid)}kcal)과 비교하면 {_pct_text(kw, mid, "적어요", "많아요")}.</p>')
    elif r:
        rank_txt = (f'<p>{E(label)} {n:,}개를 {E(u)}당 단백질이 많은 순으로 줄 세우면 <b>{r:,}등</b>이에요. '
                    f'단백질 중간값({f1(mid)}g)과 비교하면 {_pct_text(x["p"], mid, "적어요", "많아요")}.</p>')

    # 영양성분 표
    rows = [("열량", "kcal", "kcal"), ("탄수화물", "carb", "g"), ("당류", "sugar", "g"), ("단백질", "p", "g"), ("지방", "fat", "g"), ("나트륨", "na", "mg")]
    th = f'<th>한 봉지({f1(w)}{unit})</th>' if has_w else ""
    trs = "".join(f'<tr><th scope="row">{l}</th>{f"<td>{f1(bag(k))}{un}</td>" if has_w else ""}<td>{f1(x.get(k))}{un}</td></tr>' for l, k, un in rows)
    table = f'<table class="nt"><thead><tr><th></th>{th}<th>{E(u)}당</th></tr></thead><tbody>{trs}</tbody></table>'

    alts = alternatives(x, ctx, corner)
    alt_title = f"비슷한 크기, 더 가벼운 {label}" if corner == "snack" else f"단백질이 더 많은 {label}"
    alt_html = (f'<section class="psec"><h2>{E(alt_title)}</h2><div class="alts">{"".join(_alt_card(y, corner) for y in alts)}</div></section>' if alts else "")

    q = html.escape(name, quote=True)
    ask = f"{name}, 한 봉지 다 먹으면?" if has_w and corner == "snack" else f"{name}, 칼로리와 단백질은?"
    body = f"""<section class="hero sm"><div class="in"><p class="crumb"><a href="/">{E(corners[corner])}</a> › <a href="/{cid}/">{E(label)}</a></p>
<h1 class="ph">{E(name)}{badge}</h1><p class="ask">{E(ask)}</p>{f'<p class="lead">{E(maker_txt)}</p>' if maker_txt else ""}</div></section>
<div class="in pwrap"><div class="pbox">{big}
<div class="mac" role="img" aria-label="열량 구성 탄수화물 {round(c/t*100)}%, 단백질 {round(p/t*100)}%, 지방 {round(f/t*100)}%"><i style="width:{c/t*100:.1f}%;background:var(--c)"></i><i style="width:{p/t*100:.1f}%;background:var(--p)"></i><i style="width:{f/t*100:.1f}%;background:var(--f)"></i></div>
<p class="lgx"><span style="--k:var(--c)">탄수 {round(c/t*100)}%</span><span style="--k:var(--p)">단백질 {round(p/t*100)}%</span><span style="--k:var(--f)">지방 {round(f/t*100)}%</span></p></div>
<section class="psec"><h2>영양성분</h2>{table}<p class="small">탄수·단백질·지방 비율은 열량 기준이에요(1g당 4·4·9kcal).</p></section>
<section class="psec"><h2>같은 {E(label)} 중에서는?</h2>{rank_txt}<p><a class="btn ghost" href="/{cid}/?q={q}">{E(label)} 전체 비교 보기</a></p></section>
{alt_html}{cp_box(cid, label)}</div>"""

    if has_w:
        title = f"{name} 칼로리 - 한 봉지({f1(w)}{unit}) 다 먹으면 {f1(kw)}kcal"
        desc = (f"{maker_txt + ' ' if maker_txt else ''}{name} 한 봉지 {f1(w)}{unit} 다 먹으면 {f1(kw)}kcal, 러닝 {run_t(kw, rice)}. "
                f"탄수화물 {f1(bag('carb'))}g, 당류 {f1(bag('sugar'))}g, 단백질 {f1(bag('p'))}g, 지방 {f1(bag('fat'))}g, 나트륨 {f1(bag('na'))}mg.")
    else:
        title = f"{name} 칼로리·단백질 - {u}당 {f1(x['kcal'])}kcal, 단백질 {f1(x['p'])}g"
        desc = (f"{maker_txt + ' ' if maker_txt else ''}{name} {u}당 열량 {f1(x['kcal'])}kcal, 단백질 {f1(x['p'])}g, "
                f"탄수화물 {f1(x['carb'])}g, 지방 {f1(x['fat'])}g, 당류 {f1(x['sugar'])}g, 나트륨 {f1(x['na'])}mg.")
    return shell(title, desc, f"/p/{x['pid']}/", body, current=cid)
