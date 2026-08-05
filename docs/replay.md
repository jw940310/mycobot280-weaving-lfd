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

## 2. Cartesian 재생 + Planning 성공률 분석 (07.30)

웨이포인트를 `/compute_cartesian_path`에 넣어 관절 궤적으로 풀고, 도달 비율
(fraction)을 보고한다. 원하면 로봇에 재생한다.

```bash
# move_group 먼저 (fake 컨트롤러 또는 Gazebo)
ros2 launch mycobot_280_lfd_moveit_config demo.launch.py

# 성공률 분석 (shape·진폭별 fraction, 실행 없이 계획만)
ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args -p analyze:=true
# 단일 재생 (라이브러리 line, 진폭 8mm)
ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args \
    -p library_shape:=line -p amplitude_mm:=8.0 -p execute:=true
```

### Planning 성공률 (fraction)

시작 상태를 첫 웨이포인트에 맞춰야(=`/compute_ik`로 풀어 start_state로 넣음)
fraction이 의미 있다. eef_step=2mm, avoid_collisions=true 기준 전 조건 100%:

| shape | A=정본 | A=3mm | A=5mm | A=8mm |
|---|---|---|---|---|
| line / zigzag / crescent | 100% | 100% | 100% | 100% |

위빙 궤적이 작업공간 안에 온전히 들어간다(진폭 8mm까지 도달 가능).

### 재생에서 걸렸던 세 가지

1. **시작점 불일치**: 궤적은 첫 웨이포인트 q0에서 시작하는데 로봇은 home에
   있어 "start point deviates ... 0.01"로 거부된다. 현재 관절상태를 궤적 앞에
   램프(기본 2s)로 이어붙여 해결(`prepend_current_state`). 리드인 덕에 q0
   속도가 ≈0이라 이음매가 매끄럽다.
2. **시간 미부여**: `compute_cartesian_path`는 기하 경로만 주고 시간
   파라미터화를 안 한다(전 점 t=0). 관절공간 누적 호길이에 비례해 원본 위빙
   시간에 시간을 매긴다(`time_parameterize`). 정지 구간은 자연히 압축된다.
3. **execute_trajectory가 안 움직임**: move_group의 `/execute_trajectory`
   액션은 이 `mock_components/GenericSystem` 구성에서 SUCCESS를 반환하면서도
   관절을 움직이지 않는다(컨트롤러가 goal 도달을 보고하나 /joint_states 불변).
   그래서 `JointTrajectoryController`의 토픽(`/arm_controller/joint_trajectory`)
   에 직접 발행한다 — 관절 기록으로 베이스 관절이 ±0.13rad로 위빙 진동함을
   확인. RViz에서 로봇 팔이 작업물 위 위빙 궤적을 따라 움직인다.

### 두 가지 재생 뷰

**작업물까지 보려면 Gazebo** (권장) — lfd_workpiece(작업대+시편)가 이미
스폰돼 있어 로봇이 시편 위에서 위빙하는 것을 그대로 본다. 컨트롤러가 같은
`arm_controller`라 재생 노드가 그대로 붙는다.

```bash
ros2 launch mycobot_280_lfd_moveit_config gazebo_demo.launch.py
# (다른 터미널) 재생
ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args \
    -p library_shape:=line -p amplitude_mm:=15.0 -p execute:=true
```

**빠른 확인은 RViz 전용 뷰** — Gazebo 없이 가볍게 본다. MoveIt 데모 RViz의
MotionPlanning '유령 로봇'을 빼고 단일 로봇 + TCP 펜 트레이스 + 웨이포인트만
띄운다. 작업물은 표시하지 않는다(그건 Gazebo의 몫).

```bash
ros2 launch mycobot_280_lfd_replay replay_view.launch.py
ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args \
    -p library_shape:=line -p amplitude_mm:=15.0 -p execute:=true
```

