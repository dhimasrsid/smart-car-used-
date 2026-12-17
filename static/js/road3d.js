// Jalan depresiasi 3D. Kalau Three.js/WebGL tidak tersedia, SVG 2D tetap tampil.
(() => {
  const cv = document.getElementById('gl'), stage = cv && cv.parentElement;
  if (!cv || !window.THREE) return;
  const T = THREE;
  let R;
  try { R = new T.WebGLRenderer({ canvas: cv, antialias: true }); } catch (e) { return; }
  stage.classList.add('on3d');
  R.setPixelRatio(Math.min(devicePixelRatio, 2));
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const S = new T.Scene(); S.background = new T.Color('#070B18'); S.fog = new T.Fog('#070B18', 25, 85);
  const cam = new T.PerspectiveCamera(60, 1, .1, 300);
  const mat = c => new T.MeshBasicMaterial({ color: c, side: T.DoubleSide });
  const lm = c => new T.LineBasicMaterial({ color: c });
  const line = (pts, c) => new T.Line(new T.BufferGeometry().setFromPoints(pts), lm(c));
  const V = (x, y, z) => new T.Vector3(x, y, z);

  const grid = new T.GridHelper(400, 100, '#24345E', '#16224A'); grid.position.y = -1; S.add(grid);
  const sp = []; for (let i = 0; i < 600; i++) sp.push((Math.random() - .5) * 200, Math.random() * 60 + 8, -Math.random() * 180 + 30);
  const sg = new T.BufferGeometry(); sg.setAttribute('position', new T.Float32BufferAttribute(sp, 3));
  S.add(new T.Points(sg, new T.PointsMaterial({ color: '#93A4C8', size: .25 })));

  // mobil: profil samping diekstrusi
  const car = new T.Group(), body = new T.Group(), shape = new T.Shape();
  [[-2, .35], [-2, 1], [-1.3, 1.1], [-.7, 1.75], [.6, 1.75], [1.2, 1.15], [1.95, .95], [2, .35]].forEach((p, i) => i ? shape.lineTo(...p) : shape.moveTo(...p));
  const eg = new T.ExtrudeGeometry(shape, { depth: 1.7, bevelEnabled: false }); eg.translate(0, 0, -.85);
  body.add(new T.Mesh(eg, mat('#101C44')), new T.LineSegments(new T.EdgesGeometry(eg), lm('#4FE3FF')));
  for (const x of [-1.3, 1.3]) for (const z of [-.9, .9]) {
    const w = new T.Mesh(new T.TorusGeometry(.38, .1, 8, 20), mat('#4FE3FF')); w.position.set(x, .38, z); body.add(w);
  }
  for (const z of [-.6, .6]) { const l = new T.Mesh(new T.BoxGeometry(.08, .14, .4), mat('#FF4D7D')); l.position.set(-2.03, .85, z); body.add(l); }
  const beam = new T.Mesh(new T.ConeGeometry(1.8, 8, 24, 1, true), new T.MeshBasicMaterial({ color: '#FFB63D', transparent: true, opacity: .12, depthWrite: false }));
  beam.rotation.z = Math.PI / 2; beam.position.set(6, .8, 0); body.add(beam);
  body.rotation.y = Math.PI / 2; car.add(body); S.add(car);

  let road = new T.Group(), key = '', h = [], years = [], i = 0; S.add(road);
  const yAt = k => { k = Math.max(0, Math.min(10, k)); const a = Math.min(Math.floor(k), 9); return h[a] + (h[a + 1] - h[a]) * (k - a); };
  const label = text => {
    const c = document.createElement('canvas'); c.width = 256; c.height = 96;
    const g = c.getContext('2d'); g.font = '700 64px "Chakra Petch", sans-serif'; g.fillStyle = '#E8F0FF'; g.textAlign = 'center'; g.fillText(text, 128, 70);
    const s = new T.Sprite(new T.SpriteMaterial({ map: new T.CanvasTexture(c) })); s.scale.set(3.2, 1.2, 1); return s;
  };
  function build() {
    road.traverse(o => { if (o.geometry && !o.isSprite) o.geometry.dispose(); if (o.material) { o.material.map && o.material.map.dispose(); o.material.dispose(); } });
    S.remove(road); road = new T.Group(); S.add(road);
    const pos = [], idx = [], L = [], Rt = [];
    h.forEach((y, k) => {
      const z = -k * 10;
      pos.push(-3, y, z, 3, y, z); L.push(V(-3, y + .05, z)); Rt.push(V(3, y + .05, z));
      if (k < 10) { const a = k * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
      road.add(line([V(-3.6, y, z), V(-3.6, y + 4, z), V(3.6, y + 4, z), V(3.6, y, z)], k % 5 ? '#24345E' : '#FF4D7D'));
      const s = label(years[k]); s.position.set(0, y + 4.8, z); road.add(s);
    });
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
    road.add(new T.Mesh(g, mat('#121D3F')), line(L, '#4FE3FF'), line(Rt, '#4FE3FF'));
    for (let k = 0; k < 10; k += .3) road.add(line([V(0, yAt(k) + .08, -k * 10), V(0, yAt(k + .15) + .08, -(k + .15) * 10)], '#FFB63D'));
  }
  addEventListener('road', e => {
    const d = e.detail; i = d.i; years = d.years;
    const k = d.v.join() + years[0];
    if (k !== key) { key = k; const m = Math.max(...d.v); h = d.v.map(q => q / m * 14); build(); }
  });

  let mx = 0, my = 0, px = null, seen = true, first = true;
  const t = document.getElementById('t');
  cv.addEventListener('pointerdown', e => { px = e.clientX; cv.setPointerCapture(e.pointerId); });
  cv.addEventListener('pointerup', () => px = null);
  cv.addEventListener('pointercancel', () => px = null);
  cv.addEventListener('pointermove', e => {
    const r = cv.getBoundingClientRect(); mx = (e.clientX - r.left) / r.width - .5; my = (e.clientY - r.top) / r.height - .5;
    if (px !== null) { t.value = +t.value + (e.clientX - px) / r.width * 12; px = e.clientX; t.dispatchEvent(new Event('input')); }
  });
  new ResizeObserver(() => { const w = stage.clientWidth, H = cv.clientHeight; R.setSize(w, H, false); cam.aspect = w / H; cam.fov = w < H ? 75 : 60; cam.updateProjectionMatrix(); }).observe(stage);
  new IntersectionObserver(e => seen = e[0].isIntersecting).observe(stage);
  const want = V(0, 0, 0), look = V(0, 0, 0), aim = V(0, 0, 0);
  R.setAnimationLoop(() => {
    if (!seen || !h.length) return;
    const z = -i * 10, y = yAt(i);
    car.position.set(0, y, z); car.rotation.x = Math.atan((yAt(i + .2) - yAt(i - .2)) / 4);
    want.set(calm ? 0 : mx * 7, y + 5 - (calm ? 0 : my * 3), z + 11);
    aim.set(0, yAt(i + 1) + 1, z - 10);
    const s = calm || first ? 1 : .08; first = false;
    cam.position.lerp(want, s); look.lerp(aim, s); cam.lookAt(look);
    R.render(S, cam);
  });
})();
