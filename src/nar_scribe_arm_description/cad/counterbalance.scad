// 중력 보상 — 무영장력(zero free length) 인장 코일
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
//
// J2·J4 는 **무영장력**이다. τ = k·a·b·sin φ 로 중력의 sin 을 기하학이
// 직접 만든다 — 캠처럼 깎아서 만드는 것이 아니라 A·B 두 점의 위치가 만든다.
// 자유장 0 은 스프링 하나로 만드는 물건이 아니라 케이블로 만든다: 코일을
// 링크 옆에 눕히고 케이블을 B 의 시브로 빼서, 턴버클로 "|AB| = 0 일 때
// 코일이 자유장" 이 되게 맞춘다. 그러면 코일 몸통은 L0 + |AB| 이고, REV 2
// 초안이 못 쓴다고 했던 8.7 : 1 신장은 실제로는 2.4 : 1 이 된다.
//
// 가스 스프링에서 되돌아온 이유는 **마찰**이다. 질소 가스 스프링의 로드 씰
// 마찰은 힘의 3~10 % 이고, 1,551 N 이면 캠 반경 52 mm 를 지나 관절에서
// 2.4~8.1 N·m 의 히스테리시스가 된다 — 수용 시험 7 의 판정선 2 N(팁)을
// 모델이 아니라 씰이 깨는 것이다. 코일은 시브·케이블 마찰뿐이라 그 자리가
// 0.9~1.3 N·m 다. 온도도 10 배 낫다 (가스 0.3 %/℃ · 강 G 0.03 %/℃).
//
// 대신 정확하지 않다. 케이블이 B 에서 꺾여야 하고 시브를 감는 호가 φ 에
// 따라 변한다 — 그 항이 무영장력을 깨뜨린다. 남는 잔여토크는 build_cad.py
// 가 정확 모델로 계산해 _cam.json 에 적는다. 0 이 아니지만 **반복된다**.
include <cartridge.scad>
include <gen_spring.scad>

// ── G1/G4 인장 코일 스프링 (J2 · J4) ────────────────────────────
// 치수는 손으로 적지 않는다. build_cad.py 가 (a, b, k) 를 풀 때 선경·평균경·
// 코일수가 함께 정해지고 gen_spring.scad 가 [d, D, n, L0, 전장, 접힘수] 로
// 넘긴다. 여기 그려지는 것은 **최대 신장 상태** 다 — 간섭은 거기서 난다.
//
// 코일은 linear_extrude 의 twist 로 만든다. 단면이 나선 축이 아니라 수평면에
// 놓이므로 단면적이 1/cos(나선각) 만큼 부푸는데, 나선각을 10° 이하로 묶어
// 두었으므로 그 오차는 1.5 % 다. 구를 쭉 늘어놓는 것보다 삼각형이 훨씬 적다.
module coil(d, D, n, len) {
  linear_extrude(height=len, twist=-360*n, slices=max(48, ceil(n*10)), convexity=8)
    translate([D/2, 0]) circle(d=d, $fn=12);
}

// 훅(고리) 대신 나사 플러그다. 인장 스프링의 파손은 거의 항상 굽은 고리에서
// 나고, 그 자리는 몸통보다 허용응력이 절반이다. 끝 코일에 박는 나사 플러그로
// 응력을 몸통으로 되돌린다.
//
// 플러그는 통짜 원반이 아니라 **스포크 3개짜리 거미**다. 통짜로 그렸더니 C 가
// 큰(보어가 넓은) 코일에서 끝단 8개가 코일 자체만큼 무거웠고, 그 무게가 다시
// 중력 토크로 돌아왔다. 부피식은 build_cad.py 의 spr_end_vol 과 같은 식이다 —
// 최적화가 끝단 값을 모르면 보어만 넓은 이상한 스프링을 고른다.
module plug(d, D) {
  ro = (D - d)/2; rim = 1.6*d; h = 2.2*d;
  union() {
    difference() {                                   // 나사산이 잡히는 림
      cylinder(h=h, d=2*ro, $fn=28);
      translate([0, 0, -1]) cylinder(h=h+2, d=2*(ro-rim), $fn=28);
    }
    for (i = [0 : 2]) rotate([0, 0, 120*i])          // 스포크
      translate([-0.9*d, 0, 0]) cube([1.8*d, ro, 0.6*h]);
    cylinder(h=h, d=3*d, $fn=20);                    // 허브
    translate([0, 0, h]) difference() {              // 아이렛
      union() {
        cylinder(h=1.2*d, d=2.4*d, $fn=20);
        translate([0, 0, 1.2*d]) rotate([90, 0, 0])
          cylinder(h=1.6*d, d=2.6*d, center=true, $fn=20);
      }
      translate([0, 0, 1.2*d]) rotate([90, 0, 0])
        cylinder(h=3*d, d=1.1*d, center=true, $fn=16);
    }
  }
}

