const runT = (m) => { m = Math.round(m); if (m < 1) return '1분 미만'; const h = Math.floor(m / 60), r = m % 60; return h ? (r ? `${h}시간 ${r}분` : `${h}시간`) : `${m}분`; };
// 홈 화면: 전체 제품 검색 (검색창을 처음 쓸 때만 search.json을 받아옴)
{
  const $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const NAME = { icecream: '아이스크림', snack: '과자', tteokbokki: '떡볶이', ramen: '라면·면', bakery: '빵·디저트', drinks: '음료', 'chicken-breast': '닭가슴살', 'chicken-sausage': '닭가슴살 소시지', salad: '샐러드', konjac: '곤약밥·곤약면', 'greek-yogurt': '그릭요거트', shake: '다이어트 쉐이크', 'protein-drink': '프로틴 음료', 'protein-bar': '단백질바' };
  const f1 = v => v == null ? '-' : (Math.round(v * 10) / 10).toLocaleString('ko-KR');
  let D = null, loading = null;
  const ready = () => loading || (loading = fetch('/search.json').then(r => r.json()).then(j => { D = j; }));
  const box = $('gres'), input = $('gq');
  function show(q) {
    q = q.trim().toLowerCase().replace(/\s+/g, '');
    if (!q) { box.hidden = true; return; }
    box.hidden = false;
    if (!D) { box.innerHTML = '<p class="gnote">검색 준비 중…</p>'; return; }
    const hit = D.filter(r => r[0].toLowerCase().replace(/\s+/g, '').includes(q))
      .sort((a, b) => (b[5] - a[5]) || (a[0].length - b[0].length)).slice(0, 12);
    box.innerHTML = hit.length ? hit.map(r => {
      const v = r[2] != null ? `한 봉지 <b>${f1(r[2])}kcal</b>` : `${esc(r[4])}당 <b>${f1(r[3])}kcal</b>`;
      return `<a class="gi" href="${r[6] ? `/p/${r[6]}/` : `/${r[1]}/?q=${encodeURIComponent(r[0])}`}"><span class="gn">${esc(r[0])}</span><span class="gc">${esc(NAME[r[1]] || '')}</span><span class="gv">${v}</span></a>`;
    }).join('') + `<p class="gnote">${hit.length}개 표시 · 익숙한 브랜드 제품 먼저</p>`
      : '<p class="gnote">찾는 제품이 없어요. 다른 이름으로 검색해 보세요.</p>';
  }
  const go = () => { show(input.value); ready().then(() => show(input.value)).catch(() => { loading = null; box.innerHTML = '<p class="gnote">검색 데이터를 불러오지 못했어요. 새로고침해 주세요.</p>'; }); };
  input.addEventListener('focus', () => ready().catch(() => {}), { once: true });
  input.addEventListener('input', go);
  $('sform').addEventListener('submit', e => { e.preventDefault(); go(); });
  document.querySelectorAll('.kw').forEach(b => b.addEventListener('click', () => { input.value = b.dataset.q; go(); }));
}

// "다 먹으면 이만큼": 열 때마다, 그리고 "다른 간식" 버튼을 누를 때마다 무작위 8개
{
  const P = window.FACTS || [], N = window.SHOW || 8, el = document.getElementById('facts'), btn = document.getElementById('refresh');
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const f1 = v => (Math.round(v * 10) / 10).toLocaleString('ko-KR');
  let last = [];
  function shuffle() {
    if (!el || P.length <= N) return;
    const fresh = P.filter(p => !last.includes(p[0]));           // 방금 본 간식은 되도록 빼기
    const pool = (fresh.length >= N ? fresh : P).slice();
    for (let i = pool.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [pool[i], pool[j]] = [pool[j], pool[i]]; }
    const pick = pool.slice(0, N); last = pick.map(p => p[0]);
    el.innerHTML = pick.map(([n, c, kw, w, u, r, id]) => `<a class="fact" href="${id ? `/p/${id}/` : `/${c}/?q=${encodeURIComponent(n)}`}"><p class="fn">${esc(n)}</p><p class="fv">${f1(kw)}<small>kcal</small></p><p class="fb">한 봉지 ${f1(w)}${esc(u)} · 러닝 ${runT(r)}</p></a>`).join('');
  }
  shuffle();
  if (btn) btn.addEventListener('click', () => { shuffle(); btn.classList.remove('spin'); void btn.offsetWidth; btn.classList.add('spin'); });
}
