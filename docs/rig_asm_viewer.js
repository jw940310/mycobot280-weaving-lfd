"use strict";
const D = JSON.parse(document.getElementById("asm").textContent);
// 소분류 색. 차가운 회색 위에 **관절 암만 구리색**이다 — 이 리그에서
// REV 3→5 사이에 세 번 바뀐 곳이 거기이고, 시선이 먼저 가야 할 곳도 거기다.
// 말단은 둘로 갈라진다. 검은 쪽은 **우리가 만드는 홀더**, 밝은 회색은
// **사는 용접기** — 설계자가 치수를 정하는 경계가 그 색 경계다.
const GC = ["#7C8D90","#68757A","#5C6D78","#8A7060","#9AA8A8","#C6822F","#2A3134","#B4BABD","#7C8460"];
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
// 리그는 가로(스팬 2400)로도 세로(마스트 상단 2810)로도 크다. 분해하면
// 양쪽으로 더 벌어지므로 여유를 조금 크게 잡는다.
function fitDist(){
  const a = Math.max(cv.clientWidth / Math.max(cv.clientHeight, 1), 0.4);
  const th = Math.tan(FOV * Math.PI / 360);
  const r = Math.hypot(HALF[0], HALF[1]);      // 회전해도 변하지 않는 가로 반경
  return Math.max(HALF[2] / th, r / (a * th)) * 1.30;
}
const HOME = {az:34, el:14, d:0, t:CEN.slice()};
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
// 프리셋은 **경계를 보는** 쪽이다. 이 리그의 설계 논점이 전부
// "어디까지가 매크로이고 어디부터가 팔인가" 에 걸려 있다.
function only(keys){
  const K = new Set(keys);
  D.parts.forEach((p, i) => {
    const v = K.has(D.groups[p.g].k);
    vis[i] = v; p._cb.checked = v; p._row.classList.toggle("off", !v);
  });
  sync(); render();
}
document.getElementById("macro").onclick = () => only(["F","B","R","P","Z"]);
document.getElementById("arm").onclick = () => only(["A","E","T"]);
document.getElementById("torch").onclick = () => only(["E","T"]);

/* ── 조작 ─────────────────────────────────────────────────── */
const ex = document.getElementById("ex"), exv = document.getElementById("exv");
ex.addEventListener("input", () => {
  explode = ex.value / 100 * 1.4;
  exv.textContent = explode.toFixed(2);
  render();
});
const VIEWS = {iso:[34,14], front:[90,0], side:[0,0], top:[0,88]};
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
