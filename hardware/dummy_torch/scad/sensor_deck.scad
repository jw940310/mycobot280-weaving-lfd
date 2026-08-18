// =============================================================================
// 센서 데크 — WT901C 마운트 + 마커 큐브 스토크를 한 부품으로 출력한다.
//
// 설계 의도
//   1) 큐브↔IMU 상대 자세는 "조립"이 아니라 "출력"으로 결정된다.
//      두 개를 각각 배럴에 붙이면 조인트가 두 개라 각도 오차가 두 배가 된다.
//   2) 고정은 WT901C 자체 고정 방식을 그대로 쓴다 — 플랜지 양 끝 귀의 장공 2개
//      (3.1 폭 x 12 길이, 피치 42.8) 에 M3 를 통과시켜 데크의 인서트에 조인다.
//      전용 클램프 부품이 사라진다.
//   3) 구속 분배
//        X : M3 나사축 ↔ 장공 폭(3.1). 여유 0.1 mm 라 사실상 고정
//        Y : 장공이 12 mm 라 나사로는 못 잡는다 → +Y 리세스 벽의 데이텀 패드 2점이 잡고
//            -Y 쪽 플렉셔 탭 2개가 밀어 붙인다
//        Z : 리세스 바닥 3점 패드
//      → 분해·재조립해도 같은 자리에 앉는다.
//   4) 데크 바닥은 완전 평면. 배럴 상면 평탄 레일에 전면 접촉시켜
//      볼트 조임에 데크가 휘지 않게 한다.
//
// 출력: 데크 바닥면(z = barrel_top)을 베드에 붙여 그대로 위로 쌓는다. 서포트 불필요.
// =============================================================================
include <lib.scad>

// --- WT901C 안착 좌표 ---------------------------------------------------------
imu_cx = imu_cx();                              // 리세스 중심 X
rec_l  = imu_rec_l();                           // 리세스 장축
rec_w  = imu_rec_w();                           // 리세스 단축 (-Y 쪽에 여유를 더 준다)
rec_cy = imu_rec_cy();                          // 리세스 중심 Y (+Y 벽을 데이텀으로 고정)
rec_z  = deck_top - imu_recess;                 // 리세스 바닥 z

// 모듈이 실제로 앉는 위치 (= 데이텀)
//   장공이 4.0 x 15 로 헐거워 나사로는 X 도 Y 도 못 잡는다.
//   3-2-1 을 전부 데이텀 패드로 구성한다: 바닥 3점 / +Y 2점 / -X 1점.
wall_x0 = imu_cx - rec_l/2;                     // -X 벽 안쪽면
wall_y1 = rec_cy + rec_w/2;                     // +Y 벽 안쪽면
mod_x0  = wall_x0 + imu_pad_h;                  // 패드에 닿은 플랜지 -X 모서리
mod_x1  = mod_x0 + imu_case_l;
mod_y1  = wall_y1 - imu_pad_h;                  // 패드에 닿은 플랜지 +Y 모서리
mod_y0  = mod_y1 - imu_case_w;
mod_xc  = imu_mod_xc();                         // params.scad 와 공유 (배럴 도피 구멍이 같은 값을 본다)
mod_yc  = imu_mod_yc();
mod_z0  = rec_z + imu_pad_h;

cradle_x0 = imu_cx - rec_l/2 - imu_wall;
cradle_x1 = imu_cx + rec_l/2 + imu_wall;
cradle_y  = rec_w/2 + imu_wall;

// --- 데크 외곽 (평면도) -------------------------------------------------------
module deck_plan() {
  // 후방 나사 로브 — 리세스 바깥에 체결점을 두기 위한 자리
  hull() {
    translate([deck_screw_x[0], 0])
      offset(r = 4) square([8, 2*deck_screw_y + 4], center = true);
    translate([imu_cx, 0])
      offset(r = 4) square([cradle_x1 - cradle_x0 - 8, 2*cradle_y - 8], center = true);
  }
  hull() {
    translate([imu_cx, 0])
      offset(r = 4) square([cradle_x1 - cradle_x0 - 8, 2*cradle_y - 8], center = true);
    translate([stalk_cx, 0])
      offset(r = 4) square([stalk_base - 8, stalk_base - 8], center = true);
  }
}

