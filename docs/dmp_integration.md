# DMP 연동·학습·추출·일반화·라이브러리 (W4 07.22~07.28)

합성 위빙 궤적(W3)을 DMP로 다루는 전 과정 기록: `movement_primitives` 연동
(07.22), shape별 스킬 학습(07.23), 위빙 파라미터 추출(07.24), 시작/끝점·
진폭 일반화(07.27), 스킬 라이브러리 v1.0 구축(07.28, M2).

## 1. 의존성 설치

이 머신에는 `python3-pip`이 없고 세션 안에서 `sudo`도 못 쓴다. PyPI 배포판을
직접 받아 사용자 site-packages(`~/.local/lib/python3.10/site-packages`)에
푸는 방식으로 우회했다.

```bash
bash scripts/install_python_deps.sh      # 재실행 안전
ros2 run mycobot_280_lfd_dmp check_dmp_env
```

| 패키지 | 버전 | 배포 형태 | 비고 |
|---|---|---|---|
| `pytransform3d` | 3.15.0 | wheel (py3-none-any) | 그대로 unzip |
| `movement_primitives` | 0.9.1 | sdist만 존재 | 순수 파이썬 디렉터리만 복사 |

`numpy` 1.21.5 / `scipy` 1.8.0 / `lxml` 4.8.0은 우분투 기본 패키지로 이미
있었고, 위 두 라이브러리와 호환됐다.

### Cython 가속은 빌드하지 않았다

`movement_primitives`는 선택적으로 `dmp_fast`(Cython) 확장을 갖는데, 이
머신에는 Cython이 없다. 미존재 시 라이브러리가 순수 파이썬 스텝 함수로 자동
폴백하며, 위빙 궤적 규모(~400행, 4초)에서 학습+재현이 약 1.1초라 문제되지
않는다. 실시간 루프에 DMP를 넣게 되면(W5 이후) 그때 재검토할 것.

## 2. 연동 계층

궤적 스키마와 DMP 라이브러리 사이는 `mycobot_280_lfd_dmp.bridge` 한 곳으로만
연결한다. 학습 스크립트가 `movement_primitives`를 직접 부르지 않게 해서,
라이브러리 교체 시 수정 지점을 하나로 묶는 게 목적이다.

```python
from mycobot_280_lfd_dmp.bridge import fit, reproduce, to_trajectory

dmp = fit(traj)                                   # 학습
T, Y = reproduce(dmp, goal_y=new_goal)            # 일반화 재현
repro = to_trajectory(T, Y, 'line_0001_dmp', traj.meta)   # 스키마 v1 복원
```

**쿼터니언 규약이 맞아떨어진다**: 스키마 v1도 w-first, pytransform3d /
movement_primitives도 w-first라 변환 없이 이어붙인다. 순서 변환이 필요한
곳은 ROS 메시지 경계뿐이고 거기서는 `schema.quat_*` 헬퍼를 쓴다.

재현 궤적은 계측값이 아니므로 `source: synthetic`을 유지하고, 출처는 메타
데이터 `dmp:` 키(라이브러리, 원본 trial, 가중치 수)에 남긴다. 실물 로봇
재생분은 W7 이후 `robot_replay`로 기록한다.

## 3. 기동 과도응답과 정지 리드인

처음엔 재현 오차가 위빙 진폭 5mm의 약 25%(전체 RMSE 1.0~1.7mm)로 커 보였다.
원인은 표현력이 아니라 **경계조건**이었다: DMP는 **시작 속도를 0으로 강제**
하는데, 합성 데모는 위빙 위상 중간(=횡방향 속도 최대)에서 출발하므로 DMP가
정지 상태에서 따라잡는 과도 구간을 거친다. 그래서 오차가 **초기 20% 구간에
집중**됐고(line 기준 구간별 y오차 3.26→1.06→0.21→0.23→0.25 mm), 이를 확인한
근거:

- `n_weights_per_dim`을 30 → 120으로 올려도 RMSE가 1.04mm에서 **포화** —
  표현력 문제가 아니라는 증거. (기본값을 30으로 둔 근거)
- `allow_final_velocity`는 거의 무영향(1.622 → 1.621 mm) — 끝점이 아니라
  시작점 제약이 문제이므로.

### 해결: 아크 스타트 dwell (기본 적용)

