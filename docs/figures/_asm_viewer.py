#!/usr/bin/env python3
"""조립 뷰어 HTML 을 만든다 — _asm_view.json 을 통째로 품는 자체 완결 페이지.

  python3 _asm_data.py 1400     # 형상 데이터 먼저
  python3 _asm_viewer.py        # → docs/asm_viewer.html

색·서체는 arm_design.html 의 것을 그대로 쓴다. 같은 설계의 두 화면이므로
다른 정체성을 줄 이유가 없다. 소분류 색만 이 페이지가 새로 정하는데,
**카운터밸런스만 따뜻한 구리색**이고 나머지는 전부 차가운 회색-청록이다.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
D = json.load(open(os.path.join(HERE, "_asm_view.json"), encoding="utf-8"))

HTML = r"""<title>Scribe Arm 분해도</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap">
<style>
:root{
  --ground:#EDF1F2; --panel:#FFFFFF; --panel-2:#F6F9F9;
  --ink:#141A1B; --mut:#5C6A6C; --rule:#C6D0D1; --rule-2:#DDE5E6;
  --acc:#0C6C84; --acc-soft:#DCECF0; --hot:#BC4E16;
  --sky:0.94,0.96,0.97; --gnd:0.55,0.58,0.60; --bg3d:#E4EAEB;
  --shadow:0 1px 2px rgba(20,26,27,.06),0 8px 24px rgba(20,26,27,.07);
}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]){
    --ground:#101617; --panel:#171E20; --panel-2:#1C2426;
    --ink:#E4ECEC; --mut:#8B9B9D; --rule:#2B3638; --rule-2:#222C2E;
    --acc:#54B8CF; --acc-soft:#123038; --hot:#E28A56;
    --sky:0.30,0.35,0.38; --gnd:0.10,0.12,0.13; --bg3d:#0B1011;
    --shadow:0 1px 2px rgba(0,0,0,.4),0 8px 24px rgba(0,0,0,.35);
  }
}
:root[data-theme="dark"]{
  --ground:#101617; --panel:#171E20; --panel-2:#1C2426;
  --ink:#E4ECEC; --mut:#8B9B9D; --rule:#2B3638; --rule-2:#222C2E;
  --acc:#54B8CF; --acc-soft:#123038; --hot:#E28A56;
  --sky:0.30,0.35,0.38; --gnd:0.10,0.12,0.13; --bg3d:#0B1011;
  --shadow:0 1px 2px rgba(0,0,0,.4),0 8px 24px rgba(0,0,0,.35);
}
*{box-sizing:border-box}
body{
  margin:0; background:var(--ground); color:var(--ink);
  font:400 14px/1.5 "IBM Plex Sans KR","Noto Sans KR",system-ui,sans-serif;
  -webkit-font-smoothing:antialiased;
}
.app{display:grid; grid-template-columns:308px 1fr; height:100vh; min-height:520px}
/* ── 좌측 부품 트리 ─────────────────────────────────────── */
.rail{
  display:flex; flex-direction:column; min-height:0;
  background:var(--panel); border-right:1px solid var(--rule);
}
.rail-h{padding:18px 18px 14px; border-bottom:1px solid var(--rule-2)}
.eyebrow{
  font:500 10.5px/1 "IBM Plex Mono",monospace; letter-spacing:.14em;
  text-transform:uppercase; color:var(--acc); margin:0 0 7px;
}
.rail-h h1{margin:0; font:600 18px/1.25 inherit; letter-spacing:-.01em}
.rail-h p{margin:6px 0 0; font-size:12.5px; color:var(--mut); line-height:1.45}
.tree{flex:1; overflow-y:auto; overscroll-behavior:contain; padding:6px 0 10px}
.grp{border-bottom:1px solid var(--rule-2)}
.grp-h{display:flex; align-items:center; gap:9px; padding:0 16px 0 14px}
.grp-h:hover{background:var(--panel-2)}
.grp-t{
  display:flex; align-items:center; gap:9px; flex:1; min-width:0; border:0;
  background:none; color:inherit; font:600 12.5px/1 inherit; text-align:left;
  padding:11px 0; cursor:pointer;
}
.swatch{width:9px; height:9px; border-radius:2px; flex:none}
.grp-h .nm{flex:1; letter-spacing:-.005em}
.qty{font:400 11px/1 "IBM Plex Mono",monospace; color:var(--mut); font-variant-numeric:tabular-nums}
.caret{width:9px; height:9px; flex:none; color:var(--mut); transition:transform .15s}
.grp.closed .caret{transform:rotate(-90deg)}
.grp.closed .rows{display:none}
.rows{padding:0 0 8px}
.row{
  display:flex; align-items:center; gap:9px; padding:4px 16px 4px 30px;
  cursor:pointer; line-height:1.35;
}
.row:hover{background:var(--panel-2)}
.row.off .pid,.row.off .lbl{opacity:.38}
.pid{
  font:500 11px/1 "IBM Plex Mono",monospace; color:var(--acc);
  min-width:34px; flex:none;
}
.lbl{flex:1; font-size:12px; color:var(--ink); overflow:hidden; text-overflow:ellipsis; white-space:nowrap}
input[type=checkbox]{
  appearance:none; width:13px; height:13px; flex:none; margin:0; cursor:pointer;
  border:1.5px solid var(--rule); border-radius:3px; background:var(--panel);
  display:grid; place-content:center;
}
input[type=checkbox]:checked{background:var(--acc); border-color:var(--acc)}
input[type=checkbox]:checked::after{
  content:""; width:7px; height:4px; border:1.7px solid var(--panel);
  border-top:0; border-right:0; transform:rotate(-45deg) translate(0,-1px);
}
input[type=checkbox]:indeterminate{background:var(--acc); border-color:var(--acc)}
input[type=checkbox]:indeterminate::after{content:""; width:7px; height:0; border-top:1.7px solid var(--panel)}
:focus-visible{outline:2px solid var(--acc); outline-offset:2px}
.rail-f{
  padding:11px 16px; border-top:1px solid var(--rule-2);
  display:flex; flex-wrap:wrap; gap:7px; align-items:center;
}
.btn{
  border:1px solid var(--rule); background:var(--panel); color:var(--ink);
  border-radius:6px; padding:6px 10px; cursor:pointer;
  font:500 11.5px/1 inherit; white-space:nowrap;
}
.btn:hover{border-color:var(--acc); color:var(--acc)}
.btn.on{background:var(--acc); border-color:var(--acc); color:var(--panel)}
/* ── 3D 무대 ────────────────────────────────────────────── */
.stage{position:relative; min-width:0; background:var(--bg3d)}
canvas{display:block; width:100%; height:100%; touch-action:none; cursor:grab}
canvas.drag{cursor:grabbing}
.hud{
  position:absolute; top:14px; right:16px; text-align:right; pointer-events:none;
  font:400 11px/1.6 "IBM Plex Mono",monospace; color:var(--mut);
  font-variant-numeric:tabular-nums;
}
.hud b{color:var(--ink); font-weight:500}
.dock{
  position:absolute; left:16px; bottom:16px; right:16px;
  display:flex; flex-wrap:wrap; gap:10px; align-items:center;
  background:var(--panel); border:1px solid var(--rule); border-radius:9px;
  padding:9px 12px; box-shadow:var(--shadow);
}
.dock .cap{
  font:500 10.5px/1 "IBM Plex Mono",monospace; letter-spacing:.1em;
  text-transform:uppercase; color:var(--mut);
}
input[type=range]{
  appearance:none; width:150px; height:3px; border-radius:2px;
  background:var(--rule); outline:none; cursor:pointer;
}
input[type=range]::-webkit-slider-thumb{
  appearance:none; width:14px; height:14px; border-radius:50%;
  background:var(--acc); border:2px solid var(--panel); box-shadow:0 0 0 1px var(--acc);
}
input[type=range]::-moz-range-thumb{
  width:12px; height:12px; border-radius:50%; background:var(--acc);
  border:2px solid var(--panel);
}
.val{font:500 11.5px/1 "IBM Plex Mono",monospace; color:var(--ink);
     min-width:30px; font-variant-numeric:tabular-nums}