`tcp_trace` 노드가 tf의 `g_base→joint6_flange`를 모아 도구가 지나간 자리를
`nav_msgs/Path`(주황)로 그린다 — 로봇이 위빙을 '그리는' 펜 트레이스로, W8
실물 종이 Pen Trace의 예고편이다. 큰 호는 home→시작자세 이동(램프), 작업물
위 작은 지그재그가 위빙이다. 트레이스를 지우려면 `tcp_trace`를 재시작한다.

## 3. 충돌 회피 + IK/특이점 회피 (07.31)

```bash
# 두 전략 실증 (작업물 충돌·도달성 경계)
ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args -p safety_demo:=true
```

### 충돌 회피 — 작업물을 계획 씬에 넣어야 실제로 피한다

lfd_workpiece는 Gazebo 물리용이라 MoveIt 계획 씬에는 없다. 그래서
`avoid_collisions=True`로 계획해도 **자기충돌만** 피하고 시편은 무시된다.
`scene.py`가 작업물(작업대+시편)을 `CollisionObject`로 `/apply_planning_scene`에
넣어 진짜 충돌 회피를 만든다(형상은 model.sdf를 옮김). 재생 노드는 계획 전
자동으로 이걸 추가한다(`add_workpiece` 기본 true).

위빙을 시편 속으로 낮추며 계획한 fraction(avoid_collisions=True):

| TCP 시편 위 | 작업물 없음 | 작업물 있음 |
|---|---|---|
| +8mm(정본) / +4mm | 100% | 100% |
| 0mm(표면) / −4mm | 100% | **0%** (관통 거부) |

같은 궤적이 작업물 유무로 100%↔0%가 갈린다 — 충돌 객체가 관통을 막는 증거.
플랜지 반경 탓에 실효 안전 스탠드오프는 ~+4mm.

### IK/특이점 회피 — 도달 불가 구간을 감지해 실행 거부

Cartesian 경로는 시작 상태를 첫 웨이포인트 IK 해로 맞추므로, 도달 불가 배치는
곧장 드러난다. 심을 로봇에서 +x로 밀며:

| 심 +x | fraction | 판정 |
|---|---|---|
| 0 / +60mm | 100% | 전구간 도달 |
| +120mm | 71.6% | 부분 도달(작업공간 경계/특이점) → 실행 거부 |
| +150mm 이상 | IK 실패 | 첫점 도달 불가 → 실행 거부 |

전략(재생 경로에 적용): 첫점 IK 실패면 실행 거부, `fraction < min_fraction`
(기본 0.99)이면 충돌·경계·특이점 가능성으로 보고 실행 거부한다 — 나쁜 경로를
로봇에 내리지 않는다. `jump_threshold`로 특이점 근처 관절 점프도 가드할 수 있다.

## 4. 속도/스케일 튜닝 (08.03)

위빙 재생 속도를 `speed_scale`로 조절한다 — DMP 원본 timing을 나눠 빠르게/
느리게 만든다(1.0=원본, 0.5=절반 속도, 2.0=2배). `time_parameterize`가 관절
공간 호길이로 시간을 매기고 중앙차분으로 관절 속도까지 넣는다.

```bash
ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args -p tuning_demo:=true
ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args \
    -p library_shape:=line -p speed_scale:=0.5 -p execute:=true   # 검증용 느린 재생
```

### 관절 속도 한계 대비 스케일

관절 속도 한계 2.0944 rad/s(joint_limits.yaml). 관절 속도는 스케일에 비례:

| speed_scale | 재생[s] | 최대 관절속도 | 판정 |
|---|---|---|---|
| 0.5 | 8.6 | 8% | OK |
| 1.0(원본) | 4.3 | 17% | OK |
| 2.0 | 2.15 | 34% | OK |
| 6.0 | 0.72 | 97% | OK |
| 8.0 | 0.54 | 125% | 한계 초과 |