합성 생성기가 각 데모 앞에 **정지 리드인**(`schema.with_lead_in`, 기본
0.5초)을 붙인다. 시작 속도가 0이 되어 DMP 제약과 맞아떨어지고, 과도가
사라진다. 용접의 아크 스타트 dwell과도 물리적으로 대응한다.
`generate_trajectories --lead-in 0` 으로 끌 수 있다.

리드인 0.5초 전/후 (line_0001):

| | 초기 20% RMSE | 전체 RMSE | 최대 오차 |
|---|---|---|---|
| 리드인 없음 | 3.52 mm | 1.67 mm | 4.40 mm |
| **리드인 0.5초** | **0.19 mm** | **0.28 mm** | **0.69 mm** |

리드인 적용 후 30 trial 전수 재현 RMSE는 **0.21~0.36 mm**, 최대 오차
0.5~1.3 mm로 전 구간 균일하다(정상상태 RMSE ≈ 전체 RMSE).

`bridge.reproduction_error()`는 전체값과 정상상태값(초기 20% 제외)을 함께
반환한다 — 리드인이 없는 데모(예: 실측 데이터)를 받았을 때도 추종 품질을
정직하게 재기 위한 진단 지표로 남겨둔다. `check_dmp_env`의 합격 기준(정상상태
1.0 mm)도 이 값에 건다.

RViz로 눈으로 확인:

```bash
ros2 launch mycobot_280_lfd_dmp dmp_compare.launch.py \
    demo_csv:=<데모.csv> dmp_csv:=<재현.csv>
```

파랑(데모)·주황(DMP 재현)이 시작 구간까지 포개지면 리드인이 먹은 것이다.
화면 원점에 고정된 좌표축은 workpiece 프레임(정지), 움직이는 축이
tcp_demo/tcp_dmp(동기 재생이라 겹쳐 보임)다.

## 4. DMP 스킬 모델 학습 (07.23)

shape당 프로토타입 DMP 스킬 하나를 학습해 `.npz`로 저장한다.

```bash
ros2 run mycobot_280_lfd_dmp train_dmp --shape all   # → data/models/{shape}.npz
```

### medoid를 쓰고 가중치 평균을 안 쓰는 이유

위빙은 진동 운동이고 시연마다 주파수가 지터로 다르다(이 데이터셋은 약 15%).
위상 공간에서 여러 시연의 forcing weights를 **평균하면 어긋난 진동이 겹쳐
진폭이 뭉개진다**(측정상 약 9% 감쇠). 그래서 평균 대신 **medoid** — 위빙
파라미터(진폭·주파수·속도)가 데이터셋 평균에 가장 가까운 대표 시연 — 를 골라
그 하나로 학습한다. 프로토타입은 '깨끗한 정본 위빙'이고, 진폭·주파수 같은
변이는 07.24에서 파라미터로 뽑아 변조한다.

### 학습 결과 (shape당 시연 10건, `n_weights_per_dim=30`)

| shape | medoid | 자기적합 RMSE | 진폭 충실도 |
|---|---|---|---|
| line | line_0010 | 0.24 mm | 99% |
| zigzag | zigzag_0003 | 0.25 mm | 91% |
| crescent | crescent_0006 | 0.30 mm | 104% |

(zigzag 91%는 삼각파의 날카로운 꼭짓점을 30가중치 DMP가 약간 둥글리기 때문.)

### 품질 지표 주의: 재타겟 pose RMSE

프로토타입을 각 시연의 시작/끝점·시간으로 재타겟해 pose 점별 RMSE를 재면
2.5~4.5 mm로 크게 나온다. 이는 **모델 결함이 아니라** 시연 간 위빙 주파수
차이로 생기는 위상 드리프트다 — 점별 RMSE는 주파수가 다른 진동을 비교하는 데
부적합하다(단일 medoid를 재타겟해도 같은 값이 나온다). 모델 충실도는 medoid
자기적합 RMSE와 진폭 보존으로 판단하고, 주파수까지 정렬한 비교는 07.27
변조로 넘긴다 — 그 재료인 진폭·주파수는 07.24(§5)가 뽑아 모델 메타
(`weave_params`)에 기록해 둔다.

### 모델 파일 (`model.py`)