.sep{width:1px; height:20px; background:var(--rule-2); flex:none}
.grow{flex:1}
.note{position:absolute; left:16px; top:14px; max-width:320px;
      font-size:11.5px; line-height:1.5; color:var(--mut); pointer-events:none}
@media (max-width:860px){
  .app{grid-template-columns:1fr; grid-template-rows:minmax(0,42vh) 1fr}
  .rail{border-right:0; border-bottom:1px solid var(--rule)}
  .note{display:none}
}
</style>

<div class="app">
  <aside class="rail">
    <div class="rail-h">
      <p class="eyebrow">NAR Scribe Arm · REV 4</p>
      <h1>분해 조립도</h1>
      <p>체크를 끄면 그 부품이 사라진다. 분해 슬라이더는 부품을 각자의 링크
         원점에서 바깥으로 민다 — 축을 따라 쌓인 카트리지와 스프링 챔버가
         그때 벌어진다.</p>
    </div>
    <div class="tree" id="tree"></div>
    <div class="rail-f">
      <button class="btn" id="all">전부</button>
      <button class="btn" id="none">없음</button>
      <button class="btn" id="inner">속 보기</button>
      <button class="btn" id="cb">보상계만</button>
    </div>
  </aside>

  <main class="stage">
    <canvas id="cv"></canvas>
    <p class="note">끌어서 회전 · 휠로 확대 · Shift+끌기로 이동</p>
    <div class="hud" id="hud"></div>
    <div class="dock">
      <span class="cap">분해</span>
      <input type="range" id="ex" min="0" max="100" value="0">
      <span class="val" id="exv">0.00</span>
      <span class="sep"></span>
      <span class="cap">시점</span>
      <button class="btn" data-view="iso">등각</button>
      <button class="btn" data-view="front">정면</button>
      <button class="btn" data-view="side">측면</button>
      <button class="btn" data-view="top">평면</button>
      <span class="grow"></span>
      <button class="btn" id="reset">초기화</button>
    </div>
  </main>
