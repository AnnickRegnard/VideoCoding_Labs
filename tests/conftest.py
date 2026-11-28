"""Shared pytest setup.

- Puts the repository root on sys.path so the tests can import the lab
  modules (first_seminar, exercise8, exercise9) without packaging them.
- Forces the non-interactive matplotlib backend, because exercise8/exercise9
  import pyplot at module level and no window must ever open during tests.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