`movement_primitives` 객체를 pickle하지 않고 순수 배열(.npz) + JSON 메타로
저장한다 — 라이브러리 버전에 안 묶이고 사람이 열어볼 수 있게. `DMPSkill.load`
→ `to_dmp()`로 되살리며, 가중치 주입 재생이 원본 학습 DMP와 비트 단위로
일치함을 확인했다. 저장 포맷은 `data/`(gitignore)에 두고 코드+seed로 재생성
한다.

RViz 확인: `dmp_compare.launch.py`에 데모=medoid, 재현=프로토타입 CSV를 물리면
전 구간 포개진다(정본 위빙 재현).

## 5. 위빙 파라미터 추출 (07.24)

궤적에서 위빙의 물리 파라미터(진폭·주파수·이송속도)를 되뽑는다. 프로토타입은
'정본 위빙' 하나만 담으므로(§4), 시연/인스턴스 간 변이는 이 파라미터로 다룬다
— 07.27 일반화(진폭 변경)와 W8 실측 특성 분석의 재료다.

```bash
ros2 run mycobot_280_lfd_dmp extract_weave_params data/trajectories/synthetic/*/*.csv --quiet
```

### 알고리즘 (`weave_params.py`, ROS 비의존)

리드인 제거 → 심 좌표계 추정(최소자승 평균속도 방향 = 이송 u, XY 수직 = 위빙 v)
→ 횡성분 detrend → 피크 검출. 설계에서 걸렸던 것들:

- **진폭은 극대·극소 평균차가 아니라 인접 극값 차의 평균**으로 잰다. 이송축
  추정이 1~3° 기울면 40mm 이송이 횡방향으로 새고 부분 주기 탓에 detrend가 그
  기울기를 다 못 없앤다. 극대·극소를 따로 평균하면 그 잔류 드리프트가 편향으로
  남지만(zigzag −3.7%), 인접 차이는 드리프트가 상쇄돼 −1.5%로 준다.
- **이송속도는 최소자승 기울기**로 잰다. 양 끝점 차이를 쓰면 crescent의 이송
  성분에 있는 `bulge·A·|sin|` 항 때문에 시작·끝 위상이 달라 최대 6% 왜곡된다.
- 주파수는 극값 간격(반주기) 중앙값. ~4주기 신호라 FFT 분해능(0.25Hz)이 너무
  거칠고, Hilbert/FFT 진폭은 삼각파 고조파에 편향돼 쓰지 않는다.

### 정확도 (합성 30건, 정답 = 생성 메타)

| | 평균 편향 | \|최대\| |
|---|---|---|
| 진폭 | −0.7% | 7.9% |
| 주파수 | +0.0% | 2.6% |
| 이송속도 | +0.0% | 2.0% |

노이즈 0 궤적에선 편향이 진폭 ≤1.5% / 주파수·속도 ≤0.4%까지 내려가, 남은
오차는 대부분 주입 노이즈(0.3mm, 위빙 대역과 겹침)의 실현분이다. 추출값은
`train_dmp`가 모델 메타 `weave_params`에 기록한다.

### 실시간 노드 (`weave_param_monitor`)

tf의 `workpiece→tcp_target`(W3 발행)을 슬라이딩 윈도우에 모아 주기적으로
파라미터를 추정·발행한다(`~/params` Float64MultiArray). 재생 궤적(W5)·실측
캡처(W8)를 같은 노드로 본다.

```bash
ros2 run mycobot_280_lfd_dmp weave_param_monitor --ros-args -p tcp_frame:=tcp_target
```

주의: `window_s`는 한 번의 위빙 패스보다 짧게 — 윈도우가 재생 루프의 되감기
지점을 걸치면 이송속도가 상쇄돼 0에 가까워진다(진폭·주파수는 강건).

## 6. 일반화 (07.27)

프로토타입 스킬을 새 시작/끝점·재생시간·위빙 진폭으로 변형한다.

```bash
ros2 run mycobot_280_lfd_dmp dmp_generalize data/models/line.npz -o out.csv \
    --start 0.0 0.008 0.008 --amplitude-mm 8.0
```

### DMP의 자연 노브는 넷, 나머지는 파생값

