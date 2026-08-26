# OpenSCAD 모델을 인벤터로 넘기기

NAR Scribe Arm 의 CAD 는 OpenSCAD 로 쓰여 있다. 그걸 Autodesk Inventor 에서
**진짜 솔리드**로 열기까지의 경로와, 가는 길에 밟은 지뢰를 적어 둔다.

핵심 명령:

```bash
python3 src/nar_scribe_arm_description/scripts/build_step.py            # 전부
python3 src/nar_scribe_arm_description/scripts/build_step.py --recolor  # 이름·색만
python3 src/nar_scribe_arm_description/scripts/build_step.py --verify   # 검증만
```

결과는 `exports/step/` 에 나온다 (`.gitignore` 됨 — 언제든 다시 만든다).

| 파일 | 내용 |
|---|---|
| `nar_scribe_arm.step` | 조립 전체. 부품 83 종 · 배치 132 점. **이것을 연다** |
| `nar_scribe_arm_ko.step` | 같은 것, 이름만 한글 |
| `parts/<그룹>/<부품ID>.step` | 낱개, 부품 원점 |
| `읽어보기.txt` | 인벤터에서 여는 절차 |

---

## 왜 STL 이 아니라 STEP 인가

STL 은 삼각형 목록이다. 곡면도 치수도 축도 없다. 그래서 인벤터가 못 읽는 게
아니라 **파일에 없는 것을 복원할 수 없다**. 어떤 CAD 도 마찬가지다.

그런데 OpenSCAD 의 `.csg` 출력은 원시 형상과 불리언 트리를 그대로 보존한다:

```
difference {
  cylinder(h = 271, r = 42.5);      // 상완 CFRP 튜브 Ø85
  cylinder(h = 273, r = 39.5);      // t3 보어
}
```

이 모델은 부품 84 종이 `cylinder` 517 · `cube` 58 · `sphere` 36 · 불리언으로만
되어 있고 `polyhedron` 이 하나도 없다. CSG → B-rep 변환에 가장 좋은 형태다.
FreeCAD 의 OpenSCAD 워크벤치가 이 트리를 OCC 로 다시 세운다.

결과: 상완 튜브 T1 이 삼각형 512 개가 아니라 **면 4 개**(바깥 원기둥 · 안쪽
원기둥 · 위아래 고리)가 된다. 전체로는 366,817 삼각형 → **2,840 면**.

---

## 파이프라인 5 단계

| 단계 | 실행 | 하는 일 |
|---|---|---|
| 1 | 시스템 파이썬 | `openscad -o *.csg` + `placement.json` (이름·색·배치) |
| 2 | **freecadcmd (콘솔)** | `_csg_to_step.py` — importCSG → OCC 솔리드 → `brep/` |
| 3 | **freecad (오프스크린 GUI)** | `_brep_to_step.py` — 이름·색 붙여 STEP 내보내기 |
| 4 | 시스템 파이썬 | OCC 가 문자열 안에 접어 넣은 줄바꿈 제거 |
| 5 | 시스템 파이썬 | 이름을 STEP 의 **모든 이름 칸**에 복사 |

배치는 `build_cad.py` 의 `ASM` 표가 정본이다 — 여기서 다시 적지 않는다.
페이로드(K1~K6, 토치)는 원래 외부 STL 이라 CSG 가 없다. STEP 에서 빠지고
`exports/inventor/` 의 메시로 남는다.

FreeCAD 는 1.1.3 AppImage 를 `~/opt/freecad/squashfs-root` 에 풀어 쓴다
(`--appimage-extract`, sudo 불필요). 다른 곳이면 `FREECAD` · `FREECAD_GUI`
환경변수로 지정한다.

---

## 인벤터 쪽 지뢰

### 1. 빈 이름 칸 — 부품이 전부 `[o]:1, [o]:2 …` 로 나온다  ★ 진짜 원인

