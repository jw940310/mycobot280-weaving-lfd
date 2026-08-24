// 토치 엔드 — J7 플랜지 · 위빙 전담 마이크로 스테이지 2축 · 오프셋 클램프
//
// 위빙은 팔이 아니라 이 스테이지가 만든다. 사람 팔로 0.5~3 Hz 를 반복
// 재현할 수 없기 때문이고, 그래서 계측 암 쪽 공진 21 Hz 조건도 이 스테이지의
// 이동질량이 만든다. 크로스롤러 ±30 mm.
//
// 오프셋 90 mm 는 계산이 아니라 3D 간섭 스윕에서 역산한 값이다 —
// 60/70/80 mm 는 건 후단이 전완을 2~5 mm 로 스친다.
include <cartridge.scad>

RAIL_W = 10; RAIL_H = 6;
D_BARREL_CAD = 36.2;      // K2655-2 실측 배럴경 (docs/K2655-2.STEP)

// E1 J7 플랜지 = X 스테이지 고정 베이스
module e1_j7_flange() {
  c = cart("C");
  difference() {
    union() {
      cylinder(h=7, d=c[2]+24);
      translate([-MST_W/2, -MST_D/2, 7]) cube([MST_W, MST_D, 8]);
    }
    translate([0,0,-1]) cylinder(h=9, d=c[3]+2);
    for (i=[0:3]) rotate([0,0,90*i])
      translate([(c[2]+15)/2,0,-1]) cylinder(h=9, d=4.2);
    for (sx=[-1,1], sy=[-1,1])
      translate([sx*(MST_W/2-7), sy*(MST_D/2-7), 8]) cylinder(h=9, d=4.2);
  }
}
// E2 크로스롤러 레일 (X 2본 · Y 2본 공용 단면)
module e2_rail(len) {
  difference() {
    translate([-len/2, -RAIL_W/2, 0]) cube([len, RAIL_W, RAIL_H]);
    for (x=[-len/2+9 : 18 : len/2-8]) translate([x,0,-1]) cylinder(h=RAIL_H+2, d=3.6);
    for (sy=[-1,1]) translate([0, sy*RAIL_W/2, RAIL_H/2])
      rotate([0,90,0]) cylinder(h=len+2, d=RAIL_H*0.72, center=true, $fn=6);
  }
}
module e2_x_rail() { e2_rail(MST_W-8); }
module e5_y_rail() { e2_rail(MST_D-8); }

// E3 X 캐리지 (= Y 스테이지 고정부) · E6 Y 캐리지 (= 이동질량 본체)
module carriage(w, d, span, h=12) {
  difference() {
    translate([-w/2,-d/2,0]) cube([w, d, h]);
    for (sy=[-1,1]) translate([0, sy*span/2, -1])
      translate([-w/2-1, -RAIL_W/2-0.3, 0]) cube([w+2, RAIL_W+0.6, RAIL_H+1]);
    for (sx=[-1,1], sy=[-1,1])
      translate([sx*(w/2-7), sy*(d/2-6), -1]) cylinder(h=h+2, d=4.2);
  }
}
module e3_x_carriage() { carriage(MST_W-14, MST_D-4, 48); }
module e6_y_carriage() { carriage(MST_W-22, MST_D-10, 44); }

// E4/E7 위빙 구동 — 볼스크류 + 커플링. 스텝 모터는 BOM 항목이다.
module e4_screw(len) {
  cylinder(h=len, d=8);
  translate([0,0,len]) cylinder(h=14, d=16);
}
module e4_x_screw() { e4_screw(MST_W-10); }
module e7_y_screw() { e4_screw(MST_D-10); }

