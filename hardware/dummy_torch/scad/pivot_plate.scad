// =============================================================================
// 피벗 캘리브레이션 딤플 플레이트
//
//   Ø6 볼 팁을 이 원뿔 시트에 앉히고 토치 자세만 바꿔가며 20~30 포즈를 찍으면
//   구 중심(= TCP)이 불변점으로 남는다. 시트 각(90°)이 볼보다 무디므로
//   접촉은 항상 "원" 이고, 기울여도 구 중심은 시트 축 위 같은 높이에 머문다.
//
//   시트 중심의 z 높이 (플레이트 윗면 기준):
//     h = (D/2)/sin(θ/2) - (d/2)/tan(θ/2)   ... 여기서는 아래 echo 로 출력
//   workpiece 마커 보드 옆에 나사 4개로 고정해 두고 쓴다.
// =============================================================================
include <lib.scad>

pp_hole_d = 4.5;
pp_inset  = 7;

// 시트 원뿔에 Ø6 볼이 앉았을 때 구 중심이 뜨는 높이
half = pivot_cone_ang / 2;
seat_depth  = (pivot_cone_d/2) / tan(half);              // 시트 깊이
ball_center_h = (tip_ball_d/2) / sin(half) - seat_depth; // 윗면 기준 구 중심 높이

module pivot_plate() {
  difference() {
    union() {
      linear_extrude(height = pivot_plate_t)
        offset(r = 5) square([pivot_plate_xy - 10, pivot_plate_xy - 10], center = true);
      // 시트 주변 보스 — 주변 살을 두껍게 해서 시트가 눌리지 않게
      cylinder(h = pivot_plate_t + 2, d = 20);
    }
    // 원뿔 시트
    translate([0, 0, pivot_plate_t + 2 + eps])
      cylinder(h = seat_depth + eps, d1 = 0, d2 = pivot_cone_d, $fn = 96);
    // 고정 구멍 4
    for (sx = [-1, 1], sy = [-1, 1])
      translate([sx*(pivot_plate_xy/2 - pp_inset), sy*(pivot_plate_xy/2 - pp_inset), -1])
        cylinder(h = pivot_plate_t + 2, d = pp_hole_d);
    // 각인
    translate([0, -pivot_plate_xy/2 + 9, pivot_plate_t - 0.5])
      linear_extrude(height = 0.6)
        text("PIVOT", size = 6, halign = "center", valign = "center",
             font = "Liberation Sans:style=Bold");
  }
}

echo(str("[pivot] 시트 깊이 = ", seat_depth, " mm"));
echo(str("[pivot] 볼 중심 높이(보스 윗면 기준) = ", ball_center_h, " mm"));
