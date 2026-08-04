# 위빙 재생 (W5~)

DMP 스킬 라이브러리(M2)가 만든 위빙 궤적을 시뮬레이션 로봇으로 재생하는
계층(`mycobot_280_lfd_replay`). W5에서 변환기부터 시작한다.

## 1. DMP 궤적 → MoveIt2 웨이포인트 변환 (07.29)

스킬 라이브러리/CSV의 궤적은 TCP 포즈를 **workpiece 기준**으로 담는데, MoveIt
은 계획 좌표계(planning group `arm`의 base_link = **g_base**)의 포즈를 쓴다.
변환기가 그 좌표 변환과 쿼터니언 순서 변환을 맡는다.

```bash
# 라이브러리 스킬을 진폭 7mm로 일반화해 웨이포인트로 변환 + RViz 표시
ros2 launch mycobot_280_lfd_replay waypoint_view.launch.py \
    library_shape:=line amplitude_mm:=7.0 stride:=4

# 특정 CSV 변환
ros2 run mycobot_280_lfd_replay waypoint_converter --ros-args \
    -p csv:=<궤적.csv> -p stride:=4
```

발행: `~/waypoints` (geometry_msgs/PoseArray, frame=g_base). 이 포즈열이
07.30 Cartesian 재생(`/compute_cartesian_path`)의 입력이 된다.

### 변환 수식 (`moveit_convert.py`)

workpiece가 parent(g_base)에 `xyz`/`rpy`로 놓여 있을 때:

```
위치   p_base = wp_xyz + R(wp_rpy) · p_wp
자세   q_base = q(wp_rpy) ⊗ q_wp          (w-first 쿼터니언 곱)
```

- 순수 변환부(`pose_workpiece_to_base`/`trajectory_to_base`)는 ROS 비의존이라
  단독 검증된다: rpy=0 항등, yaw=90° 회전, 회전행렬↔쿼터니언 일관성 확인.
- W3 `check_ik`는 `workpiece.rpy≠0`을 건너뛰었지만, 변환기는 회전까지 합성한다
  (rpy=0에서는 `check_ik`의 `wp_xyz+pos`와 완전히 일치함을 확인).
- 쿼터니언은 스키마가 w-first, ROS msg가 (x,y,z,w) — 경계에서
  `schema.quat_wxyz_to_msg`로 재정렬한다.

### stride (웨이포인트 솎기)

Cartesian path는 `eef_step`으로 웨이포인트 사이를 보간하므로 100Hz 원본을 다
넘길 필요가 없다. `stride`로 솎되 **끝점은 항상 포함**한다(재생 도달 보장).
line 궤적(428행)을 stride=4로 변환하면 109 웨이포인트.

### 검증 (RViz)

`waypoint_view.launch.py`는 로봇 모델(g_base 프레임 제공) + 변환기 + RViz를
띄운다. 웨이포인트가 g_base 기준 좌표축 다발(PoseArray)로 로봇 앞 작업물 위에
위빙 패턴을 그리고, 각 축 방향이 TCP 자세(수직 토치)를 보인다. move_group
없이 변환만 확인한다(실제 재생은 07.30).
