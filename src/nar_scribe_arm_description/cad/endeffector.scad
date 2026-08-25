// 토치 엔드 — J7 플랜지 · 강체 페디스털 · 오프셋 클램프
//
// 위빙 마이크로 스테이지 2축은 뺐다. 캡처 리그는 사람이 한 위빙을 재기만
// 하면 되고, 정확한 파형을 만드는 것은 재생 로봇(myCobot)의 일이다 —
// 스키마 v1 은 TCP 포즈 8열뿐이라 스테이지 채널이 들어갈 자리도 없고,
// weave_params.extract() 는 궤적에서 위빙을 되뽑는다.
// 빠진 것: 크로스롤러 레일 ×4, 캐리지 ×2, 볼스크류 ×2.
//
// 스테이지가 차지하던 39 mm 는 E1 의 페디스털이 강체로 채운다. L4 = 408.3
// 을 지키기 위해서다 — 그 숫자가 도달·공진·오차예산의 뿌리다.
//
// 오프셋 90 mm 는 계산이 아니라 3D 간섭 스윕에서 역산한 값이다 —
// 60/70/80 mm 는 건 후단이 전완을 2~5 mm 로 스친다.
include <cartridge.scad>

D_BARREL_CAD = 36.2;      // K2655-2 실측 배럴경 (docs/K2655-2.STEP)

// E1 J7 플랜지 + 페디스털 — 스테이지가 있던 39 mm 를 채우는 강체.
// 안을 파내 배선을 통과시킨다(슬립링 → 토치 케이블). 벽 7 mm.
module e1_j7_flange() {
  c = cart("C");
  difference() {
    union() {
      cylinder(h=7, d=c[2]+24);
      translate([-EP_W/2, -EP_D/2, 7]) cube([EP_W, EP_D, END_Z-7]);
    }
    translate([0,0,-1]) cylinder(h=9, d=c[3]+2);            // 슬립링 통로
    for (i=[0:3]) rotate([0,0,90*i])
      translate([(c[2]+15)/2,0,-1]) cylinder(h=9, d=4.2);   // J7 샤프트 체결
    translate([-EP_W/2+7, -EP_D/2+7, 6])                    // 살빼기 + 배선실
      cube([EP_W-14, EP_D-14, END_Z-14]);
    for (sx=[-1,1], sy=[-1,1])                              // E8 G10 체결
      translate([sx*EP_BX, sy*EP_BY, END_Z-10]) cylinder(h=12, d=4.2);
    translate([-EP_W/2-1, -6, 12]) cube([8, 12, 14]);       // 케이블 출구
  }
}

// E8 G10 절연 블록 — 아크 전류가 계측계로 들어오는 경로를 끊는다.
// 스테이지가 없어져도 이 순서는 그대로다: 절연체가 하중 경로 위에 있어야
// 수백 A 가 J7 베어링과 엔코더를 지나지 않는다.
module e8_g10_block() {
  difference() {
    translate([-26,-22,0]) cube([52, 44, 18]);
    for (sx=[-1,1], sy=[-1,1])
      translate([sx*EP_BX, sy*EP_BY, -1]) cylinder(h=20, d=5.2);
  }
}

// E9 오프셋 브래킷 — 배럴 축을 J7 축에서 GUN_OFF 밀어낸다.
//
// 좌표는 토치 프레임 그대로다: 원점 = 배럴 축, +Z = 노즐 쪽.
// 배럴을 페디스털 *위* 에 얹으면 손목 스택이 74 mm 두꺼워져 L4 가 408 → 481
// 로 늘어난다. 그러면 도달·공진·오차 예산이 전부 다시 계산돼야 한다. 그래서
// 브래킷을 Z 자로 꺾어 배럴을 페디스털과 *같은 높이* 에서 옆으로 물게 했다.
// 덕분에 §3 의 L4 = 408.3 이 그대로 유지되고, 편심 모멘트 팔도 짧아진다.
//
// 전류 경로: 토치 → 칼라 → 리브 → 베이스판 → E8 G10 → E1 페디스털.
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
// E12 IMU 하우징 — 자세 제2트랙. 토치와 같은 강체에 실린다.
module e12_imu_housing() {
  difference() {
    translate([-15,-11,0]) cube([30, 22, 14]);
    translate([-12,-8,3]) cube([24, 16, 12]);
    for (sx=[-1,1]) translate([sx*12, 0, -1]) cylinder(h=6, d=3.4);
  }
}
