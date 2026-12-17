/* 스와이 3D 도서관 (lab/library.html 에서 불러 씀)
   정문 → 사서 데스크 → 인기 대출 게시판 → 서가. 스크롤 위치가 카메라 위치를 정한다. */
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const H = document.documentElement;
const cv = document.getElementById('l3-cv');
const loadEl = document.getElementById('l3-load');
const sayEl = document.getElementById('l3-say');
let DATA = {}; try { DATA = JSON.parse(document.getElementById('l3-data').textContent || '{}'); } catch (e) {}
const COARSE = matchMedia('(pointer: coarse)').matches;
const rmq = matchMedia('(prefers-reduced-motion: reduce)');
const still = () => rmq.matches || H.classList.contains('still');
const fail = e => { H.classList.add('l3-nogl'); console.error(e); };
window.__l3boot = true; // 3D 파일은 다 받았음 (준비가 오래 걸려도 카드만 보기로 바꾸지 않음)

try { await main(); } catch (e) { fail(e); }

async function main() {
const R = new THREE.WebGLRenderer({ canvas: cv, antialias: true, powerPreference: 'high-performance' });
R.setPixelRatio(Math.min(devicePixelRatio, COARSE ? 1.5 : 2));
R.toneMapping = THREE.ACESFilmicToneMapping;
R.toneMappingExposure = 1.05;
R.shadowMap.enabled = true;
R.shadowMap.type = THREE.PCFSoftShadowMap;
R.shadowMap.autoUpdate = false;
await Promise.race([document.fonts ? document.fonts.ready : Promise.resolve(), new Promise(r => setTimeout(r, 1500))]);

const scene = new THREE.Scene();
const FOG_OUT = new THREE.Color('#b9e2a6'), FOG_IN = new THREE.Color('#2a1a10');
scene.fog = new THREE.Fog(FOG_OUT.clone(), 25, 90);
scene.background = FOG_OUT.clone();
const pm = new THREE.PMREMGenerator(R);
scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.35;
const cam = new THREE.PerspectiveCamera(40, 1, 0.1, 200);

let sd = 7; const rnd = () => ((sd = (sd * 16807) % 2147483647) - 1) / 2147483646;
const M = (c, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.82, metalness: 0, ...o });
const glow = (c, i = 2) => new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: i, roughness: 0.6 });
const add = (parent, mesh, x = 0, y = 0, z = 0, shadow = true) => { mesh.position.set(x, y, z); if (shadow) { mesh.castShadow = true; mesh.receiveShadow = true; } parent.add(mesh); return mesh; };
const RB = (w, h, d, r = 0.03) => new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2.2, h / 2.2, d / 2.2));
const FONT = '"Pretendard","Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';
const onWall = (a, r, y = 0) => new THREE.Vector3(Math.sin(a) * r, y, -Math.cos(a) * r);
const deg = d => d * Math.PI / 180;

/* ---------- 인스턴스(책·잎·돌을 한 번에 그림) ---------- */
const D = new THREE.Object3D();
class Inst {
  constructor(geo, mat, shadow = true) { this.geo = geo; this.mat = mat; this.l = []; this.shadow = shadow; }
  put(parent, x, y, z, sx, sy, sz, rx = 0, ry = 0, rz = 0, color) {
    D.position.set(x, y, z); D.rotation.set(rx, ry, rz); D.scale.set(sx, sy, sz); D.updateMatrix();
    const m = parent ? new THREE.Matrix4().multiplyMatrices(parent.matrixWorld, D.matrix) : D.matrix.clone();
    this.l.push([m, color ? new THREE.Color(color) : null]);
  }
  build() {
    const im = new THREE.InstancedMesh(this.geo, this.mat, this.l.length);
    this.l.forEach(([m, c], i) => { im.setMatrixAt(i, m); if (c) im.setColorAt(i, c); });
    im.castShadow = this.shadow; im.receiveShadow = true; scene.add(im); this.im = im; return im;
  }
}
const BOOKS = new Inst(new RoundedBoxGeometry(1, 1, 1, 2, 0.08), M('#ffffff', { roughness: 0.7 }));
const LEAVES = new Inst(new THREE.SphereGeometry(1, 8, 6), M('#ffffff', { roughness: 0.75 }));
const STONES = new Inst(new THREE.CylinderGeometry(1, 1, 1, 14), M('#ffffff', { roughness: 0.9 }), false);
const POSTS = new Inst(new THREE.CylinderGeometry(1, 1, 1, 8), M('#b07a48', { roughness: 0.8 }));
const LEAFC = ['#4f9a3e', '#6cb04a', '#8fd65a', '#3f7f36'];
const leaf = (parent, x, y, z, s = 0.1) => LEAVES.put(parent, x, y, z, s * (1.1 + rnd() * 0.5), s * 0.42, s * 0.75, rnd() * 3, rnd() * 3, rnd() * 3, LEAFC[rnd() * 4 | 0]);

/* ---------- 캔버스 텍스처 ---------- */
function canvasTex(w, h, draw, repeat) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d'); draw(g, w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...repeat); }
  return t;
}
const grain = (g, s, base, n, dark, light) => {
  g.fillStyle = base; g.fillRect(0, 0, s, s);
  for (let i = 0; i < n; i++) { const x = rnd() * s; g.strokeStyle = rnd() < 0.5 ? dark : light; g.lineWidth = 1 + rnd() * 4;
    g.beginPath(); g.moveTo(x, 0); for (let y = 0; y <= s; y += 32) g.lineTo(x + Math.sin(y * 0.02 + i) * 8, y); g.stroke(); }
};
const woodTex = canvasTex(512, 512, (g, s) => { grain(g, s, '#8a5a36', 90, 'rgba(60,32,16,.28)', 'rgba(190,130,80,.18)');
  for (let i = 0; i < 14; i++) { g.strokeStyle = 'rgba(50,26,12,.35)'; g.lineWidth = 2; g.beginPath(); g.ellipse(rnd() * s, rnd() * s, 6 + rnd() * 6, 14 + rnd() * 12, 0, 0, Math.PI * 2); g.stroke(); } }, [6, 2]);
const barkTex = canvasTex(512, 512, (g, s) => { grain(g, s, '#5e3c22', 140, 'rgba(30,16,6,.45)', 'rgba(150,100,60,.25)');
  for (let i = 0; i < 40; i++) { g.fillStyle = rnd() < 0.5 ? 'rgba(90,150,60,.55)' : 'rgba(120,180,80,.45)'; g.beginPath(); g.ellipse(rnd() * s, rnd() * s, 10 + rnd() * 30, 6 + rnd() * 14, rnd() * 3, 0, Math.PI * 2); g.fill(); } }, [8, 3]);
