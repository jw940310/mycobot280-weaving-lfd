"""DMP 스킬 라이브러리 v1.0 — 학습된 shape별 스킬의 통합 접근점 (W4 07.28, M2).

개별 조각(model/train/weave_params/generalize)을 하나의 버전 찍힌 컬렉션으로
묶는다. 소비자(W5 재생 변환기 등)는 파일 배치를 몰라도 이 클래스만 쓰면
스킬을 조회하고 일반화 재현을 얻는다.

디렉터리 규약: <root>/library.json (매니페스트) + <root>/<shape>.npz (스킬).
매니페스트는 build_library.py가 만들고 품질 게이트 통과 기록을 담는다.
"""
import json
from pathlib import Path

from .generalize import retarget_seam, skill_source_meta
from .bridge import to_trajectory
from .model import DMPSkill

LIBRARY_SCHEMA = 'mycobot_lfd_dmp_library'
LIBRARY_VERSION = '1.0'
MANIFEST_NAME = 'library.json'

DEFAULT_ROOT = Path.home() / 'ros2_ws/data/models'


class SkillLibrary:
    """매니페스트 + 스킬 .npz 묶음을 읽어 조회·일반화를 제공한다."""

    def __init__(self, manifest, skills, root):
        self.manifest = manifest
        self._skills = skills          # {shape: DMPSkill}
        self.root = Path(root)

    @classmethod
    def load(cls, root=DEFAULT_ROOT):
        """<root>/library.json과 거기 등재된 스킬들을 로드."""
        root = Path(root)
        manifest_path = root / MANIFEST_NAME
        if not manifest_path.exists():
            raise FileNotFoundError(
                f'매니페스트 없음: {manifest_path} — build_library 먼저 실행')
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        if manifest.get('schema') != LIBRARY_SCHEMA:
            raise ValueError(f"라이브러리 매니페스트가 아님: {manifest.get('schema')!r}")

        skills = {}
        for shape, entry in manifest['skills'].items():
            skills[shape] = DMPSkill.load(root / entry['file'])
        return cls(manifest, skills, root)

    @property
    def version(self):
        return self.manifest.get('version')

    @property
    def shapes(self):
        return tuple(self._skills)

    def get(self, shape):
        """shape의 DMPSkill. 없으면 KeyError(사용 가능 목록 안내)."""
        if shape not in self._skills:
            raise KeyError(f'{shape!r} 스킬 없음 — 사용 가능: {self.shapes}')
        return self._skills[shape]

    def info(self, shape):
        """매니페스트에 기록된 shape의 요약(품질·파라미터·검증)."""
        return self.manifest['skills'][shape]

    def generalize(self, shape, start_xyz=None, goal_xyz=None,
                   execution_time=None, amplitude_m=None):
        """shape 스킬을 새 조건으로 재현해 (T, Y) 반환 (generalize 위임)."""
        return retarget_seam(self.get(shape), start_xyz=start_xyz,
                             goal_xyz=goal_xyz, execution_time=execution_time,
                             amplitude_m=amplitude_m)

    def trajectory(self, shape, trial_id=None, **kwargs):
        """일반화 결과를 스키마 v1 Trajectory로 반환 (좌표계는 스킬에서 승계)."""
        skill = self.get(shape)
        T, Y = self.generalize(shape, **kwargs)
        dmp_meta = {'from_library': self.version, 'shape': shape}
        return to_trajectory(T, Y, trial_id or f'{shape}_gen',
                             skill_source_meta(skill), dmp_meta)

    def __repr__(self):
        return (f'SkillLibrary(v{self.version}, shapes={self.shapes}, '
                f'root={self.root})')