STEP 은 부품 이름을 적는 칸이 여러 개인데, OCC(FreeCAD)는 `PRODUCT` 에만
적고 나머지를 **빈 문자열로 둔다**:

```
PRODUCT('B1 base mount plate','B1 base mount plate','',(#8))   ← 채워져 있다
PRODUCT_DEFINITION_FORMATION('','',#553)                        ← 비어 있다
PRODUCT_DEFINITION('design','',#552,#555)                       ← 비어 있다
```

인벤터는 비어 있는 쪽을 본다. 그래서 부품이 전부 같은 빈 이름이 되고,
구분하려고 `:1 :2 :3` 만 붙는다. 5 단계(`enrich_names`)가 이름을 세 곳 모두와
`NEXT_ASSEMBLY_USAGE_OCCURRENCE.id` 에 복사해 해결한다 (이 모델에서 766 곳).

### 2. 한글 이름 — UTF-8 바이트 그대로면 읽힌다

인벤터에서 **한글이 그대로 보이는 것을 확인했다**. OCC 가 쓰는 방식(UTF-8
바이트를 그대로 흘려 씀) 그대로 두면 된다.

규격(ISO 10303-21)대로라면 비 ASCII 는 `\X2\<UTF-16BE>\X0\` 로 이스케이프해야
한다. 한때 그게 문제라고 판단해 변환했었는데 **그건 오진이었다** — 진짜 원인은
1번이었다. 이스케이프판이 인벤터에서 읽히는지는 확인하지 않았다. 안 건드리는
쪽이 확인된 길이므로 그대로 둔다.

### 3. 인벤터는 첫 변환 결과를 캐시한다

STEP 을 열면 인벤터가 `.iam` 과 부품 `.ipt` 를 디스크에 만든다. 그 뒤로 그
`.iam` 을 열면 새 STEP 을 안 읽는다. **파일을 고쳤으면 빈 폴더에 풀고 `.step`
을 직접 열 것.**

### 4. 멀티바디 부품

`S1` 3 바디, `S2`·`S3` 2 바디. 떨어진 게 아니라 면끼리 **정확히 맞닿아**
있다 (S1 은 z=74, S3 은 z=6). 겹치질 않으니 CGAL 도 OCC 도 합치지 않는다.
인벤터에서 바디 하나로 만들려면 `Combine` 한 번이면 된다.

---

## FreeCAD 쪽 지뢰

### 색은 GUI 가 떠 있어야 실린다

색은 `ImportGui.export` 로만 나간다. 콘솔에서는 `ViewObject` 자체가 없고,
`FreeCADGui.setupWithoutGUI()` 로도 안 생긴다 (`FreeCAD.GuiUp == 0`). 답은
GUI 바이너리를 화면 없이 띄우는 것:

```bash
QT_QPA_PLATFORM=offscreen APPDIR=~/opt/freecad/squashfs-root \
  ~/opt/freecad/squashfs-root/usr/bin/freecad script.py
```

GUI 는 스크립트가 끝나도 이벤트 루프로 들어가 안 죽으므로 마지막에
`os._exit(0)` 한다. `--console` 을 같이 주면 대화형 콘솔로 들어가 걸린다.

### importCSG 는 반드시 콘솔로

오프스크린 GUI 로 importCSG 를 돌리면 **G3 에서 멎는다** (1 시간 타임아웃에
걸렸다). 콘솔로는 83 종이 58 초다. 그래서 2 · 3 단계를 갈라 놓았다.

### hull() 은 OpenSCAD 실행파일에 위임된다

OCC 에 볼록포 연산이 없어서 워크벤치가 `openscad` 를 다시 부른다
(`CGALFeature`). GUI 라면 `InitGui` 가 경로를 찾아 주지만 콘솔에선 아무도 안
채운다. 직접 일러 줘야 한다:

```python
FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Mod/OpenSCAD") \
       .SetString("openscadexecutable", "/usr/bin/openscad")