const floorTex = canvasTex(512, 512, (g, s) => {
  g.fillStyle = '#6b4428'; g.fillRect(0, 0, s, s);
  for (let r = 0; r < 8; r++) { const y = r * s / 8; g.fillStyle = r % 2 ? '#734a2c' : '#654026'; g.fillRect(0, y, s, s / 8);
    g.fillStyle = 'rgba(40,22,10,.6)'; g.fillRect(0, y, s, 3); let x = (r * 97) % 160; while (x < s) { g.fillRect(x, y, 3, s / 8); x += 140 + rnd() * 120; } }
}, [5, 5]);
const grassTex = canvasTex(512, 512, (g, s) => {
  g.fillStyle = '#6aae4c'; g.fillRect(0, 0, s, s);
  for (let i = 0; i < 2600; i++) { const x = rnd() * s, y = rnd() * s; g.strokeStyle = ['#5a9a40', '#7cc05a', '#8fd065', '#4f8a38'][i % 4]; g.lineWidth = 2;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + rnd() * 4 - 2, y - 6 - rnd() * 8); g.stroke(); }
  for (let i = 0; i < 40; i++) { g.fillStyle = ['#fff6c8', '#ffd0e4', '#e8e4ff'][i % 3]; g.beginPath(); g.arc(rnd() * s, rnd() * s, 3, 0, Math.PI * 2); g.fill(); }
}, [26, 26]);
const skyTex = canvasTex(64, 512, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#e6fbef'); gr.addColorStop(0.45, '#cdeec0'); gr.addColorStop(0.55, '#b9e2a6'); gr.addColorStop(1, '#8cc477'); g.fillStyle = gr; g.fillRect(0, 0, w, h); });
const forestTex = canvasTex(512, 512, (g, s) => {
  const gr = g.createLinearGradient(0, 0, 0, s); gr.addColorStop(0, '#f2fde3'); gr.addColorStop(0.55, '#c6f0b4'); gr.addColorStop(1, '#8fd89a'); g.fillStyle = gr; g.fillRect(0, 0, s, s);
  const sun = g.createRadialGradient(360, 110, 0, 360, 110, 200); sun.addColorStop(0, 'rgba(255,255,220,.95)'); sun.addColorStop(1, 'rgba(255,255,220,0)'); g.fillStyle = sun; g.fillRect(0, 0, s, s);
  g.fillStyle = 'rgba(120,190,120,.45)'; for (let i = 0; i < 6; i++) g.fillRect(30 + i * 85 + rnd() * 20, 0, 22 + rnd() * 18, s);
  const trunk = (x, w, c) => { g.fillStyle = c; g.beginPath(); g.moveTo(x, s); g.bezierCurveTo(x - 20, s * 0.6, x + 25, s * 0.35, x - 5, 0); g.lineTo(x + w - 5, 0); g.bezierCurveTo(x + w + 25, s * 0.35, x + w - 20, s * 0.6, x + w, s); g.fill();
    g.strokeStyle = '#2c6a33'; g.lineWidth = 9; g.beginPath(); for (let y = s; y > 0; y -= 8) g.lineTo(x + w / 2 + Math.sin(y * 0.04) * w * 0.55, y); g.stroke(); };
  trunk(70, 70, '#3f8f46'); trunk(372, 80, '#46994a');
  for (let i = 0; i < 26; i++) { g.fillStyle = i % 2 ? '#7fcf5a' : '#a6e46a'; g.beginPath(); g.arc(rnd() * s, rnd() * 120, 30 + rnd() * 40, 0, Math.PI * 2); g.fill(); }
  g.strokeStyle = '#6b4226'; g.lineWidth = 4; g.beginPath(); g.moveTo(130, 330); g.quadraticCurveTo(256, 380, 380, 336); g.stroke();
  for (let i = 0; i < 16; i++) { const t = (i + 0.5) / 16, x = 130 + t * 250, y = 345 + Math.sin(t * Math.PI) * 32; g.fillStyle = '#b07a48'; g.fillRect(x - 6, y - 6, 12, 14); }
  g.save(); g.translate(250, 250); g.fillStyle = '#f0d79c'; g.beginPath(); g.roundRect(-40, -10, 80, 70, 14); g.fill();
  g.fillStyle = '#7a4a2a'; g.beginPath(); g.roundRect(-12, 18, 24, 42, 12); g.fill();
  g.fillStyle = '#d0702e'; g.beginPath(); g.moveTo(-64, 0); g.quadraticCurveTo(0, -110, 64, 0); g.quadraticCurveTo(0, -14, -64, 0); g.fill();
  g.fillStyle = '#ffe9c4'; [[-20, -36, 8], [18, -24, 6], [2, -58, 5]].forEach(([x, y, r]) => { g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill(); }); g.restore();
});
const runeTex = kind => canvasTex(512, 512, (g, s) => {
  g.translate(s / 2, s / 2); g.strokeStyle = '#fff'; g.lineCap = 'round';
  if (kind === 0) { g.lineWidth = 6; g.beginPath(); g.arc(0, 0, 236, 0, Math.PI * 2); g.stroke(); g.lineWidth = 3; g.beginPath(); g.arc(0, 0, 200, 0, Math.PI * 2); g.stroke();
    for (let i = 0; i < 48; i++) { g.save(); g.rotate(i / 48 * Math.PI * 2); if (i % 4 === 0) { g.beginPath(); g.arc(218, 0, 7, 0, Math.PI * 2); g.stroke(); } else { g.beginPath(); g.moveTo(208, -4 + (i % 3) * 3); g.lineTo(228, 4 - (i % 2) * 6); g.stroke(); } g.restore(); } }
  else { g.lineWidth = 4; g.beginPath(); g.arc(0, 0, 170, 0, Math.PI * 2); g.stroke();
    for (const off of [0, Math.PI / 3]) { g.beginPath(); for (let i = 0; i <= 3; i++) { const a = off + i / 3 * Math.PI * 2 - Math.PI / 2; i ? g.lineTo(Math.cos(a) * 170, Math.sin(a) * 170) : g.moveTo(Math.cos(a) * 170, Math.sin(a) * 170); } g.stroke(); }
    g.lineWidth = 3; g.beginPath(); g.arc(0, 0, 70, 0, Math.PI * 2); g.stroke(); }
});
const dotTex = canvasTex(64, 64, (g, s) => { const r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.3, 'rgba(255,255,255,.6)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, s, s); });
function signTex(text, sub) {
  return canvasTex(1024, 256, (g, w, h) => {
    grain(g, 1024, '#7a4a2a', 40, 'rgba(40,20,8,.35)', 'rgba(190,130,80,.2)');
    g.strokeStyle = '#3a2416'; g.lineWidth = 10; g.strokeRect(5, 5, w - 10, h - 10);
    g.textAlign = 'center'; g.textBaseline = 'middle';
    g.shadowColor = '#c6ff3d'; g.shadowBlur = 24; g.fillStyle = '#e9ff9a'; g.font = '800 ' + (sub ? 104 : 120) + 'px ' + FONT;
    g.fillText(text, w / 2, sub ? h * 0.42 : h / 2);
    if (sub) { g.shadowBlur = 0; g.fillStyle = '#f3e3c3'; let fs = 40; g.font = '700 40px ' + FONT; while (g.measureText(sub).width > w - 70 && fs > 22) { fs -= 2; g.font = '700 ' + fs + 'px ' + FONT; } g.fillText(sub, w / 2, h * 0.8); }
  });
}
const PINS = ['#FF5D8F', '#5FD4FF', '#FFD36B', '#C6FF3D', '#8B7CFF'];
const NOTE = ['#fff3a6', '#c9f3ff', '#ffd6e6', '#e3ffb8', '#e6e0ff'];
const corkTex = canvasTex(1024, 680, (g, w, h) => {
  g.fillStyle = '#c48a52'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 4000; i++) { g.fillStyle = rnd() < 0.5 ? 'rgba(90,50,20,.35)' : 'rgba(240,200,150,.3)'; g.fillRect(rnd() * w, rnd() * h, 3, 3); }
  const items = (DATA.gh && DATA.gh.length) ? DATA.gh.slice(0, 5) : [{ n: '오늘은/조용함', v: '' }];
  const pos = [[180, 175], [500, 160], [830, 185], [330, 480], [690, 490]];
  items.forEach((it, k) => {
    const [cx, cy] = pos[k]; g.save(); g.translate(cx, cy); g.rotate((rnd() - 0.5) * 0.16);
    g.shadowColor = 'rgba(0,0,0,.35)'; g.shadowBlur = 14; g.shadowOffsetY = 6; g.fillStyle = NOTE[k % 5]; g.fillRect(-140, -115, 280, 230); g.shadowColor = 'transparent';
    g.fillStyle = PINS[k % 5]; g.beginPath(); g.arc(0, -100, 14, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#1a1424'; g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    g.font = '900 64px ' + FONT; g.fillText(String(k + 1), -118, -30);
    const parts = String(it.n).split('/'); const repo = parts.pop(), owner = parts.join('/');
    g.font = '600 26px ' + FONT; g.fillStyle = '#5a5066'; g.fillText(owner.slice(0, 18), -118, 20);
    let fs = 40; g.font = '800 ' + fs + 'px ' + FONT; while (g.measureText(repo).width > 240 && fs > 20) { fs -= 2; g.font = '800 ' + fs + 'px ' + FONT; }
    g.fillStyle = '#1a1424'; g.fillText(repo, -118, 64);
    if (it.v) { g.font = '700 28px ' + FONT; g.fillStyle = '#7a5a10'; g.fillText('★ ' + it.v, -118, 102); }
    g.restore();
  });
});

/* ================= 바깥: 거대 나무 + 정문 ================= */
const sky = new THREE.Mesh(new THREE.SphereGeometry(150, 32, 16), new THREE.MeshBasicMaterial({ map: skyTex, side: THREE.BackSide, fog: false }));
scene.add(sky);
const ground = new THREE.Mesh(new THREE.CircleGeometry(140, 64), M('#ffffff', { map: grassTex, roughness: 0.95 }));
ground.rotation.x = -Math.PI / 2; ground.position.y = -0.02; ground.receiveShadow = true; scene.add(ground);
const RW = 8, RT = 8.5, GAP = 0.17, WD = RT * Math.sin(GAP), YS = 3.95 - WD, ZF = RT * Math.cos(GAP);
const barkMat = M('#ffffff', { map: barkTex, roughness: 0.95 });
const trunk = new THREE.Mesh(new THREE.CylinderGeometry(RT, RT, 34, 96, 1, true, GAP, Math.PI * 2 - 2 * GAP), barkMat);
trunk.position.y = 17; trunk.receiveShadow = true; scene.add(trunk);
const lintel = new THREE.Mesh(new THREE.CylinderGeometry(RT, RT, 30, 10, 1, true, -GAP, 2 * GAP), barkMat);
lintel.position.y = 3.9 + 15; scene.add(lintel);
{ // 문 둘레 면(아치 구멍)
  const s = new THREE.Shape(); s.moveTo(-1.9, 0); s.lineTo(1.9, 0); s.lineTo(1.9, 4.15); s.lineTo(-1.9, 4.15); s.closePath();
  const hole = new THREE.Path(); hole.moveTo(-WD, 0); hole.lineTo(WD, 0); hole.lineTo(WD, YS); hole.absarc(0, YS, WD, 0, Math.PI, false); hole.lineTo(-WD, 0); s.holes.push(hole);
  add(scene, new THREE.Mesh(new THREE.ShapeGeometry(s, 24), M('#6a4428', { map: barkTex })), 0, 0, ZF + 0.01, false);
  const trim = M('#b07a48', { map: woodTex });
  add(scene, new THREE.Mesh(RB(0.3, YS, 0.36, 0.06), trim), -WD - 0.08, YS / 2, ZF + 0.12);
  add(scene, new THREE.Mesh(RB(0.3, YS, 0.36, 0.06), trim), WD + 0.08, YS / 2, ZF + 0.12);
  add(scene, new THREE.Mesh(new THREE.TorusGeometry(WD + 0.08, 0.16, 12, 40, Math.PI), trim), 0, YS, ZF + 0.12);
  add(scene, new THREE.Mesh(RB(3.4, 0.14, 1.4, 0.05), M('#8a8070')), 0, 0.03, ZF + 0.55, false);
  add(scene, new THREE.Mesh(RB(2.2, 0.03, 0.9, 0.02), M('#5a3fd1')), 0, 0.11, ZF + 0.95, false);
}
// 문짝 두 개 (스크롤하면 안쪽으로 열림)
function doorLeaf(side) {
  const s = new THREE.Shape();
  if (side < 0) { s.moveTo(0, 0); s.lineTo(WD, 0); s.lineTo(WD, YS + WD); s.absarc(WD, YS, WD, Math.PI / 2, Math.PI, false); s.lineTo(0, 0); }
  else { s.moveTo(0, 0); s.lineTo(0, YS); s.absarc(-WD, YS, WD, 0, Math.PI / 2, false); s.lineTo(-WD, 0); s.lineTo(0, 0); }
  const g = new THREE.Group(); g.position.set(side * WD, 0, ZF - 0.08); scene.add(g);
  const geo = new THREE.ExtrudeGeometry(s, { depth: 0.12, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 2, curveSegments: 20 });
  geo.translate(0, 0, -0.06);
  add(g, new THREE.Mesh(geo, M('#9a6438', { map: woodTex })), 0, 0, 0);
  const cx = -side * WD * 0.5;
  for (let i = 1; i < 4; i++) add(g, new THREE.Mesh(RB(0.03, YS * 0.95, 0.02, 0.01), M('#5a3820')), -side * WD * i / 4, YS * 0.5, 0.08, false);
  add(g, new THREE.Mesh(new THREE.CircleGeometry(0.26, 24), new THREE.MeshStandardMaterial({ color: '#ffe3a0', emissive: '#ffb84a', emissiveIntensity: 1.4 })), cx, YS + 0.2, 0.09, false);
  add(g, new THREE.Mesh(new THREE.TorusGeometry(0.27, 0.04, 8, 24), M('#5a3820')), cx, YS + 0.2, 0.09, false);
  add(g, new THREE.Mesh(new THREE.SphereGeometry(0.07, 16, 12), glow('#c6ff3d', 1.6)), -side * (WD - 0.25), 1.6, 0.12, false);
  return g;
}
const leafL = doorLeaf(-1), leafR = doorLeaf(1);
// 간판
{ const g = new THREE.Group(); g.position.set(0, 4.85, ZF + 0.25); g.rotation.z = -0.03; scene.add(g); g.updateMatrixWorld(true);
  add(g, new THREE.Mesh(RB(3.9, 0.95, 0.16, 0.06), M('#5a3820', { map: woodTex })), 0, 0, 0);
  const t = signTex('SwAI 도서관', DATA.sign3d || '고양이 사서 상주 · 24시 운영');
  add(g, new THREE.Mesh(new THREE.PlaneGeometry(3.7, 0.86), new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: '#ffffff', emissiveIntensity: 0.55, roughness: 0.8 })), 0, 0, 0.085, false);
  for (let i = 0; i < 18; i++) leaf(g, -1.95 + rnd() * 0.5 + (i % 2) * 3.4, -0.4 + rnd() * 0.9, 0.12, 0.13);
}
// 문 옆 등불 기둥
[-1, 1].forEach(s => {
  add(scene, new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.08, 2.4, 10), M('#3a2416')), s * 2.5, 1.2, ZF + 0.9);
  add(scene, new THREE.Mesh(RB(0.34, 0.44, 0.34, 0.06), new THREE.MeshStandardMaterial({ color: '#ffdf8a', emissive: '#ffc04a', emissiveIntensity: 2.6 })), s * 2.5, 2.62, ZF + 0.9, false);
  add(scene, new THREE.Mesh(new THREE.ConeGeometry(0.28, 0.2, 6), M('#3a2416')), s * 2.5, 2.95, ZF + 0.9);
});
const doorL = new THREE.PointLight('#ffc46a', 9, 9, 1.6); doorL.position.set(0, 2.8, ZF + 1.6); scene.add(doorL);
// 뿌리·이끼·덩굴
for (let i = 0; i < 12; i++) {
  const a = deg(30 + i * 27); if (Math.abs(Math.sin(a / 2)) < 0.25) continue;
  const p = new THREE.Vector3(Math.sin(a) * (RT + 0.5), 0.25, Math.cos(a) * (RT + 0.5));
  const r = add(scene, new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), barkMat), p.x, p.y, p.z); r.scale.set(0.9, 0.7, 2.4); r.rotation.y = a;
}
for (let i = 0; i < 260; i++) { const a = deg(25 + rnd() * 310), y = rnd() < 0.5 ? rnd() * 1.4 : 5.5 + rnd() * 10; leaf(null, Math.sin(a) * (RT + 0.08), y, Math.cos(a) * (RT + 0.08), 0.16 + rnd() * 0.1); }
function helix(r0, a0, a1, y0, y1, w, n = 80) {
  const pts = []; for (let i = 0; i <= n; i++) { const t = i / n, a = a0 + (a1 - a0) * t; pts.push(new THREE.Vector3(Math.sin(a) * r0, y0 + (y1 - y0) * t, Math.cos(a) * r0)); }
  const c = new THREE.CatmullRomCurve3(pts); add(scene, new THREE.Mesh(new THREE.TubeGeometry(c, n * 2, w, 8), M('#3f7f36')), 0, 0, 0);
  for (let i = 0; i < n / 2; i++) { const p = c.getPoint(rnd()); leaf(null, p.x, p.y, p.z, 0.2); }
}
helix(RT + 0.12, deg(-70), deg(-25), 0.2, 9, 0.09);
helix(RT + 0.12, deg(70), deg(28), 0.2, 11, 0.1);
helix(RT + 0.12, deg(-40), deg(40), 6.5, 12, 0.07);
// 디딤돌 길
for (let i = 0; i < 10; i++) STONES.put(null, (i % 2 ? 0.45 : -0.4) + rnd() * 0.2, 0.0, ZF + 2 + i * 1.25, 0.55 + rnd() * 0.15, 0.08, 0.42, 0, rnd() * 3, 0, '#c9bba3');
// 풀·꽃
for (let i = 0; i < 520; i++) { const a = rnd() * Math.PI * 2, r = RT + 0.6 + rnd() * 18; const x = Math.sin(a) * r, z = Math.cos(a) * r; if (Math.abs(x) < 1.3 && z > RT) continue; leaf(null, x, 0.04, z, 0.18 + rnd() * 0.12); }
// 먼 숲 나무
const farMat = M('#5a7a40', { map: barkTex, roughness: 0.95 });
const farTrees = [];
[[60, 22, 2.2], [95, 30, 3], [130, 26, 2.6], [165, 34, 3.4], [200, 28, 2.8], [235, 31, 3.1], [270, 24, 2.4], [300, 20, 1.8], [40, 34, 2.8], [320, 33, 2.6]].forEach(([b, r, w], i) => {
  const x = Math.sin(deg(b)) * r, z = Math.cos(deg(b)) * r; farTrees.push([x, z, w]);
  add(scene, new THREE.Mesh(new THREE.CylinderGeometry(w * 0.85, w * 1.1, 60, 24, 1, true), farMat), x, 30, z, false);
  for (let k = 0; k < 6; k++) { const c = add(scene, new THREE.Mesh(new THREE.SphereGeometry(w * 2.2, 16, 12), M(LEAFC[(i + k) % 4], { roughness: 0.9 })), x + (rnd() - 0.5) * w * 3, 16 + rnd() * 10, z + (rnd() - 0.5) * w * 3, false); c.scale.y = 0.7; }
  const pts = []; for (let k = 0; k <= 40; k++) { const t = k / 40, a = t * 9; pts.push(new THREE.Vector3(x + Math.sin(a) * w * 1.05, t * 16, z + Math.cos(a) * w * 1.05)); }
  add(scene, new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 160, 0.14, 6), M('#3f7f36')), 0, 0, 0, false);
});
{ // 밧줄 다리 (먼 나무 둘 사이)
  const [ax, az] = farTrees[7], [bx, bz] = farTrees[8]; const A = new THREE.Vector3(ax, 8, az), B = new THREE.Vector3(bx, 8, bz);
  const mid = A.clone().add(B).multiplyScalar(0.5); mid.y -= 2;
  const c = new THREE.QuadraticBezierCurve3(A, mid, B);
  [-0.6, 0.6].forEach(o => add(scene, new THREE.Mesh(new THREE.TubeGeometry(c, 40, 0.05, 6), M('#8a6a40')), 0, 1.1 + o * 0, o, false));
  for (let i = 1; i < 40; i++) { const p = c.getPoint(i / 40); STONES.put(null, p.x, p.y, p.z, 0.5, 0.06, 0.28, 0, Math.atan2(B.x - A.x, B.z - A.z), 0, '#b07a48'); }
}
{ // 버섯 지붕 나무집 (먼 나무 하나에)
  const [x, z, w] = farTrees[2]; const g = new THREE.Group(); g.position.set(x - w * 1.6, 7, z + w * 0.4); scene.add(g);
  add(g, new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.3, 2, 20), M('#f0d79c')), 0, 0, 0, false);
  add(g, new THREE.Mesh(RB(0.5, 0.9, 0.1, 0.05), M('#7a4a2a')), 0, -0.4, 1.25, false);
  const cap = add(g, new THREE.Mesh(new THREE.SphereGeometry(1.9, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), M('#d0702e')), 0, 0.9, 0, false); cap.scale.y = 0.8;
  add(g, new THREE.Mesh(RB(2.8, 0.15, 2.8, 0.05), M('#8a5a34')), 0, -1.1, 0, false);
}

