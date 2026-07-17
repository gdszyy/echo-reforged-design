"""Repository-root executable for the independent read-only F-only audit."""

from __future__ import annotations

import sys
from pathlib import Path


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
if str(EXPERIMENT_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT_ROOT))

from auditor.audit_formation import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
