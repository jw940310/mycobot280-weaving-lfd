// =============================================================================
// 공용 형상 모듈
// =============================================================================
include <params.scad>

// 모서리 R 단면의 X 방향 각재. x = 0 .. len, YZ 단면 중심은 축 위.
module rrect_bar(len, w, h, r) {
  rotate([0, 90, 0])
    linear_extrude(height = len)
      offset(r = r) square([h - 2*r, w - 2*r], center = true);
}

// y 반평면. side = +1 → y ≥ +gap/2 (좌측 셸), side = -1 → y ≤ -gap/2 (우측 셸)
module half_space(side, gap = shell_gap) {
  big = 500;
  if (side > 0) translate([-big/2,  gap/2, -big/2]) cube([big, big, big]);
  else          translate([-big/2, -big - gap/2, -big/2]) cube([big, big, big]);
}

// 타원 로프트용 얇은 디스크
module ell_disk(rx, ry, t = 0.6) {
  scale([rx, ry, 1]) cylinder(h = t, d = 2, center = true);
}

// -----------------------------------------------------------------------------
// 배럴 / 그립 외형과 내부 캐비티
// -----------------------------------------------------------------------------
// 센서 데크 착좌용 평탄 레일 (배럴 윗면 일부를 평평하게)
module rail_outer() {
  translate([(rail_x0 + rail_x1)/2, 0, rail_z0])
    linear_extrude(height = barrel_top - rail_z0)
      offset(r = rail_r)
        square([rail_x1 - rail_x0 - 2*rail_r, rail_w - 2*rail_r], center = true);
}

module rail_cavity() {
  t = wall_body;
  translate([(rail_x0 + rail_x1)/2, 0, rail_z0 + t])
    linear_extrude(height = barrel_top - rail_z0 - 2*t)
      offset(r = rail_r - t)
        square([rail_x1 - rail_x0 - 2*rail_r, rail_w - 2*rail_r], center = true);
}

module barrel_outer() {
  union() {
    rrect_bar(barrel_len, barrel_w, barrel_h, barrel_r);
    rail_outer();
  }
}

module barrel_cavity() {
  t = wall_body;
  union() {
    translate([t, 0, 0])
      rrect_bar(barrel_len - 2*t, barrel_w - 2*t, barrel_h - 2*t, barrel_r - t);
    rail_cavity();
  }
}

// 그립 로프트. hull() 은 볼록껍질이라 웨이스트가 사라지므로 인접 스테이션끼리만 hull 한다.
// s > 0 이면 반경을 s 만큼 줄인 내부 캐비티용 형상.
module grip_loft(s = 0) {
  for (i = [0 : len(grip_prof) - 2])
    hull()
      for (k = [i, i + 1]) {
        p = grip_prof[k];
        translate([grip_x - p[0]*tan(grip_rake), 0, barrel_bot - p[0]])
          ell_disk(p[1] - s, p[2] - s);
      }
}

module grip_outer() { grip_loft(0); }

module grip_cavity() {
  intersection() {
    grip_loft(wall_grip);
    // 버트 바닥에 wall_grip 두께를 남긴다
    translate([-250, -125, barrel_bot - grip_drop + wall_grip])
      cube([500, 250, 500]);
  }
}

// -----------------------------------------------------------------------------
// 체결 보스
//   좌측 셸(side=+1): 외피 → 분할면 관통 슬리브, 바깥에서 카운터보어
//   우측 셸(side=-1): 분할면 → 내부 블라인드 보스, M3 인서트 압입
//   하중 경로: 나사머리 → 좌보스 → 분할면 → 우보스 → 인서트  (셸을 찌그러뜨리지 않는다)
// -----------------------------------------------------------------------------
module boss_left(x, z, len_y) {
  translate([x, shell_gap/2, z]) rotate([-90, 0, 0]) cylinder(h = len_y, d = boss_d);
}

module boss_left_cut(x, z, cb_y) {
  translate([x, cb_y, z]) rotate([-90, 0, 0]) cylinder(h = 80, d = m3_head_d);
  translate([x, -eps,  z]) rotate([-90, 0, 0]) cylinder(h = 80, d = m3_free_d);
}

module boss_right(x, z, len_y) {
  translate([x, -shell_gap/2, z]) rotate([90, 0, 0]) cylinder(h = len_y, d = boss_d);
}

module boss_right_cut(x, z) {
  translate([x, -shell_gap/2 + eps, z]) rotate([90, 0, 0])
    cylinder(h = m3_thread_len, d = m3_selftap_d);
}

// M3 접시머리 자리 (축 = +Z, top_z 가 판 윗면)
module m3_csk_z(top_z) {
  translate([0, 0, top_z - m3_csk_h])
    cylinder(h = m3_csk_h + eps, d1 = m3_free_d, d2 = m3_csk_d);
}

// M3 셀프태핑 하부 구멍 (축 = +Z)
module m3_selftap_z(depth = m3_thread_len) {
  cylinder(h = depth + eps, d = m3_selftap_d);
}

// 다월 핀 구멍 (양쪽 셸 대칭)
module dowel_hole(x, z, side) {
  translate([x, side * shell_gap/2, z])
    rotate([side > 0 ? -90 : 90, 0, 0])
      cylinder(h = dowel_len/2 + 0.8, d = dowel_d + 2*fit_dowel);
}

// -----------------------------------------------------------------------------
// 넥 소켓 축 좌표계
//   사용법:  neck_frame() translate([0,0,t]) <형상>;   t = 소켓 입구부터의 거리
//   local +Z  →  neck_dir()
// -----------------------------------------------------------------------------
module neck_frame() {
  translate(neck_org()) rotate([0, 90 + neck_angle, 0]) children();
}