/* ================= 안: 나무 속 서재 ================= */
const wallGeo = new THREE.CylinderGeometry(RW, RW, 12.5, 96, 24, true);
{ const p = wallGeo.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), a = Math.atan2(z, x);
  const r = RW + Math.sin(a * 7 + y * 0.6) * 0.14 + Math.sin(a * 17 - y * 1.1) * 0.05; p.setX(i, Math.cos(a) * r); p.setZ(i, Math.sin(a) * r); } wallGeo.computeVertexNormals(); }
add(scene, new THREE.Mesh(wallGeo, M('#a06b40', { side: THREE.BackSide, map: woodTex })), 0, 6.25, 0, false).receiveShadow = true;
const floor = new THREE.Mesh(new THREE.CircleGeometry(RW + 0.2, 96), M('#9a6a44', { map: floorTex })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
add(scene, new THREE.Mesh(new THREE.CircleGeometry(RW + 0.2, 64), M('#3a2416', { side: THREE.BackSide })), 0, 12.4, 0, false).rotation.x = -Math.PI / 2;
// 둥근 창 (뒤쪽 높이)
{ const win = new THREE.Group(); win.position.set(0, 6.0, -RW + 0.35); scene.add(win);
  win.add(new THREE.Mesh(new THREE.CircleGeometry(1.85, 64), new THREE.MeshBasicMaterial({ map: forestTex })));
  add(win, new THREE.Mesh(new THREE.TorusGeometry(1.9, 0.2, 20, 64), M('#b07a48')), 0, 0, 0.05);
  add(win, new THREE.Mesh(new THREE.TorusGeometry(2.12, 0.08, 12, 64), M('#6b4428')), 0, 0, 0.02);
  for (let i = 0; i < 40; i++) { const a = Math.PI * (0.02 + rnd() * 0.96); win.updateMatrixWorld(true); leaf(win, Math.cos(a) * 2.05, Math.sin(a) * 2.05, 0.2, 0.16); }
  const sl = new THREE.SpotLight('#dcffc0', 60, 18, 0.7, 0.8, 1.5); sl.position.set(0, 6, -RW + 0.6); sl.target.position.set(0, 0.6, 0.6); scene.add(sl, sl.target); }
// 2층 발코니 (뒤쪽 창 앞은 비움)
const BAL = 5.0, BIN = 6.3, OPEN = 0.62;
{ const wood = M('#b07a48', { map: woodTex, side: THREE.DoubleSide });
  const ring = new THREE.Mesh(new THREE.RingGeometry(BIN, RW + 0.1, 96, 1, Math.PI / 2 + OPEN, Math.PI * 2 - 2 * OPEN), wood); ring.rotation.x = -Math.PI / 2; ring.position.y = BAL; ring.receiveShadow = true; ring.castShadow = true; scene.add(ring);
  const edge = new THREE.Mesh(new THREE.CylinderGeometry(BIN, BIN, 0.32, 96, 1, true, Math.PI + OPEN, Math.PI * 2 - 2 * OPEN), M('#8a5530', { map: woodTex, side: THREE.DoubleSide }));
  edge.position.y = BAL - 0.16; scene.add(edge);
  const rail = new THREE.Mesh(new THREE.TorusGeometry(BIN + 0.05, 0.06, 8, 120, Math.PI * 2 - 2 * OPEN), M('#c08a52'));
  rail.rotation.set(-Math.PI / 2, 0, Math.PI / 2 + OPEN); rail.position.y = BAL + 0.85; rail.castShadow = true; scene.add(rail);
  for (let d = 0; d < 360; d += 7) { const a = deg(d); if (Math.abs(Math.atan2(Math.sin(a), Math.cos(a))) < OPEN) continue; const p = onWall(a, BIN + 0.05); POSTS.put(null, p.x, BAL + 0.42, p.z, 0.035, 0.85, 0.035); } }
// 책장
const BOOKC = ['#7b5cff', '#5a3fd1', '#ff6fae', '#c8487a', '#4cc3ff', '#2a7fc0', '#3ddc97', '#219a6c', '#ffcf4a', '#d4932a', '#efe4c8', '#b04a3a'];
let potions = 0;
function bookcase(a, r, y0, w, h, rows, opt = {}) {
  const g = new THREE.Group(); const p = onWall(a, r, y0); g.position.copy(p); g.rotation.y = -a; scene.add(g); g.updateMatrixWorld(true);
  const wood = M('#b07a48', { map: woodTex }), dark = M('#3a2416');
  add(g, new THREE.Mesh(RB(w, h, 0.08), dark), 0, h / 2, -0.24);
  add(g, new THREE.Mesh(RB(0.14, h + 0.1, 0.56, 0.05), wood), -w / 2, h / 2 + 0.05, 0);
  add(g, new THREE.Mesh(RB(0.14, h + 0.1, 0.56, 0.05), wood), w / 2, h / 2 + 0.05, 0);
  add(g, new THREE.Mesh(RB(w + 0.26, 0.16, 0.66, 0.06), wood), 0, h + 0.1, 0.02);
  const step = (h - 0.12) / rows;
  for (let i = 0; i < rows; i++) {
    const y = 0.06 + i * step; add(g, new THREE.Mesh(RB(w - 0.1, 0.09, 0.54, 0.03), wood), 0, y, 0);
    const hh = step - 0.14; let bx = -w / 2 + 0.1;
    while (bx < w / 2 - 0.1) {
      if (rnd() < 0.07) { bx += 0.06 + rnd() * 0.08; continue; }
      if (opt.potions !== false && potions < 26 && rnd() < 0.06) { potions++; const c = ['#3ddc97', '#ff6fae', '#4cc3ff', '#c6ff3d'][rnd() * 4 | 0];
        add(g, new THREE.Mesh(new THREE.SphereGeometry(0.1, 16, 12), glow(c, 0.9)), bx + 0.1, y + 0.15, 0.02, false);
        add(g, new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.04, 0.1, 10), M('#efe4c8')), bx + 0.1, y + 0.3, 0.02, false); bx += 0.24; continue; }
      const bw = 0.07 + rnd() * 0.08, bh = hh * (0.62 + rnd() * 0.34), bd = 0.32 + rnd() * 0.08; if (bx + bw > w / 2 - 0.08) break;
      const lean = rnd() < 0.05 ? -0.2 : 0;
      let col = BOOKC[rnd() * BOOKC.length | 0]; if (opt.lime && rnd() < opt.lime) col = '#c6ff3d';
      BOOKS.put(g, bx + bw / 2 + (lean ? 0.05 : 0), y + 0.045 + bh / 2, 0.02, bw, bh, bd, 0, 0, lean, col);
      bx += bw + 0.008 + (lean ? 0.06 : 0);
    }
    for (let k = 0; k < 3; k++) leaf(g, -w / 2 + 0.2 + rnd() * (w - 0.4), y + 0.06, 0.25, 0.12);
  }
  return g;
}
bookcase(0, 7.35, 0, 2.6, 3.7, 4);
[-38, 38, -62, 62].forEach(d => bookcase(deg(d), 7.3, 0, 2.3, 3.8, 4));
for (let d = 50; d <= 310; d += 26) bookcase(deg(d), 7.6, BAL, 2.0, 2.5, 2, { potions: false });
const stacks = bookcase(deg(95), 7.3, 0, 3.6, 3.9, 5, { lime: 0.12 });
{ const t = signTex('📚 서가 · 지난 호', '휠 굴리면 책장 넘어감'); const g = new THREE.Group(); const p = onWall(deg(95), 7.2, 4.5); g.position.copy(p); g.rotation.y = -deg(95); scene.add(g);
  add(g, new THREE.Mesh(RB(3.0, 0.75, 0.12, 0.05), M('#5a3820', { map: woodTex })), 0, 0, 0);
  add(g, new THREE.Mesh(new THREE.PlaneGeometry(2.86, 0.68), new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: '#ffffff', emissiveIntensity: 0.5 })), 0, 0, 0.07, false); }
