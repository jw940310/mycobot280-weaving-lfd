// =============================================================================
// 파트 선택 / 어셈블리 미리보기
//
//   단일 파트 STL:  openscad -D 'part="body_left"' -o body_left.stl parts.scad
//   전체 미리보기 :  openscad parts.scad            (part = "assembly")
// =============================================================================
include <params.scad>
use <lib.scad>
use <torch_body.scad>
use <sensor_deck.scad>
use <marker_cube.scad>
use <pivot_plate.scad>

part = "assembly";
hi   = 0;                       // chk_cube_hole 에서 볼 구멍 번호 (0..3)

// -----------------------------------------------------------------------------
// 넥은 바디와 일체이므로 별도 조립품이 없다. 강구만 따로 놓는다.
// -----------------------------------------------------------------------------
module tip_ball() {
  neck_frame() translate([0, 0, nozzle_face_t + tip_center_out]) sphere(d = tip_ball_d);
}

module imu_mock() { color("#1c5f2c", 0.9) wt901c_mock(); }

module assembly() {
  color("#e8e4dc") body_half( 1);
  color("#d8d4cc") body_half(-1);
  color("#4a90d9") sensor_deck();
  imu_mock();
  color("#f5f5f5") translate(cube_ctr()) marker_cube();
  color("#c0c0c8") tip_ball();
}

// -----------------------------------------------------------------------------
if      (part == "assembly")    assembly();
else if (part == "body_left")   body_half_printable( 1);
else if (part == "body_right")  body_half_printable(-1);
else if (part == "sensor_deck") translate([0, 0, -barrel_top]) sensor_deck();
else if (part == "marker_cube") marker_cube_printable();
else if (part == "pivot_plate") pivot_plate();
// 문서용 뷰 — 센서 데크에 제조사 WT901C 원본이 앉은 모습
else if (part == "deck_imu") { color("#4a90d9") sensor_deck(); imu_mock(); }
// 문서용 뷰 — 큐브↔스토크 정합 분해도. 네 구멍 전부 보스가 있고,
// 나사·다월이 스토크 캐비티 직선부 안(축 방향 ±7)에 들어오는 게 보인다.
else if (part == "cube_exploded") {
  color("#4a90d9") sensor_deck();
  // 큐브는 y=0 에서 반 잘라 안쪽 보스 4개가 보이게 한다
  color("#f5f5f5") intersection() {
    translate(cube_ctr() + [0, 0, 46]) marker_cube();
    translate([0, 0, -200]) cube([400, 200, 400]);
  }
  color("#b0b4bc") for (p = stalk_screw_pts())
    translate([stalk_cx + p[0], p[1], deck_top + stalk_h - 16]) cylinder(h = 66, d = 3, $fn = 24);
  // 다월은 큐브 보스에 압입되어 있으므로 큐브와 함께 올라간다
  color("#d08a30") for (p = stalk_dowel_pts())
    translate([stalk_cx + p[0], p[1],
               cube_ctr()[2] + 46 - cube_size/2 - (dowel_len - dowel_in_cube)])
      cylinder(h = dowel_len, d = 3, $fn = 24);
}
// 문서용 뷰 — 마운트 분해도. 리세스·데이텀 패드 3-2-1 과 장공↔나사 정렬이 보인다.
else if (part == "deck_exploded") {
  color("#4a90d9") sensor_deck();
  translate([0, 0, 34]) imu_mock();
  rz = deck_top - imu_recess;
  color("#b0b4bc") for (x = imu_screw_x())
    translate([x, imu_mod_yc(), rz - 8]) cylinder(h = 54, d = 3, $fn = 24);
}
// --- 간섭 검사: 아래 파트들의 부피가 0 이면 간섭 없음 --------------------------
else if (part == "chk_deck_body")
  intersection() { sensor_deck(); union() { body_half(1); body_half(-1); } }
else if (part == "chk_cube_deck")
  intersection() { translate(cube_ctr()) marker_cube(); sensor_deck(); }
else if (part == "chk_imu_deck")
  intersection() { wt901c_mock(); sensor_deck(); }
else if (part == "chk_imu_cube")
  intersection() { wt901c_mock(); translate(cube_ctr()) marker_cube(); }
else if (part == "chk_ball")
  intersection() { tip_ball(); union() { body_half(1); body_half(-1); } }
else if (part == "chk_shells")
  intersection() { body_half(1); body_half(-1); }
