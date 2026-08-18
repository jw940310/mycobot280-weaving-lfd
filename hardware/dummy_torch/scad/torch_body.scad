// =============================================================================
// 토치 바디 — 배럴 + 권총 그립 + 일체형 스완넥/노즐. y = 0 평면에서 좌/우 셸로 분할.
// 두 셸 모두 "분할면을 베드에 붙여" 출력한다 → 서포트 0, 보스는 전부 수직.
//
// 넥이 배럴에서 그대로 뻗어나오므로 조립할 넥 부품이 없다.
// 볼 컵도 반쪽씩 나뉘어, 셸을 조이면 Ø6 강구를 물어준다 (스냅 구조 불필요).
// =============================================================================
include <lib.scad>

// -----------------------------------------------------------------------------
// 체결점 테이블
//   [ x, z, cb_y ]   cb_y = 좌측 셸 카운터보어가 멈추는 y 평면
// -----------------------------------------------------------------------------
body_screws = [
  [  20,   0, 13.8 ],           // 배럴 후단
  [ 133,  -7, 13.8 ],           // 배럴 전단 (넥 뿌리 바로 뒤)
  [  30, -60, 13.6 ],           // 그립 중단
  [  19, -96, 12.8 ]            // 그립 하단
];

// 다월 핀. 넥에도 2개 박는다 — 넥의 측방 굽힘에서는 분할면에 전단이 걸리므로
// 나사만으로는 좌/우 셸이 서로 미끄러진다.
body_dowels   = [ [  70,   0 ], [  33, -50 ], [ 121,   0 ] ];
neck_dowels_t = [ 34, 82 ];     // 넥 축 위 위치 (t)

// 센서 데크 체결점(deck_screw_x/y)은 params.scad 에 있다 — 데크와 값을 공유해야 하므로.

//  [ x, 경량화 구멍 Ø (0 이면 없음), 구멍 z ]
//  50 / 106.5 : 데크 인서트 지지     130 / 141 : 넥 뿌리 지지 + 전면 마감
bulkheads_def = [ [ 45, 22, 0 ], [ 110, 22, 0 ], [ 130, 16, 0 ], [ 141, 0, 0 ] ];
bulkhead_t    = 1.4;

// 케이블 진입 슬롯 + 스트레인 릴리프. 데크 후단(x=38)보다 뒤에 둬서 데크에 안 가린다.
// 타이 슬롯은 원래 센서 데크에 있었는데 데크↔배럴 체결 나사와 겹쳐서 배럴로 옮겼다.
cable_slot_x = 20;              // 케이블 진입 슬롯 후단
cable_slot_l = 10;
cable_slot_w = 11;
tie_slot_x   = 22;              // 케이블 타이 슬롯 (X 시작)
tie_slot_l   = 6;
tie_slot_w   = 3;
tie_slot_y   = 9;               // 중심 |y| — 케이블 구멍(±5.5)과 2 mm 이상 떨어뜨린다

// -----------------------------------------------------------------------------
// 일체형 넥 + 노즐 + 볼 컵
//   t = 0 이 배럴 전면. 넥 뿌리는 배럴 안쪽으로 neck_root_blend 만큼 파고든다.
// -----------------------------------------------------------------------------
stem_t0 = nozzle_face_t;                        // 137   노즐 끝면
cup_t0  = nozzle_face_t + tip_center_out - 3.5; // 145.5
cup_t1  = nozzle_face_t + tip_center_out + 1.0; // 150.0 (볼이 2 mm 튀어나온다)
ball_t  = nozzle_face_t + tip_center_out;       // 149   ★ TCP

