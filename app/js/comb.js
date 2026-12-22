// The comb: a wooden hive frame whose cells are the recording. Columns are time, rows are pitch,
// honey depth is loudness, and capped cells are the sound the model took for a queen's call.
import * as T from '../vendor/three.min.js';
import { ROWS } from './rows.js';
const R = 1, DX = Math.sqrt(3) * R, DY = 1.5 * R, DEPTH = 2.1;
const hex = (r, z) => Array.from({ length: 6 }, (_, i) => { const a = Math.PI / 6 + i * Math.PI / 3; return [r * Math.cos(a), r * Math.sin(a), z]; });
function geo(quads, tris = []) {
  const p = [];
  for (const [a, b, c, d] of quads) p.push(...a, ...b, ...c, ...a, ...c, ...d);
  for (const t of tris) for (const v of t) p.push(...v);
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); g.computeVertexNormals(); return g;
}
function wallGeo() {                                                      // rim, bevel, inner walls and floor of one cell
  const o = hex(R * 1.0, 0), m = hex(R * .93, .1), n = hex(R * .84, 0), b = hex(R * .8, -DEPTH), q = [];
  for (let i = 0; i < 6; i++) { const j = (i + 1) % 6; q.push([o[i], o[j], m[j], m[i]], [m[i], m[j], n[j], n[i]], [n[i], n[j], b[j], b[i]]); }
  return geo(q, b.map((v, i) => [[0, 0, -DEPTH - .12], v, b[(i + 1) % 6]]));
}
function capGeo() {                                                       // a slightly domed wax cap
  const a = hex(R * .84, 0), b = hex(R * .62, .2), q = [], c = [0, 0, .26];
  for (let i = 0; i < 6; i++) { const j = (i + 1) % 6; q.push([a[i], a[j], b[j], b[i]]); }
  return geo(q, b.map((v, i) => [c, v, b[(i + 1) % 6]]));
}
function wood() {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 128; const g = c.getContext('2d'); let s = 7; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647;
  g.fillStyle = '#c9a273'; g.fillRect(0, 0, 1024, 128);
  for (let i = 0; i < 150; i++) {
    const y = rnd() * 128, k = rnd() * 5, f = .003 + rnd() * .004, p = rnd() * 6; g.strokeStyle = `rgba(${90 + rnd() * 40},${52 + rnd() * 25},${22 + rnd() * 12},${.06 + rnd() * .2})`; g.lineWidth = .5 + rnd() * 1.8; g.beginPath();
    for (let x = 0; x <= 1024; x += 16) g.lineTo(x, y + Math.sin(x * f + p) * k); g.stroke();
  }
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 4; return t;
}
export class Comb {
  constructor(canvas, { reduced }) {
    this.canvas = canvas; this.reduced = reduced;
    const r = this.r = new T.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'low-power' });
    r.shadowMap.enabled = true; r.shadowMap.type = T.PCFShadowMap; r.toneMapping = T.NeutralToneMapping; r.toneMappingExposure = 1.02;
    this.scene = new T.Scene(); this.cam = new T.PerspectiveCamera(24, 2, 1, 2000);
    const pm = new T.PMREMGenerator(r); this.scene.environment = pm.fromScene(new T.RoomEnvironment(), .05).texture; this.scene.environmentIntensity = .42;
    this.scene.add(new T.HemisphereLight('#ffffff', '#9fb7ae', .55));
    const k = this.key = new T.DirectionalLight('#fff1d6', 3.1); k.castShadow = true; k.shadow.mapSize.set(2048, 1024); k.shadow.bias = -.002; k.shadow.normalBias = .05; k.shadow.radius = 5; this.scene.add(k, k.target);
    this.wall = new T.Mesh(new T.PlaneGeometry(900, 500), new T.ShadowMaterial({ color: '#0d2a24', opacity: .26 })); this.wall.position.z = -9; this.wall.receiveShadow = true; this.scene.add(this.wall);
    this.waxM = new T.MeshPhysicalMaterial({ color: '#f1dca6', roughness: .55, sheen: .4, sheenColor: '#fff3cf', side: T.DoubleSide });
    this.honeyM = new T.MeshPhysicalMaterial({ color: '#ffffff', roughness: .16, clearcoat: 1, clearcoatRoughness: .12, side: T.DoubleSide });
    this.capM = new T.MeshPhysicalMaterial({ color: '#ffffff', roughness: .62, side: T.DoubleSide });
    this.woodM = new T.MeshStandardMaterial({ map: wood(), roughness: .78 });
    this.g = new T.Group(); this.scene.add(this.g); this.tilt = [0, 0]; this.aim = [0, 0]; this.cols = 0; this.dirty = true;
    this.ray = new T.Raycaster(); this.loop = this.loop.bind(this); this.visible = true;
    new IntersectionObserver(e => { this.visible = e.at(-1).isIntersecting; if (this.visible) this.kick(); }).observe(canvas);
    canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); this.lost?.(); });
    if (!reduced) addEventListener('pointermove', e => { this.aim = [(e.clientX / innerWidth - .5) * .16, (e.clientY / innerHeight - .5) * .08]; this.kick(); }, { passive: true });
  }
  build(cols) {
    this.g.clear(); this.cols = cols; const n = cols * ROWS, W = (cols - .5) * DX, H = (ROWS - 1) * DY; this.W = W; this.H = H;
    this.level = new Float32Array(n); this.cur = new Float32Array(n); this.cap = new Float32Array(n); this.curCap = new Float32Array(n); this.kind = new Uint8Array(n); this.head = -1; this.pos = [];
    const wax = new T.InstancedMesh(wallGeo(), this.waxM, n), d = new T.Object3D(), c = new T.Color(); wax.receiveShadow = wax.castShadow = true;
    this.honey = new T.InstancedMesh(geo([], hex(R * .83, 0).map((v, i, a) => [[0, 0, -.06], v, a[(i + 1) % 6]])), this.honeyM, n); this.honey.receiveShadow = true;
    this.caps = new T.InstancedMesh(capGeo(), this.capM, n); this.caps.castShadow = this.caps.receiveShadow = true;
    let s = 3; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647;
    for (let y = 0; y < ROWS; y++) for (let x = 0; x < cols; x++) {
      const i = y * cols + x, px = x * DX + (y & 1 ? DX / 2 : 0) - W / 2, py = y * DY - H / 2; this.pos.push([px, py]);
      d.position.set(px, py, 0); d.rotation.set((rnd() - .5) * .05, (rnd() - .5) * .05, 0); d.updateMatrix(); wax.setMatrixAt(i, d.matrix); wax.setColorAt(i, c.setHSL(.115 + rnd() * .015, .62, .8 + rnd() * .1));
    }
    this.g.add(wax, this.honey, this.caps); this.wax = wax;
    const bar = (w, h, z, x, y, rep) => { const m = new T.Mesh(new T.BoxGeometry(w, h, z), this.woodM); m.position.set(x, y, -DEPTH / 2 + .2); m.castShadow = m.receiveShadow = true; this.g.add(m); return m; };
    const t = 3.0, y1 = H / 2 + DY + t / 2 + .1, x1 = W / 2 + DX * .95 + t / 2;
    bar(W + 2 * DX + 2 * t + 9, t, 5.6, 0, y1); bar(W + 2 * DX + 2 * t, t * .7, 4.4, 0, -y1 + .5); const ls = bar(H + 2 * DY, t, 4.4, -x1, 0); ls.rotation.z = Math.PI / 2; const rs = bar(H + 2 * DY, t, 4.4, x1, 0); rs.rotation.z = Math.PI / 2;
    this.outer = [W + 2 * DX + 2 * t + 9, H + 2 * DY + 2 * t]; this.key.position.set(-W * .32, H * 1.5, 62); const S = this.key.shadow.camera; S.left = -W * .62; S.right = W * .62; S.top = H; S.bottom = -H; S.far = 220; S.updateProjectionMatrix();
    this.m = new T.Matrix4(); this.co = new T.Color(); this.size(); this.write(1);
  }
  size() {
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight; if (!w || !h) return; this.r.setPixelRatio(Math.min(devicePixelRatio, 2)); this.r.setSize(w, h, false); this.cam.aspect = w / h;
    const f = Math.tan(this.cam.fov * Math.PI / 360), [ow, oh] = this.outer || [100, 50]; this.dist = Math.max((ow * .53) / (f * this.cam.aspect), (oh * .56) / f) + 3; this.cam.updateProjectionMatrix(); this.kick();
  }
  /** level 0..1 per cell; cap 0..1 per cell; kind 1 toot, 2 quack */
  set(level, cap, kind) { this.level.set(level); this.cap.set(cap); this.kind.set(kind); this.kick(); }
  playhead(c) { if (c !== this.head) { this.head = c; this.kick(); } }
  kick() { this.dirty = true; if (!this.raf) this.raf = requestAnimationFrame(this.loop); }
  write(k) {
    let move = 0; const { cols, m, co } = this;
    for (let i = 0; i < this.cur.length; i++) {
      const x = i % cols, a = this.level[i] - this.cur[i], b = this.cap[i] - this.curCap[i]; this.cur[i] += a * k; this.curCap[i] += b * k; move = Math.max(move, Math.abs(a), Math.abs(b));
      const l = this.cur[i], [px, py] = this.pos[i], near = this.head < 0 ? 0 : Math.max(0, 1 - Math.abs(x + (((i / cols | 0) & 1) ? .5 : 0) - this.head) / 1.3);
      m.makeScale(1, 1, 1); m.setPosition(px, py, -DEPTH + .12 + l * (DEPTH - .35)); this.honey.setMatrixAt(i, m);
      l < .5 ? co.set('#f0cf86').lerp(MID, l * 2) : co.copy(MID).lerp(DARK, l * 2 - 1); if (near) co.lerp(LIT, near * .55); this.honey.setColorAt(i, co);
      const c = this.curCap[i]; if (c < .02) m.makeScale(0, 0, 0); else { m.makeScale(.6 + .4 * c, .6 + .4 * c, 1); m.setPosition(px, py, -.25 + c * .75 + near * .9); } this.caps.setMatrixAt(i, m); this.caps.setColorAt(i, this.kind[i] === 2 ? RED : WHITE);
    }
    for (const q of [this.honey, this.caps]) { q.instanceMatrix.needsUpdate = true; q.instanceColor.needsUpdate = true; } return move;
  }
  loop() {
    this.raf = 0; if (!this.cols || !this.visible) return; const k = this.reduced ? 1 : .2, mv = this.write(k), dx = this.aim[0] - this.tilt[0], dy = this.aim[1] - this.tilt[1]; this.tilt[0] += dx * .08; this.tilt[1] += dy * .08;
    const yaw = -.075 + this.tilt[0], p = .1 - this.tilt[1], D = this.dist; this.cam.position.set(Math.sin(yaw) * D, Math.sin(p) * D, Math.cos(yaw) * Math.cos(p) * D); this.cam.lookAt(-.6, 0, -1); this.r.render(this.scene, this.cam);
    if (mv > .004 || Math.abs(dx) + Math.abs(dy) > .002) this.kick();
  }
  pick(e) {
    const b = this.canvas.getBoundingClientRect(); this.ray.setFromCamera(new T.Vector2((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2), this.cam);
    const h = this.ray.intersectObject(this.wax)[0] || this.ray.intersectObject(this.honey)[0] || this.ray.intersectObject(this.caps)[0]; return h ? { col: h.instanceId % this.cols, row: h.instanceId / this.cols | 0 } : null;
  }
}
const MID = new T.Color('#d17a17'), DARK = new T.Color('#5a1a08'), LIT = new T.Color('#fff0c4'), WHITE = new T.Color('#fbfaf4'), RED = new T.Color('#a3281a');