DMP가 독립적으로 주는 노브는 **시작점·끝점·execution_time·진폭**뿐이다.
이송속도·위빙 주파수·피치는 이들에서 나오는 파생값이라 따로 '고정'하려면
결합 방정식을 풀어야 한다 — 그래서 모듈은 네 노브만 노출하고, 파생값은
CLI가 `weave_params`로 **측정해 리포트**한다(억지 보정 안 함).

실측한 동작(각 항목 정량 확인):

| 변경 | 결과 |
|---|---|
| 시작점 횡 +8mm | start 정확 도달, 진폭 보존, 위빙 따라감 |
| 경로 40→65mm | goal 도달, 진폭 보존, **피치 11.6→18.6mm** (주기 수 고정→퍼짐) |
| 진폭 목표 8mm | **실측 8.00mm** (±0.4%), 끝점 보존 |
| 복합(시작+진폭+exec) | 노브가 독립적으로 합성됨 |

경로가 길어지면 같은 주기 수가 퍼져 피치가 커진다 — 주기 '수'는 고정 forcing
term에 박혀 있어 못 바꾼다(피치 유지 = 주파수 변조 = 재학습 영역).

### 진폭은 forcing이 아니라 궤적 횡성분을 사후 스케일한다

forcing weights를 곱하는 방식은 **틀렸다**. 리드인 dwell은 forcing이 goal
당김을 상쇄해 구현되는데(이송축으로 goal이 멀수록 상쇄가 크다), weights를
곱하면 그 균형이 깨져 **시작에서 뒤로 튕긴다**(목표 8mm에서 −12.7mm 후진).
대신 재현된 궤적의 심-수직(횡) 성분만 사후 스케일한다 — 횡변위는 dwell·끝점
에서 ≈0이라 스케일해도 0으로 남아 dwell이 보존된다(후진 −0.05mm 유지).
목표 진폭은 재현 후 실제 진폭을 `weave_params`로 재고 그 비율로 스케일하므로,
시작/끝점 변경과 겹쳐도 표준 추출기 기준으로 정확히 맞는다.

RViz 확인: `dmp_compare.launch.py`에 데모=원본, 재현=일반화 CSV를 물리면
같은 심 위에서 진폭만 다른 두 위빙이 겹쳐 보인다.

## 7. 스킬 라이브러리 v1.0 (07.28, M2)

지금까지의 조각(학습·추출·일반화)을 하나의 버전 찍힌 컬렉션으로 묶는다.
소비자(W5 재생 변환기 등)는 파일 배치를 몰라도 `SkillLibrary`만 쓰면 된다.

```bash
ros2 run mycobot_280_lfd_dmp build_library    # 학습+검증+매니페스트 → green이면 M2 달성
```

### 빌드·검증 (`build_library.py`)

전 shape를 학습하고 각 스킬을 **품질 게이트**로 검증한 뒤, 통과 기록을 담은
매니페스트 `data/models/library.json`을 쓴다. 게이트를 하나라도 못 넘으면
`all_passed=false`로 기록하고 exit 1 — 이 명령이 green인 것이 M2의 증거다.

| 게이트 | 상한/범위 | 실측(line/zigzag/crescent) |
|---|---|---|
| 자기적합 RMSE | ≤ 0.5 mm | 0.24 / 0.25 / 0.30 |
| 진폭 충실도 | 85~115 % | 99 / 91 / 104 |
| 일반화 끝점오차 | ≤ 1.0 mm | 0.19 / 0.14 / 0.13 |
| 일반화 진폭오차 | ≤ 5 % | −0.2 / −0.1 / −0.1 |

일반화 게이트는 대표 시나리오(시작점 횡 +5mm + 진폭 목표 6mm)를 실제로 걸어
끝점 도달과 진폭을 재측정한 값이다 — 라이브러리가 '쓸 수 있는' 상태인지 확인.

### 소비 API (`library.py`)

```python
from mycobot_280_lfd_dmp.library import SkillLibrary
lib = SkillLibrary.load()                       # data/models/library.json
lib.shapes                                       # ('line', 'zigzag', 'crescent')
T, Y = lib.generalize('line', start_xyz=..., amplitude_m=0.007)
traj = lib.trajectory('line', amplitude_m=0.007)  # 스키마 v1 Trajectory (좌표계 승계)
```

매니페스트·스킬 `.npz`는 `data/`(gitignore)에 두고 `build_library`로 재생성
한다. 코드(라이브러리 API·빌더)만 커밋 대상이다.
