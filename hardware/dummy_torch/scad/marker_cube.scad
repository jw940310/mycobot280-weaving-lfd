// =============================================================================
// ArUco 다면 마커 큐브
//
//   한 변 54 / 타일 50 (마커 36 + 여백 7) / 리세스 0.4
//   리세스가 인화지 타일의 정렬 지그 역할을 한다 — 눈대중으로 붙여도
//   마커 중심이 면 중심에서 ±0.2 mm 안에 들어온다. 이게 곧 큐브 캘리브레이션이다.
//
//   면 배정 (큐브 프레임 = 토치 바디 프레임과 축 평행):
//     +X 전방 / +Y 좌측 / -X 후방 / -Y 우측 / +Z 상면    (-Z 는 마운트면)
//
//   출력: 열린 -Z 면을 베드에 붙인다. 서포트 없음.
//         상면은 브리징 구간이므로 내부 십자 리브 + 상면 6 layer 로 처리한다.
// =============================================================================
include <lib.scad>

h = cube_size/2;
tile_pocket = tile_size + tile_clr;          // 50.4

// 마커를 붙일 5개 면의 [법선, 회전] 정의
cube_faces = [
  [  1,  0,  0 ],
  [  0,  1,  0 ],
  [ -1,  0,  0 ],
  [  0, -1,  0 ],
  [  0,  0,  1 ]
];

module cube_shell() {
  difference() {
    cube([cube_size, cube_size, cube_size], center = true);
    // 내부 캐비티 — -Z 로 열려 있다. 상면만 wall_cube_top 을 남긴다.
    translate([0, 0, -1])
      cube([cube_size - 2*wall_cube,
            cube_size - 2*wall_cube,
            cube_size - wall_cube_top + 2], center = true);
  }
}

// 상면 브리징 지지 + 큐브 비틀림 강성
module cube_ribs() {
  intersection() {
    cube([cube_size - 2*wall_cube + 0.02,
          cube_size - 2*wall_cube + 0.02,
          cube_size], center = true);
    union() {
      cube([cube_size, cube_rib_t, cube_size], center = true);
      cube([cube_rib_t, cube_size, cube_size], center = true);
    }
  }
}

// 바닥 마운트 패드 (스토크 플랜지와 짝) + 벽으로 가는 거싯
module cube_mount() {
  translate([0, 0, -h])
    cube([cube_pad, cube_pad_y, cube_pad_t*2], center = true);   // 아래 절반은 나중에 잘린다
  // 보스 4개 — 네 구멍 전부 살을 준다.
  //   나사 2개(대각) : Ø8 x 9 → 패드 4 와 합쳐 셀프태핑 8 mm 확보
  //   다월 2개(대각) : Ø7 x 6 → 다월이 6.5 mm 물린다
  //   큐브 속이 비어 있으므로 위로 세우는 편이 패드를 통째로 두껍게 하는 것보다 훨씬 가볍다.
  for (p = stalk_screw_pts())
    translate([p[0], p[1], -h + cube_pad_t - 0.01])
      cylinder(h = cube_stud_h, d = cube_stud_d);
  for (p = stalk_dowel_pts())
    translate([p[0], p[1], -h + cube_pad_t - 0.01])
      cylinder(h = cube_dpin_h, d = cube_dpin_d);
  // 패드 → 측벽 거싯 4개 (벽 안쪽면까지만, 바깥으로 삐져나가지 않게)
  gl = (h - wall_cube) - (cube_pad/2 - 1);
  for (a = [0, 90, 180, 270])
    rotate([0, 0, a])
      translate([cube_pad/2 - 1, -1.0, -h])
        cube([gl, 2.0, 14], center = false);
}

module cube_cuts() {
  // 5면 타일 리세스
  for (n = cube_faces) {
    if (n[0] != 0)
      translate([n[0]*(h - tile_recess/2 + eps), 0, 0])
        cube([tile_recess + 2*eps, tile_pocket, tile_pocket], center = true);
    if (n[1] != 0)
      translate([0, n[1]*(h - tile_recess/2 + eps), 0])
        cube([tile_pocket, tile_recess + 2*eps, tile_pocket], center = true);
    if (n[2] != 0)
      translate([0, 0, n[2]*(h - tile_recess/2 + eps)])
        cube([tile_pocket, tile_pocket, tile_recess + 2*eps], center = true);
  }

  // 패드 아래 절반 잘라내기 (바닥면 평탄화)
  translate([0, 0, -h - 20]) cube([200, 200, 40], center = true);

  // 다월 2 — 여기에 압입한다 (플랜지는 통과 구멍이라 얇아서 압입면이 될 수 없다).
  // 5.5 압입 + 4.5 돌출 → 플랜지 4 mm 를 지나 0.5 가 스토크 캐비티로 들어간다.
  for (p = stalk_dowel_pts())
    translate([p[0], p[1], -h - eps])
      cylinder(h = dowel_in_cube + eps, d = dowel_d + 2*fit_press);

  // M3 2 (반대 대각) — 아래에서 보스에 직접 태핑한다. 너트도 인서트도 없다.
  for (p = stalk_screw_pts())
    translate([p[0], p[1], -h - eps])
      cylinder(h = m3_thread_len + eps, d = m3_selftap_d);

  // 조립 방향 표식 — 마운트면에 +X 각인.
  // 보스(0,±7)·(±7,0) 를 스치지 않도록 빈 모서리에 둔다.
  translate([9.5, 9.5, -h - eps])
    linear_extrude(height = 0.6)
      text("X+", size = 3.5, halign = "center", valign = "center",
           font = "Liberation Sans:style=Bold");
}

module marker_cube() {
  difference() {
    union() { cube_shell(); cube_ribs(); cube_mount(); }
    cube_cuts();
  }
}

// 출력 배치 — 열린 면을 베드에
module marker_cube_printable() { translate([0, 0, h]) marker_cube(); }