// 사다리
{ const g = new THREE.Group(); const p = onWall(deg(-128), 6.9); g.position.copy(p); g.rotation.y = deg(128); g.rotation.x = 0; scene.add(g);
  const tilt = 0.22; const lad = new THREE.Group(); lad.rotation.x = -tilt; g.add(lad);
  [-0.32, 0.32].forEach(x => add(lad, new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 5.4, 8), M('#c08a52')), x, 2.7, 0));
  for (let i = 0; i < 13; i++) add(lad, new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.64, 8), M('#a06b40')), 0, 0.3 + i * 0.4, 0).rotation.z = Math.PI / 2; }
// 게시판 (왼쪽 벽)
{ const g = new THREE.Group(); const p = onWall(deg(-95), 7.45, 2.5); g.position.copy(p); g.rotation.y = deg(95); scene.add(g);
  add(g, new THREE.Mesh(RB(3.5, 2.4, 0.16, 0.08), M('#8a5530', { map: woodTex })), 0, 0, 0);
  add(g, new THREE.Mesh(new THREE.PlaneGeometry(3.2, 2.12), M('#ffffff', { map: corkTex, roughness: 0.95 })), 0, 0, 0.09, false);
  const t = signTex('🔥 인기 대출 게시판', '깃허브 오늘 떡상 AI'); const sg = new THREE.Group(); sg.position.set(0, 1.62, 0.05); sg.rotation.z = 0.02; g.add(sg);
  add(sg, new THREE.Mesh(RB(3.0, 0.7, 0.12, 0.05), M('#5a3820', { map: woodTex })), 0, 0, 0);
  add(sg, new THREE.Mesh(new THREE.PlaneGeometry(2.86, 0.64), new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: '#ffffff', emissiveIntensity: 0.5 })), 0, 0, 0.07, false);
  [-1, 1].forEach(s => { add(g, new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, 0.3, 12), M('#f6efdd')), s * 1.95, -1.0, 0.25);
    add(g, new THREE.Mesh(new THREE.SphereGeometry(0.05, 10, 8), new THREE.MeshStandardMaterial({ color: '#ffd76a', emissive: '#ffb030', emissiveIntensity: 4 })), s * 1.95, -0.78, 0.25, false); });
  const bl = new THREE.PointLight('#ffc46a', 3, 5, 1.6); bl.position.set(0, 0.6, 1.4); g.add(bl); }
// 덩굴 (천장에서)
function vine(a, top, len, seed) {
  const pts = []; const r = RW - 0.3;
  for (let i = 0; i <= 8; i++) { const t = i / 8; pts.push(new THREE.Vector3(Math.sin(a) * r + Math.sin(t * 6 + seed) * 0.12, top - t * len, -Math.cos(a) * r + Math.cos(t * 5 + seed) * 0.08)); }
  const c = new THREE.CatmullRomCurve3(pts);
  add(scene, new THREE.Mesh(new THREE.TubeGeometry(c, 40, 0.035, 8), M('#2f6b33')), 0, 0, 0, false);
  for (let i = 1; i < 16; i++) { const p = c.getPoint(i / 16); leaf(null, p.x, p.y, p.z, 0.13); }
}
for (let i = 0; i < 22; i++) vine(deg(-170 + i * 16 + rnd() * 6), 12.2, 1.5 + rnd() * 3.2, i);
[-0.5, -0.3, 0.3, 0.5].forEach((a, i) => vine(a, 9.5, 2.2 + i * 0.3, i + 30));
// 매달린 등불
const lamps = [];
[[-3.2, 7.4, -3.0, 1], [3.2, 7.4, -3.0, 1], [0, 8.6, -4.8, 0], [-4.4, 6.8, 2.6, 0], [4.4, 6.8, 2.6, 0], [-2.2, 8.2, 3.6, 0], [2.2, 8.2, 3.6, 0], [0, 9.2, 0.5, 1]].forEach(([x, y, z, L]) => {
  add(scene, new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 12.4 - y), M('#8a7a5a')), x, (12.4 + y) / 2 + 0.2, z, false);
  add(scene, new THREE.Mesh(new THREE.ConeGeometry(0.22, 0.16, 6), M('#4a2e1c')), x, y + 0.28, z);
  add(scene, new THREE.Mesh(RB(0.3, 0.38, 0.3, 0.05), new THREE.MeshStandardMaterial({ color: '#ffdf8a', emissive: '#ffc04a', emissiveIntensity: 2.4 })), x, y, z, false);
  if (L) { const p = new THREE.PointLight('#ffc46a', 4.5, 9, 1.6); p.position.set(x, y - 0.3, z); scene.add(p); lamps.push(p); }
});

/* 책상 */
const desk = new THREE.Group(); desk.position.set(0, 0, 0.35); scene.add(desk);
add(desk, new THREE.Mesh(RB(2.3, 0.86, 0.95, 0.06), M('#8a5530', { map: woodTex })), 0, 0.43, 0);
add(desk, new THREE.Mesh(RB(2.6, 0.12, 1.15, 0.05), M('#b07a48', { map: woodTex })), 0, 0.92, 0);
add(desk, new THREE.Mesh(RB(1.9, 0.52, 0.05, 0.03), M('#6b4428')), 0, 0.44, 0.47);
function starShape(r) { const s = new THREE.Shape(); for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2 - Math.PI / 2, rr = i % 2 ? r * 0.38 : r; i ? s.lineTo(Math.cos(a) * rr, Math.sin(a) * rr) : s.moveTo(Math.cos(a) * rr, Math.sin(a) * rr); } s.closePath(); return s; }
const starGeo = (r, d = 0.02) => new THREE.ExtrudeGeometry(starShape(r), { depth: d, bevelEnabled: true, bevelThickness: 0.006, bevelSize: 0.006, bevelSegments: 2 });
add(desk, new THREE.Mesh(starGeo(0.13), glow('#c6ff3d', 2.2)), 0, 0.45, 0.48, false);
{ const b = new THREE.Group(); b.position.set(-0.72, 0.99, 0.12); b.rotation.y = 0.25; desk.add(b);
  add(b, new THREE.Mesh(RB(0.78, 0.025, 0.52, 0.01), M('#5a3fd1')), 0, 0, 0);
  add(b, new THREE.Mesh(RB(0.36, 0.03, 0.48, 0.01), M('#f4ecd4')), -0.18, 0.03, 0).rotation.z = 0.1;
  add(b, new THREE.Mesh(RB(0.36, 0.03, 0.48, 0.01), M('#efe4c8')), 0.18, 0.03, 0).rotation.z = -0.1; }
[['#5a3fd1', 0.44, 0], ['#ff6fae', 0.38, 0.3], ['#3ddc97', 0.42, -0.2]].forEach(([c, w, r], i) => { add(desk, new THREE.Mesh(RB(w, 0.09, 0.3, 0.02), M(c)), 0.62, 1.03 + i * 0.095, 0.05).rotation.y = r; });
add(desk, new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.15, 0.04, 24), M('#d1a54c', { metalness: 0.6, roughness: 0.35 })), 1.02, 1.0, -0.12);
add(desk, new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.065, 0.34, 20), M('#f6efdd')), 1.02, 1.19, -0.12);
const flame = add(desk, new THREE.Mesh(new THREE.SphereGeometry(0.05, 16, 12), new THREE.MeshStandardMaterial({ color: '#ffd76a', emissive: '#ffb030', emissiveIntensity: 4 })), 1.02, 1.42, -0.12, false);
flame.scale.set(1, 1.8, 1);
const candleL = new THREE.PointLight('#ffb45a', 2.6, 4.5, 1.6); candleL.position.set(1.02, 1.55, 0.25); scene.add(candleL);

/* ---------- 고양이 사서 ---------- */
const fur = new THREE.MeshPhysicalMaterial({ color: '#15121b', roughness: 0.55, sheen: 0.7, sheenRoughness: 0.4, sheenColor: new THREE.Color('#7f6fe0') });
const cat = new THREE.Group(); cat.position.set(0, 0.35, -0.42); scene.add(cat);
const body = add(cat, new THREE.Mesh(new THREE.SphereGeometry(1, 40, 32), fur), 0, 0.68, 0); body.scale.set(0.56, 0.66, 0.5);
const head = new THREE.Group(); head.position.set(0, 1.5, 0.02); cat.add(head);
add(head, new THREE.Mesh(new THREE.SphereGeometry(0.44, 40, 32), fur), 0, 0, 0).scale.set(1.1, 0.95, 1);
[-1, 1].forEach(s => add(head, new THREE.Mesh(new THREE.SphereGeometry(0.2, 24, 18), fur), s * 0.18, -0.13, 0.22).scale.set(1, 0.8, 0.85));
add(head, new THREE.Mesh(new THREE.SphereGeometry(0.12, 24, 18), M('#3a3248', { roughness: 0.7 })), 0, -0.14, 0.37).scale.set(1.3, 0.8, 0.7);
const ears = [-1, 1].map(s => { const e = new THREE.Group(); e.position.set(s * 0.28, 0.3, -0.02); e.rotation.z = -s * 0.38; head.add(e);
  add(e, new THREE.Mesh(new THREE.ConeGeometry(0.16, 0.36, 24), fur), 0, 0.14, 0); add(e, new THREE.Mesh(new THREE.ConeGeometry(0.095, 0.22, 20), M('#8a4f7e')), 0, 0.1, 0.07); return e; });
const eyeMat = new THREE.MeshStandardMaterial({ color: '#c6ff3d', emissive: '#9be21a', emissiveIntensity: 1.1, roughness: 0.25 });
const eyes = [-1, 1].map(s => { const e = new THREE.Group(); e.position.set(s * 0.16, 0.02, 0.36); head.add(e);
  add(e, new THREE.Mesh(new THREE.SphereGeometry(0.105, 28, 20), eyeMat), 0, 0, 0, false).scale.set(1, 1.12, 0.55);
  const pupil = add(e, new THREE.Mesh(new THREE.SphereGeometry(0.1, 20, 16), M('#0b0a10', { roughness: 0.2 })), 0, 0, 0.035, false); pupil.scale.set(0.3, 0.9, 0.3);
  add(e, new THREE.Mesh(new THREE.SphereGeometry(0.026, 12, 10), new THREE.MeshBasicMaterial({ color: '#ffffff' })), -0.03, 0.05, 0.06, false);
  e.userData.pupil = pupil; return e; });
