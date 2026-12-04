// (tools/movefx_check.py) the workshop's preview of a move (vfx.js makeEffect, its bloom as the preview draws it) beside our 3D model
// of it for the game (tools/movefx.py), the model drawn as Skyrim's effect shader draws it: additive, its texture times its colour
// scale and vertex alpha, faded at grazing angles where it has falloff, its texture sliding, grown and faded as src/Gun.cpp GrowEx
// grows it - no bloom (the game has none of its own). Same camera, same moments. window.checkFrames(job) -> [png data URLs]
(function () {
  let R = null, W = 0, H = 0, rt = null, quad = null, qcam = null, blurM = null, addM = null;
  function setup(w, h) {
    if (R && w === W && h === H) return;
    W = w, H = h;
    const c = document.createElement('canvas');
    R = new THREE.WebGLRenderer({ canvas: c, antialias: true, preserveDrawingBuffer: true, alpha: false });
    R.setPixelRatio(1); R.setSize(W, H, false); R.outputEncoding = THREE.sRGBEncoding; R.autoClear = false;
    const mk = (a, b) => new THREE.WebGLRenderTarget(a, b, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, type: THREE.HalfFloatType });
    rt = { a: mk(W / 2, H / 2), b: mk(W / 2, H / 2), c: mk(W / 4, H / 4), d: mk(W / 4, H / 4) };
    qcam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    blurM = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, dir: { value: new THREE.Vector2() } }, depthTest: false, depthWrite: false,
      vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }',
      fragmentShader: `uniform sampler2D t; uniform vec2 dir; varying vec2 u; void main(){ vec4 c = texture2D(t, u) * 0.2270270270;
        c += (texture2D(t, u + dir * 1.3846153846) + texture2D(t, u - dir * 1.3846153846)) * 0.3162162162;
        c += (texture2D(t, u + dir * 3.2307692308) + texture2D(t, u - dir * 3.2307692308)) * 0.0702702703; gl_FragColor = c; }` });
    addM = new THREE.ShaderMaterial({ uniforms: { a: { value: null }, c: { value: null }, k: { value: 1 } }, depthTest: false, depthWrite: false, transparent: true,
      blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }',
      fragmentShader: 'uniform sampler2D a, c; uniform float k; varying vec2 u; void main(){ vec3 g = texture2D(a, u).rgb * 0.6 + texture2D(c, u).rgb * 0.9; gl_FragColor = vec4(g * k, 1.); }' });
    quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), blurM); quad.frustumCulled = false;
  }
  function pass(m, target) { quad.material = m; R.setRenderTarget(target); R.clear(); R.render(quad, qcam); }
  function drawPreview(scene, cam) {   // (viewer.js's picture: the scene, its glow blurred and added back)
    R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.05;
    R.setRenderTarget(null); R.setClearColor(0x000000, 1); R.clear();
    cam.layers.mask = 3; R.render(scene, cam);
    cam.layers.mask = 2; R.setRenderTarget(rt.a); R.clear(); R.render(scene, cam); cam.layers.mask = 3;
    const s = Math.max(W, H) / 720;
    blurM.uniforms.t.value = rt.a.texture; blurM.uniforms.dir.value.set(1.4 * s / (W / 2), 0); pass(blurM, rt.b);
    blurM.uniforms.t.value = rt.b.texture; blurM.uniforms.dir.value.set(0, 1.4 * s / (H / 2)); pass(blurM, rt.a);
    blurM.uniforms.t.value = rt.a.texture; blurM.uniforms.dir.value.set(2.2 * s / (W / 4), 0); pass(blurM, rt.c);
    blurM.uniforms.t.value = rt.c.texture; blurM.uniforms.dir.value.set(0, 2.2 * s / (H / 4)); pass(blurM, rt.d);
    blurM.uniforms.t.value = rt.d.texture; blurM.uniforms.dir.value.set(3.0 * s / (W / 4), 0); pass(blurM, rt.c);
    blurM.uniforms.t.value = rt.c.texture; blurM.uniforms.dir.value.set(0, 3.0 * s / (H / 4)); pass(blurM, rt.d);
    addM.uniforms.a.value = rt.a.texture; addM.uniforms.c.value = rt.d.texture; addM.uniforms.k.value = 1.15;
    quad.material = addM; R.setRenderTarget(null); R.render(quad, qcam);
  }
  const SVS = `attribute float aA; varying vec2 vUv; varying float vA, vF; uniform vec2 off; uniform float fall;
    void main(){ vUv = uv + off; vA = aA; vec4 mv = modelViewMatrix * vec4(position, 1.);
      vec3 n = normalize(normalMatrix * normal); vF = fall > .5 ? abs(dot(n, normalize(-mv.xyz))) : 1.;
      gl_Position = projectionMatrix * mv; }`;
  const SFS = `uniform sampler2D tex; uniform float k; varying vec2 vUv; varying float vA, vF;
    void main(){ vec3 c = texture2D(tex, vUv).rgb; gl_FragColor = vec4(c * k * vA * vF, 1.); }`;
  const texCache = {};
  function texOf(name) {
    if (!texCache[name]) { const t = new THREE.TextureLoader().load(window.MV_TEX + name); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.encoding = THREE.sRGBEncoding; texCache[name] = t; }
    return texCache[name];
  }
  // one model (its shapes from tools/movefx.py, in the game's units, z up) as a group in the workshop's units (y up): game = workshop x 2.1
  function model(shapes) {
    const g = new THREE.Group(), parts = [];
    for (const s of shapes) {
      const pos = [], uv = [], aa = [], idx = [];
      const bbS = /billboard=[1-9]/.test(s.extra || '');   // (a billboard's quad: its XY faces you, as Skyrim's NiBillboardNode turns it)
      for (const v of s.v) { if (bbS) pos.push(v[0], v[1], v[2]); else pos.push(v[0], v[2], -v[1]); uv.push(v[3], 1 - v[4]); aa.push(v[5]); }
      for (const t of s.t) idx.push(t[0], t[1], t[2]);
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
      geo.setAttribute('aA', new THREE.Float32BufferAttribute(aa, 1)); geo.setIndex(idx); geo.computeVertexNormals();
      const ex = Object.fromEntries((s.extra || '').split(/\s+/).filter(Boolean).map(x => x.split('=')));
      const m = new THREE.ShaderMaterial({ uniforms: { tex: { value: texOf(s.tex) }, k: { value: s.scale }, off: { value: new THREE.Vector2() }, fall: { value: ex.falloff === '1' ? 1 : 0 } },
        vertexShader: SVS, fragmentShader: SFS, transparent: true, depthWrite: false, side: THREE.DoubleSide,
        blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor });
      const mesh = new THREE.Mesh(geo, m); mesh.frustumCulled = false;
      const holder = new THREE.Group(); holder.add(mesh); g.add(holder);
      if (ex.at) { const a = ex.at.split(',').map(Number); holder.position.set(a[0], a[2], -a[1]); }
      parts.push({ mesh, holder, bb: ex.billboard && ex.billboard !== '0', vs: +(ex.vscroll || 0), us: +(ex.uscroll || 0), base: s.scale });
    }
    return { g, parts };
  }
  // job: { el, role, opt, size, w, h, eye: [x, y, z], look: [x, y, z], fov, times: [...], pieces: [{ model, at: [x,y,z] game, s0, s1, grow, life, fade, delay }] }
  window.checkFrames = function (job) {
    setup(job.w, job.h);
    const pv = new THREE.Scene(); pv.background = new THREE.Color(0);
    const fx = makeEffect(job.el, job.role, job.opt, { at: [0, 0, 0], size: job.size || 1, seed: 11 });
    pv.add(fx.g);
    const mine = new THREE.Scene(); mine.background = new THREE.Color(0);
    const pcs = job.pieces.map(p => { const m = model(window.MV_MODELS[p.model]); mine.add(m.g); return Object.assign({ m }, p); });
    const cam = new THREE.PerspectiveCamera(job.fov || 50, job.w / job.h, 5, 20000);
    cam.position.set(...job.eye); cam.lookAt(...job.look);
    const out = [];
    for (const t of job.times) {
      fx.f(t); drawPreview(pv, cam); out.push(R.domElement.toDataURL('image/png'));
      for (const p of pcs) {
        const tt = t - (p.delay || 0), on = tt >= 0 && tt <= p.life;
        p.m.g.visible = on; if (!on) continue;
        const gk = Math.min(1, tt / p.grow), e = 1 - (1 - gk) * (1 - gk), s = (p.s0 + (p.s1 - p.s0) * e) / 2.1;
        const light = tt <= p.fade ? 1 : Math.max(0, 1 - (tt - p.fade) / Math.max(.01, p.life - p.fade));
        p.m.g.position.set(p.at[0] / 2.1, p.at[2] / 2.1, -p.at[1] / 2.1); p.m.g.scale.setScalar(s);
        for (const q of p.m.parts) {
          q.mesh.material.uniforms.k.value = q.base * light;
          q.mesh.material.uniforms.off.value.set(q.us ? tt / q.us : 0, q.vs ? tt / q.vs : 0);
          if (q.bb) { q.holder.updateWorldMatrix(true, false); const wq = new THREE.Quaternion(); q.holder.parent.getWorldQuaternion(wq); q.mesh.quaternion.copy(wq.invert().multiply(cam.quaternion)); }
        }
      }
      R.toneMapping = THREE.NoToneMapping; R.setRenderTarget(null); R.setClearColor(0, 1); R.clear(); cam.layers.mask = 1; R.render(mine, cam);
      out.push(R.domElement.toDataURL('image/png'));
    }
    return out;
  };
  window.preloadTex = async function () {
    const names = new Set(); for (const k in window.MV_MODELS) for (const s of window.MV_MODELS[k]) names.add(s.tex);
    await Promise.all([...names].map(n => new THREE.TextureLoader().loadAsync(window.MV_TEX + n).then(t => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.encoding = THREE.sRGBEncoding; texCache[n] = t; })));
    return names.size;
  };
  window.checkReady = true;
})();