// E8 G10 절연 블록 — 아크 전류가 계측계로 들어오는 경로를 끊는다
module e8_g10_block() {
  difference() {
    translate([-26,-22,0]) cube([52, 44, 18]);
    for (sx=[-1,1], sy=[-1,1])
      translate([sx*19, sy*15, -1]) cylinder(h=20, d=5.2);
  }
}
// E9 오프셋 브래킷 — 배럴 축을 스테이지 축에서 GUN_OFF 밀어낸다.
//
// 좌표는 micro_y 프레임 그대로다: 원점 = 배럴 축, +Z = 노즐 쪽.
// 배럴을 스테이지 *위* 에 얹으면 손목 스택이 74 mm 두꺼워져 L4 가 408 → 481
// 로 늘어난다. 그러면 도달·공진·오차 예산이 전부 다시 계산돼야 한다. 그래서
// 브래킷을 Z 자로 꺾어 배럴을 Y 캐리지와 *같은 높이* 에서 옆으로 물게 했다.
// 덕분에 §3 의 L4 = 408.3 이 그대로 유지되고, 편심 모멘트 팔도 짧아진다.
//
// 전류 경로: 토치 → 칼라 → 리브 → 베이스판 → E8 G10 → Y 캐리지.
// 절연체가 하중 경로 위에 그대로 있어야 아크 전류가 계측계로 못 들어온다.
module e9_offset_bracket() {
  r = D_BARREL_CAD/2; wall = 9; bz0 = 18; bz1 = 30; ch = 76;
  difference() {
    union() {
      translate([-24,-19,bz0]) cube([48, 38, bz1-bz0]);        // G10 위 베이스판
      for (sy=[-1,1]) translate([0, sy*13-4, 0]) hull() {      // 꺾인 리브 2장
        translate([-22, 0, bz0]) cube([22, 8, bz1-bz0]);
        translate([-GUN_OFF+r, 0, -ch/2]) cube([10, 8, ch]);
      }
      translate([-GUN_OFF, -(r+wall), -ch/2])                  // 반쪽 칼라 (+X 측)
        cube([r+wall, 2*(r+wall), ch]);
    }
    // 클램프 보어는 배럴경과 같으면 두 원통면이 겹친다 — 페이로드는
    // STEP, 브래킷은 OpenSCAD 라 삼각형 분할까지 달라 더 심하다.
    translate([-GUN_OFF,0,0])
      cylinder(h=ch+2, d=D_BARREL_CAD+2*FIT_GAP, center=true);
    for (sy=[-1,1], sz=[-1,1])                                 // 클램프 볼트 (X 방향)
      translate([-GUN_OFF-30, sy*(r+6), sz*ch*0.32])
        rotate([0,90,0]) cylinder(h=52, d=6.4);
    for (sx=[-1,1], sy=[-1,1])
      translate([sx*17, sy*13, bz0-1]) cylinder(h=bz1-bz0+2, d=5.2);
    translate([-GUN_OFF-1, -(r+wall+1), -ch/2-1])              // 칼라 살빼기
      cube([r+wall*0.45, 2*(r+wall+1), ch*0.22]);
  }
}
// E10 클램프 캡 — 칼라의 −X 반쪽. 볼트 4개로 배럴을 문다.
module e10_clamp_cap() {
  r = D_BARREL_CAD/2; wall = 9; ch = 76;
  difference() {
    translate([-GUN_OFF-(r+wall), -(r+wall), -ch/2])
      cube([r+wall, 2*(r+wall), ch]);
    // 클램프 보어는 배럴경과 같으면 두 원통면이 겹친다 — 페이로드는
    // STEP, 브래킷은 OpenSCAD 라 삼각형 분할까지 달라 더 심하다.
    translate([-GUN_OFF,0,0])
      cylinder(h=ch+2, d=D_BARREL_CAD+2*FIT_GAP, center=true);
    for (sy=[-1,1], sz=[-1,1])
      translate([-GUN_OFF-30, sy*(r+6), sz*ch*0.32])
        rotate([0,90,0]) cylinder(h=52, d=6.4);
    translate([-GUN_OFF-(r+wall)-1, -(r+wall+1), -ch/2-1])
      cube([wall*0.55, 2*(r+wall+1), ch*0.22]);
  }
}
// E12 IMU 하우징 — 자세 제2트랙. 이동질량에 같이 실린다.
module e12_imu_housing() {
  difference() {
    translate([-15,-11,0]) cube([30, 22, 14]);
    translate([-12,-8,3]) cube([24, 16, 12]);
    for (sx=[-1,1]) translate([sx*12, 0, -1]) cylinder(h=6, d=3.4);
  }
}