</div>

<script id="asm" type="application/json">__DATA__</script>
<script>
"use strict";
const D = JSON.parse(document.getElementById("asm").textContent);
// 소분류 색. 차가운 회색-청록 위에 **카운터밸런스만 구리색**이다 —
// 이 팔에서 세 번 뒤집힌 곳이 거기이고, 시선이 먼저 가야 할 곳도 거기다.
const GC = ["#7C8D90","#9AA8A8","#5C6D78","#252B2D","#C6822F","#6E797A","#7C8460","#8A7060"];
const hex = h => [parseInt(h.slice(1,3),16)/255, parseInt(h.slice(3,5),16)/255,
                  parseInt(h.slice(5,7),16)/255];

/* ── 형상 버퍼 복원 ───────────────────────────────────────── */
const bin = atob(D.geom), U8 = new Uint8Array(bin.length);
for (let i = 0; i < bin.length; i++) U8[i] = bin.charCodeAt(i);

const cv = document.getElementById("cv");
const gl = cv.getContext("webgl", {antialias:true, alpha:false});
if (!gl) document.querySelector(".stage").innerHTML =
  '<p style="padding:40px;color:var(--mut)">이 브라우저가 WebGL 을 지원하지 않습니다.</p>';

const VS = `
attribute vec3 aPos; attribute vec3 aNrm;
uniform mat4 uP, uV, uM; uniform mat3 uN; uniform vec3 uLo, uSz;
varying vec3 vN, vW;
void main(){
  vec3 p = (aPos + 32768.0) / 65535.0 * uSz + uLo;
  vec4 w = uM * vec4(p, 1.0);
  vW = w.xyz; vN = uN * aNrm;
  gl_Position = uP * uV * w;
}`;
const FS = `
precision mediump float;
varying vec3 vN, vW;
uniform vec3 uCol, uEye, uSky, uGnd;
void main(){
  vec3 n = normalize(vN);
  vec3 v = normalize(uEye - vW);
  if (dot(n, v) < 0.0) n = -n;               // 간이화로 뒤집힌 면 보정
  vec3 l = normalize(vec3(-0.35, -0.75, 0.75));
  float d = max(dot(n, l), 0.0);
  float h = 0.5 + 0.5 * n.z;
  vec3 amb = mix(uGnd, uSky, h);
  float rim = pow(1.0 - max(dot(n, v), 0.0), 3.0);
  vec3 c = uCol * (0.34 * amb + 0.62 * d + 0.16) + rim * 0.10 * uSky;
  gl_FragColor = vec4(min(c, vec3(1.0)), 1.0);
}`;
function sh(t, src){
  const s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS))
    throw new Error("셰이더 컴파일 실패 — " + gl.getShaderInfoLog(s));
  return s;
}
const prog = gl.createProgram();
gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS));
gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS));
gl.bindAttribLocation(prog, 0, "aPos"); gl.bindAttribLocation(prog, 1, "aNrm");
gl.linkProgram(prog); gl.useProgram(prog);
const U = {};
for (const k of ["uP","uV","uM","uN","uLo","uSz","uCol","uEye","uSky","uGnd"])
  U[k] = gl.getUniformLocation(prog, k);

