#!/usr/bin/env python3
"""마커 큐브용 ArUco 자산 생성기.

만드는 것
  1) print/marker_sheet.png  — A4 600 dpi, 5면 타일 + 재단선. 실측 mm 로 인쇄된다.
  2) config/marker_cube.yaml — 큐브 프레임 기준 5면 마커 포즈 (검출 노드가 읽는 파일)

ID 선택
  DICT_4X4_50 은 비트 수가 적어 원거리 검출에 유리한 대신 ID 간 해밍 거리가 좁다.
  50개 중 서로 가장 멀리 떨어진 5개를 탐욕적으로 골라 오검출을 줄인다.

면 정의 (큐브 프레임 = 토치 바디 프레임과 축 평행)
  face 0 : +X (전방)   face 1 : +Y (좌)   face 2 : -X (후방)
  face 3 : -Y (우)     face 4 : +Z (상면)      -Z 는 스토크 마운트면이라 비운다

마커 좌표계는 OpenCV 규약을 따른다 — 원점은 마커 중심, +Z 가 마커 바깥 법선,
+X 는 마커 이미지의 오른쪽, +Y 는 위쪽.

    python3 scripts/gen_marker_assets.py
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np

# --- 큐브 제원 (scad/params.scad 와 일치시킬 것) --------------------------------
CUBE_SIZE = 54.0
TILE_SIZE = 50.0
MARKER_SIZE = 36.0
TILE_RECESS = 0.3
PAPER_T = 0.22
DICT_NAME = "DICT_4X4_50"
N_FACES = 5

FACE_OFFSET = CUBE_SIZE / 2 - TILE_RECESS + PAPER_T

DPI = 600
MM_PER_IN = 25.4
A4_MM = (210.0, 297.0)


def mm2px(mm: float) -> int:
    return int(round(mm / MM_PER_IN * DPI))


# ------------------------------------------------------------------------------
# ID 선택
# ------------------------------------------------------------------------------
def all_bits(dictionary) -> np.ndarray:
    """딕셔너리 전체 마커의 데이터 비트 (n, markerSize**2).

    bytesList 를 직접 디코딩하면 OpenCV 버전마다 시그니처가 달라진다.
    테두리 1비트를 포함해 (markerSize+2) px 로 그린 뒤 안쪽만 잘라내는 게 안전하다.
    """
    m = dictionary.markerSize
    n = dictionary.bytesList.shape[0]
    out = np.empty((n, m * m), dtype=np.uint8)
    for i in range(n):
        img = cv2.aruco.drawMarker(dictionary, i, m + 2)
        out[i] = (img[1:m + 1, 1:m + 1] > 127).astype(np.uint8).flatten()
    return out


# 흑백 비율 제한. 거의 전부 검은 마커(흰 셀 1~2개)는 해밍 거리는 멀지만
# 내부 코너가 없어 서브픽셀 정밀화가 약해지고 어두운 얼룩과 혼동되기 쉽다.
BIT_BALANCE = (5, 11)          # 16 비트 중 흰 셀 개수 허용 범위


def pick_ids(dictionary, n: int) -> list[int]:
    """흑백 균형을 만족하는 후보 중 서로 해밍 거리가 최대가 되도록 고른다."""
    bits = all_bits(dictionary)
    ones = bits.sum(axis=1)
    lo, hi = BIT_BALANCE
    cands = [i for i in range(bits.shape[0]) if lo <= ones[i] <= hi]
    if len(cands) < n:
        cands = list(range(bits.shape[0]))

    def hamming(a: int, b: int) -> int:
        return int(np.count_nonzero(bits[a] != bits[b]))

    # 시드는 후보들과 평균 거리가 가장 먼 것으로
    seed = max(cands, key=lambda i: sum(hamming(i, j) for j in cands))
    chosen = [seed]
    while len(chosen) < n:
        best = max((c for c in cands if c not in chosen),
                   key=lambda c: min(hamming(c, x) for x in chosen))
        chosen.append(best)
    chosen.sort()
    return chosen


# ------------------------------------------------------------------------------
# 인쇄 시트
# ------------------------------------------------------------------------------
FACE_LABEL = ["+X (front)", "+Y (left)", "-X (rear)", "-Y (right)", "+Z (top)"]


SETS = 2                       # 여분 1세트 더 인쇄 (마커는 찍히고 긁힌다)


def draw_crop_marks(sheet, x0, y0, tile_px) -> None:
    """타일 네 귀퉁이 바깥에 ㄱ자 재단 마크. 선 위가 아니라 마크를 이어 자른다."""
    off, ln, th = mm2px(1.2), mm2px(4.0), max(1, mm2px(0.25))
    for sx, cx in ((1, x0), (-1, x0 + tile_px)):
        for sy, cy in ((1, y0), (-1, y0 + tile_px)):
            cv2.line(sheet, (cx - sx*off, cy - sy*off),
                     (cx - sx*(off + ln), cy - sy*off), 0, th)
            cv2.line(sheet, (cx - sx*off, cy - sy*off),
                     (cx - sx*off, cy - sy*(off + ln)), 0, th)


def build_sheet(dictionary, ids: list[int]) -> np.ndarray:
    sheet = np.full((mm2px(A4_MM[1]), mm2px(A4_MM[0])), 255, np.uint8)
    tile_px, marker_px = mm2px(TILE_SIZE), mm2px(MARKER_SIZE)
    pad = (tile_px - marker_px) // 2

    cols, margin, gap = 3, 16.0, 8.0
    for idx in range(SETS * len(ids)):
        k, mid = idx % len(ids), ids[idx % len(ids)]
        r, c = divmod(idx, cols)
        x0 = mm2px(margin + c * (TILE_SIZE + gap))
        y0 = mm2px(margin + r * (TILE_SIZE + gap + 4.0))

        tile = np.full((tile_px, tile_px), 255, np.uint8)
        img = cv2.aruco.drawMarker(dictionary, mid, marker_px)
        tile[pad:pad + marker_px, pad:pad + marker_px] = img
        sheet[y0:y0 + tile_px, x0:x0 + tile_px] = tile

        # 타일 경계선 (연회색 0.15 mm) + 바깥쪽 재단 마크
        cv2.rectangle(sheet, (x0, y0), (x0 + tile_px - 1, y0 + tile_px - 1),
                      170, max(1, mm2px(0.15)))
        draw_crop_marks(sheet, x0, y0, tile_px)
        cv2.putText(sheet, f"face{k} id={mid} {FACE_LABEL[k]}",
                    (x0, y0 + tile_px + mm2px(4.4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, 60, 3, cv2.LINE_AA)

    for i, note in enumerate([
        f"{DICT_NAME}   marker {MARKER_SIZE:.0f} mm   tile {TILE_SIZE:.0f} mm   "
        f"quiet zone {(TILE_SIZE - MARKER_SIZE) / 2:.0f} mm",
        "PRINT AT 100% (no fit-to-page), matte photo paper. "
        "Verify the 100 mm ruler with calipers before cutting.",
        "Cut along the crop marks, then drop each tile into the 50.4 mm recess "
        "on the cube face. 2 sets printed (1 spare).",
    ]):
        cv2.putText(sheet, note, (mm2px(16), mm2px(A4_MM[1] - 21 + i * 6.0)),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.35, 40, 3, cv2.LINE_AA)

    # 인쇄 배율 검증용 100 mm 기준자
    ry = mm2px(A4_MM[1] - 33)
    cv2.line(sheet, (mm2px(16), ry), (mm2px(116), ry), 0, max(1, mm2px(0.3)))
    for t in range(0, 101, 10):
        x, big = mm2px(16 + t), (t % 50 == 0)
        cv2.line(sheet, (x, ry - mm2px(3 if big else 1.8)),
                 (x, ry + mm2px(3 if big else 1.8)), 0, max(1, mm2px(0.3)))
    cv2.putText(sheet, "100 mm", (mm2px(120), ry + mm2px(2)),
                cv2.FONT_HERSHEY_SIMPLEX, 1.35, 0, 3, cv2.LINE_AA)
    return sheet


# ------------------------------------------------------------------------------
# 면 포즈
# ------------------------------------------------------------------------------
def face_poses() -> list[tuple[np.ndarray, np.ndarray]]:
    """각 면의 (R_cube_marker, t_cube_marker).

    R 의 열이 각각 마커 프레임 X/Y/Z 축을 큐브 프레임에서 표현한 것.
    마커 +Z 는 항상 면 바깥 법선. 위쪽(+Y)은 옆면 4개는 큐브 +Z,
    상면은 큐브 -X 로 잡는다 (앞쪽 위에서 내려다볼 때 똑바로 보인다).
    """
    ex, ey, ez = np.eye(3)
    specs = [
        (ex, ez),     # face 0 : +X, up = +Z
        (ey, ez),     # face 1 : +Y, up = +Z
        (-ex, ez),    # face 2 : -X, up = +Z
        (-ey, ez),    # face 3 : -Y, up = +Z
        (ez, -ex),    # face 4 : +Z, up = -X
    ]
    out = []
    for normal, up in specs:
        z_m = normal
        y_m = up
        x_m = np.cross(y_m, z_m)
        R = np.column_stack([x_m, y_m, z_m])
        t = normal * FACE_OFFSET
        out.append((R, t))
    return out


def rot_to_quat(R: np.ndarray) -> np.ndarray:
    """회전행렬 → 쿼터니언 (x, y, z, w)."""
    w = np.sqrt(max(0.0, 1.0 + R[0, 0] + R[1, 1] + R[2, 2])) / 2.0
    if w > 1e-8:
        x = (R[2, 1] - R[1, 2]) / (4 * w)
        y = (R[0, 2] - R[2, 0]) / (4 * w)
        z = (R[1, 0] - R[0, 1]) / (4 * w)
    else:  # w ≈ 0 인 180° 회전
        d = np.diag(R)
        i = int(np.argmax(d))
        q = np.zeros(3)
        q[i] = np.sqrt(max(0.0, (d[i] + 1) / 2))
        j, k = (i + 1) % 3, (i + 2) % 3
        q[j] = (R[j, i] + R[i, j]) / (4 * q[i])
        q[k] = (R[k, i] + R[i, k]) / (4 * q[i])
        x, y, z = q
    return np.array([x, y, z, w])


def write_yaml(path: Path, ids: list[int], poses) -> None:
    lines = [
        "# 자동 생성 — scripts/gen_marker_assets.py",
        "# 수정하지 말고 스크립트를 다시 돌릴 것.",
        "#",
        "# 큐브 프레임: 원점 = 큐브 중심, 축은 토치 바디 프레임(+X 전방/+Y 좌/+Z 상)과 평행.",
        "# 각 면의 pose 는 T_cube_marker (마커 프레임을 큐브 프레임에서 본 것).",
        "# 마커 프레임은 OpenCV 규약 (+Z = 면 바깥 법선).",
        "marker_cube:",
        f"  dictionary: {DICT_NAME}",
        f"  marker_length_m: {MARKER_SIZE / 1000.0:.4f}",
        f"  cube_size_mm: {CUBE_SIZE}",
        f"  face_offset_mm: {FACE_OFFSET:.3f}   # 큐브 중심 → 마커 평면 (리세스·종이 두께 반영)",
        "  faces:",
    ]
    for k, (mid, (R, t)) in enumerate(zip(ids, poses)):
        q = rot_to_quat(R)
        lines += [
            f"    - face: {k}",
            f"      id: {mid}",
            f"      label: \"{FACE_LABEL[k]}\"",
            "      t_xyz_m: [{:+.5f}, {:+.5f}, {:+.5f}]".format(*(t / 1000.0)),
            "      q_xyzw:  [{:+.6f}, {:+.6f}, {:+.6f}, {:+.6f}]".format(*q),
            "      R_rowmajor: [{}]".format(
                ", ".join(f"{v:+.0f}" for v in R.flatten())),
        ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ------------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = ap.parse_args()

    dictionary = cv2.aruco.Dictionary_get(getattr(cv2.aruco, DICT_NAME))
    ids = pick_ids(dictionary, N_FACES)

    bits = all_bits(dictionary)[ids]
    dmin = min(int(np.count_nonzero(bits[i] != bits[j]))
               for i in range(len(ids)) for j in range(i + 1, len(ids)))

    sheet_dir = args.root / "print"
    cfg_dir = args.root / "config"
    sheet_dir.mkdir(exist_ok=True)
    cfg_dir.mkdir(exist_ok=True)

    sheet = build_sheet(dictionary, ids)
    out_png = sheet_dir / "marker_sheet.png"
    cv2.imwrite(str(out_png), sheet)

    poses = face_poses()
    out_yaml = cfg_dir / "marker_cube.yaml"
    write_yaml(out_yaml, ids, poses)

    print(f"딕셔너리   : {DICT_NAME}")
    print(f"선택 ID    : {ids}  (최소 해밍 거리 {dmin} / {dictionary.markerSize**2} bit)")
    print(f"마커 크기  : {MARKER_SIZE} mm,  타일 {TILE_SIZE} mm,  "
          f"여백 {(TILE_SIZE - MARKER_SIZE) / 2} mm")
    print(f"face_offset: {FACE_OFFSET:.3f} mm")
    print(f"→ {out_png}  ({DPI} dpi, A4, 100% 배율로 인쇄)")
    print(f"→ {out_yaml}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