// Z 데이텀 패드 3점 아래에 바닥살이 남아 있는지 (경량화 창이 먹지 않았는지).
// 온전하면 패드 하나당 약 45 mm^3, 창에 뚫렸으면 8 mm^3 이하로 떨어진다.
// 무게중심 측정용 — 인쇄물 전체를 조립 위치에 합쳐서 내보낸다 (밀도가 모두 같으므로
// 이 형상의 부피 중심 = 인쇄물의 무게중심)
else if (part == "cog")
  union() {
    body_half(1); body_half(-1); sensor_deck();
    translate(cube_ctr()) marker_cube();
  }
// IMU 장공 나사 위로 육각렌치(Ø7)가 들어가는지 — 큐브/스토크에 걸리면 부피가 잡힌다
else if (part == "chk_driver")
  intersection() {
    for (sx = [-1, 1])
      translate([imu_pocket_x + imu_case_l/2 + sx*imu_slot_pitch/2, 0, deck_top])
        cylinder(h = 40, d = 7);
    union() { translate(cube_ctr()) marker_cube(); sensor_deck(); }
  }
// 데크↔배럴 나사 4개 둘레에 살이 온전한지 (다른 구멍과 겹치면 부피가 준다).
// 링 외경 9 는 +Y 벽 릴리프(y=17.9~)에 닿지 않는 한계값.
// 온전하면 나사당 pi/4*(9^2-6.6^2)*3 = 88 mm^3, 4개 합 약 353.
else if (part == "chk_deck_screw_ring")
  intersection() {
    sensor_deck();
    for (x = deck_screw_x, sy = [-1, 1])
      translate([x, sy*deck_screw_y, barrel_top])
        difference() {
          cylinder(h = deck_t, d = 9);
          translate([0, 0, -1]) cylinder(h = deck_t + 2, d = 6.6);
        }
  }
// 큐브 정합 구멍 4개 각각에 살이 있는지. hi = 0..3 으로 하나씩 본다.
// 보스가 있으면 pi/4*(6.4^2-3.6^2)*6 = 132 mm^3, 패드(4)뿐이면 88 로 떨어진다.
else if (part == "chk_cube_hole")
  intersection() {
    translate(cube_ctr()) marker_cube();
    translate(cube_ctr() + [cube_fix_pts()[hi][0], cube_fix_pts()[hi][1], -cube_size/2])
      difference() {
        cylinder(h = 6, d = 6.4);
        translate([0, 0, -1]) cylinder(h = 8, d = 3.6);
      }
  }
// 스토크 플랜지의 정합 구멍 4개가 전부 관통인지 (Ø2.4 봉이 지나가면 0)
else if (part == "chk_flange_thru")
  intersection() {
    sensor_deck();
    for (p = cube_fix_pts())
      translate([stalk_cx + p[0], p[1], deck_top + stalk_h - stalk_flange_t - 2])
        cylinder(h = stalk_flange_t + 4, d = 2.4);
  }
// 스토크 안에서 큐브 나사를 조일 수 있는지 — 드라이버 통로(Ø7)가 막히면 부피가 잡힌다
else if (part == "chk_stalk_access")
  intersection() {
    sensor_deck();
    for (p = stalk_screw_pts())
      translate([stalk_cx + p[0], p[1], barrel_top - 1])
        cylinder(h = stalk_h + deck_t - stalk_flange_t + 1, d = 7);
  }
else if (part == "chk_pads")
  intersection() {
    sensor_deck();
    for (p = imu_z_pads())
      translate([p[0], p[1], barrel_top - 0.5])
        cylinder(h = deck_t + imu_pad_h + 1, d = imu_pad_d, $fn = 48);
  }
else                            assembly();

// -----------------------------------------------------------------------------
// 파생 좌표 리포트
// -----------------------------------------------------------------------------
tcp = tcp_pos();
ctr = cube_ctr();
r   = cube_to_tcp();
rn  = norm(r);
fx  = 960 / tan(35);                                   // 1920px, HFOV 70° 가정

echo(str("[geom] TCP            = [", tcp[0], ", ", tcp[1], ", ", tcp[2], "] mm"));
echo(str("[geom] 큐브 중심      = [", ctr[0], ", ", ctr[1], ", ", ctr[2], "] mm"));
echo(str("[geom] 큐브→TCP       = [", r[0], ", ", r[1], ", ", r[2], "]  |r| = ", rn, " mm"));
echo(str("[geom] 각도 1° 당 TCP 위치 오차 = ", rn * PI / 180, " mm"));
echo(str("[geom] 전체 길이(X)   = ", tcp[0], " mm,  전체 높이 = ",
         deck_top + stalk_h + cube_size - (barrel_bot - grip_drop), " mm"));
echo(str("[aruco] 마커 ", marker_size, " mm @0.6/0.8/1.0 m = ",
         marker_size*fx/600, " / ", marker_size*fx/800, " / ", marker_size*fx/1000, " px"));
echo(str("[aruco] face_offset   = ", face_offset, " mm"));