// 팩은 링크 중심선을 기준으로 **좌우 대칭**이다. 가스 스프링은 한쪽에만
// 달려 있어 1,551 N × 66 mm ≈ 103 N·m 를 관절 베어링이 모멘트로 받았다.
// 코일은 싸서 두 가닥으로 나눌 수 있으므로 그 모멘트가 0 이 된다.
function pack_od(sp)   = sp[1] + sp[0];                     // 코일 외경
function pack_off(d_tube, sp) = d_tube/2 + pack_od(sp)/2 + 8;   // 가닥 축 ±y
function fold_pitch(sp) = pack_od(sp) + 8;                 // 접힌 가닥 간격 (x)

module spring_pack(sp, d_tube) {
  d = sp[0]; D = sp[1]; n = sp[2]; len = sp[4]; nser = sp[5]; npar = sp[6];
  body = len - 2*(3.4*d);
  off = pack_off(d_tube, sp);
  fp  = fold_pitch(sp);
  for (sy = (npar == 1) ? [-1] : [-1, 1])
    for (i = [0 : nser-1])
      translate([(i - (nser-1)/2) * fp, sy*off, 0]) {
        translate([0, 0, 3.4*d]) coil(d, D, n, body);
        translate([0, 0, 3.4*d]) mirror([0, 0, 1]) plug(d, D);
        translate([0, 0, len - 3.4*d]) plug(d, D);
      }
}
module g1_spring_j2() { spring_pack(SPR_J2, D2); }
module g4_spring_j4() { spring_pack(SPR_J4, D3); }

// ── G2/G5 스프링 팩 브래킷 — 코일을 튜브 옆에 잡는다 ─────────────
// 반쪽 클램프로 CFRP 튜브를 감싸고, 팔꿈치 쪽 끝에서 코일 한쪽을 문다.
// 접은 팩(nser = 2)이면 이 끝이 **접힘 요크**다 — 두 가닥을 하나로 잇는
// 떠 있는 부재라 여기에 고정 볼트가 없다. 케이블은 반대쪽에서 나간다.
module pack_bracket(d_tube, sp) {
  d = sp[0]; D = sp[1]; nser = sp[5]; npar = sp[6];
  off = pack_off(d_tube, sp);
  fp  = fold_pitch(sp);
  sides = (npar == 1) ? [-1] : [-1, 1];
  bar = fp*(nser - 1) + 34;                  // 요크 바 길이 (x)
  difference() {
    union() {
      tube(28, d_tube + 24, d_tube + FIT);   // 반쪽 클램프 링
      for (sy = [-1, 1])                     // 볼트 러그
        translate([-9, sy*(d_tube/2 + 2), 0]) cube([18, 10, 28]);
      for (sy = sides) {
        translate([-11, (sy > 0 ? d_tube/2 : -off - 13), 6])
          cube([22, off - d_tube/2 + 13, 14]);              // 팔
        translate([-bar/2, sy*off - 13, 0]) cube([bar, 26, 16]);   // 요크 바
      }
    }
    for (sy = sides) for (i = [0 : nser-1])  // 플러그 핀 구멍
      translate([(i - (nser-1)/2)*fp, sy*off, 8]) rotate([0, 90, 0])
        cylinder(h=bar + 20, d=d*1.15, center=true, $fn=16);
    for (sy = [-1, 1])                       // 클램프 볼트
      translate([0, sy*(d_tube/2 + 7), -1]) cylinder(h=30, d=5.2, $fn=16);
  }
}
module g2_bracket_j2() { pack_bracket(D2, SPR_J2); }
module g5_bracket_j4() { pack_bracket(D3, SPR_J4); }

// ── G3/G6 시브 암 — 무영장력의 B 점 ─────────────────────────────
// 관절축에서 링크 *뒤* 로 b 만큼 뻗어 시브를 얹는다. 이 팔의 길이가 곧
// 보상 법칙의 b 이므로 임의로 정할 수 없다 — gen_spring.scad 가 준다.
// 케이블 장력이 계측 베어링을 지나지 않도록, 암은 요크의 하중경로 보스에
// 물리고 카트리지 플랜지에는 닿지 않는다. 시브는 암이 품는다.
module sheave(rB) {
  difference() {
    union() {
      cylinder(h=9, d=rB*2+9, $fn=36);
      translate([0, 0, 1.5]) cylinder(h=6, d=rB*2+16, $fn=36);
    }
    translate([0, 0, -1]) cylinder(h=11, d=6.4, $fn=20);
    translate([0, 0, 4.5]) rotate_extrude($fn=36)
      translate([rB+8, 0]) circle(d=3.6, $fn=10);
  }
}

