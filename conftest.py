"""Root conftest: make the skill-comply `scripts` package importable from root.

Root pytest inserts the repository root on sys.path, so the root `scripts/`
namespace package shadows `skills/skill-comply/scripts` and breaks
`from scripts import classifier`. Insert the real package first so every test
collects under root pytest the same way it does under targeted pytest.
"""
import sys
from pathlib import Path

_skill_comply_dir = Path(__file__).resolve().parent / "skills" / "skill-comply"
_skill_comply_dir_str = str(_skill_comply_dir)
if _skill_comply_dir_str not in sys.path:
    sys.path.insert(0, _skill_comply_dir_str)
