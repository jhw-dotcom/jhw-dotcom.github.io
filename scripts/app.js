const runT = (m) => { m = Math.round(m); if (m < 1) return '1분 미만'; const h = Math.floor(m / 60), r = m % 60; return h ? (r ? `${h}시간 ${r}분` : `${h}시간`) : `${m}분`; };
// 카테고리 페이지: 한 봉지/100g 기준 전환, 정렬, 검색, 더 보기
// (첫 30개는 HTML에 이미 들어 있어 검색엔진도 읽을 수 있음. 바꿀 때만 data.json을 받아옴)
{
  const C = window.CAT, $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const f1 = v => v == null ? '-' : (Math.round(v * 10) / 10).toLocaleString('ko-KR');
  const LAB = { kcal: 'kcal', p: '단백질 g', p100: '100kcal당 단백질 g', carb: '탄수화물 g', fat: '지방 g', sugar: '당류 g', na: '나트륨 mg' };
  let D = null, s = C.sort, m = C.mode, q = '', n = 30, z = false;
  const val = (x, k) => x[k] == null ? null : (m === 'bag' && k !== 'p100' ? x[k] * x.w / 100 : x[k]);
  const metric = () => s === 'fam' ? C.base : s;
  const cmp = () => {
    const k = metric(), f = s === 'fam' ? (a, b) => (b.fam || 0) - (a.fam || 0) : () => 0;
    const g = (k === 'p' || k === 'p100') ? (a, b) => val(b, k) - val(a, k) : (a, b) => (val(a, k) ?? 1e9) - (val(b, k) ?? 1e9);
    return (a, b) => f(a, b) || g(a, b);
  };

  function card(x, i) {
    const c = (x.carb || 0) * 4, p = x.p * 4, f = (x.fat || 0) * 9, t = c + p + f || 1, pc = v => (v / t * 100).toFixed(1);
    const unit = x.u.replace('100', '');
    let bag = '';
    if (x.w) { const kw = x.kcal * x.w / 100; bag = `<p class="bag">한 봉지(${f1(x.w)}${unit}) 다 먹으면 <b>${f1(kw)}kcal</b><span>러닝 ${runT(kw / C.rice)}</span></p>`; }
    const basis = m === 'bag' ? `한 봉지(${f1(x.w)}${unit})` : x.u;
    const st = [['kcal', '열량', 'kcal'], ['carb', '탄수', 'g'], ['p', '단백질', 'g'], ['fat', '지방', 'g'], ['sugar', '당류', 'g'], ['na', '나트륨', 'mg']].map(([k, l, u]) => `${l} ${f1(val(x, k))}${u}`).join(' · ');
    return `<article class="it${i < 3 ? ' top' : ''}"><div class="rk">${i + 1}</div><div class="bd">`
      + `<h3 class="nm">${x.pid ? `<a href="/p/${x.pid}/">${esc(x.name)}</a>` : esc(x.name)}${x.light ? '<span class="badge">제로·저당</span>' : ''}</h3><p class="mk">${esc(x.maker)}</p>${bag}`
      + `<div class="mac" role="img" aria-label="열량 구성 탄수화물 ${Math.round(c / t * 100)}%, 단백질 ${Math.round(p / t * 100)}%, 지방 ${Math.round(f / t * 100)}%"><i style="width:${pc(c)}%;background:var(--c)"></i><i style="width:${pc(p)}%;background:var(--p)"></i><i style="width:${pc(f)}%;background:var(--f)"></i></div>`
      + `<p class="st">${esc(basis)} 기준 · ${st}</p></div><div class="big"><b>${f1(val(x, metric()))}</b><small>${LAB[metric()]}</small></div></article>`;
  }
  function render() {
    document.querySelectorAll('.seg button').forEach(b => b.setAttribute('aria-pressed', b.dataset.m === m));
    const qq = q.trim().toLowerCase();
    const all = D.filter(x => (m !== 'bag' || (x.w || 0) >= C.minw) && (!z || x.light) && (!qq || (x.name + ' ' + x.maker).toLowerCase().includes(qq))).sort(cmp());
    $('cnt').textContent = `${all.length.toLocaleString('ko-KR')}개 · 상위 ${Math.min(n, all.length)}개 표시` + (m === 'bag' ? ` (포장 무게 ${C.minw}g 이상 제품만)` : '') + (z ? ' · 제로·저당만' : '');
    $('list').innerHTML = all.length ? all.slice(0, n).map(card).join('') : '<div class="empty">찾는 제품이 없어요. 다른 단어로 검색해 보세요.</div>';
    $('more').hidden = all.length <= n;
  }
  let loading = null;
  const ready = () => loading || (loading = fetch('data.json').then(r => r.json()).then(j => { D = j; }));
  const go = () => { $('cnt').textContent = '불러오는 중…'; ready().then(render).catch(() => { loading = null; $('cnt').textContent = '데이터를 불러오지 못했어요. 새로고침해 주세요.'; }); };
  document.querySelector('.seg').addEventListener('click', e => { const b = e.target.closest('button'); if (!b || b.dataset.m === m) return; m = b.dataset.m; n = 30; go(); });
  $('sort').addEventListener('change', e => { s = e.target.value; n = 30; go(); });
  $('q').addEventListener('input', e => { q = e.target.value; n = 30; go(); });
  if ($('zero')) $('zero').addEventListener('click', e => { z = !z; e.currentTarget.setAttribute('aria-pressed', z); n = 30; go(); });
  $('more').addEventListener('click', () => { n += 30; go(); });
  // 홈 검색에서 넘어온 경우 (?q=제품이름): 검색창에 넣고 바로 찾기
  try { const q0 = new URLSearchParams(location.search).get('q'); if (q0) { $('q').value = q0; q = q0; go(); } } catch (e) {}
}
