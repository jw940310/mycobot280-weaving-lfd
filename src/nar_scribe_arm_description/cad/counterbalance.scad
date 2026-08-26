// 중력 보상 — 힌지 안 동축 머신드 코일 토션 스프링 (FARO US 6,904,691 그대로)
//
// 특허의 배치는 이렇다. 짧은 힌지 관절(short joint 18) 안에 통쇠에서 깎은
// 코일 스프링을 **힌지축과 동축으로** 넣고, 넓은 양단 링이 각각 고정측과
// 회전측에 물린다. 락킹 포스트 3개가 그 물림을 만들고, 그 중 하나가 원호
// 슬롯 안에서 접선 나사에 밀려 와인드업(프리로드)을 맞춘다.
//
// REV 3 까지 J2·J4 는 이 방식을 쓰지 않았다. 캠+케이블+가스 스프링이었다가
// 무영장력 인장 코일로 갔는데, 둘 다 카운터밸런스가 **몸체 밖** 으로 나왔다 —
// 축 뒤로 148 mm 뻗은 시브 암, 튜브 옆에 눕힌 스프링 팩, 어깨의 앵커
// 브래킷. 팔 폭이 85 → 165 mm 가 됐다. 특허 구조를 재현한다면서 카운터
// 밸런스만 밖에 매달린 꼴이라 REV 4 에서 되돌렸다.
//
// 되돌리며 무엇을 내주는지는 분명히 해 둔다. 토션 스프링은 τ = τ0 + k·φ
// 이고 중력은 τ = m·g·r·sin φ 다. 직선으로 사인을 못 따라간다 — 최적
// 맞춤은 k = 0 (정토크)이고 그때도 30~150° 구간에서 팁 15.3 N 이 남는다.
// 실물은 k > 0 이라 더 크다. 이 잔여는 **용접사가 든다**. 그래도 되는
// 이유는 원래 작업이 그렇기 때문이다 — 토치 자중 9.9 N 을 어차피 들고
// 용접한다. 완전 보상은 토치까지 지워서 시연을 오히려 왜곡한다.
//
// k 를 낮추는 길은 코일을 길게(n↑) 굵은 지름으로(D↑) 감는 것뿐인데 둘 다
// 소켓이 커지는 대가다. 자리는 params.scad 의 MS2_CH_* / MS4_CH_* 가 정하고,
// 그 안에서 (t, b, n) 을 고르는 것은 build_cad.py 의 tors_solve 다.
//
// 리본은 마레이징 300 (ASTM A538 Grade C) 이다. 17-4PH 로도 되지만 허용
// 굽힘이 900 → 1400 MPa 로 올라가면 같은 자리에서 리본을 얇게 감을 수 있고,
// 그만큼 n 이 늘어 k 가 내려간다 — 팁 잔여 23.3 → 18.6 N 이 그 차이다.
include <cartridge.scad>
include <gen_spring.scad>

// ms = [od, id, coilh, turns, slota, endh] — gen_spring.scad 가 준다.
//
// 좌표는 **피치 보스 프레임** 이다: z = 0 이 관절축, +Z 가 챔버 쪽(+Y).
// 카트리지 하우징이 ±cart[1]/2 를 쓰므로 챔버는 그 위에서 시작한다.
//   z = c/2      챔버 턱 (하우징 보어 Ø c[0] → 챔버 보어로 넓어지는 자리)
//   +10          스프링 아래 링      +2·endh+coilh 위 링 끝
//   +8           아버 구동 플랜지    +13          커버
function ms_len(ms)      = 2 * ms[5] + ms[2];        // 스프링 전장
function ms_plate_t()    = 10;                       // 조정 플레이트 두께
function ms_z0(cs)       = cart(cs)[1] / 2;          // 조정 플레이트 밑면 = 챔버 턱
function ms_spr_z(cs)    = ms_z0(cs) + ms_plate_t(); // 스프링 아래 링 밑면
function ms_top(cs, ms)  = ms_spr_z(cs) + ms_len(ms);// 스프링 위끝 = 구동 플랜지 밑면
function ms_cover_z(cs, ms) = ms_top(cs, ms) + 9;    // 커버 플랜지 밑면
function ms_cham(ms)     = ms[0] + 2 * MS_CH_GAP;    // 챔버 보어
function ms_chax(cs, ms) = ms_cover_z(cs, ms) + 7 - cart(cs)[1] / 2;   // 챔버 길이

