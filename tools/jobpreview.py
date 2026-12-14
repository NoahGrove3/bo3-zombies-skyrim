#!/usr/bin/env python3
"""A look at fxwrite jobs (build/spellmenu/<name>.job) without the game: each job's shapes drawn by three.js in headless Chromium the
way the game's effect shader draws them (additive or alpha, its colour times its scale, flipbooks stepping, textures scrolling,
falloff / rim, billboards), at two moments of the loop, on a dark ground - one contact sheet.

    python3 tools/jobpreview.py out.png name [name ...]      (three.js from /tmp/claude-0/prev/node_modules)
"""
import json, math, pathlib, re, sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / 'build' / 'spellmenu'
TEXROOT = ROOT / 'assets' / 'fx' / 'Textures'
PREV = pathlib.Path('/tmp/claude-0/prev')


def parse(job):
    shapes = []
    for line in job.read_text().splitlines():
        t = line.split()
        if not t: continue
        if t[0] == 'shape':
            o = dict(kv.split('=', 1) for kv in t[2:] if '=' in kv)
            shapes.append(dict(name=t[1], o=o, v=[], n=[], f=[]))
        elif t[0] == 'v': shapes[-1]['v'].append([float(x) for x in t[1:]])
        elif t[0] == 'n': shapes[-1]['n'].append([float(x) for x in t[1:]])
        elif t[0] == 't': shapes[-1]['f'].append([int(x) for x in t[1:]])
    return shapes


def texpng(path, cache={}):
    if path in cache: return cache[path]
    src = TEXROOT / path.replace('\\', '/')
    im = Image.open(src).convert('RGBA')
    w = 2048 if im.size[0] > 2048 else im.size[0]
    im = im.resize((w, int(im.size[1] * w / im.size[0])), Image.LANCZOS)
    out = PREV / ('tex_' + re.sub(r'\W', '_', path) + '.png')
    im.save(out)
    cache[path] = out.name
    return out.name


