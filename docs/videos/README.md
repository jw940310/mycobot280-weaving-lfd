# 진행 현황 영상 (W1~W6)

myCobot 280 위빙 LfD 파이프라인의 1~6주차 결과 중 "보여줄 만한 것"만 골라
영상으로 뽑았다. 전부 **1280x720 / 30fps / mp4**, 나레이션 없이 자막으로 설명한다.

| # | 파일 | 길이 | 무엇을 보여주나 | 근거 문서 |
|---|---|---|---|---|
| 1 | `01_weaving_replay_pen_trace.mp4` | 52s | 학습한 위빙 스킬 3종(line/zigzag/crescent)을 시뮬레이션 로봇으로 재생. TCP 펜 트레이스(주황)가 도구가 지나간 자리를 그린다 | [replay.md](../replay.md) §1~2 |
| 2 | `02_digital_twin_gazebo.mp4` | 27s | 디지털 트윈 — Gazebo 물리 시뮬레이션에서 같은 궤적 실행 (RTF 1.00) | [replay.md](../replay.md) §2 |
| 3 | `03_dmp_skill_learning_generalization.mp4` | 51s | 시연 10건 → medoid → DMP 학습 → 시작점·경로 길이·진폭 일반화 | [dmp_integration.md](../dmp_integration.md) §4~7 |
| 4 | `04_quantitative_validation.mp4` | 37s | 재현율·충돌 회피·도달성·속도 한계의 정량 결과 | [replay.md](../replay.md) §3~6 |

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
