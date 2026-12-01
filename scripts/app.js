// 카테고리 페이지: 정렬·검색·더 보기 (첫 30개는 HTML에 이미 들어 있어 검색엔진이 읽을 수 있음)
{
  const C = window.CAT, $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const f1 = v => v == null ? '-' : (Math.round(v * 10) / 10).toLocaleString('ko-KR');
  const COL = { p: 'p', p100: 'p', kcal: 'kcal', carb: 'carb', fat: 'fat' };
  let D = null, s = C.sort, q = '', n = 30;
  const cmp = k => (k === 'p' || k === 'p100') ? (a, b) => b[k] - a[k] : (a, b) => (a[k] ?? 1e9) - (b[k] ?? 1e9);
  const extra = x => s === 'sugar' ? ` · 당류 ${f1(x.sugar)}g` : s === 'na' ? ` · 나트륨 ${f1(x.na)}mg` : s === 'p100' ? ` · 100kcal당 단백질 ${f1(x.p100)}g` : '';
  function row(x, i, col) {
    const c = (x.carb || 0) * 4, p = x.p * 4, f = (x.fat || 0) * 9, t = c + p + f || 1, pc = v => (v / t * 100).toFixed(1);
    const unit = x.u.replace('100', '');
    const cell = (k, u, l) => `<div class="n${k === col ? ' on' : ''}"><small>${l}</small>${f1(x[k])}${u}</div>`;
    return `<div class="it"><div class="rk">${i + 1}</div><div class="pd"><div class="nm">${esc(x.name)}${x.light ? '<span class="badge">가벼운 버전</span>' : ''}</div>`
      + `<div class="mk">${esc(x.maker)}${x.u !== C.u ? ' · ' + esc(x.u) + ' 기준' : ''}${extra(x)}</div>`
      + (x.w ? `<div class="whole">포장 그대로(${f1(x.w)}${unit}) 다 먹으면 <b>${f1(x.kcal * x.w / 100)}kcal</b></div>` : '')
      + `<div class="mac" role="img" aria-label="열량 구성 탄수화물 ${Math.round(c / t * 100)}%, 단백질 ${Math.round(p / t * 100)}%, 지방 ${Math.round(f / t * 100)}%"><i style="width:${pc(c)}%;background:var(--c)"></i><i style="width:${pc(p)}%;background:var(--p)"></i><i style="width:${pc(f)}%;background:var(--f)"></i></div></div>`
      + cell('kcal', '', '열량 kcal') + cell('carb', 'g', '탄수화물') + cell('p', 'g', '단백질') + cell('fat', 'g', '지방') + '</div>';
  }
  function render() {
    const qq = q.trim().toLowerCase();
    const all = D.filter(x => !qq || (x.name + ' ' + x.maker).toLowerCase().includes(qq)).sort(cmp(s));
    $('cnt').textContent = `제품 ${all.length}개 중 ${Math.min(n, all.length)}개 표시`;
    $('list').innerHTML = all.length ? all.slice(0, n).map((x, i) => row(x, i, COL[s])).join('') : '<div class="empty">찾는 제품이 없어요. 다른 단어로 검색해 보세요.</div>';
    $('more').hidden = all.length <= n;
  }
  let loading = null;
  const ready = () => loading || (loading = fetch('data.json').then(r => r.json()).then(j => { D = j; }));
  const go = () => ready().then(render).catch(() => { $('cnt').textContent = '데이터를 불러오지 못했어요. 새로고침해 주세요.'; });
  $('sort').addEventListener('change', e => { s = e.target.value; n = 30; go(); });
  $('q').addEventListener('input', e => { q = e.target.value; n = 30; go(); });
  $('more').addEventListener('click', () => { n += 30; go(); });
}