module neck_outer() {
  neck_frame() {
    // 뿌리 → 어깨 테이퍼
    translate([0, 0, -neck_root_blend])
      cylinder(h = neck_root_blend + neck_len, d1 = neck_root_d, d2 = neck_tip_d);
    // 노즐
    translate([0, 0, neck_len]) cylinder(h = nozzle_len, d1 = nozzle_d1, d2 = nozzle_d2);
    // 팁 스템
    translate([0, 0, stem_t0])
      cylinder(h = cup_t0 - stem_t0, d1 = nozzle_d2 - 2, d2 = tip_stem_d + 2);
    // 볼 컵 — 적도(t=149)보다 1 mm 더 감싸 강구를 잡는다
    translate([0, 0, cup_t0]) cylinder(h = cup_t1 - cup_t0, d = tip_cup_d);
    // 보조 마커 플레이트용 평탄 패드 (구멍 없음 — 양면테이프나 셀프태핑으로 붙인다)
    if (aux_marker_pad)
      hull() {
        translate([-(nozzle_d1/2 - 1.5), 0, neck_len + 8]) rotate([0, -90, 0])
          cylinder(h = 3.5, d = 12);
        translate([0, 0, neck_len - 14]) cylinder(h = 1, d = neck_tip_d + 0.5);
      }
  }
}

module neck_cavity() {
  w = neck_wall;
  neck_frame() {
    translate([0, 0, -neck_root_blend - 6])
      cylinder(h = neck_root_blend + 6 + neck_len,
               d1 = neck_root_d - 2*w, d2 = neck_tip_d - 2*w);
    translate([0, 0, neck_len])
      cylinder(h = nozzle_len - 8, d1 = nozzle_d1 - 2*w, d2 = nozzle_d2 - 2*w);
  }
}

module ball_seat() {
  neck_frame() translate([0, 0, ball_t]) sphere(d = tip_ball_d + 2*fit_press);
}

// 넥 축 위의 다월 구멍
module neck_dowel_hole(t, side) {
  neck_frame() translate([0, side * shell_gap/2, t])
    rotate([side > 0 ? -90 : 90, 0, 0])
      cylinder(h = dowel_len/2 + 0.8, d = dowel_d + 2*fit_dowel);
}

// 배럴 단면을 채우는 격벽 — 넥 뿌리 지지 + 데크 인서트 자리 + 배럴 비틀림 강성
module bulkheads() {
  t = wall_body;
  for (b = bulkheads_def)
    difference() {
      translate([b[0], 0, 0])
        rrect_bar(bulkhead_t, barrel_w - 2*t + 0.02, barrel_h - 2*t + 0.02, barrel_r - t);
      if (b[1] > 0)
        translate([b[0] - eps, 0, b[2]]) rotate([0, 90, 0])
          cylinder(h = bulkhead_t + 2*eps, d = b[1]);
    }
}

// 데크 인서트 보스.
//   보스만 두면 셸 안쪽 천장에 매달린 꼴이라(출력 시 model +Y = print +Z)
//   아랫면이 허공에서 시작해 처진다. 분할면(y=0)까지 리브로 이어 베드에서 받친다.
module deck_bosses() {
  for (x = deck_screw_x, s = [-1, 1]) {
    translate([x - 1.4, s > 0 ? 0 : -17, 6]) cube([2.8, 17, 13.5]);
    translate([x, s * deck_screw_y, 6]) cylinder(h = 13.5, d = 7.5);
  }
}

// -----------------------------------------------------------------------------
// 트리거 / 가드 — 기본 비활성 (params.scad 참고). 형상만 남겨 두었다.
// -----------------------------------------------------------------------------
module trigger_solid() {
  translate([trigger_x, 0, trigger_z]) rotate([0, trigger_tilt, 0])
    hull() for (sx = [-1, 1], sz = [-1, 1])
      translate([sx*(trigger_len/2 - 3), 0, sz*(3 - 1.5)])
        rotate([90, 0, 0]) cylinder(h = trigger_w, d = 3, center = true, $fn = 24);
  hull() {
    translate([trigger_x + 4, 0, trigger_z + 8]) rotate([0, trigger_tilt, 0])
      cube([10, trigger_w, 4], center = true);
    translate([trigger_x + 6, 0, barrel_bot - 1]) cube([13, trigger_w, 4], center = true);
  }
}

guard_path = [ [92, -21], [96, -37], [89, -53], [72, -61], [56, -58] ];

