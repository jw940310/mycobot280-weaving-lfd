"""DMP 스킬 라이브러리 v1.0 빌드·검증 (W4 07.28, M2 마일스톤).

전 shape를 학습(train.py)하고, 각 스킬을 품질 게이트로 검증한 뒤, 통과 기록을
담은 매니페스트(library.json)를 쓴다. 이 명령이 green이면 M2 '구축 완료'다.

  ros2 run mycobot_280_lfd_dmp build_library

품질 게이트 — 지금까지 실측한 값에 여유를 둔 상한/범위:
  자기적합 RMSE   ≤ 0.5 mm   (실측 0.24~0.30)
  진폭 충실도     85~115 %   (실측 91~104, zigzag 삼각파가 하한)
  일반화 끝점오차  ≤ 1.0 mm   (실측 ~0.2)
  일반화 진폭오차  ≤ 5 %      (실측 ~0.4)
게이트를 하나라도 못 넘으면 매니페스트에 기록하고 exit 1.
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

from .bridge import DEFAULT_N_WEIGHTS, to_arrays
from .generalize import retarget_seam, seam_axis
from .library import (LIBRARY_SCHEMA, LIBRARY_VERSION, MANIFEST_NAME,
                      DEFAULT_ROOT)
from .train import SHAPES, load_trials, train_shape, weave_amplitude_mm
from .weave_params import extract_arrays

GATES = {'self_fit_rmse_mm': 0.5, 'amp_fidelity_pct': (85.0, 115.0),
         'gen_endpoint_mm': 1.0, 'gen_amp_pct': 5.0}


def generalization_check(skill):
    """대표적 일반화(시작 횡이동 + 진폭 목표)를 걸어 끝점·진폭 오차를 잰다.

    라이브러리가 '쓸 수 있는' 상태인지 확인하는 스모크 — 시작점을 횡으로 5mm
    옮기고 진폭을 6mm로 지정해 재현한 뒤, 의도한 시작점 도달과 진폭을 검증한다.
    """
    u, _ = seam_axis(skill)
    perp = np.array([-u[1], u[0], 0.0])
    new_start = skill.start_y[:3] + perp * 0.005      # 횡 +5mm
    target_amp = 0.006                                 # 6mm
    T, Y = retarget_seam(skill, start_xyz=new_start, amplitude_m=target_amp)

    start_err = float(np.linalg.norm(Y[0, :3] - new_start) * 1000)
    goal_err = float(np.linalg.norm(Y[-1, :3] - skill.goal_y[:3]) * 1000)
    amp = extract_arrays(T, Y[:, :3], lead_in_s=None).amplitude_m
    amp_err = float((amp / target_amp - 1.0) * 100)
    return {'start_err_mm': round(start_err, 3),
            'goal_err_mm': round(goal_err, 3),
            'amp_err_pct': round(amp_err, 2)}


def evaluate(shape, trials, n_weights):
    """한 shape를 학습·검증해 (skill, 매니페스트 엔트리, 통과여부) 반환."""
    skill, _, medoid_err = train_shape(shape, trials, n_weights)

    amp_proto = weave_amplitude_mm(_reproduce(skill))
    amp_demos = np.mean([weave_amplitude_mm(to_arrays(t)[1]) for t in trials])
    fidelity = float(amp_proto / amp_demos * 100)

    gen = generalization_check(skill)

    checks = {
        'self_fit_rmse_mm': medoid_err['rmse_mm'] <= GATES['self_fit_rmse_mm'],
        'amp_fidelity_pct': (GATES['amp_fidelity_pct'][0] <= fidelity
                             <= GATES['amp_fidelity_pct'][1]),
        'gen_endpoint_mm': max(gen['start_err_mm'], gen['goal_err_mm'])
        <= GATES['gen_endpoint_mm'],
        'gen_amp_pct': abs(gen['amp_err_pct']) <= GATES['gen_amp_pct'],
    }
    entry = {
        'file': f'{shape}.npz',
        'medoid_trial': skill.meta['medoid_trial'],
        'n_demos': skill.meta['n_demos'],
        'self_fit_rmse_mm': round(medoid_err['rmse_mm'], 3),
        'amplitude_fidelity_pct': round(fidelity, 1),
        'weave_params': skill.meta['weave_params'],
        'generalization_check': gen,
        'gates_passed': all(checks.values()),
        'failed_gates': [k for k, ok in checks.items() if not ok],
    }
    return skill, entry, all(checks.values())


def _reproduce(skill):
    """프로토타입 native 재현의 (N×7) 포즈 — 진폭 충실도 측정용."""
    from .bridge import reproduce
    _, Y = reproduce(skill.to_dmp())
    return Y


def main(argv=None):
    p = argparse.ArgumentParser(
        description='DMP 스킬 라이브러리 v1.0 빌드·검증 (M2)')
    p.add_argument('--data-root', type=Path,
                   default=Path.home() / 'ros2_ws/data/trajectories')
    p.add_argument('--out-dir', type=Path, default=DEFAULT_ROOT)
    p.add_argument('--n-weights', type=int, default=DEFAULT_N_WEIGHTS)
    args = p.parse_args((argv if argv is not None else sys.argv)[1:])
    args.out_dir.mkdir(parents=True, exist_ok=True)

    skills_meta, all_ok = {}, True
    print(f'DMP 스킬 라이브러리 v{LIBRARY_VERSION} 빌드 → {args.out_dir}')
    for shape in SHAPES:
        trials = load_trials(args.data_root, shape)
        if not trials:
            print(f'  {shape}: 시연 없음 — 실패')
            all_ok = False
            continue
        skill, entry, ok = evaluate(shape, trials, args.n_weights)
        skill.save(args.out_dir / entry['file'])
        skills_meta[shape] = entry
        all_ok = all_ok and ok
        mark = 'OK ' if ok else 'FAIL'
        print(f"  [{mark}] {shape:9s} 자기적합 {entry['self_fit_rmse_mm']:.3f}mm  "
              f"진폭충실도 {entry['amplitude_fidelity_pct']:.0f}%  "
              f"일반화 끝점 {max(entry['generalization_check']['start_err_mm'], entry['generalization_check']['goal_err_mm']):.2f}mm "
              f"진폭 {entry['generalization_check']['amp_err_pct']:+.1f}%")
        if not ok:
            print(f'         못 넘은 게이트: {entry["failed_gates"]}')

    manifest = {
        'schema': LIBRARY_SCHEMA,
        'version': LIBRARY_VERSION,
        'created': datetime.now().isoformat(timespec='seconds'),
        'n_weights_per_dim': args.n_weights,
        'quality_gates': GATES,
        'skills': skills_meta,
        'all_passed': all_ok,
    }
    (args.out_dir / MANIFEST_NAME).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f'\n매니페스트 → {args.out_dir / MANIFEST_NAME}')
    if all_ok:
        print(f'M2 라이브러리 v{LIBRARY_VERSION} 구축 완료 — 전 게이트 통과 '
              f'({len(skills_meta)} shape)')
        return 0
    print('실패: 일부 게이트를 못 넘음 (매니페스트 all_passed=false)')
    return 1


if __name__ == '__main__':
    sys.exit(main())
