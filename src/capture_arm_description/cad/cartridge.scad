// 베어링·인코더 카트리지 — FARO US 7,032,321 구조
//
// 특허가 말하는 모듈성이 핵심이다. 관절마다 따로 설계하는 대신 카트리지를
// 3 사이즈(A/B/C)로 만들어 미리 프리로드까지 조립해 두고, 듀얼 소켓 조인트의
// 구멍에 접착으로 꽂는다. 그래서 정밀도를 내야 하는 면이 카트리지 안에만
// 있고, 밖의 골격 부품은 정밀도 요구가 한 등급 낮아진다.
//
// 구성 (특허 부호 병기):
//   C1 하우징 64          C8  시일 58 ×2
//   C2 샤프트 60 (중공)   C9  인코더 그레이팅 디스크 94
//   C3 베어링 ×2 (듀플렉스) C10 리드헤드 기판 96 + 리드헤드 92 ×2
//   C4 내측 슬리브 54     C11 리드헤드 마운팅 플레이트 100
//   C5 외측 슬리브 56     C12 슬립링 (롱 카트리지 전용)
//   C6 내측 너트 66       C13 배선 커버 88
//   C7 외측 너트 68       C14 온도센서 (Quantum X 는 관절마다 넣는다)
//
// 프리로드는 내측 슬리브를 외측보다 PRELOAD_GAP(0.0127 mm = 0.0005 in) 만큼
// 짧게 깎아 너트를 조이면 저절로 생기게 한다 — 특허 그대로.
include <lib.scad>

// 카트리지 내부 Z 좌표. 원점 = 하우징 아래면, +Z = 출력(샤프트 플랜지) 쪽.
function cz_disk(c)  = 4;                       // 인코더 디스크
function cz_b1(c)    = 12;                      // 아래 베어링 하단
function cz_b2(c)    = 12 + c[7];               // 위 베어링 하단
function cz_top(c)   = c[1];                    // 하우징 위면

// ── C1 하우징 ────────────────────────────────────────────────────
module c1_housing(s="A") {
  c = cart(s); OD=c[0]; H=c[1]; bD=c[5]; bB=c[6];
  difference() {
    union() {
      cylinder(h=H, d=OD);
      cylinder(h=c[10], d=c[9]);                 // 플랜지 72 — 소켓에 앉는 턱
    }
    // 베어링 보어 + 아래쪽 어깨(외륜 좌면)
    translate([0,0,cz_b1(c)]) cylinder(h=H, d=bD);
    translate([0,0,-1]) cylinder(h=cz_b1(c)+1, d=c[8]+8);   // 인코더 캐비티
    // 위쪽 외측 너트 자리 (나사산은 표시하지 않는다)
    translate([0,0,cz_b2(c)+bB]) cylinder(h=H, d=bD+2.4);
    // 배선 채널 86 — 특허의 wire cover 88 이 여기 스냅된다
    translate([OD/2-4, -4, 4]) cube([6, 8, H-8]);
    // 볼트 6개로 소켓에 고정(+접착)
    // 볼트 원은 하우징 OD 와 플랜지 OD 의 중간 — OD 원통과 접하면 비다양체가 된다
    for (i=[0:5]) rotate([0,0,60*i+30])
      translate([(c[0]+c[9])/4, 0, -1]) cylinder(h=c[10]+2, d=4.5);
    // 온도센서 포켓 C14
    rotate([0,0,150]) translate([OD/2-5, -3, H*0.55]) cube([7, 6, 8]);
  }
}

// ── C2 샤프트 (중공 — 슬립링이 들어간다) ─────────────────────────
module c2_shaft(s="A", long=true) {
  c = cart(s); SD=c[2]; SB=c[3]; H=c[1]; bd=c[4]; bB=c[6];
  difference() {
    union() {
      cylinder(h=H+10, d=bd);                              // 베어링 내륜 좌면
      translate([0,0,cz_disk(c)-2]) cylinder(h=2, d=c[8]-8); // 디스크 접착 좌면 102
      translate([0,0,H+10]) cylinder(h=8, d=SD+14);          // 샤프트 상부 하우징 62
    }
    translate([0,0,-1]) cylinder(h=H+20, d=long ? SB : SB-6);
    if (!long)                                    // 힌지는 슬립링이 없다
      translate([0,0,H+13]) rotate([90,0,0])
        cylinder(h=SD+20, d=SB-8, center=true);   // 스프링 포스트 통로
  }
}

