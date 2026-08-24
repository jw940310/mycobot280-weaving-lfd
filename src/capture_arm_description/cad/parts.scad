// 부품 하나만 렌더한다.  openscad -D 'PART="S1"' -o out.stl parts.scad
//
// 조립 배치는 여기 없다 — scripts/build_cad.py 의 표가 정본이다. 부품마다
// 따로 CGAL 을 돌리면 관절 하나가 2분에서 4초로 줄고, 부품별 STL 이 그대로
// BOM 의 질량 계산 입력이 된다.
include <socket.scad>
include <tube.scad>
include <counterbalance.scad>
include <endeffector.scad>

PART = "S1";
SZ   = "A";      // 카트리지 부품용 사이즈

module render_part(p, s) {
  // ── 카트리지 (사이즈 A/B/C) ──
  if      (p=="C1") c1_housing(s);
  else if (p=="C2L") c2_shaft(s, true);
  else if (p=="C2S") c2_shaft(s, false);
  else if (p=="C3D") bearing(cart("D")[4], cart("D")[5], cart("D")[6]);
  else if (p=="C3") bearing(cart(s)[4], cart(s)[5], cart(s)[6]);
  else if (p=="C4") c4_inner_sleeve(s);
  else if (p=="C5") c5_outer_sleeve(s);
  else if (p=="C6") c6_inner_nut(s);
  else if (p=="C7") c7_outer_nut(s);
  else if (p=="C8") c8_seal(s);
  else if (p=="C9") c9_disk(s);
  else if (p=="C10") c10_board(s);
  else if (p=="C11") c11_plate(s);
  else if (p=="C12") c12_slipring(s);
  else if (p=="C13") c13_cover(s);
  // ── 골격 ──
  else if (p=="S1") s1_shoulder();
  else if (p=="S2") s2_elbow();
  else if (p=="S3") s3_wrist();
  else if (p=="S4") s4_wrist_out();
  else if (p=="A1") a1_pitch_yoke_j2();
  else if (p=="A2") a2_pitch_yoke_j4();
  else if (p=="B1") b1_mount_plate();
  else if (p=="B2") b2_kinematic_seat();
  else if (p=="B3") b3_j1_adapter();
  // ── 튜브 ──
  else if (p=="T1") t1_upper_tube();
  else if (p=="T2") t2_upper_sleeve();
  else if (p=="T3") t3_upper_sleeve_top();
  else if (p=="T4") t4_fore_tube();
  else if (p=="T5") t5_fore_sleeve();
  else if (p=="T6") t6_fore_sleeve_top();
  // ── 중력 보상 ──
  else if (p=="G1") g1_spring_j2();
  else if (p=="G2") g2_anchor_j2();
  else if (p=="G3") g3_cam_j2();
  else if (p=="G4") g4_spring_j4();
  else if (p=="G5") g5_anchor_j4();
  else if (p=="G6") g6_cam_j4();
  else if (p=="G7") g7_machined_spring_j6();
  else if (p=="G8") g8_idler();
  // ── 엔드 이펙터 ──
  else if (p=="E1") e1_j7_flange();
  else if (p=="E2") e2_x_rail();
  else if (p=="E3") e3_x_carriage();
  else if (p=="E4") e4_x_screw();
  else if (p=="E5") e5_y_rail();
  else if (p=="E6") e6_y_carriage();
  else if (p=="E7") e7_y_screw();
  else if (p=="E8") e8_g10_block();
  else if (p=="E9") e9_offset_bracket();
  else if (p=="E10") e10_clamp_cap();
  else if (p=="E12") e12_imu_housing();
  else assert(false, str("알 수 없는 부품: ", p));
}

render_part(PART, SZ);