HTML = r"""<html><body style="margin:0;background:#151419"><script src="node_modules/three/build/three.min.js"></script><script>
const D = __DATA__;
const W = 360, H = 360;
const r = new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:true}); r.setSize(W*D.models.length, H*D.times.length); document.body.appendChild(r.domElement);
r.setClearColor(0x151419); r.autoClear = false; r.clear();
const loader = new THREE.TextureLoader(); const texs = {}; let pending = 0;
function T(p){ if(!texs[p]){ pending++; texs[p] = loader.load(p, ()=>{pending--;}); texs[p].wrapS = texs[p].wrapT = THREE.RepeatWrapping; texs[p].flipY = false;} return texs[p]; }
const VS = `attribute float a; varying vec2 vUv; varying float vA; varying vec3 vN; varying vec3 vV; uniform vec2 off;
 void main(){ vUv = uv + off; vA = a; vN = normalize(normalMatrix*normal); vec4 mv = modelViewMatrix*vec4(position,1.0); vV = normalize(-mv.xyz); gl_Position = projectionMatrix*mv; }`;
const FS = `uniform sampler2D map; uniform vec3 col; uniform float sc; uniform int mode; uniform int alpha; varying vec2 vUv; varying float vA; varying vec3 vN; varying vec3 vV;
 void main(){ vec4 t = texture2D(map, vUv); float f = 1.0; float d = abs(dot(normalize(vN), normalize(vV)));
  if(mode==1) f = d; if(mode==2) f = 1.0-d;
  if(alpha==1) gl_FragColor = vec4(t.rgb*col*sc, t.a*vA*f); else gl_FragColor = vec4(t.rgb*t.a*col*sc*vA*f, 1.0); }`;
function build(shapes, time){
  const g = new THREE.Group();
  for(const s of shapes){
    const o = s.o; const pos=[], uv=[], al=[], nrm=[];
    s.v.forEach((v,i)=>{ pos.push(v[0],v[1],v[2]); uv.push(v[3],v[4]); al.push(v.length>8?v[8]:1); const n=s.n[i]||[0,0,1]; nrm.push(n[0],n[1],n[2]); });
    const idx=[]; s.f.forEach(f=>idx.push(f[0],f[1],f[2]));
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos,3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv,2));
    geo.setAttribute('a', new THREE.Float32BufferAttribute(al,1)); geo.setAttribute('normal', new THREE.Float32BufferAttribute(nrm,3)); geo.setIndex(idx);
    let off=[0,0];
    if(o.flip){ const [c,rw]=o.flip.split('x').map(Number); const fr=Math.floor((time+(+o.phase||0))*(+o.fps||60))%(c*rw); off=[(fr%c)/c, Math.floor(fr/c)/rw]; }
    if(o.uscroll) off[0]+= time/(+o.uscroll); if(o.vscroll) off[1]+= time/(+o.vscroll);
    const c = (o.color||'1,1,1,1').split(',').map(Number); const alpha = o.blend==='alpha';
    const m = new THREE.ShaderMaterial({vertexShader:VS, fragmentShader:FS, transparent:true, depthWrite:false, side:THREE.DoubleSide,
      blending: alpha?THREE.NormalBlending:THREE.AdditiveBlending,
      uniforms:{map:{value:T(s.png)}, col:{value:new THREE.Vector3(c[0],c[1],c[2])}, sc:{value:+o.scale||1}, mode:{value:o.rim?2:(o.falloff?1:0)}, alpha:{value:alpha?1:0}, off:{value:new THREE.Vector2(off[0],off[1])}}});
    const mesh = new THREE.Mesh(geo, m);
    if(o.billboard){ const at=(o.at||'0,0,0').split(',').map(Number); mesh.userData.bb=at; }
    g.add(mesh);
  }
  return g;
}
function draw(){
  if(pending>0){ setTimeout(draw, 100); return; }
  D.models.forEach((md, mi)=>{ D.times.forEach((t, ti)=>{
    const scene = new THREE.Scene(); const g = build(md.shapes, t); g.rotation.x = -Math.PI/2; g.rotation.z = (md.spin!==undefined?md.spin:0.6); scene.add(g);
    const cam = new THREE.PerspectiveCamera(35, 1, 0.1, 500); cam.position.set(0, 4, md.dist||48); cam.lookAt(0,0,0);
    g.updateMatrixWorld(true);
    g.children.forEach(m=>{ if(m.userData.bb){ const at=new THREE.Vector3(...m.userData.bb).applyMatrix4(g.matrixWorld); m.parent.remove(m); scene.add(m); m.position.copy(at); m.quaternion.copy(cam.quaternion); } });
    r.setViewport(mi*W, (D.times.length-1-ti)*H, W, H); r.setScissor(mi*W, (D.times.length-1-ti)*H, W, H); r.setScissorTest(true); r.render(scene, cam);
  });});
  document.title='done';
}
D.models.forEach(md=>md.shapes.forEach(s=>T(s.png)));
setTimeout(draw, 300);
</script></body></html>"""


def main(out, names):
    PREV.mkdir(parents=True, exist_ok=True)
    models = []
    for nm in names:
        shapes = parse(WORK / f'{nm}.job')
        for s in shapes: s['png'] = texpng(s['o']['tex'])
        models.append(dict(name=nm, shapes=shapes, spin=float(__import__('os').environ.get('SPIN', '0.6'))))
    (PREV / 'view.html').write_text(HTML.replace('__DATA__', json.dumps(dict(models=models, times=[0.0, 0.9]))))
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--allow-file-access-from-files'])
        pg = b.new_page(viewport=dict(width=360 * len(models), height=720))
        pg.goto(f'file://{PREV}/view.html')
        pg.wait_for_function('document.title=="done"', timeout=120000)
        pg.screenshot(path=out)
        b.close()
    print(out)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