// ── C4/C5 프리로드 슬리브 ────────────────────────────────────────
module c4_inner_sleeve(s="A") {
  c = cart(s);
  tube(c[7]-c[6]-PRELOAD_GAP, c[4]+(c[5]-c[4])*0.28, c[4]+FIT_GAP);
}
module c5_outer_sleeve(s="A") {
  c = cart(s);
  tube(c[7]-c[6], c[5]-FIT_GAP, c[5]-(c[5]-c[4])*0.28);
}

// ── C6/C7 너트 ───────────────────────────────────────────────────
module c6_inner_nut(s="A") { c=cart(s); tube(6, c[4]+9, c[3]+2); }
module c7_outer_nut(s="A") { c=cart(s); tube(6, c[5]+2.2, c[5]-8); }

// ── C8 시일 ──────────────────────────────────────────────────────
module c8_seal(s="A") { c=cart(s); tube(SEAL_T, c[5]-1, c[4]+1); }

// ── C9 인코더 그레이팅 디스크 (유리, 샤프트에 접착) ──────────────
module c9_disk(s="A") {
  c = cart(s);
  difference() {
    cylinder(h=DISK_T, d=c[8]);
    translate([0,0,-1]) cylinder(h=DISK_T+2, d=c[8]-12);
  }
}

// ── C10 리드헤드 기판 + C11 마운팅 플레이트 ──────────────────────
// 리드헤드 2개를 180° 대향으로 둬 편심(런아웃)을 평균으로 지운다.
module c10_board(s="A") {
  c = cart(s); R = c[8]/2;
  // 리드헤드는 그레이팅 반경 바로 안쪽에 앉는다. 캐비티(Ø c[8]+8) 밖으로
  // 나가면 하우징을 뚫는다 — 처음 설계에서 그렇게 나왔다.
  for (i=[0:HEADS-1]) rotate([0,0,360/HEADS*i]) {
    translate([R-13, -7, 0]) cube([16, 14, BOARD_T]);
    translate([R-8, -4, BOARD_T]) cube([9, 8, 4.5]);   // 리드헤드 92
  }
}
module c11_plate(s="A") {
  c = cart(s);
  difference() {
    tube(PLATE_T, c[8]+6, c[8]-14);
    for (i=[0:HEADS-1]) rotate([0,0,360/HEADS*i])
      translate([c[8]/2-4, 0, -1]) cylinder(h=PLATE_T+2, d=3.5);
  }
}

// ── C12 슬립링 (롱 카트리지 — 무한 회전) ─────────────────────────
module c12_slipring(s="A") { c=cart(s); tube(c[1]*0.6, c[3]-1.5, c[3]-9); }

// ── C13 배선 커버 (채널 86 에 스냅) ──────────────────────────────
module c13_cover(s="A") {
  c = cart(s);
  difference() {
    translate([c[0]/2-4.4, -4.4, 4]) cube([2.4, 8.8, c[1]-8]);
    translate([c[0]/2-3.2, -3, 6]) cube([2, 6, c[1]-12]);
  }
}

// ── 카트리지 조립 ────────────────────────────────────────────────
module cartridge(s="A", long=true) {
  c = cart(s);
  color("#8d949a") c1_housing(s);
  color("#b9c0c6") c2_shaft(s, long);
  translate([0,0,cz_b1(c)]) bearing(c[4], c[5], c[6]);
  translate([0,0,cz_b2(c)]) bearing(c[4], c[5], c[6]);
  translate([0,0,cz_b1(c)+c[6]]) { color("#a8a2b8") c4_inner_sleeve(s);
                                   color("#a8a2b8") c5_outer_sleeve(s); }
  translate([0,0,cz_b2(c)+c[6]]) color("#6f7680") c6_inner_nut(s);
  translate([0,0,cz_b2(c)+c[6]+7]) color("#6f7680") c7_outer_nut(s);
  translate([0,0,cz_b1(c)-SEAL_T]) color("#2f3336") c8_seal(s);
  translate([0,0,cz_disk(c)]) color("#3f6d7a") c9_disk(s);
  translate([0,0,cz_disk(c)+DISK_T+0.8]) color("#2b5a2b") c10_board(s);
  translate([0,0,cz_disk(c)+DISK_T+0.8+BOARD_T+5]) color("#8d949a") c11_plate(s);
  if (long) translate([0,0,14]) color("#c8a24a") c12_slipring(s);
  color("#2f3336") c13_cover(s);
}