```

`hull` 을 쓰는 부품: `S1 S2 S3 A1 A2 E9`.

### 임포트 뒤 다시 recompute 하지 말 것

임포트 중 찍히는 `Recompute failed : hull00N` 은 파싱 도중의 초기 시도라
무시해도 된다 — 문서가 다 서면 형상은 채워져 있다. 여기서 전부 `touch()` 하고
다시 돌리면 importCSG 가 구워 둔 변환이 어긋나 **부피가 틀어진다**
(S1 에서 754,973 → 795,503 mm³, +5 %).

### 최상위 객체 고르기

importCSG 는 `circle` · `polygon` 같은 **2D 헬퍼를 최상위로 남긴다**. 아무
생각 없이 담으면 형상이 망가진다 (G1 스프링이 부피 2 % 로 나왔다). 최상위
중 `Shape.Solids` 가 있는 것만 고를 것.

`linear_extrude(twist=)` 는 제대로 처리된다 — G1 이 진짜 나선 스윕으로
나온다 (면 18 개).

### OCC 는 문자열 안에서 줄을 접는다

긴 줄을 72 자쯤에서 접는데 **문자열 리터럴 안에서도** 끊는다. 그러면 이름
한가운데 줄바꿈이 박힌다. 4 단계에서 걷어낸다.

---

## 검증

메시(정본)와 STEP 의 부피를 부품별로 대조한다. `--verify` 가 한다.

**차이의 부호와 크기까지 예측된다.** STL 은 원을 64 각형으로 근사하므로 STEP
부피가 조금 **크게** 나와야 맞다. 64 각형/원 면적비가 0.9984 이니 원통 살이
많은 부품은 +0.16 % 쯤 뜬다.

| | 값 |
|---|---|
| 부피 차이 중앙값 | **+0.161 %** (예측과 일치) |
| 최대 | +1.432 % — 베어링 `C3*`, 스프링 `G1`·`G4` (곡면이 심해 STL 이 더 깎인다) |
| 최소 | −0.157 % |
| 솔리드 | 83 / 83 유효 |
| 경계상자 | 227.2 × 265.0 × 1262.0 mm — 페이로드 뺀 메시 경계상자와 일치 |

부호가 반대이거나 몇 %씩 벌어지면 불리언이 틀어진 것이다.

---

## 이름과 색

이름은 `부품ID 명칭 [세그먼트] 번호`:

```
C1C cartridge housing (64) [elbow] 2
T1 upper arm CFRP tube D85 t3 [upper-arm]
```

세그먼트는 `base · shoulder · upper-arm · elbow · forearm · wrist ·
wrist-out · end · torch`. 같은 카트리지가 7 벌 들어가므로 어느 관절의 것인지는
여기서 본다. 한글판은 `nar_scribe_arm_ko.step`, 대응표는
`exports/inventor/부품표.csv`.

색은 **소분류가 색상을, 부품ID 가 그 안의 명도를** 정한다 (고유 43 색). 계열로
묶이면서 부품끼리도 갈린다. 사이즈 A~D 는 같은 색이다 — 같은 부품의 크기
차이일 뿐이라 색까지 다르면 오히려 헷갈린다.

| 소분류 | 색 |
|---|---|
| 베이스 · 키네마틱 | 청회색 |
| 듀얼 소켓 골격 | 알루미늄 회색 |
| 베어링 · 인코더 카트리지 | 청록 |
| 피치 출력 요크 | 앰버 |
| CFRP 튜브 · 슬리브 | 흑연 |
| 카운터밸런스 | 구리 |
| 말단 · 절연 · 클램프 | 자주 |

---

## 메시가 필요할 때

`build_cad.py --inventor` 가 부품을 **조립 좌표로 옮긴** STL 138 점 + 이름 붙은
OBJ 1 점 + 부품표를 `exports/inventor/` 에 쓴다. 원점 고정으로 앉히면 구속
없이 조립이 선다. 토치(페이로드)는 STEP 에 없으니 이쪽을 쓴다.