add(head, new THREE.Mesh(new THREE.SphereGeometry(0.04, 16, 12), M('#ff7fb2', { roughness: 0.4 })), 0, -0.085, 0.455).scale.set(1.3, 0.8, 0.7);
[-1, 1].forEach(s => { const b = new THREE.Mesh(new THREE.CircleGeometry(0.07, 20), new THREE.MeshBasicMaterial({ color: '#ff6fae', transparent: true, opacity: 0.35, depthWrite: false })); b.position.set(s * 0.27, -0.11, 0.37); b.rotation.y = s * 0.55; head.add(b); });
[-1, 1].forEach(s => [0.06, -0.02, -0.1].forEach((dy, i) => { const w = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.36, 6), M('#efeaff', { roughness: 0.5 })); w.rotation.z = Math.PI / 2 + s * (i - 1) * 0.18; w.position.set(s * 0.4, -0.12 + dy * 0.6, 0.3); head.add(w); }));
const hat = new THREE.Group(); hat.position.set(0.02, 0.33, -0.01); hat.rotation.z = -0.1; head.add(hat);
add(hat, new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.72, 0.045, 56), M('#4b35b8', { roughness: 0.6 })), 0, 0, 0);
add(hat, new THREE.Mesh(new THREE.TorusGeometry(0.71, 0.03, 12, 56), M('#6f58ec', { roughness: 0.5 })), 0, 0.01, 0).rotation.x = Math.PI / 2;
const coneGeo = new THREE.ConeGeometry(0.38, 1.0, 40, 20); coneGeo.translate(0, 0.5, 0);
{ const p = coneGeo.attributes.position; for (let i = 0; i < p.count; i++) { const t = p.getY(i); p.setX(i, p.getX(i) + 0.36 * t * t * t); p.setY(i, p.getY(i) - 0.08 * t * t * t); } coneGeo.computeVertexNormals(); }
add(hat, new THREE.Mesh(coneGeo, M('#5a3fd1', { roughness: 0.6 })), 0, 0.02, 0);
add(hat, new THREE.Mesh(new THREE.CylinderGeometry(0.385, 0.4, 0.1, 40, 1, true), glow('#c6ff3d', 0.55)), 0, 0.08, 0, false);
const starMat = glow('#ffd24a', 1.3);
[[-0.08, 0.42, 0.29, 0.06], [0.12, 0.62, 0.2, 0.045], [-0.2, 0.22, 0.3, 0.04]].forEach(([x, y, z, r]) => add(hat, new THREE.Mesh(starGeo(r, 0.01), starMat), x, y, z, false).lookAt(new THREE.Vector3(x * 3, y, 2)));
const tipStar = add(hat, new THREE.Mesh(starGeo(0.07, 0.015), starMat), 0.4, 0.84, 0, false);
[-1, 1].forEach(s => add(cat, new THREE.Mesh(new THREE.SphereGeometry(0.13, 24, 18), fur), s * 0.23, 0.69, 0.42).scale.set(1, 0.55, 1.35));
const tail = new THREE.Group(); tail.position.set(0.36, 0.35, -0.12); cat.add(tail);
{ const c = new THREE.CatmullRomCurve3([new THREE.Vector3(0, 0, 0), new THREE.Vector3(0.35, 0.12, 0.02), new THREE.Vector3(0.55, 0.55, 0.04), new THREE.Vector3(0.48, 0.95, 0.06), new THREE.Vector3(0.28, 1.05, 0.06)]);
  add(tail, new THREE.Mesh(new THREE.TubeGeometry(c, 48, 0.075, 16), fur), 0, 0, 0); add(tail, new THREE.Mesh(new THREE.SphereGeometry(0.075, 16, 12), fur), 0.28, 1.05, 0.06); }

/* 마법진 */
const runeA = new THREE.Mesh(new THREE.PlaneGeometry(2.8, 2.8), new THREE.MeshBasicMaterial({ map: runeTex(0), color: '#c6ff3d', transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }));
const runeB = new THREE.Mesh(new THREE.PlaneGeometry(2.8, 2.8), new THREE.MeshBasicMaterial({ map: runeTex(1), color: '#a99bff', transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }));
[runeA, runeB].forEach((m, i) => { m.rotation.x = -Math.PI / 2; m.position.set(0, 0.012 + i * 0.004, 1.75); scene.add(m); });
const magicL = new THREE.PointLight('#a99bff', 2.2, 4, 1.6); magicL.position.set(0, 0.5, 1.75); scene.add(magicL);

/* 버섯 */
function mushroom(x, z, s, cap, dark, glowing) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.scale.setScalar(s); scene.add(g);
  add(g, new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.14, 0.42, 20), M('#f2e6c8')), 0, 0.21, 0);
  const capM = glowing ? new THREE.MeshStandardMaterial({ color: cap, emissive: cap, emissiveIntensity: 0.7, roughness: 0.6 }) : M(cap, { roughness: 0.6 });
  add(g, new THREE.Mesh(new THREE.SphereGeometry(0.36, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2), capM), 0, 0.38, 0).scale.set(1, 0.72, 1);
  add(g, new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.3, 0.04, 32), M(dark)), 0, 0.37, 0);
  for (let i = 0; i < 6; i++) { const a = rnd() * Math.PI * 2, el = 0.35 + rnd() * 0.6; const d = new THREE.Mesh(new THREE.SphereGeometry(0.045, 12, 10), M('#fff6e2'));
    d.position.set(Math.cos(a) * Math.cos(el) * 0.36, 0.38 + Math.sin(el) * 0.36 * 0.72, Math.sin(a) * Math.cos(el) * 0.36); d.scale.set(1, 0.5, 1); g.add(d); }
}
mushroom(-2.3, 1.5, 1.3, '#e0803a', '#a9531f'); mushroom(-1.75, 2.05, 0.75, '#e0803a', '#a9531f');
mushroom(2.35, 1.35, 1.2, '#8b7cff', '#5a3fd1', true); mushroom(1.85, 2.0, 0.65, '#8b7cff', '#5a3fd1', true);
mushroom(-4.3, ZF + 0.9, 2.2, '#e0803a', '#a9531f'); mushroom(-3.3, ZF + 2.0, 1.1, '#e0803a', '#a9531f');
mushroom(4.2, ZF + 1.0, 2.0, '#8b7cff', '#5a3fd1', true); mushroom(3.2, ZF + 2.2, 1.0, '#8b7cff', '#5a3fd1', true);
for (let i = 0; i < 70; i++) { const a = rnd() * Math.PI * 2, r = 3.4 + rnd() * 4.2; leaf(null, Math.cos(a) * r, 0.03, Math.sin(a) * r, 0.11); }

/* 날아다니는 책 */
const flyers = [0, 1, 2, 3].map(i => {
  const g = new THREE.Group(); scene.add(g);
  const cover = new THREE.MeshStandardMaterial({ color: ['#7b5cff', '#ff6fae', '#3ddc97', '#4cc3ff'][i], roughness: 0.6 });
  const L = new THREE.Group(), Rr = new THREE.Group(); g.add(L, Rr);
  add(L, new THREE.Mesh(RB(0.24, 0.02, 0.32, 0.008), cover), -0.12, 0, 0); add(L, new THREE.Mesh(RB(0.22, 0.02, 0.3, 0.008), M('#f4ecd4')), -0.12, 0.018, 0);
  add(Rr, new THREE.Mesh(RB(0.24, 0.02, 0.32, 0.008), cover), 0.12, 0, 0); add(Rr, new THREE.Mesh(RB(0.22, 0.02, 0.3, 0.008), M('#efe4c8')), 0.12, 0.018, 0);
  return { g, L, Rr, ph: i * 1.7, r: 1.8 + i * 0.5, y: 2.7 + i * 0.4, sp: 0.3 + i * 0.06 };
});

/* 반딧불 */
const FN = COARSE ? 60 : 110;
const fp = new Float32Array(FN * 3), fc = new Float32Array(FN * 3), fseed = [];
const FCOL = ['#e8ff8a', '#c6ff3d', '#ffcf4a', '#b9adff'].map(c => new THREE.Color(c));
for (let i = 0; i < FN; i++) { const out = i % 3 === 0; fseed.push(out ? [rnd() * 14 - 7, rnd() * 4 + 0.3, ZF + 1 + rnd() * 9, rnd() * 6, 0.1 + rnd() * 0.25] : [rnd() * 10 - 5, rnd() * 6 + 0.3, rnd() * 8 - 4.5, rnd() * 6, 0.1 + rnd() * 0.25]); const c = FCOL[i % 4]; fc.set([c.r, c.g, c.b], i * 3); }
const fgeo = new THREE.BufferGeometry(); fgeo.setAttribute('position', new THREE.BufferAttribute(fp, 3)); fgeo.setAttribute('color', new THREE.BufferAttribute(fc, 3));
scene.add(new THREE.Points(fgeo, new THREE.PointsMaterial({ size: 0.14, map: dotTex, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })));

[BOOKS, LEAVES, STONES, POSTS].forEach(i => i.build());

/* ---------- 안 움직이는 부품은 재질별로 한 덩어리로 합침 ----------
   부품 500여 개를 하나씩 그리면(그림자까지 두 번) 폰이 버벅여서, 문·고양이·날아다니는 책처럼 움직이는 것만 빼고 합친다. */
{
  scene.updateMatrixWorld(true);
  const dyn = new Set(); [leafL, leafR, cat, runeA, runeB, flame, ...flyers.map(f => f.g)].forEach(o => o.traverse(c => dyn.add(c)));
  const bins = new Map();
  scene.traverseVisible(o => {
    if (!o.isMesh || o.isInstancedMesh || dyn.has(o)) return;
    const m = o.material;
    if (Array.isArray(m) || !m.isMeshStandardMaterial || m.isMeshPhysicalMaterial || m.map || m.emissiveMap || m.envMap || m.transparent || m.alphaTest > 0 || m.vertexColors) return;
    if (o.matrixWorld.determinant() <= 0) return;
    const key = [m.roughness, m.metalness, m.emissive.getHexString(), m.emissiveIntensity, m.side, m.flatShading, m.toneMapped, m.fog, o.castShadow, o.receiveShadow].join('|');
    let g = o.geometry.clone();
    for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k);
    g.morphAttributes = {};
    if (!g.index) g.setIndex([...Array(g.attributes.position.count).keys()]); // 모두 색인 있는 모양으로 맞춰야 합칠 수 있음
    if (!g.attributes.normal) g.computeVertexNormals();
    g.applyMatrix4(o.matrixWorld); g.clearGroups();
    const n = g.attributes.position.count, col = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { col[i * 3] = m.color.r; col[i * 3 + 1] = m.color.g; col[i * 3 + 2] = m.color.b; }
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    if (!bins.has(key)) bins.set(key, { m, o, geos: [], objs: [] });
    const b = bins.get(key); b.geos.push(g); b.objs.push(o);
  });
  for (const { m, o, geos, objs } of bins.values()) {
    let geo = null; try { geo = mergeGeometries(geos, false); } catch (e) {}
    if (!geo) continue; // 못 합치면 원래 부품 그대로 둠
    const mat = m.clone(); mat.color.set('#ffffff'); mat.vertexColors = true;
    const mesh = new THREE.Mesh(geo, mat); mesh.castShadow = o.castShadow; mesh.receiveShadow = o.receiveShadow;
    mesh.matrixAutoUpdate = false; mesh.updateMatrix(); scene.add(mesh);
    objs.forEach(x => x.removeFromParent());
  }
}

