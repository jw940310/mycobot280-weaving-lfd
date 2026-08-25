// 중력 보상
//
// FARO 는 짧은 힌지 관절(short joint 18) 안에 통쇠에서 깎은 머신드 코일
// 스프링을 힌지축과 동축으로 넣고, 넓은 양단 링이 샤프트와 하우징 측면에
// 물리고 락킹 포스트 3개가 소켓 조인트의 홈에 들어간다. 포스트 하나는
// 나사로 원주 방향 위치를 바꿔 와인드업을 맞춘다 (US 6,904,691).
//
// 그 방식을 J6 에는 그대로 쓰고, J2·J4 에는 쓰지 않았다. 이유:
// 비틀림 스프링은 τ = k·θ 이고 중력은 τ = m·g·L·sin φ 라서 90° 에서 맞추면
// 30° 에서 8.5 N·m 가 남는다. FARO 는 프로브가 0.2 kg 이라 그 잔차가
// 손에 안 느껴지지만, 우리는 3.7 kg 토치라 용접사가 시연 내내 팔과 싸운다.
// J2·J4 는 제로 프리렝스 인장 스프링(τ = k·a·b·sin φ)으로 sin 을 정확히
// 따라가게 하고, 대신 FARO 처럼 캐니스터를 밖에 달지 않고 소켓 주철과
// 튜브 안쪽에 넣는다.
include <cartridge.scad>

// ── G1/G4 인장 스프링 (J2 · J4) ──────────────────────────────────
// 표시용 코일. 실제 사양(자유장·강성·프리로드)은 build_cad.py 가 캠 프로파일을
// 역산할 때 함께 정하고 문서 표로 나간다.
module coil_spring(d_out, wire, len, turns) {
  linear_extrude(height=len, twist=-360*turns, slices=ceil(turns*14), convexity=8)
    translate([(d_out-wire)/2, 0]) circle(d=wire, $fn=14);
}
module g1_spring_j2() { coil_spring(34, 5.0, 150, 26); }
module g4_spring_j4() { coil_spring(28, 4.2, 132, 26); }

// ── G2/G5 앵커 — 스프링 한쪽을 고정 링크에 잡는다 ────────────────
module anchor(d, b) {
  difference() {
    union() { translate([-b/2,-b/2,0]) cube([b,b,12]);
              translate([0,0,12]) cylinder(h=8, d=d); }
    translate([0,0,14]) rotate([90,0,0]) cylinder(h=b+2, d=7, center=true);
    for (sx=[-1,1]) translate([sx*b*0.3, 0, -1]) cylinder(h=11, d=5.2);
  }
}
module g2_anchor_j2() { anchor(26, 34); }
module g5_anchor_j4() { anchor(24, 30); }

// ── G7 머신드 코일 스프링 (J6) — FARO 부품 그대로 ────────────────
// J6 토크가 작아 통쇠 코일로 충분하다. 벽을 얇게(t 4) 잡아 k 를 낮췄다.
module g7_machined_spring_j6() {
  // 표시용이라 분할을 낮춘다. 실물은 통쇠 절삭이라 분할 개념이 없다.
  $fn = 40;
  machined_spring(od=44, id=36, endh=5, coilh=30, turns=4, slot=72);
}

// ── G3/G6 캠 — 프로파일은 build_cad.py 가 역산해 gen_cam.scad 로 낸다 ──
// 계측 베어링과 하중경로를 분리한다: 케이블 장력이 인코더·베어링을 지나지
// 않도록 캠이 별도 핀으로 받는다.
include <gen_cam.scad>
module cam_from_profile(prof, t, bore) {
  difference() {
    linear_extrude(height=t) polygon(prof);
    translate([0,0,-1]) cylinder(h=t+2, d=bore);
    for (i=[0:3]) rotate([0,0,90*i+45])
      translate([(bore+15)/2, 0, -1]) cylinder(h=t+2, d=4.2);
    translate([0,0,t*0.35]) linear_extrude(height=t)   // 케이블 홈
      difference() { offset(r=-2.5) polygon(prof); offset(r=-6.5) polygon(prof); }
  }
}
module g3_cam_j2() { cam_from_profile(CAM_J2, 16, cart("A")[2]+2); }
module g6_cam_j4() { cam_from_profile(CAM_J4, 13, cart("B")[2]+2); }

// ── G8 케이블 아이들러 풀리 ──────────────────────────────────────
module g8_idler() {
  difference() {
    union() {
      tube(12, 34, 9);
      translate([0,0,2]) tube(8, 40, 30);            // 케이블 홈 어깨
    }
    translate([0,0,3.5]) rotate_extrude() translate([17,0]) circle(d=5.5);
  }
}
