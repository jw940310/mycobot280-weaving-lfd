# 경량 더미 토치 (CO2/MIG 건 형태)

ArUco 마커 큐브 + WitMotion WT901C IMU를 동일 강체에 고정한 위빙 시연용 더미 토치.
설계 근거·오차 예산·캘리브레이션 절차는 [../../docs/dummy_torch_design.md](../../docs/dummy_torch_design.md).

![조립](img/iso.png)

전장 229 mm · 인쇄물 115 g / 완성 139~153 g · 마커 36 mm (0.8 m에서 62 px) · TCP = Ø6 강구 중심

출력 부품은 4개뿐이다 — 바디 셸 좌/우, 센서 데크, 마커 큐브. 넥과 노즐은 바디에 일체이고
트리거·가드·IMU 클램프는 없다. IMU 는 **제조사 STL 원본을 그대로 import** 해서 배치했고,
자체 장공(4.0 × 15, 피치 42.8)으로 M3 직결한다. 장공이 헐거워 위치는 리세스 벽의
데이텀 패드(−X 1점 / +Y 2점 / 바닥 3점)가 잡는다.

**체결은 전부 M3 셀프태핑**이다 — 열간삽입 인서트도 너트도 쓰지 않는다.
인쇄물에 Ø2.6 하부 구멍만 있고 M3 기계나사가 스스로 나사산을 낸다.
나일론 나사는 PLA 에 나사산을 못 내므로 쓰지 말 것.

> **Prusa MK3 기준으로 맞춰 놓았다** — 가장 큰 파트(바디 셸)가 236 × 136 mm 로
> 베드 250 × 210 에 여유 7 mm/변으로 들어간다. 브림은 넣지 말 것.

## 디렉터리

```
scad/     OpenSCAD 소스 (params.scad 하나만 고치면 전체가 따라온다)
  params.scad       모든 치수·공차. 여기부터 볼 것
  lib.scad          공용 형상 모듈
  torch_body.scad   배럴 + 권총 그립 + 일체형 넥/노즐/볼컵 (좌/우 셸)
  sensor_deck.scad  WT901C 마운트 + 마커 큐브 스토크 (원본 STL import)
  marker_cube.scad  54 mm 5면 마커 큐브
  pivot_plate.scad  피벗 캘리브레이션 딤플 플레이트
  parts.scad        파트 선택 / 어셈블리 / 간섭 검사
  render.sh         전체 STL 일괄 렌더
stl/      렌더된 STL (출력 방향 적용됨)
WT901C.stl  제조사 센서 원본 — sensor_deck.scad 가 import 한다 (지우지 말 것)
config/   marker_cube.yaml — 면별 마커 포즈 (검출 노드가 읽는다)
print/    marker_sheet.png — A4 600 dpi 마커 시트
scripts/  자산 생성 / 검증 스크립트
img/      미리보기 렌더 (iso / side / deck / imu_mount / cube_mount)
          — 전부 WT901C.stl 원본이 들어간 상태로 렌더된 것
```

## 사용법

OpenSCAD가 없으면 먼저 설치한다 (sudo 필요 — 직접 실행하지 말고 사용자에게 요청):

```bash
sudo apt install openscad
```

전체 STL 렌더:

```bash
./scad/render.sh                          # 또는 OPENSCAD=/path/to/openscad ./scad/render.sh
```

단일 파트 / 어셈블리 확인:

```bash
openscad scad/parts.scad                                      # 어셈블리 미리보기
openscad -D 'part="marker_cube"' -o out.stl scad/parts.scad   # 단일 파트
```

마커 시트와 `marker_cube.yaml` 재생성 (큐브 치수를 바꿨을 때):

```bash
python3 scripts/gen_marker_assets.py
```

무게·수밀성 확인:

```bash
python3 scripts/stl_report.py stl/*.stl
```

간섭 검사 — `chk_pads`(107 mm³ 이상이어야 정상)를 뺀 나머지는 부피가 0이어야 한다:

```bash
for c in chk_shells chk_deck_body chk_cube_deck chk_imu_deck chk_imu_cube \
         chk_ball chk_driver chk_stalk_access chk_flange_thru; do
  openscad -D "part=\"$c\"" -o /tmp/$c.stl scad/parts.scad 2>/dev/null
done
python3 scripts/stl_report.py /tmp/chk_*.stl
```

살이 남아 있어야 하는 검사 (부피가 커야 정상):

| 파트 | 기대값 | 뜻 |
|---|---|---|
| `chk_pads` | ≈ 154 mm³ | IMU Z 데이텀 돌기 3점 아래 바닥살 |
| `chk_deck_screw_ring` | ≈ 353 mm³ | 데크↔배럴 나사 4개 둘레가 다른 구멍과 안 겹침 |
| `chk_cube_hole` (`-D hi=0..3`) | 각 ≈ 132 mm³ | 큐브 정합 구멍 4개 각각에 보스가 있음 (88이면 패드뿐) |

## 출력 전 확인

- 마커 시트는 **배율 100%** 로 인쇄하고, 시트 아래 100 mm 기준자를 캘리퍼스로 검증한 뒤 자른다.
- 큐브는 흰색 필라멘트, 상면 top layer 6장 (내부 십자 리브 위 브리징 구간).
- 서포트는 어느 파트도 필요 없다. 방향은 `render.sh` 가 이미 잡아 놓았다.
- 조립 순서에 함정이 하나 있다 — **마커 큐브를 센서 데크에 먼저 결합**해야 한다.
  큐브는 5면이 막혀 있어 나중에는 나사를 조일 수 없다. 설계 문서 8절 참고.
  다월은 **큐브 보스에 압입**하고(플랜지는 통과 구멍), 나사는 Y축 구멍(±7)이다.
- WT901C 는 **−X·+Y 데이텀 패드 쪽으로 밀어붙인 채** 장공 나사를 조인다.
  장공이 4.0 × 15 로 헐거워 나사는 위치를 안 잡아준다 — 이 밀어붙임이 X·Y 재현성을 만든다.
- `imu_slot_pitch = 42.8` 은 데이터시트와 제조사 STL 이 일치하는 값이다. 그래도 모듈 입고 후
  캘리퍼스로 한 번 확인하고, 다르면 이 값만 고쳐 `sensor_deck` 만 다시 뽑으면 된다.