/* ---------- 펼쳐 보기: 서가에서 책 한 권이 빠져나와 눈앞에서 펼쳐짐 ----------
   책 원점 = 책등(왼쪽 모서리) 가운데. x: 책장 방향, y: 높이, z: 두께(앞표지가 +z). */
const BW = 0.3, BH = 0.42, BT = 0.05, CT = 0.008, NP = 8;
const bookG = new THREE.Group(); scene.add(bookG);
const mkCanvasTex = () => { const c = document.createElement('canvas'); c.width = 512; c.height = 720; const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 4; return tx; };
const coverT = mkCanvasTex(), pageT = mkCanvasTex();
const coverM = new THREE.MeshStandardMaterial({ map: coverT, roughness: 0.5 });
const caseM = new THREE.MeshStandardMaterial({ color: '#3a2a9a', roughness: 0.5 });
const endM = new THREE.MeshStandardMaterial({ color: '#2c1f7a', roughness: 0.8 });
const edgeM = M('#d9ceb2', { roughness: 0.95 });
const pageM = new THREE.MeshStandardMaterial({ map: pageT, roughness: 0.92 });
const leafM = new THREE.MeshStandardMaterial({ color: '#d8cdb2', roughness: 0.95, side: THREE.DoubleSide });
add(bookG, new THREE.Mesh(new THREE.BoxGeometry(BW, BH, CT), caseM), BW / 2, 0, -BT / 2 + CT / 2, false);
add(bookG, new THREE.Mesh(new THREE.BoxGeometry(CT * 1.6, BH, BT), caseM), -CT * 0.3, 0, 0, false);
add(bookG, new THREE.Mesh(new THREE.BoxGeometry(BW - 0.012, BH - 0.014, BT - 2 * CT), [edgeM, edgeM, edgeM, edgeM, pageM, edgeM]), (BW - 0.012) / 2, 0, 0, false);
const coverH = new THREE.Group(); coverH.position.set(0, 0, BT / 2 - CT / 2); bookG.add(coverH);
add(coverH, new THREE.Mesh(new THREE.BoxGeometry(BW, BH, CT), [caseM, caseM, caseM, caseM, coverM, endM]), BW / 2, 0, 0, false);
const LZ0 = BT / 2 - CT + 0.0012, LZ1 = BT / 2 + 0.0015;
const leaves = [...Array(NP)].map((_, j) => {
  const h = new THREE.Group(); h.position.z = LZ0; bookG.add(h);
  const pg = new THREE.PlaneGeometry(BW - 0.016, BH - 0.018, 6, 1); pg.translate((BW - 0.016) / 2, 0, 0);
  add(h, new THREE.Mesh(pg, leafM), 0, 0, 0, false); return h;
});
bookG.traverse(o => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
/* 고양이가 두 앞발로 오늘 책을 내밀고 있음 (누르면 받아서 펼쳐짐) */
const HS = 1.65, HOLD_Y = 0.9, HOLD_Z = 0.68;
const hold = new THREE.Group(); hold.position.set(0, HOLD_Y, HOLD_Z); hold.rotation.x = -0.16; hold.scale.setScalar(HS); cat.add(hold);
const seatBook = () => { hold.add(bookG); bookG.position.set(-BW / 2, 0, 0); bookG.quaternion.identity(); bookG.scale.setScalar(1); };
seatBook();
const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: dotTex, color: '#c6ff3d', transparent: true, opacity: 0.25, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }));
halo.position.set(0, 0, -0.06); halo.scale.set(0.44, 0.58, 1); hold.add(halo);
const pawM = fur;
const paws = [-1, 1].map(s => { const pw = add(hold, new THREE.Mesh(new THREE.SphereGeometry(0.075, 20, 14), pawM), s * (BW / 2 + 0.005), -0.1, 0.045, false); pw.scale.set(0.9, 1.15, 0.8); return pw; });
const BOOKCOL = { days: '#6a52e8', weeks: '#ff6fae' };
const BKD = (() => { try { return JSON.parse(document.getElementById('l3-books').textContent || '{}'); } catch (e) { return {}; } })();
const keyOf = a => { const m = /(?:^|\/)(days|weeks)\/(\d{4}-\d{2}-\d{2})\//.exec(a.getAttribute('href') || ''); return m ? m[1] + '/' + m[2] : null; };
const heldLink = () => { const pn = [...document.querySelectorAll('#desk .l3-pnl')].find(x => !x.hidden); return pn && pn.querySelector('a[href]'); };
let heldKey = null;
function refreshHeld(force) {
  const a = heldLink(), k = a && keyOf(a);
  if (!k || !BKD[k] || (k === heldKey && !force)) return;
  heldKey = k; paintBook(BKD[k], BOOKCOL[k.split('/')[0]], k);
}
const plain = s => String(s || '').replace(/<[^>]*>/g, '').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, "'");
function wrapText(g, s, x, y, maxW, lh, maxLines) {
  const words = [...s]; let line = '', n = 0;
  for (let i = 0; i < words.length; i++) {
    const tryL = line + words[i];
    if (g.measureText(tryL).width > maxW && line) { if (n === maxLines - 1) { g.fillText(line.replace(/\s+$/, '') + '…', x, y + n * lh); return n + 1; } g.fillText(line, x, y + n * lh); n++; line = words[i].trimStart(); }
    else line = tryL;
  }
  if (line) { g.fillText(line, x, y + n * lh); n++; }
  return n;
}
function readSet() { try { return new Set(JSON.parse(localStorage.getItem('swai.read') || '[]')); } catch (e) { return new Set(); } }
function paintBook(info, col, key) {
  const base = new THREE.Color(col || '#3a2a9a'), css = base.getStyle(), dark = base.clone().multiplyScalar(0.55).getStyle();
  caseM.color.copy(base).multiplyScalar(0.8); endM.color.copy(base).multiplyScalar(0.45);
  let c = coverT.image, g = c.getContext('2d');
  const gr = g.createRadialGradient(150, 160, 20, 256, 360, 520); gr.addColorStop(0, css); gr.addColorStop(1, dark);
  g.fillStyle = gr; g.fillRect(0, 0, 512, 720);
  g.strokeStyle = 'rgba(198,255,61,.75)'; g.lineWidth = 4; g.strokeRect(26, 26, 460, 668);
  g.strokeStyle = 'rgba(198,255,61,.35)'; g.lineWidth = 2; g.strokeRect(38, 38, 436, 644);
  g.fillStyle = '#C6FF3D'; g.font = '700 22px ' + FONT; g.textBaseline = 'top'; g.fillText('SwAI 도서관 · 대출 중', 64, 84);
  g.fillStyle = '#F6F1FF'; g.font = '800 44px ' + FONT; const n = wrapText(g, plain(info.t), 64, 150, 384, 58, 6);
  g.fillStyle = '#C6FF3D'; g.font = '600 20px ' + FONT; wrapText(g, plain(info.ck), 64, 170 + n * 58, 384, 28, 2);
  g.font = '56px ' + FONT; g.fillText('🐾', 64, 590);
  if (key) {
    if (readSet().has(key)) { // 읽은 책: 대출 완료 도장
      g.save(); g.translate(360, 590); g.rotate(-0.22); g.strokeStyle = 'rgba(255,111,174,.92)'; g.fillStyle = 'rgba(255,111,174,.92)'; g.lineWidth = 5;
      g.beginPath(); g.arc(0, 0, 74, 0, Math.PI * 2); g.stroke(); g.lineWidth = 2; g.beginPath(); g.arc(0, 0, 64, 0, Math.PI * 2); g.stroke();
      g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '900 30px ' + FONT; g.fillText('대출', 0, -16); g.fillText('완료 ✓', 0, 20); g.restore();
    } else { // 안 읽은 책: NEW 띠
      g.save(); g.translate(512, 0); g.rotate(Math.PI / 4); g.fillStyle = '#C6FF3D'; g.fillRect(-120, 58, 240, 54);
      g.fillStyle = '#0B0B0F'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '900 32px ' + FONT; g.fillText('NEW', 0, 86); g.restore();
    }
  }
  coverT.needsUpdate = true;
  c = pageT.image; g = c.getContext('2d');
  g.fillStyle = '#F7F0DE'; g.fillRect(0, 0, 512, 720);
  const sh = g.createLinearGradient(0, 0, 60, 0); sh.addColorStop(0, 'rgba(110,70,30,.28)'); sh.addColorStop(1, 'rgba(110,70,30,0)'); g.fillStyle = sh; g.fillRect(0, 0, 60, 720);
  g.fillStyle = '#6A52E8'; g.font = '700 20px ' + FONT; g.textBaseline = 'top'; wrapText(g, plain(info.ck), 60, 70, 400, 28, 2);
  g.fillStyle = '#1D1726'; g.font = '800 38px ' + FONT; const m2 = wrapText(g, plain(info.t), 60, 140, 396, 52, 6);
  g.strokeStyle = 'rgba(70,45,20,.16)'; g.lineWidth = 2;
  for (let y = 170 + m2 * 52; y < 640; y += 34) { g.beginPath(); g.moveTo(60, y); g.lineTo(452, y); g.stroke(); }
  g.fillStyle = '#6A52E8'; g.font = '700 22px ' + FONT; g.fillText('펼치는 중 →', 60, 650);
  pageT.needsUpdate = true;
}
paintBook({ t: '', ck: '' }); refreshHeld(true);
{ const dk = document.getElementById('desk'); if (dk) new MutationObserver(() => { if (!fly) refreshHeld(); }).observe(dk, { attributes: true, subtree: true, attributeFilter: ['hidden'] }); }


/* ---------- 빛 ---------- */
const hemi = new THREE.HemisphereLight('#e6ffd2', '#6b4428', 1.4); scene.add(hemi);
const sun = new THREE.DirectionalLight('#fff0d6', 2.4); sun.position.set(4, 13, 10); sun.target.position.set(0, 1, 0);
sun.castShadow = true; sun.shadow.mapSize.set(COARSE ? 1024 : 2048, COARSE ? 1024 : 2048);
Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 34 }); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03; sun.shadow.radius = 4;
scene.add(sun, sun.target);

/* ---------- 빛 번짐 ---------- */
const composer = new EffectComposer(R);
composer.addPass(new RenderPass(scene, cam));
const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.5, 0.55, 0.86);
composer.addPass(bloom); composer.addPass(new OutputPass());

/* ---------- 카메라 길 (정거장 4곳) ---------- */
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const PATHS = {
  pc: { f: [44, 40, 43.5, 40, 42, 40], p: [V(0, 2.0, 22), V(0, 2.0, 12.8), V(0, 2.05, 6.0), V(-2.6, 2.4, 2.6), V(0, 2.6, 3.6), V(2.6, 2.4, 2.6)], l: [V(0, 4.3, 8), V(0, 2.1, 6), V(0, 1.7, 0), V(-7.4, 2.3, 1.5), V(0, 1.8, -0.4), V(7.4, 2.1, 1.5)] },
  mid: { f: [48, 48, 56.5, 48, 50, 48], p: [V(0, 2.8, 25), V(0, 2.1, 13), V(0, 2.3, 6.0), V(-1.8, 2.6, 2.2), V(0, 2.8, 3.8), V(1.8, 2.6, 2.2)], l: [V(0, 5.0, 8), V(0, 2.1, 6), V(0, 1.5, 0), V(-7.4, 2.0, 0.9), V(0, 1.6, -0.4), V(7.4, 1.8, 0.9)] },
  ph: { f: [58, 58, 60, 58, 62, 58], p: [V(0, 3.2, 29), V(0, 2.2, 13.5), V(0, 2.5, 5.3), V(-1.0, 2.9, 1.8), V(0, 3.0, 4.6), V(1.0, 2.9, 1.8)], l: [V(0, 5.6, 8), V(0, 2.1, 6), V(0, 0.5, 0), V(-7.4, 1.6, 0.7), V(0, 1.4, -0.4), V(7.4, 1.4, 0.7)] },
};
let curP, curL, curF;
function setPath(k) { const s = PATHS[k]; curF = s.f; curP = new THREE.CatmullRomCurve3(s.p, false, 'catmullrom', 0.35); curL = new THREE.CatmullRomCurve3(s.l, false, 'catmullrom', 0.35); }
const RIN = 6.0; // 실내에서 카메라가 방 중심에서 벗어날 수 있는 최대 거리 (벽·열린 문짝에 안 닿게)
function resize() {
  const w = innerWidth, h = innerHeight, asp = w / h;
  R.setSize(w, h, false); composer.setSize(w, h); bloom.resolution.set(w / 2, h / 2); cam.aspect = asp;
  setPath(asp < 0.8 ? 'ph' : asp < 1.25 ? 'mid' : 'pc');
}
addEventListener('resize', resize);