module deck_plate() {
  translate([0, 0, barrel_top]) linear_extrude(height = deck_t) deck_plan();
}

// --- 스토크 (데크 → 큐브) -----------------------------------------------------
module stalk_loft(s = 0, z0 = deck_top, z1 = deck_top + stalk_h) {
  hull() {
    translate([stalk_cx, 0, z0]) linear_extrude(height = 0.6)
      offset(r = 5) square([stalk_base - 10 - 2*s, stalk_base - 10 - 2*s], center = true);
    translate([stalk_cx, 0, z1 - 0.6]) linear_extrude(height = 0.6)
      offset(r = 4) square([stalk_flange - 8 - 2*s, stalk_flange - 8 - 2*s], center = true);
  }
}

module stalk_solid() { stalk_loft(0); }

module stalk_cavity() {
  intersection() {
    stalk_loft(wall_deck, barrel_top - 1, deck_top + stalk_h - 3);
    translate([-200, -100, barrel_top - 1]) cube([400, 200, 400]);
  }
}

// 상부 3 mm 플랜지가 브리징으로 처지지 않게 십자 리브를 남긴다
module stalk_ribs() {
  intersection() {
    stalk_loft(0);
    union() {
      translate([stalk_cx, 0, deck_top + stalk_h/2 - 1])
        cube([40, 1.4, stalk_h + 4], center = true);
      translate([stalk_cx, 0, deck_top + stalk_h/2 - 1])
        cube([1.4, 40, stalk_h + 4], center = true);
    }
  }
}

// --- WT901C 리세스 벽 ---------------------------------------------------------
module cradle_walls() {
  translate([imu_cx, rec_cy, rec_z])
    linear_extrude(height = deck_top - rec_z)
      offset(r = 3) square([cradle_x1 - cradle_x0 - 6, 2*cradle_y - 6], center = true);
}

// 플랜지 안착 리세스. 데크 판 자체를 파야 하므로 deck_cuts 에서 한 번에 뺀다
// (벽 블록에서만 빼면 그 아래 데크 판이 그대로 남아 모듈이 뜬다).
module imu_recess_cut() {
  translate([imu_cx, rec_cy, rec_z])
    linear_extrude(height = imu_recess + 2)
      offset(r = 2) square([rec_l - 4, rec_w - 4], center = true);
}

// 장공 나사 인서트 보스 — 데크 아래(배럴 레일 안쪽)로 내려가 인서트 깊이를 확보한다.
// 배럴 레일에 뚫린 도피 구멍에 들어가므로 위치 결정 핀 역할도 겸한다.
module imu_bosses() {
  for (x = imu_screw_x())
    translate([x, mod_yc, barrel_top - imu_boss_h])
      cylinder(h = imu_boss_h + (rec_z - barrel_top), d = imu_boss_d);
}

// --- 데이텀 패드 --------------------------------------------------------------
//   Z 3점 : 리세스 바닥. 장공·인서트 보스·경량화 창을 피한 자리.
//   Y 2점 : +Y 벽 안쪽면.
function imu_z_pads() = [ [mod_xc - 15, mod_yc - 11], [mod_xc - 15, mod_yc + 11],
                          [mod_xc + 16, mod_yc] ];
imu_y_pads = [ mod_xc - 13, mod_xc + 13 ];

module datum_pads() {
  // Z 3점
  for (p = imu_z_pads())
    translate([p[0], p[1], rec_z]) cylinder(h = imu_pad_h, d = imu_pad_d);
  // +Y 2점 (Y 병진 + 요 구속)
  for (x = imu_y_pads)
    translate([x, wall_y1, rec_z + imu_recess/2]) rotate([90, 0, 0])
      cylinder(h = imu_pad_h, d = 3.0);
  // -X 1점 (X 병진 구속)
  translate([wall_x0, mod_yc, rec_z + imu_recess/2]) rotate([0, 90, 0])
    cylinder(h = imu_pad_h, d = 3.0);
}

