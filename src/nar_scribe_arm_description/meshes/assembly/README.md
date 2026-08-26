# 조립품 STL

조립 정본은 `urdf/nar_scribe_arm.urdf.xacro` 다. STL 은 관절을 담지 못하므로
여기 있는 파일은 **한 자세로 굳은 스냅샷**이다. 자세를 바꾸려면 다시 만들어야
한다 — 파일이 스스로 움직이지 않는다. URDF 를 못 읽는 CAD 뷰어·슬라이서에
통째로 넣거나 형상을 외부에 보낼 때 쓴다.

| 파일 | 자세 J1..J7 [deg] | 삼각형 | 용도 |
|---|---|---|---|
| `assembly.stl` | 전부 0 (원점) | 354,749 | 전체 해상도 |
| `assembly_coarse.stl` | 전부 0 (원점) | 6,038 | 뷰어·미리보기 (295 KB) |
| `assembly_work.stl` | 0, −35, 0, 70, 0, 25, 0 | 354,749 | 작업 자세 예시 |

단위는 m 로 URDF 와 같다. 원점 자세 TCP 는 (0.0776, 0, 1.4859) m 이고
`check_urdf` 로 검증한 값과 일치한다.

다시 만들기 — `scripts/build_cad.py` 가 `meshes/*.stl` 을 `fk()` 로 놓고 합친다.

    python3 build_cad.py --asm                                    # 원점, 위 표 1행
    python3 build_cad.py --asm OUT.stl --coarse                   # 간이 메시
    python3 build_cad.py --asm OUT.stl --pose 0,-35,0,70,0,25,0

`--pose` 는 값 7 개다: 관절 J1..J7 [deg]. 위빙 마이크로 스테이지는 REV 2 에서
뺐다 — 위빙은 재생 로봇이 만들고 캡처 리그는 재기만 한다.