// 팔은 **가운데 포크 한 쌍**이고, 좌우 시브는 B 에 가로지른 핀이 함께 받는다.
// 처음에는 좌우로 팔을 두 벌 뻗었는데 알루미늄이 0.8 kg 이 나왔다 — 그 무게가
// 그대로 중력 토크로 돌아온다. 팔을 가운데로 모으고 핀을 늘리면 0.4 kg 이다.
module sheave_arm(zfl, sp, d_tube) {
  b = zfl[1]; rB = zfl[2]; npar = sp[6];
  off = pack_off(d_tube, sp);
  ear = 8; half = 20;                        // 포크 판 두께 · 포크 반간격
  sides = (npar == 1) ? [-1] : [-1, 1];
  difference() {
    union() {
      rotate([90, 0, 0])                     // 축 보스 (관절축 = y)
        cylinder(h=2*(half + ear), d=44, center=true, $fn=36);
      for (se = [-1, 1])                     // 가운데 포크 2장
        translate([0, se*(half + ear/2), 0]) rotate([90, 0, 0])
          linear_extrude(height=ear, center=true)
            hull() { circle(d=42, $fn=32); translate([0, b]) circle(d=26, $fn=24); }
      translate([0, 0, b]) rotate([90, 0, 0])          // B 의 가로 핀
        cylinder(h=2*(off + 10), d=15, center=true, $fn=24);
    }
    rotate([90, 0, 0]) cylinder(h=400, d=32, center=true, $fn=32);   // 샤프트 관통
    for (i = [0 : 3]) {                                              // 하중경로 볼트
      an = 90*i + 45;
      translate([19*cos(an), 0, 19*sin(an)]) rotate([90, 0, 0])
        cylinder(h=120, d=4.2, center=true, $fn=12);
    }
  }
  for (sy = sides)                            // 시브는 팔이 품는다
    translate([0, sy*off - 4.5, b]) rotate([-90, 0, 0]) sheave(rB);
}
module g3_sheave_arm_j2() { sheave_arm(ZFL_J2, SPR_J2, D2); }
module g6_sheave_arm_j4() { sheave_arm(ZFL_J4, SPR_J4, D3); }

// ── G7 머신드 코일 스프링 (J6) — FARO 부품 그대로 ────────────────
// J6 토크가 작아 통쇠 코일로 충분하다. 벽을 얇게(t 4) 잡아 k 를 낮췄다.
module g7_machined_spring_j6() {
  // 표시용이라 분할을 낮춘다. 실물은 통쇠 절삭이라 분할 개념이 없다.
  $fn = 40;
  machined_spring(od=44, id=36, endh=5, coilh=30, turns=4, slot=72);
}

// ── G8 케이블 시브 (단품 도면용) ────────────────────────────────
// 홈 반경 8 mm. Ø3 벡트란 로프에 D/d = 5.3 이다 — 강 와이어로프였다면
// D/d ≥ 15 라 시브가 Ø45 가 되고, 그러면 감김 호의 변화가 커져 잔여토크가
// 4.9 N·m 로 올라간다. 시브를 작게 유지하는 것이 로프 재질을 정했다.
// 조립에서는 시브 암(G3/G6)이 품으므로 여기서는 단품으로만 남긴다.
module g8_sheave() { sheave(ZFL_J2[2]); }

// ── G9 케이블 앵커 클레비스 + 턴버클 — 고정측 A ──────────────────
// 무영장력의 A 점이자 유일한 조정 지점이다. 턴버클이 케이블 길이를 바꾸면
// "|AB| = 0 일 때 자유장" 조건이 옮겨간다 — 캠은 한 번 깎으면 끝이지만
// 이쪽은 조립 후 잔여토크를 재면서 맞출 수 있다. 좌우 두 가닥을 한 부재가
// 받으므로 관절에는 순수 반력만 남고 모멘트가 생기지 않는다.
module anchor_pair(d_tube, sp) {
  off = pack_off(d_tube, sp);
  difference() {
    union() {
      translate([-19, -off - 13, 0]) cube([38, 2*off + 26, 12]);   // 소켓 취부 바
      for (sy = [-1, 1]) translate([0, sy*off, 12]) {
        cylinder(h=22, d=17, $fn=24);
        translate([0, 0, 22]) for (sx = [-1, 1])
          translate([sx*6 - 3, -5, 0]) cube([6, 10, 19]);          // 클레비스 귀
      }
    }
    for (sy = [-1, 1]) for (sx = [-1, 1])
      translate([sx*13, sy*(off + 7), -1]) cylinder(h=14, d=5.2, $fn=16);
    for (sy = [-1, 1]) translate([0, sy*off, 14]) {
      cylinder(h=20, d=9, $fn=20);                                 // 턴버클 나사부
      translate([0, -20, 36]) rotate([-90, 0, 0])
        cylinder(h=40, d=6.2, $fn=16);                             // 클레비스 핀
    }
  }
}
module g9_anchor_j2() { anchor_pair(D2, SPR_J2); }
module g9_anchor_j4() { anchor_pair(D3, SPR_J4); }