// --- 음의 형상 ----------------------------------------------------------------
module deck_cuts() {
  imu_recess_cut();

  // 배럴 체결 (리세스 바깥). 데크가 3 mm 라 소켓헤드 카운터보어(3.2)는 안 들어간다
  // → 접시머리(1.5) 자리를 판다.
  for (x = deck_screw_x, s = [-1, 1]) {
    translate([x, s*deck_screw_y, barrel_top - 1]) cylinder(h = deck_t + 2, d = m3_free_d);
    translate([x, s*deck_screw_y, 0]) m3_csk_z(deck_top);
  }

  // WT901C 장공용 M3 (피치 42.8) — 아래로 내려간 보스에 직접 태핑
  for (x = imu_screw_x())
    translate([x, mod_yc, rec_z - m3_thread_len])
      m3_selftap_z(m3_thread_len + 1);

  // 커넥터(XH2.54-4P) 도피 — -Y 벽을 끊는다
  translate([imu_cx - imu_conn_w/2, rec_cy - cradle_y - 1, rec_z + 0.8])
    cube([imu_conn_w, imu_wall + 3, imu_recess + 2]);

  // 케이블 타이 슬롯 (스트레인 릴리프) — 데크 후단
  for (s = [-1, 1])
    translate([cradle_x0 - 4.5, s*10, barrel_top - 1])
      cube([3.0, 4.0, deck_t + 2]);

  // 큐브 정합
  //   다월 2 : 스토크에 압입 (각도 재현성 담당)
  //   M3 2   : 스토크는 통과 구멍. 나사는 빈 스토크 안쪽에서 위로 넣어
  //            큐브 패드의 육각 너트에 물린다 (큐브가 5면 막혀 있어 위에서 못 조인다)
  for (s = [-1, 1]) {
    translate([stalk_cx + s*stalk_dowel_s/2, 0, deck_top + stalk_h - 6])
      cylinder(h = 6 + 1, d = dowel_d + 2*fit_press);
    translate([stalk_cx, s*stalk_screw_s/2, deck_top + stalk_h - 5])
      cylinder(h = 6, d = m3_free_d);
  }

  axis_marks();
}

// 리세스 바닥 각인 — WT901C 실크의 X 화살표를 여기에 맞춘다.
module axis_marks() {
  d = 0.5;
  translate([imu_cx - 24, mod_yc - 14.0, rec_z - d])
    linear_extrude(height = d + eps)
      text("X+>", size = 3.4, halign = "left", valign = "center",
           font = "Liberation Sans:style=Bold");
}

// --- 최종 파트 ----------------------------------------------------------------
module sensor_deck() {
  union() {
    difference() {
      union() {
        difference() {
          union() { deck_plate(); stalk_solid(); cradle_walls(); imu_bosses(); }
          stalk_cavity();
        }
        stalk_ribs();
      }
      deck_cuts();
    }
    datum_pads();
  }
}

// -----------------------------------------------------------------------------
// WT901C — 제조사 원본 STL 을 그대로 불러온다 (직접 만든 목업 대체).
//   원본 좌표계: X = 폭 36.1, Y = 높이 15, Z = 길이 51.3 (z = -43.15 .. 8.15)
//   rotate([90,0,90]) 이 (x,y,z) → (z,x,y) 로 보내 우리 규약(X=장축, Y=단축, Z=높이)에 맞춘다.
//   회전 후 원본은 X -43.15..8.15 / Y 0..36.1 / Z 0..15 에 놓이므로,
//   플랜지의 -X·+Y·바닥 모서리를 데이텀에 맞춰 평행이동한다.
// -----------------------------------------------------------------------------
module wt901c_mock() {
  translate([mod_x0 + imu_case_l/2 + 17.5, mod_y1 - imu_case_w, mod_z0])
    rotate([90, 0, 90]) import(imu_stl, convexity = 6);
}
