cmake_minimum_required(VERSION 3.8)
project(nar_scribe_arm_description)

find_package(ament_cmake REQUIRED)

# cad/ 가 형상의 정본이다 (OpenSCAD 부품 소스 + params.scad 치수표).
# meshes/ 는 scripts/build_cad.py 가 그것을 렌더·조립해 만든 산출물이고,
# urdf/generated_*.xacro 도 같은 스크립트가 만든다.
install(DIRECTORY urdf meshes launch rviz cad
  DESTINATION share/${PROJECT_NAME}
)

install(PROGRAMS
  scripts/build_cad.py
  scripts/step_tess.py
  DESTINATION lib/${PROJECT_NAME}
)

ament_package()
