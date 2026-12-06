"""Seed synthetic data. Thin wrapper so the documented path works: `python scripts/seed.py [--reset]`."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

from app.seed import _main  # noqa: E402

if __name__ == "__main__":
    asyncio.run(_main())
