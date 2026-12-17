(function () {
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const nf = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 2 });
  const F = { rp: v => v >= 1000 ? 'Rp ' + nf.format(v / 1000) + ' M' : 'Rp ' + nf.format(Math.round(v)) + ' jt', pct: v => nf.format(v) + '%', num: v => nf.format(v) };
  const C = { a: css('--cyan'), b: css('--rose'), c: css('--amber') };

  document.querySelectorAll('canvas[data-cfg]').forEach(cv => {
    const cfg = JSON.parse(document.getElementById(cv.dataset.cfg).textContent), f = F[cfg.fmt || 'num'], ink = css('--mute'), grid = css('--line') + '88';
    Chart.defaults.font.family = 'Barlow, system-ui, sans-serif';
    cfg.data.datasets.forEach(d => {
      const col = C[d.color || 'a'];
      d.borderColor = d.pointBackgroundColor = col; d.backgroundColor = cfg.type === 'line' ? col + '22' : col + 'CC';
      d.borderRadius = 5; d.fill = cfg.type === 'line' && !d.dash;
      if (cfg.type === 'line') { d.borderWidth = d.dash ? 2 : 4; d.tension = .25; d.pointRadius = 3; if (d.dash) d.borderDash = [6, 5]; }
    });
    const v = cfg.horiz ? 'x' : 'y';
    cfg.options = { responsive: true, maintainAspectRatio: false, indexAxis: cfg.horiz ? 'y' : 'x',
      plugins: { legend: { display: cfg.data.datasets.length > 1, labels: { color: ink, usePointStyle: true } }, tooltip: { callbacks: { label: c => c.dataset.label + ': ' + f(c.raw) } } },
      scales: { x: { ticks: { color: ink }, grid: { color: grid } }, y: { ticks: { color: ink }, grid: { color: grid } } } };
    const ax = cfg.options.scales[v]; ax.ticks.callback = f; ax.beginAtZero = true;
    if (cfg.max != null) ax.max = cfg.max;
    new Chart(cv, cfg);
  });

  const fm = document.getElementById('fm');
  if (!fm) return;
  const el = n => fm.elements[n];
  fm.querySelectorAll('input[type=range]').forEach(r => {
    const o = r.parentElement.querySelector('output'), show = () => o.textContent = nf.format(r.value);
    r.addEventListener('input', show); show();
  });
  const loadDefaults = async () => {
    const q = new URLSearchParams({ brand: el('brand').value, model: el('model').value });
    const d = await (await fetch('/api/defaults/?' + q)).json();
    el('year').value = d.year; el('mileage').value = d.mileage; el('fuel').value = d.fuel;
    document.getElementById('spec').textContent = d.spec;
  };
  el('brand').addEventListener('change', async () => {
    const d = await (await fetch('/api/models/?brand=' + encodeURIComponent(el('brand').value))).json();
    const m = el('model'); m.innerHTML = ''; m.add(new Option('(tidak spesifik)', ''));
    d.models.forEach(x => m.add(new Option(x, x))); if (d.models.length) m.value = d.models[0];
    loadDefaults();
  });
  el('model').addEventListener('change', loadDefaults);
})();
