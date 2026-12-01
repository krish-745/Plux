"""CLI entry point: `python -m evals.metamorphic`."""
from __future__ import annotations

import sys

from evals.metamorphic.run import main

if __name__ == "__main__":
    sys.exit(main())