// ── G1/G4 머신드 코일 스프링 ────────────────────────────────────
// 통쇠 절삭이라 실물에는 분할 개념이 없다. 표시용 분할을 낮춰 둔다 — 리본이
// 20 감김을 넘어서 $fn 을 올리면 삼각형이 링크 하나를 통째로 넘어선다.
module ms_spring(ms) {
  $fn = 32;
  machined_spring(od=ms[0], id=ms[1], endh=ms[5], coilh=ms[2],
                  turns=ms[3], slota=ms[4]);
}
module g1_spring_j2() { ms_spring(MS_J2); }
module g4_spring_j4() { ms_spring(MS_J4); }

// ── G2/G5 스프링 아버 — 회전측 하중경로 ─────────────────────────
// 스프링 토크를 **요크로 직접** 넘긴다. 카트리지 샤프트가 아니라 그 중공
// 보어를 관통해 요크 허브에 물리므로, 보상 토크가 계측 베어링과 인코더
// 디스크를 지나지 않는다 — 특허가 카운터밸런스를 힌지 관절에 따로 두는
// 이유가 이것이고, 하중경로 분리(§11 4b)를 형상으로 지킨다.
//
// Ø30 봉의 비틀림 변형은 74 N·m 에서 0.10° 다. 그 각도는 스프링 와인드업에
// 더해질 뿐 인코더 뒤쪽이라 계측에 들어오지 않는다.
function ms_arbor_d(cs)  = cart(cs)[3] - MS_ARBOR_GAP;          // 샤프트 보어 안
function ms_arbor_id(cs) = ms_arbor_d(cs) - 2 * MS_ARBOR_W;

module spring_arbor(cs, ms) {
  c    = cart(cs);
  ad   = ms_arbor_d(cs);
  hub  = 14;                          // pitch_yoke 의 허브 두께와 같아야 한다
  zy   = -(c[1] / 2 + hub);           // 요크 허브 바깥면
  ztop = ms_top(cs, ms);              // 구동 플랜지 밑면 = 스프링 위끝
  bc   = (ms[0] + ms[1]) / 2;         // 링 중심원 = 락킹 포스트 원
  fr   = ms_cham(ms) / 2 - 4;         // 구동 플랜지 반경 — 챔버 보어 안
  difference() {
    union() {
      translate([0, 0, zy]) cylinder(h=ztop + 8 - zy, d=ad);
      translate([0, 0, zy]) cylinder(h=9, d=c[2] + 16);    // 요크 체결 플랜지
      // 구동 플랜지. 지름은 **챔버 보어에서 뺀다** — 이 플랜지는 회전측이라
      // 고정된 챔버 살 안에서 돌아야 한다. 스프링 외경에 맞추면 4 mm 가 모자란다.
      translate([0, 0, ztop]) cylinder(h=8, d=fr * 2, $fn=48);
    }
    translate([0, 0, zy - 1]) cylinder(h=ztop + 10 - zy, d=ms_arbor_id(cs));
    for (i = [0 : 5]) rotate([0, 0, 60 * i])                // 요크 체결 볼트
      translate([(c[2] + 6) / 2, 0, zy - 1]) cylinder(h=11, d=4.2, $fn=16);
    rotate([0, 0, 240])                                     // 위 링 락킹 포스트
      translate([bc / 2, 0, ztop - 0.5]) cylinder(h=MS_POST_H + 1, d=MS_POST_D + 0.4,
                                                 $fn=16);
    for (i = [0 : 2]) rotate([0, 0, 120 * i + 60])          // 살빼기
      translate([bc / 2, 0, ztop - 1]) cylinder(h=10, d=22, $fn=24);
  }
}
module g2_arbor_j2() { spring_arbor("A", MS_J2); }
module g5_arbor_j4() { spring_arbor("B", MS_J4); }