const vbo = gl.createBuffer();
gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
gl.bufferData(gl.ARRAY_BUFFER, U8, gl.STATIC_DRAW);
gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 12, 0);
gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.BYTE, true, 12, 8);
gl.enable(gl.DEPTH_TEST);

/* ── 카메라 ───────────────────────────────────────────────── */
const lo = D.bbox[0], hi = D.bbox[1];
const CEN = [ (lo[0]+hi[0])/2, (lo[1]+hi[1])/2, (lo[2]+hi[2])/2 ];
const SPAN = Math.max(hi[0]-lo[0], hi[1]-lo[1], hi[2]-lo[2]);
const HALF = [(hi[0]-lo[0])/2, (hi[1]-lo[1])/2, (hi[2]-lo[2])/2];
const FOV = 34;
// 화면비를 보고 조립품이 꽉 차게 거리를 잡는다. 세로로 긴 팔이라 좁은
// 창에서는 가로가, 넓은 창에서는 세로가 거리를 정한다.
function fitDist(){
  const a = Math.max(cv.clientWidth / Math.max(cv.clientHeight, 1), 0.4);
  const th = Math.tan(FOV * Math.PI / 360);
  const r = Math.hypot(HALF[0], HALF[1]);      // 회전해도 변하지 않는 가로 반경
  return Math.max(HALF[2] / th, r / (a * th)) * 1.22;
}
const HOME = {az:37, el:16, d:0, t:CEN.slice()};
let cam = JSON.parse(JSON.stringify(HOME));

function persp(fov, a, n, f){
  const t = 1/Math.tan(fov*Math.PI/360);
  return [t/a,0,0,0, 0,t,0,0, 0,0,(f+n)/(n-f),-1, 0,0,2*f*n/(n-f),0];
}
function look(e, c, up){
  const z = nrm([e[0]-c[0], e[1]-c[1], e[2]-c[2]]);
  const x = nrm(cross(up, z)), y = cross(z, x);
  return [x[0],y[0],z[0],0, x[1],y[1],z[1],0, x[2],y[2],z[2],0,
          -dot(x,e), -dot(y,e), -dot(z,e), 1];
}
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
function nrm(v){ const l=Math.hypot(v[0],v[1],v[2])||1; return [v[0]/l,v[1]/l,v[2]/l]; }
function eye(){
  const a = cam.az*Math.PI/180, e = cam.el*Math.PI/180;
  return [cam.t[0] + cam.d*Math.cos(e)*Math.cos(a),
          cam.t[1] + cam.d*Math.cos(e)*Math.sin(a),
          cam.t[2] + cam.d*Math.sin(e)];
}

/* ── 상태 ─────────────────────────────────────────────────── */
const vis = D.parts.map(() => true);
let explode = 0;