module guard_solid() {
  for (i = [0 : len(guard_path) - 2])
    hull() for (k = [i, i + 1])
      translate([guard_path[k][0], 0, guard_path[k][1]])
        scale([1, 1.25, 1]) sphere(d = guard_bar, $fn = 24);
}

// -----------------------------------------------------------------------------
// 양의 형상 / 음의 형상
// -----------------------------------------------------------------------------
module body_shell() {
  union() {
    difference() {
      union() {
        barrel_outer();
        grip_outer();
        neck_outer();
        if (trigger_on) trigger_solid();
        if (guard_on)   guard_solid();
      }
      union() { barrel_cavity(); grip_cavity(); neck_cavity(); }
    }
    intersection() {
      union() { bulkheads(); deck_bosses(); }
      union() { barrel_outer(); grip_outer(); }
    }
  }
}

module body_cuts(side) {
  // 볼 시트 (좌/우 반쪽씩 → 조립하면 강구를 물어준다)
  ball_seat();

  // 데크 체결 — 격벽 보스에 M3 를 직접 태핑한다 (인서트 없음)
  for (x = deck_screw_x, s = [-1, 1])
    translate([x, s * deck_screw_y, barrel_top - m3_thread_len])
      m3_selftap_z(m3_thread_len + 1);

  // 셸 체결
  for (p = body_screws) {
    if (side > 0) boss_left_cut(p[0], p[1], p[2]);
    else          boss_right_cut(p[0], p[1]);
  }
  for (d = body_dowels)  dowel_hole(d[0], d[1], side);
  for (t = neck_dowels_t) neck_dowel_hole(t, side);

  // IMU 나사 보스가 내려올 자리 — 데크 밑면 보스가 배럴 레일을 뚫고 들어온다
  for (x = imu_screw_x())
    translate([x, imu_mod_yc(), barrel_top - imu_boss_h - 1])
      cylinder(h = imu_boss_h + 2, d = imu_boss_d + 2*fit_slide + 0.4);

  // 케이블: 배럴 상면 진입 슬롯
  hull() for (dx = [0, cable_slot_l], sy = [-1, 1])
    translate([cable_slot_x + dx, sy*(cable_slot_w/2 - 2), barrel_top - 4])
      cylinder(h = 10, d = 4);

  // 케이블 타이 슬롯 2개 — 타이가 진입 슬롯 구간의 셸을 감아 케이블을 눌러 고정한다
  for (sy = [-1, 1])
    translate([tie_slot_x, sy*tie_slot_y - tie_slot_w/2, barrel_top - 7])
      cube([tie_slot_l, tie_slot_w, 12]);

  // 케이블: 버트 인출
  p_last = grip_prof[len(grip_prof) - 1];
  translate([grip_x - p_last[0]*tan(grip_rake), 0, barrel_bot - grip_drop - 5])
    rotate([0, -grip_rake, 0]) cylinder(h = 14, d = butt_cable_d);
}

module body_bosses(side) {
  for (p = body_screws) {
    if (side > 0) boss_left(p[0], p[1], 40);
    else          boss_right(p[0], p[1], 12);
  }
  for (d = body_dowels)
    translate([d[0], side * shell_gap/2, d[1]])
      rotate([side > 0 ? -90 : 90, 0, 0]) cylinder(h = 9, d = boss_d);
}

// -----------------------------------------------------------------------------
// 최종 파트
// -----------------------------------------------------------------------------
module body_half(side) {
  difference() {
    intersection() {
      union() {
        body_shell();
        intersection() {
          body_bosses(side);
          union() { barrel_outer(); grip_outer(); }
        }
      }
      half_space(side);
    }
    body_cuts(side);
  }
}

// 출력 배치: 분할면을 베드에 붙이고 살이 +Z 로 올라가게 눕힌다.
//   좌측 셸(y>0)은 +90°, 우측 셸(y<0)은 -90°. 부호를 반대로 하면 베드 아래로 간다.
module body_half_printable(side) {
  rotate([side > 0 ? 90 : -90, 0, 0]) body_half(side);
}
