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
// J2·J4 는 캠+케이블+가스 스프링이다. 캠이 τ(φ)/F(x) 를 직접 구현하므로
// 스프링의 힘 특성이 무엇이든 sin 을 정확히 따라간다. 스프링은 소켓 주철
// 옆이 아니라 CFRP 튜브 *안* 에 들어간다 — 초안은 주철 밖에 매달려 있었고
// (포함 판정 12 %/8 %), 실제 길이를 넣으면 애초에 들어가지도 않았다.
include <cartridge.scad>

// ── G1/G4 가스 스프링 (J2 · J4) ──────────────────────────────────
// 치수는 손으로 적지 않는다. build_cad.py 가 캠을 역산할 때 스트로크가 함께
// 정해지고 gen_cam.scad 가 [스트로크, 신장전장, 튜브경, 로드경] 으로 넘긴다.
//
// 코일에서 가스로 바꾼 이유는 힘의 비다. 계산된 인장 코일은 프리로드 37 N
// 에서 최대 1,424 N 까지 38배로 올라간다. 그 사양의 실제 스프링은 몸통
// 230 mm 에 신장 173 mm(76 %)라 영구변형 없이 못 쓰고, 최대 전장 478 mm 가
// 어깨 기둥 200 mm 에 들어가지도 않는다. 가스 스프링은 힘비가 1.35 뿐이라
// 신장 393 mm 로 끝나고 상완 튜브(430) 안에 그대로 들어간다.
module gas_spring(gs) {
  S = gs[0]; L = gs[1]; dt = gs[2]; dr = gs[3];
  eye  = 11;                   // 아이렛 중심 높이
  neck = 6;                    // 아이렛 중심에서 몸통까지 — 핀 구멍이 접합면에
                               // 닿으면 CGAL 이 비다양체를 낸다. 띄워 둔다.
  body = S + 40;               // 실린더 몸통
  module eyelet() {
    difference() {
      union() {
        rotate([90,0,0]) cylinder(h=8, d=18, center=true);
        cylinder(h=eye+neck, d=dr+4);
      }
      rotate([90,0,0]) cylinder(h=10, d=8.2, center=true);
    }
  }
  translate([0,0,eye]) eyelet();
  // 실린더는 얇은 벽 관이다 — 안은 질소·오일이지 통쇠가 아니다. 통짜로
  // 그리면 839 g 이 나와 실제 400~500 g 급을 두 배로 잡는다.
  translate([0,0,eye+neck]) difference() {
    cylinder(h=body, d=dt);
    translate([0,0,8]) cylinder(h=body-18, d=dt-4);
  }
  translate([0,0,eye+neck+body])
    cylinder(h=L-2*(eye+neck)-body, d=dr);              // 로드
  translate([0,0,L-eye]) mirror([0,0,1]) eyelet();
}
module g1_spring_j2() { gas_spring(GS_J2); }
module g4_spring_j4() { gas_spring(GS_J4); }

// ── G2/G5 앵커 브래킷 — 가스 스프링을 튜브 옆에 잡는다 ───────────
// 튜브 안이 아니라 옆이다. 가스 스프링은 질소가 새면 교체하는 소모품이라
// 접착된 CFRP 튜브 안에 묻으면 손댈 수가 없다. 반쪽 클램프로 튜브를 감싸고
// 클레비스가 실린더 쪽 아이렛을 문다 — 로드 쪽은 케이블만 붙는 자유단이다.
module anchor(d_tube, d_gas) {
  off = d_tube/2 + d_gas/2 + 4;            // 스프링 축 오프셋
  difference() {
    union() {
      difference() {                       // 튜브 반쪽 클램프
        translate([-17, -(d_tube/2+10), 0]) cube([34, d_tube+20, 34]);
        translate([0,0,-1]) cylinder(h=36, d=d_tube+FIT);
      }
      for (sy=[-1,1])                      // 클레비스 귀 2장 (−z 쪽)
        translate([-6, -off+sy*7-3, -22]) cube([12, 6, 30]);
      translate([-6, -off-3, -4]) cube([12, off-d_tube/2+3, 12]);   // 목
    }
    translate([0,-off,-14]) rotate([0,90,0])
      cylinder(h=40, d=8.2, center=true);                           // 클레비스 핀
    for (sy=[-1,1])                                                 // 클램프 볼트
      translate([0, sy*(d_tube/2+6), 5]) cylinder(h=32, d=5.2);
  }
}
module g2_anchor_j2() { anchor(D2, GS_J2[2]); }
module g5_anchor_j4() { anchor(D3, GS_J4[2]); }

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