/* 스크롤 → 정거장 위치 u (0~3). 각 정거장 앞부분은 머물고, 뒷부분에서 다음으로 이동 */
const secs = [...document.querySelectorAll('.l3-stop')];
const smooth = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
let tops = [];
const measure = () => { tops = secs.map(s => s.getBoundingClientRect().top + scrollY); };
addEventListener('resize', measure); addEventListener('load', measure);
function scrollState() {
  const y = scrollY + 1; let i = 0; while (i < secs.length - 1 && y >= tops[i + 1]) i++;
  if (i >= secs.length - 1) return { u: secs.length - 1, i, f: 0 };
  const f = (y - tops[i]) / (tops[i + 1] - tops[i]);
  return { u: i + smooth((f - 0.42) / 0.58), i, f };
}
const guideA = [...document.querySelectorAll('.l3-guide a')];

/* 입력: PC 는 마우스로, 폰은 가로로 끌어서 살짝 둘러보기 */
const ptr = new THREE.Vector2(), ptrS = new THREE.Vector2();
let dragX = null;
addEventListener('pointermove', e => {
  if (e.pointerType === 'touch') { if (dragX === null) return; ptr.x = Math.max(-1, Math.min(1, ptr.x + (e.clientX - dragX) / innerWidth * 2.2)); dragX = e.clientX; return; }
  ptr.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight * 2 - 1));
}, { passive: true });
addEventListener('pointerdown', e => { if (e.pointerType === 'touch') dragX = e.clientX; }, { passive: true });
addEventListener('pointerup', () => { dragX = null; }); addEventListener('pointercancel', () => { dragX = null; });
document.addEventListener('mouseleave', () => ptr.set(0, 0));
let hovT = 0;
addEventListener('pointermove', e => { if (e.pointerType !== 'mouse' || fly || !window.__l3ready) return; const n = performance.now(); if (n - hovT < 90) return; hovT = n;
  const over = !e.target.closest('a,button,label,.l3-card,nav,.vctl') && (ray.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight * 2 - 1)), cam), ray.intersectObject(bookG, true).length > 0);
  document.body.style.cursor = over ? 'pointer' : ''; }, { passive: true });


/* ---------- 책 날아오기 → 표지 열림 → 종이 촤라락 → 책 속으로 ---------- */
const fade = document.createElement('div'); fade.id = 'bk-fade'; document.body.appendChild(fade);
const _m = new THREE.Matrix4(), _p = new THREE.Vector3(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _v = new THREE.Vector3(), _c = new THREE.Color();
const QY90 = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI / 2), ZERO = new THREE.Matrix4().makeScale(0, 0, 0);
let fly = null;
const clamp01 = x => x <= 0 ? 0 : x >= 1 ? 1 : x;
const easeIO = x => (x = clamp01(x)) < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const easeO = x => 1 - Math.pow(1 - clamp01(x), 3);
function pickShelfBook() {
  const im = BOOKS.im; let best = -1, bs = Infinity;
  for (let i = 0; i < im.count; i++) {
    im.getMatrixAt(i, _m); _m.decompose(_p, _q, _s); if (_s.x < 1e-4) continue;
    _v.set(0, 1, 0).applyQuaternion(_q); if (_v.y < 0.995) continue; // 기울어진 책은 빼고
    const d = _p.distanceTo(cam.position); if (d < 1.2 || d > 16) continue;
    _v.copy(_p).project(cam); if (_v.z > 1 || Math.abs(_v.x) > 0.8 || _v.y > 0.75 || _v.y < -0.6) continue;
    if (Math.abs(_v.x) < 0.3 && _v.y < 0.35) continue; // 가운데 아래(사서 데스크·고양이) 뒤 책은 가려 보여서 뺌
    const sc = d * 0.35 + Math.abs(_v.x) * 1.2 + Math.abs(_v.y - 0.25);
    if (sc < bs) { bs = sc; best = i; }
  }
  return best;
}
const stopScroll = e => e.preventDefault();
const stopKeys = e => { if ([' ', 'PageDown', 'PageUp', 'ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) e.preventDefault(); };
function lockScroll(on) {
  const f = on ? addEventListener : removeEventListener;
  f('wheel', stopScroll, { passive: false }); f('touchmove', stopScroll, { passive: false }); f('keydown', stopKeys);
}
window.__l3book = (info, href, key) => {
  if (fly || !window.__l3ready) return false;
  const fromCat = Math.abs(cu - 1) < 0.5;
  const im = BOOKS.im, i = fromCat ? -1 : pickShelfBook();
  const st = { i, href, t0: performance.now() / 1000, p0: new THREE.Vector3(), q0: new THREE.Quaternion(), s0: new THREE.Vector3(), n: new THREE.Vector3() };
  let col = key ? BOOKCOL[key.split('/')[0]] : '#3a2a9a';
  bookG.updateWorldMatrix(true, false); scene.attach(bookG); halo.visible = false;
  if (fromCat) { // 고양이 앞발에서 바로 받아 옴
    st.cat = true; st.p0.copy(bookG.position); st.q0.copy(bookG.quaternion); st.s0.copy(bookG.scale);
    st.n.copy(cam.position).sub(st.p0).normalize();
    hop = clock.elapsedTime; sayEl.textContent = '여기 있다냥! 재밌게 읽어 📕'; sayHold = hop + 2.5;
  } else if (i >= 0) {
    im.getMatrixAt(i, _m); st.m0 = _m.clone(); _m.decompose(_p, _q, _s);
    st.n.set(0, 0, 1).applyQuaternion(_q);
    st.p0.copy(_p).addScaledVector(st.n, _s.z / 2);
    st.q0.copy(_q).multiply(QY90);
    st.s0.set(_s.z / BW, _s.y / BH, _s.x / BT);
    if (im.instanceColor) { im.getColorAt(i, _c); col = _c; }
    im.setMatrixAt(i, ZERO); im.instanceMatrix.needsUpdate = true;
  } else { // 서가가 안 보이면 화면 아래에서 떠오름
    _v.set(0, -1, 0).applyQuaternion(cam.quaternion);
    st.n.copy(_v).negate();
    st.p0.copy(cam.position).addScaledVector(_v.set(0, 0, -1).applyQuaternion(cam.quaternion), 1.1).addScaledVector(st.n, -0.9);
    st.q0.copy(cam.quaternion); st.s0.set(0.8, 0.8, 0.8);
  }
  paintBook(info, col, key); heldKey = key || null;
  coverH.rotation.y = 0; leaves.forEach(h => { h.rotation.y = 0; h.position.z = LZ0; h.visible = false; });
  fly = st; bookG.visible = true; bookTick();
  H.classList.add('l3-fly'); lockScroll(true);
  const l = document.createElement('link'); l.rel = 'prefetch'; l.href = href; document.head.appendChild(l);
  return true;
};
window.__l3bookReset = () => {
  if (fly && fly.i >= 0) { BOOKS.im.setMatrixAt(fly.i, fly.m0); BOOKS.im.instanceMatrix.needsUpdate = true; }
  fly = null; seatBook(); halo.visible = !useBloom; coverH.rotation.y = 0; leaves.forEach(h => { h.rotation.y = 0; h.position.z = LZ0; h.visible = false; }); refreshHeld(true);
  H.classList.remove('l3-fly'); fade.classList.remove('on'); lockScroll(false);
};
const _fw = new THREE.Vector3(), _rt = new THREE.Vector3(), _tp = new THREE.Vector3(), _tq = new THREE.Quaternion(), _wq = new THREE.Quaternion(), _b = new THREE.Vector3(), _sc = new THREE.Vector3(1, 1, 1);
function bookTick() {
  if (!fly) return;
  const T = performance.now() / 1000 - fly.t0, ph = cam.aspect < 0.8;
  const vh = 2 * Math.tan(THREE.MathUtils.degToRad(cam.fov / 2)), vw = vh * cam.aspect;
  const op = easeIO((T - 0.68) / 0.5), dv = easeIO((T - 1.8) / 0.55);
  // 눈앞 자리: 폰은 오른쪽 쪽만, PC 는 펼친 두 쪽이 화면 가운데
  let d = ph ? Math.max(BW / (0.8 * vw), BH / (0.6 * vh)) : Math.max(2 * BW / (0.58 * vw), BH / (0.64 * vh));
  const dEnd = BH / (1.3 * vh); d += (dEnd - d) * dv;
  const ox = ph ? -BW / 2 : -BW / 2 * (1 - op) + (-BW / 2) * dv * op;
  _fw.set(0, 0, -1).applyQuaternion(cam.quaternion); _rt.set(1, 0, 0).applyQuaternion(cam.quaternion);
  _tp.copy(cam.position).addScaledVector(_fw, d).addScaledVector(_rt, ox);
  // 날아오기 (책장에서 앞으로 쑥 빠진 뒤 눈앞으로 휘어 옴)
  const f = easeIO(T / 0.78), u = 1 - f;
  _b.copy(fly.p0).addScaledVector(fly.n, 0.55);
  bookG.position.set(0, 0, 0).addScaledVector(fly.p0, u * u).addScaledVector(_b, 2 * u * f).addScaledVector(_tp, f * f);
  _wq.setFromAxisAngle(_v.set(0, 1, 0), Math.sin(f * Math.PI) * 0.35);
  _tq.copy(cam.quaternion).multiply(_wq);
  bookG.quaternion.copy(fly.q0).slerp(_tq, f);
  const g = easeO(T / 0.5); _sc.set(1, 1, 1); bookG.scale.copy(fly.s0).lerp(_sc, g);
  // 표지 열림 → 종이 촤라락
  coverH.rotation.y = -Math.PI * 0.985 * op;
  leaves.forEach((h, j) => { const s = 0.98 + j * 0.075, k = easeIO((T - s) / 0.42); h.visible = T > s; h.rotation.y = -Math.PI * (0.975 - j * 0.002) * k; h.position.z = LZ0 + (LZ1 + j * 0.0012 - LZ0) * k; });
  if (T > 2.02 && !fly.faded) { fly.faded = true; fade.classList.add('on'); }
  if (T > 2.4 && !fly.gone) { fly.gone = true; try { sessionStorage.setItem('swai.fromBook', '1'); } catch (e) {} location.href = fly.href; }
}

const ray = new THREE.Raycaster();
const LINES = [DATA.say || '어서 와냥! 오늘 뭐 읽을래?', 'AI 소식 갓 입고됐다냥 📚', '책 펼치면 바로 읽기 가능 ✨', '깃허브 떡상 보러 갈래냥? 🔥', '쓰담 고마움 ㅎ 🐾'];
let li = 0, hop = -1, sayHold = 0;
document.addEventListener('click', e => {
  if (e.target.closest('a,button,.l3-card,.l3-hero,dialog,nav')) return;
  ray.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight * 2 - 1)), cam);
  if (!fly && bookG.parent === hold && ray.intersectObject(bookG, true).length) { const a = heldLink(), k = a && keyOf(a); if (k && BKD[k] && !matchMedia('(prefers-reduced-motion: reduce)').matches) window.__l3book(BKD[k], a.href, k); else if (a) location.href = a.href; return; }
  if (ray.intersectObject(cat, true).length) { hop = clock.getElapsedTime(); li = (li + 1) % LINES.length; sayEl.textContent = LINES[li]; sayHold = hop + 3; }
});
sayEl.textContent = LINES[0];
function heroNew() { const b = document.querySelector('.l3-new'); if (b && DATA.today) b.hidden = readSet().has(DATA.today); }
heroNew(); addEventListener('pageshow', heroNew);