function theme(){
  const cs = getComputedStyle(document.documentElement);
  const num = n => cs.getPropertyValue(n).split(",").map(Number);
  return {sky:num("--sky"), gnd:num("--gnd"),
          bg:hex(cs.getPropertyValue("--bg3d").trim())};
}
let TH = theme();

function draw(){
  const dpr = Math.min(devicePixelRatio || 1, 2);
  const w = cv.clientWidth * dpr | 0, h = cv.clientHeight * dpr | 0;
  if (cv.width !== w || cv.height !== h){ cv.width = w; cv.height = h; }
  gl.viewport(0, 0, w, h);
  gl.clearColor(TH.bg[0], TH.bg[1], TH.bg[2], 1);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  const E = eye();
  if (!cam.d) cam.d = fitDist();
  gl.uniformMatrix4fv(U.uP, false, persp(FOV, w/h, SPAN*0.02, SPAN*12));
  gl.uniformMatrix4fv(U.uV, false, look(E, cam.t, [0,0,1]));
  gl.uniform3fv(U.uEye, E);
  gl.uniform3fv(U.uSky, TH.sky); gl.uniform3fv(U.uGnd, TH.gnd);
  let shown = 0, tri = 0;
  for (const it of D.inst){
    if (!vis[it.p]) continue;
    const p = D.parts[it.p], m = it.m, t = it.t, e = it.e;
    gl.uniformMatrix4fv(U.uM, false, [
      m[0],m[1],m[2],0, m[3],m[4],m[5],0, m[6],m[7],m[8],0,
      t[0]+e[0]*explode, t[1]+e[1]*explode, t[2]+e[2]*explode, 1]);
    gl.uniformMatrix3fv(U.uN, false, m);
    gl.uniform3fv(U.uLo, p.lo); gl.uniform3fv(U.uSz, p.sz);
    gl.uniform3fv(U.uCol, hex(GC[p.g]));
    gl.drawArrays(gl.TRIANGLES, p.first, p.count);
    shown++; tri += p.tri;
  }
  document.getElementById("hud").innerHTML =
    `<b>${shown}</b> / ${D.inst.length} 점 보임<br>${tri.toLocaleString()} 삼각형`;
}
let queued = false;
function render(){ if (queued) return; queued = true;
  requestAnimationFrame(() => { queued = false; draw(); }); }

/* ── 부품 트리 ────────────────────────────────────────────── */
const tree = document.getElementById("tree");
const CARET = '<svg class="caret" viewBox="0 0 10 10" aria-hidden="true">' +
  '<path d="M1 3.2 5 7.2 9 3.2" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>';
const gEls = [];
D.groups.forEach((g, gi) => {
  const idx = D.parts.map((p, i) => [p, i]).filter(([p]) => p.g === gi);
  if (!idx.length) return;
  const n = idx.reduce((s, [p]) => s + p.qty, 0);
  const el = document.createElement("section");
  el.className = "grp";
  el.innerHTML =
    `<div class="grp-h"><input type="checkbox" checked aria-label="${g.n} 전체">` +
    `<button class="grp-t" type="button">` +
    `<span class="swatch" style="background:${GC[gi]}"></span>` +
    `<span class="nm">${g.n}</span><span class="qty">${n}</span>${CARET}` +
    `</button></div><div class="rows"></div>`;
  const rows = el.querySelector(".rows");
  idx.forEach(([p, i]) => {
    const r = document.createElement("label");
    r.className = "row";
    r.innerHTML = `<input type="checkbox" checked><span class="pid">${p.id}</span>` +
      `<span class="lbl" title="${p.name}">${p.name}</span>` +
      `<span class="qty">${p.qty > 1 ? "×" + p.qty : ""}</span>`;
    const cb = r.querySelector("input");
    cb.addEventListener("change", () => {
      vis[i] = cb.checked; r.classList.toggle("off", !cb.checked); sync(); render();
    });
    rows.appendChild(r);
    p._row = r; p._cb = cb;
  });
  const gcb = el.querySelector(".grp-h input");
  gcb.addEventListener("change", () => {
    idx.forEach(([p, i]) => { vis[i] = gcb.checked; p._cb.checked = gcb.checked;
      p._row.classList.toggle("off", !gcb.checked); });
    sync(); render();
  });
  el.querySelector(".grp-t").addEventListener("click", () => el.classList.toggle("closed"));
  tree.appendChild(el);
  gEls.push({el, idx, gcb});
});
function sync(){
  for (const g of gEls){
    const on = g.idx.filter(([, i]) => vis[i]).length;
    g.gcb.checked = on > 0;
    g.gcb.indeterminate = on > 0 && on < g.idx.length;
  }
}
function setAll(v){
  D.parts.forEach((p, i) => { vis[i] = v; p._cb.checked = v;
    p._row.classList.toggle("off", !v); });
  sync(); render();
}
document.getElementById("all").onclick = () => setAll(true);
document.getElementById("none").onclick = () => setAll(false);
// 프리셋은 **속을 보는** 쪽이다. 골격과 튜브를 걷어내면 카트리지와
// 카운터밸런스가 드러난다 — 이 팔에서 궁금한 것이 거기 있다.
function only(keys){
  const K = new Set(keys);
  D.parts.forEach((p, i) => {
    const v = K.has(D.groups[p.g].k);
    vis[i] = v; p._cb.checked = v; p._row.classList.toggle("off", !v);
  });
  sync(); render();
}
document.getElementById("inner").onclick = () => only(["C","G","E","K"]);
document.getElementById("cb").onclick = () => only(["G"]);