**권고 최대 안전 스케일 ≈ 6×**(속도 한계). 원본(1×)은 17%로 여유가 크다.
검증엔 0.5×, 시연엔 1~2×를 쓴다. 재생 경로는 실행 전 최대 관절속도를 재고
한계를 넘으면 실행을 거부한다. 끝단 실행 확인: 0.5×는 총 16.1s, 2×는 9.9s로
위빙 시간이 스케일대로 바뀐다.

(가속도는 성긴 기하 경로의 유한차분이라 스파이크가 커 하드 지표로 쓰지 않는다
— 실효 가속도는 컨트롤러 보간과 eef_step 밀도에 달렸다. 속도가 실질 튜닝
파라미터다.)

## 5. End-to-End 통합 확인 (08.04)

W3~W5 전 과정을 **새 seed 데이터로 처음부터** 한 바퀴 돌려 단계 간 연결을
검증한다 — 어느 한 곳이 깨지면 여기서 잡힌다.

```bash
ros2 launch mycobot_280_lfd_moveit_config demo.launch.py rviz:=false  # 또는 gazebo_demo
ros2 run mycobot_280_lfd_replay e2e_check
```

격리 워크스페이스(`data/e2e`, gitignore)에서 정본 데이터셋을 건드리지 않고
실행한다. seed 123으로 5 trial/shape:

| 단계 | 내용 | 결과 |
|---|---|---|
| 1. 데이터 생성 | synth (3 shape × 5 trial, 리드인 0.5s) | OK 15 trial |
| 2. 라이브러리 학습 | build_library (품질 게이트) | OK 전 게이트 통과 |
| 3. 변환+계획 | 일반화(진폭 6mm+시작 이동)→웨이포인트→Cartesian | OK line/zigzag/crescent 전부 fraction 100% |

데이터→학습→일반화→변환→계획이 처음부터 하나로 꿰어짐을 확인 — W5(시뮬레이션
내 궤적 재생) 완성.

## 6. 위빙 형태 재현율 정량 평가 (W6 08.05)

파이프라인 끝단이 의도한 위빙을 얼마나 충실히 재현하는지 잰다. 의도 위빙(DMP
궤적)을 Cartesian으로 계획한 해(관절 궤적)를 `/compute_fk`로 되풀어 '실제 TCP
경로'를 얻고, workpiece 프레임에서 정규화 누적 호길이로 정렬해 비교한다.

```bash
ros2 launch mycobot_280_lfd_moveit_config demo.launch.py rviz:=false
ros2 run mycobot_280_lfd_replay evaluate_reproduction
```

| shape | 진폭 재현 | 횡 RMSE | 위치 RMSE |
|---|---|---|---|
| line | 103.0% | 0.39mm | 0.46mm |
| zigzag | 94.8% | 0.18mm | 0.21mm |
| crescent | 92.5% | 0.19mm | 0.22mm |

**전 shape 서브밀리미터 재현**(위치 RMSE 0.2~0.46mm), 진폭 충실도 92~103%.
변환·IK·Cartesian 보간을 거쳐도 위빙 형태가 유지된다(mock 하드웨어는 명령=
상태라 실행오차 0 — 물리 추종오차는 W7~8 실물 몫).

설계 노트:
- **정렬은 정규화 호길이로** 한다. travel 위치(s)로 정렬하면 crescent는 전진
  bulge 탓에 s가 비단조라 보간이 깨진다(초기 1.96mm → 호길이 정렬 0.19mm).
- **시간 기반 주파수는 안 쓴다.** FK 실제 경로엔 독립적 timing이 없어 시간
  주파수는 아티팩트(±9%)가 크다. 같은 심·웨이포인트를 따라가므로 주기 수는
  정의상 보존 — 형태 충실도는 진폭·위치 RMSE로 판단한다.

이 수치가 W6 Gate Review(08.06)의 정량 근거다: 위빙 재현 서브밀리미터.
