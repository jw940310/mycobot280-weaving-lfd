# 진행 현황 영상 (W1~W6)

myCobot 280 위빙 LfD 파이프라인의 1~6주차 결과 중 "보여줄 만한 것"만 골라
영상으로 뽑았다. 전부 **1280x720 / 30fps / mp4**. 1~4번은 나레이션 없이 자막으로
설명하고, 5번은 자막 없이 시연 화면만 담았다.

| # | 파일 | 길이 | 무엇을 보여주나 | 근거 문서 |
|---|---|---|---|---|
| 1 | `01_weaving_replay_pen_trace.mp4` | 52s | 학습한 위빙 스킬 3종(line/zigzag/crescent)을 시뮬레이션 로봇으로 재생. TCP 펜 트레이스(주황)가 도구가 지나간 자리를 그린다 | [replay.md](../replay.md) §1~2 |
| 2 | `02_digital_twin_gazebo.mp4` | 27s | 디지털 트윈 — Gazebo 물리 시뮬레이션에서 같은 궤적 실행 (RTF 1.00) | [replay.md](../replay.md) §2 |
| 3 | `03_dmp_skill_learning_generalization.mp4` | 51s | 시연 10건 → medoid → DMP 학습 → 시작점·경로 길이·진폭 일반화 | [dmp_integration.md](../dmp_integration.md) §4~7 |
| 4 | `04_quantitative_validation.mp4` | 37s | 재현율·충돌 회피·도달성·속도 한계의 정량 결과 | [replay.md](../replay.md) §3~6 |
| 5 | `05_demo_only.mp4` | 53s | **자막 없는 시연 화면만** — RViz 3종 + Gazebo. 발표 중 배경 재생이나 다른 자막을 얹을 소스로 쓴다 | — |

## 영상별 핵심 수치

**1 · 위빙 재생** — 3종 전부 Cartesian fraction 100%. 진폭 15mm 기준 최대
관절속도는 한계의 24~30%. 화면의 주황 선이 `tcp_trace`가 tf에서 모은 실제 TCP
경로이고, 큰 호는 home→시작자세 리드인, 시편 위 작은 지그재그가 위빙이다.

**2 · 디지털 트윈** — MoveIt2가 계획한 궤적을 Gazebo의 `arm_controller`가 실행.
fake 컨트롤러와 동일한 ros2_control 스택이라 재생 노드가 그대로 붙는다 (하드웨어
스왑 구조 유지). speed_scale 0.5x로 촬영.

**3 · DMP 학습·일반화** — 자기적합 RMSE 0.24/0.25/0.30mm, 진폭 충실도
99/91/104%. 일반화는 시작점 +8mm 정확 도달, 경로 40→65mm(피치 11.6→18.6mm),
진폭 목표 3mm/8mm → 실측 3.000mm/7.999mm.

**4 · 정량 검증** — 위치 RMSE 0.21~0.46mm(전 shape 서브밀리미터), 진폭 재현
92.5~103.0%. 작업물 충돌 객체 유무로 같은 궤적이 100%↔0%로 갈린다. 심을
+120mm 밀면 fraction 71.6%로 실행 거부, +150mm는 IK 실패. 권고 최대 안전
배속 ≈ 6x.

**5 · 시연 화면만** — 1·2번과 같은 재생을 다시 촬영하되 화면에 덧그린 것이 전혀
없다. 웨이포인트 좌표축·TF 같은 개발용 오버레이도 껐다(로봇·작업물·펜 트레이스만).
계획 대기(정지 화면) 구간은 잘라내고 클립 사이는 0.4초 디졸브로 이었다.
구성: line → zigzag → crescent (RViz, 각 진폭 15mm 1.0x) → line (Gazebo, 0.5x).

## 직접 돌려보기 (터미널 명령)

모든 터미널에서 공통 준비:

```bash
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
source install/setup.bash          # 빌드 전이면 colcon build --symlink-install 먼저
```

`ros2 run` 인자의 상대경로는 `~/ros2_ws` 기준이다.

### 1 · 위빙 재생 + 펜 트레이스 (RViz)

```bash
# [터미널 A] move_group(fake 컨트롤러) + 재생 전용 RViz + tcp_trace
ros2 launch mycobot_280_lfd_replay replay_view.launch.py

# [터미널 B] 3종 스킬 순차 재생 (영상과 동일: 진폭 15mm)
for s in line zigzag crescent; do
  ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args \
      -p library_shape:=$s -p amplitude_mm:=15.0 -p execute:=true
done
```