// ── G3/G6 와인드업 조정 플레이트 — 고정측 ───────────────────────
// 특허의 조정 지점 그대로다. 아래 링의 포스트 2개 중 하나는 원구멍에
// 앉히고 하나는 **원호 슬롯** 에 넣은 뒤, 접선 방향 나사로 밀어 프리로드
// 각을 맞춘다. 캠은 한 번 깎으면 끝이지만 이쪽은 조립 후 잔여를 재면서
// 맞출 수 있고, 그것이 이 방식이 남기는 유일한 조정 자유도다.
//
// 나사를 다 풀면 스프링이 완전히 이완되므로 분해도 여기서 시작한다.
module wind_plate(cs, ms) {
  c  = cart(cs);
  t  = ms_plate_t();
  od = ms_cham(ms) - 1;               // 챔버 보어에 맞춘다 — 스프링보다 크다
  bc = (c[0] + ms_cham(ms)) / 2;      // 볼트 원 = 챔버 턱 한가운데
  pc = (ms[0] + ms[1]) / 2;           // 락킹 포스트 원 = 링 중심원
  difference() {
    cylinder(h=t, d=od, $fn=64);
    translate([0, 0, -1]) cylinder(h=t + 2, d=ms[1] - 10, $fn=48);   // 아버 통과
    translate([pc / 2, 0, t - 6]) cylinder(h=7, d=MS_POST_D + 0.3, $fn=16);
    rotate([0, 0, 120]) for (a = [-9 : 3 : 9]) rotate([0, 0, a])      // 원호 슬롯
      translate([pc / 2, 0, t - 6]) cylinder(h=7, d=MS_POST_D + 0.6, $fn=16);
    rotate([0, 0, 104]) translate([pc / 2, 0, t - 3])                 // 접선 조정나사
      rotate([0, 90, 0]) cylinder(h=18, d=4.2, center=true, $fn=16);
    for (i = [0 : 3]) rotate([0, 0, 90 * i + 45])                     // 소켓 체결
      translate([bc / 2, 0, -1]) cylinder(h=t + 2, d=4.2, $fn=16);
  }
}
module g3_wind_plate_j2() { wind_plate("A", MS_J2); }
module g6_wind_plate_j4() { wind_plate("B", MS_J4); }

// ── G8/G9 챔버 커버 ─────────────────────────────────────────────
// 스프링은 축 방향으로 밀어 넣으므로 챔버 끝이 열려 있어야 한다. 커버가
// 그 자리를 막고, 아버 끝을 지나는 구멍에는 시일이 들어간다. 조립 순서가
// 커버 → 아버 → 스프링 → 조정 플레이트가 아니라 그 반대라는 뜻이다.
module chamber_cover(ms) {
  ch = ms_cham(ms);
  difference() {
    union() {
      cylinder(h=7, d=ch + 16, $fn=64);
      translate([0, 0, -5]) cylinder(h=5.2, d=ch - 0.4, $fn=64);   // 스피것
    }
    translate([0, 0, -6]) cylinder(h=15, d=ms_cham(ms) - 34, $fn=32);
    for (i = [0 : 5]) rotate([0, 0, 60 * i])
      translate([(ch + 8) / 2, 0, -1]) cylinder(h=9, d=4.2, $fn=16);
  }
}
module g8_cover_j2() { chamber_cover(MS_J2); }
module g9_cover_j4() { chamber_cover(MS_J4); }

// ── G7 머신드 코일 스프링 (J6) — 설계만, 미장착 ─────────────────
// 손목은 페이로드가 J7 축 둘레 반경 72 mm 를 쓸어서 피치 축 위에 아무것도
// 못 놓는다. 특허도 카운터밸런스는 어깨 힌지 하나뿐이다. 도면 AC 가 형상을
// 싣고 조립에는 들어가지 않는다.
module g7_machined_spring_j6() {
  $fn = 40;
  machined_spring(od=MS_OD, id=MS_ID, endh=5, coilh=MS_COIL,
                  turns=MS_TURNS, slota=MS_SLOTA);
}