/* ---------- 매 프레임 ---------- */
const clock = new THREE.Clock();
let cu = 0, first = true, nextBlink = 2, nextTwitch = 3.5;
const v = new THREE.Vector3(), lp = new THREE.Vector3(), tmp = new THREE.Vector3();
function frame(dt) {
  const t = clock.getElapsedTime(), m = still() ? 0 : 1;
  const st = scrollState();
  cu = first || !m ? st.u : cu + (st.u - cu) * (1 - Math.exp(-dt * 5)); first = false;
  // 카드: 정거장에 머무는 동안만
  secs.forEach((s, i) => s.classList.toggle('away', !(i === st.i && (i === secs.length - 1 || st.f < 0.42))));
  const near = Math.round(cu); guideA.forEach((a, i) => i === near ? a.setAttribute('aria-current', 'location') : a.removeAttribute('aria-current'));
  // 카메라
  const k = cu <= 1 ? cu * 2 : cu <= 2 ? cu + 1 : 3 + (cu - 2) * 2, tt = k / 5;
  curP.getPoint(tt, v); curL.getPoint(tt, lp);
  const k0 = Math.min(4, Math.floor(k)), fov = curF[k0] + (curF[k0 + 1] - curF[k0]) * (k - k0);
  if (Math.abs(cam.fov - fov) > 0.01) { cam.fov = fov; cam.updateProjectionMatrix(); }
  ptrS.lerp(ptr, m ? Math.min(1, dt * 3.5) : 1);
  const inside = smooth((cu - 0.55) / 0.4);
  const settle = Math.max(0, 1 - Math.abs(cu - Math.round(cu)) * 2.6); // 정거장에 섰을 때만 크게 둘러봄
  const r0 = Math.hypot(v.x, v.z);
  tmp.copy(v).sub(lp); const yaw = ptrS.x * (0.12 + 0.3 * inside) * settle; const cs = Math.cos(yaw), sn = Math.sin(yaw);
  v.set(lp.x + tmp.x * cs + tmp.z * sn, v.y + ptrS.y * (0.3 + 0.6 * inside) * settle + Math.sin(t * 0.33) * 0.05 * m, lp.z - tmp.x * sn + tmp.z * cs);
  if (inside > 0.5) { const lim = Math.max(r0, RIN), r1 = Math.hypot(v.x, v.z); if (r1 > lim) { v.x *= lim / r1; v.z *= lim / r1; } }
  cam.position.copy(v); cam.lookAt(lp);
  // 문 열림 + 바깥/안 분위기
  const open = smooth((cu - 0.08) / 0.6); leafL.rotation.y = open * 1.75; leafR.rotation.y = -open * 1.75;
  scene.fog.color.copy(FOG_OUT).lerp(FOG_IN, inside); scene.fog.near = 25 - 13 * inside; scene.fog.far = 90 - 58 * inside;
  hemi.intensity = 1.4 - 0.5 * inside; doorL.intensity = 9 * (1 - inside * 0.7);
  // 고양이
  head.rotation.y = ptrS.x * 0.5 + (cu > 1.3 ? Math.max(-0.6, Math.min(0.6, (cu - 2) * -0.8)) : 0); head.rotation.x = -ptrS.y * 0.2 + Math.sin(t * 0.9) * 0.02 * m; head.rotation.z = Math.sin(t * 0.6) * 0.04 * m;
  eyes.forEach(e => { e.userData.pupil.position.x = ptrS.x * 0.03; e.userData.pupil.position.y = ptrS.y * 0.03; });
  if (m) {
    if (t > nextBlink) { const q = t - nextBlink, s = q < 0.07 ? 1 - q / 0.07 : q < 0.14 ? (q - 0.07) / 0.07 : 1; eyes.forEach(e => e.scale.y = Math.max(0.08, s)); if (q > 0.14) nextBlink = t + 2.5 + Math.random() * 3; }
    if (t > nextTwitch) { const q = t - nextTwitch; ears[1].rotation.x = Math.sin(q * 30) * 0.25 * Math.max(0, 1 - q * 3); if (q > 0.4) { ears[1].rotation.x = 0; nextTwitch = t + 4 + Math.random() * 4; } }
    tail.rotation.z = Math.sin(t * 1.6) * 0.18; tail.rotation.y = Math.sin(t * 0.9) * 0.2; body.scale.y = 0.66 + Math.sin(t * 2) * 0.008;
    hat.rotation.z = -0.1 + Math.sin(t * 1.3) * 0.03; tipStar.rotation.y = t * 1.5;
    flame.scale.set(1 + Math.sin(t * 13) * 0.08, 1.8 + Math.sin(t * 9.7) * 0.2, 1); candleL.intensity = 2.5 + Math.sin(t * 11) * 0.35 + Math.sin(t * 7.3) * 0.25;
    lamps.forEach((L, i) => L.intensity = 4.4 + Math.sin(t * 2 + i) * 0.3);
    runeA.rotation.z = t * 0.12; runeB.rotation.z = -t * 0.2; magicL.intensity = 2 + Math.sin(t * 1.7) * 0.5;
    flyers.forEach(f => { const a = t * f.sp + f.ph; f.g.position.set(Math.cos(a) * f.r, f.y + Math.sin(t * 1.3 + f.ph) * 0.2, -0.4 + Math.sin(a) * f.r * 0.6);
      f.g.rotation.y = -a + Math.PI; f.g.rotation.z = Math.sin(t * 1.3 + f.ph) * 0.15; const fl = 0.5 + Math.sin(t * 7 + f.ph) * 0.45; f.L.rotation.z = fl; f.Rr.rotation.z = -fl; });
    for (let i = 0; i < FN; i++) { const [x, y, z, p, s] = fseed[i]; fp[i * 3] = x + Math.sin(t * 0.4 + p) * 0.4; fp[i * 3 + 1] = 0.3 + ((y + t * s) % 6); fp[i * 3 + 2] = z + Math.cos(t * 0.3 + p) * 0.3; }
    fgeo.attributes.position.needsUpdate = true;
  } else if (!frame.placed) {
    flyers.forEach(f => { f.g.position.set(Math.cos(f.ph) * f.r, f.y, -0.4 + Math.sin(f.ph) * f.r * 0.6); f.g.rotation.y = -f.ph + Math.PI; f.L.rotation.z = 0.5; f.Rr.rotation.z = -0.5; });
    for (let i = 0; i < FN; i++) fp.set(fseed[i].slice(0, 3), i * 3); fgeo.attributes.position.needsUpdate = true; frame.placed = true;
  }
  if (!fly) { hold.position.y = HOLD_Y + Math.sin(t * 2.1) * 0.018 * m; hold.rotation.z = Math.sin(t * 1.4) * 0.035 * m; halo.material.opacity = (useBloom ? 0.1 : 0.2) + (Math.sin(t * 3) * 0.5 + 0.5) * (useBloom ? 0.12 : 0.22) * m; }
  if (hop >= 0) { const q = t - hop; if (q < 0.6) { const j = Math.sin(q / 0.6 * Math.PI); cat.position.y = 0.35 + j * 0.25; hat.position.y = 0.33 + j * 0.12; hat.scale.set(1 + j * 0.06, 1 - j * 0.1, 1 + j * 0.06); } else { cat.position.y = 0.35; hat.position.y = 0.33; hat.scale.set(1, 1, 1); hop = -1; } }
  // 말풍선: 사서 데스크에 있을 때 (또는 고양이를 누른 직후)
  const showSay = Math.abs(cu - 1) < 0.14 || t < sayHold;
  sayEl.classList.toggle('on', showSay);
  if (showSay) { head.getWorldPosition(v); v.y += 1.3; v.project(cam); sayEl.style.left = ((v.x + 1) / 2 * innerWidth) + 'px'; sayEl.style.top = Math.max((1 - v.y) / 2 * innerHeight, (innerWidth < 768 ? 62 : 12) + sayEl.offsetHeight) + 'px'; }
  // 그림자: PC 는 3장마다, 폰은 문이 움직이거나 고양이가 뛸 때만 다시 그림
  const sk = Math.round(open * 200) + (cat.position.y > 0.351 ? 1e4 : 0);
  if (COARSE ? sk !== frame.sk : (frame.n = (frame.n || 0) + 1) % 3 === 1) { R.shadowMap.needsUpdate = true; frame.sk = sk; }
  bookTick();
  if (useBloom) composer.render(); else R.render(scene, cam);
}
let useBloom = !COARSE; // 폰은 빛 번짐 없이 (화면 전체를 몇 번 더 그리는 무거운 효과)
halo.visible = !useBloom; // PC 는 빛 번짐 때문에 책 뒤 빛이 고양이 얼굴까지 번져 보여서 끔
resize(); measure();
const texs = new Set();
scene.traverse(o => { if (!o.material) return; [].concat(o.material).forEach(mt => ['map', 'emissiveMap'].forEach(k => mt[k] && texs.add(mt[k]))); });
texs.forEach(tx => R.initTexture(tx));
try { if (R.compileAsync) await R.compileAsync(scene, cam); } catch (e) {}
leaves.forEach(h => h.visible = false); H.classList.add('l3-ok');
{ // 정거장마다 한 번씩 미리 그려서 처음 들어갈 때 끊기지 않게
  const y0 = scrollY, keep = first;
  for (const k of [0, 2, 3, 4, 5]) { curP.getPoint(k / 5, v); curL.getPoint(k / 5, lp); cam.position.copy(v); cam.lookAt(lp); R.shadowMap.needsUpdate = true; if (useBloom) composer.render(); else R.render(scene, cam); await new Promise(r => requestAnimationFrame(r)); }
  first = keep; if (scrollY !== y0) first = true;
}
frame(0);
loadEl.classList.add('off'); window.__l3ready = true;
/* 폰이 힘들어하면 화질을 단계적으로 낮춤: 해상도 → 빛 번짐 끄기 */
let slow = 0, avgDt = 1 / 60, dpr = R.getPixelRatio();
const adapt = dt => {
  avgDt += (dt - avgDt) * 0.05;
  if (avgDt > 1 / 32) slow++; else slow = Math.max(0, slow - 2);
  if (slow < (COARSE ? 40 : 90)) return; slow = 0; avgDt = 1 / 45;
  if (dpr > 1.01) { dpr = Math.max(1, dpr - 0.25); R.setPixelRatio(dpr); resize(); }
  else if (useBloom) useBloom = false;
};
let lastY = -1;
(function loop() {
  requestAnimationFrame(loop);
  const dt = Math.min(clock.getDelta(), 0.12);
  if (document.hidden) return;
  if (!fly && still() && scrollY === lastY && hop < 0 && Math.abs(ptr.x - ptrS.x) < 1e-3 && Math.abs(ptr.y - ptrS.y) < 1e-3) return;
  lastY = scrollY; frame(dt); if (!still()) adapt(dt);
})();
}
