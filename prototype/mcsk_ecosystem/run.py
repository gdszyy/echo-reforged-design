"""Repository-local entry point for the MCSK ecosystem."""

from __future__ import annotations

from pathlib import Path
import sys


# Keep validation runs from leaving bytecode artifacts in evidence directories,
# even if a caller forgets the documented ``-B`` interpreter option.
sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mcsk_ecosystem.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