- 의도한 웨이포인트(파랑 좌표축)까지 겹쳐 보려면 터미널 C에서 같은 파라미터로
  `ros2 run mycobot_280_lfd_replay waypoint_converter --ros-args -p library_shape:=line -p amplitude_mm:=15.0`
- 주황 트레이스는 누적된다. 지우려면 터미널 A의 런치를 재시작한다.
- 각 실행이 fraction·웨이포인트 수·최대 관절속도(한계 대비 %)를 로그로 찍는다.

### 2 · 디지털 트윈 (Gazebo)

```bash
# [터미널 A] Gazebo 물리 + arm_controller + move_group (작업물 이미 스폰됨)
ros2 launch mycobot_280_lfd_moveit_config gazebo_demo.launch.py

# [터미널 B] 같은 재생 노드를 그대로 붙인다 (영상은 0.5배속 촬영)
ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args \
    -p library_shape:=line -p amplitude_mm:=15.0 -p speed_scale:=0.5 -p execute:=true
```

RTF는 Gazebo 창 하단 Real Time Factor에서 본다. GUI 없이 돌리려면
`gui:=false rviz:=false`.

### 3 · DMP 학습·일반화

move_group 불필요, CLI만으로 영상의 수치가 그대로 재현된다.

```bash
ros2 run mycobot_280_lfd_dmp check_dmp_env            # movement_primitives 연동 확인
ros2 run mycobot_280_lfd_dmp train_dmp --shape all    # 시연 10건 → medoid → 학습 → data/models/*.npz
ros2 run mycobot_280_lfd_dmp build_library            # 품질 게이트(자기적합 RMSE·진폭 충실도) → library.json

# 일반화 3종 (영상의 시작점 / 경로 길이 / 진폭)
ros2 run mycobot_280_lfd_dmp dmp_generalize data/models/line.npz -o /tmp/line_start.csv \
    --start 0.0 0.008 0.008                           # 시작점 횡 +8mm
ros2 run mycobot_280_lfd_dmp dmp_generalize data/models/line.npz -o /tmp/line_long.csv \
    --goal 0.065 0.0 0.008                            # 경로 40→65mm (피치 11.6→18.6mm)
ros2 run mycobot_280_lfd_dmp dmp_generalize data/models/line.npz -o /tmp/line_amp8.csv \
    --amplitude-mm 8.0                                # 진폭 목표 8mm

ros2 run mycobot_280_lfd_dmp extract_weave_params data/trajectories/gen/line_*.csv  # 진폭·주파수·이송속도 재측정
```

RViz에서 원본↔일반화를 겹쳐 보려면 (인자 없으면 기본 데모/재현 CSV):

```bash
ros2 launch mycobot_280_lfd_dmp dmp_compare.launch.py \
    demo_csv:=$PWD/data/trajectories/gen/line_base.csv \
    dmp_csv:=$PWD/data/trajectories/gen/line_amp8.csv
```

### 4 · 정량 검증

```bash
# [터미널 A] move_group만 (RViz 불필요 — 전부 콘솔 리포트)
ros2 launch mycobot_280_lfd_moveit_config demo.launch.py rviz:=false

# [터미널 B] 항목별로 하나씩
ros2 run mycobot_280_lfd_replay evaluate_reproduction                            # 진폭 재현율·횡/위치 RMSE
ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args -p analyze:=true     # shape×진폭 계획 성공률
ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args -p safety_demo:=true # 작업물 충돌(100%↔0%) + 도달성 경계
ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args -p tuning_demo:=true # speed_scale별 관절속도 → 안전 배속 ≈6x
ros2 run mycobot_280_lfd_replay e2e_check                                        # 새 seed로 데이터→학습→계획 한 바퀴
```

`e2e_check`는 `data/e2e`(gitignore)에서 돌아 정본 데이터셋을 건드리지 않는다.

## 어떻게 만들었나

- 1·2번은 **실제로 돌아가는 시뮬레이션 화면 녹화**다 (합성 애니메이션 아님).
  사용자 데스크톱을 점유하지 않도록 Xephyr 중첩 X 서버(`:7`)에 RViz/Gazebo를
  띄우고 그 화면만 캡처했다.
- 3·4번은 저장소의 **실제 데이터**(`data/trajectories/`)와 문서에 기록된 측정값을
  matplotlib으로 렌더링했다.
- 조립 스크립트는 세션 스크래치패드에 있고 저장소에는 커밋하지 않았다.
  재촬영이 필요하면 `docs/replay.md`의 명령을 그대로 쓰면 된다.

> mp4는 용량이 커서(합계 약 42MB) git에 올리려면 `.gitignore` 또는 LFS 처리를
> 먼저 정하는 게 좋다.
