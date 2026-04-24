#!/usr/bin/env python3
"""
generate-index.py -- DEPRECATED (kept for backward compatibility)

This script has been superseded by tooling/skill-registry.py.
It now delegates to `skill-registry.py generate` automatically.

Exit code: propagated from skill-registry.py (non-zero on failure).

Legacy usage (still works):
  python tooling/generate-index.py
  python tooling/generate-index.py --dry-run

Preferred usage (new):
  python tooling/skill-registry.py generate
  python tooling/skill-registry.py generate --dry-run
  python tooling/skill-registry.py generate --json

Output format is generated from a single source: JSON indexes plus YAML mirrors in registry/.
"""

import sys
import subprocess
from pathlib import Path

TOOLING = Path(__file__).parent
REGISTRY = TOOLING / "skill-registry.py"


def main() -> None:
    # Print deprecation notice (stderr so it doesn't break piped JSON output)
    print(
        "[DEPRECATED] generate-index.py is superseded by skill-registry.py\n"
        "             Run instead: python tooling/skill-registry.py generate\n"
        "             Registry outputs now include JSON indexes plus YAML mirrors",
        file=sys.stderr
    )

    if not REGISTRY.exists():
        print(
            "[ERROR] skill-registry.py not found. Cannot delegate.",
            file=sys.stderr
        )
        sys.exit(1)

    # Forward all args to skill-registry.py generate
    cmd = [sys.executable, str(REGISTRY), "generate"] + sys.argv[1:]
    result = subprocess.run(cmd)
    sys.exit(result.returncode)


if __name__ == "__main__":
    main()
