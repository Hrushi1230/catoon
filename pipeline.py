#!/usr/bin/env python3
"""Launcher so the tool runs as `python pipeline.py <command>`.

Kept as a thin shim over ``cpipe.cli:main`` (the package holds all logic).
"""

import sys

from cpipe.cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