/* ── 조작 ─────────────────────────────────────────────────── */
const ex = document.getElementById("ex"), exv = document.getElementById("exv");
ex.addEventListener("input", () => {
  explode = ex.value / 100 * 1.4;
  exv.textContent = explode.toFixed(2);
  render();
});
const VIEWS = {iso:[37,16], front:[90,0], side:[0,0], top:[0,88]};
document.querySelectorAll("[data-view]").forEach(b => b.onclick = () => {
  const [a, e] = VIEWS[b.dataset.view];
  cam.az = a; cam.el = e; cam.t = CEN.slice(); cam.d = fitDist(); render();
});
document.getElementById("reset").onclick = () => {
  cam = JSON.parse(JSON.stringify(HOME));
  cam.d = fitDist();
  ex.value = 0; explode = 0; exv.textContent = "0.00"; setAll(true);
};

let drag = null;
cv.addEventListener("pointerdown", e => {
  drag = {x:e.clientX, y:e.clientY, pan:e.shiftKey || e.button === 1};
  cv.setPointerCapture(e.pointerId); cv.classList.add("drag");
});
cv.addEventListener("pointermove", e => {
  if (!drag) return;
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  drag.x = e.clientX; drag.y = e.clientY;
  if (drag.pan){
    const a = cam.az * Math.PI / 180;
    const rt = [-Math.sin(a), Math.cos(a), 0];
    const s = cam.d * 0.0016;
    cam.t[0] -= rt[0]*dx*s; cam.t[1] -= rt[1]*dx*s; cam.t[2] += dy*s;
  } else {
    cam.az -= dx * 0.42;
    cam.el = Math.max(-88, Math.min(88, cam.el + dy * 0.35));
  }
  render();
});
const stop = e => { if (drag){ drag = null; cv.classList.remove("drag"); } };
cv.addEventListener("pointerup", stop); cv.addEventListener("pointercancel", stop);
cv.addEventListener("wheel", e => {
  e.preventDefault();
  cam.d = Math.max(SPAN*0.12, Math.min(SPAN*6, cam.d * Math.exp(e.deltaY * 0.0012)));
  render();
}, {passive:false});
addEventListener("resize", render);
matchMedia("(prefers-color-scheme:dark)").addEventListener("change", () => {
  TH = theme(); render();
});
sync(); render();
</script>
"""

out = os.path.join(DOCS, "asm_viewer.html")
open(out, "w", encoding="utf-8").write(HTML.replace("__DATA__", json.dumps(D)))
print(f"{out}  {os.path.getsize(out):,} bytes")
print(f"  부품 {len(D['parts'])}종 · 인스턴스 {len(D['inst'])}점 · "
      f"{D['tri']:,} 삼각형")
