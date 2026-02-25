"""
lint.py - run all linting tools for ST_makeCatalog.

Usage:
    lint              # Lint the entire project
    lint <folder>     # Lint a specific folder
    lint <file> ...   # Lint specific files
"""

import subprocess
import sys

def main():
    """Run linting tools on given paths, or default to current directory."""
    # Paths passed in command line, default to current directory
    paths = sys.argv[1:] if len(sys.argv) > 1 else ["."]
    
    tools = [
        ["black"] + paths,
        ["flake8"] + paths,
        ["vulture"] + paths,
    ]

    for cmd in tools:
        print(f"Running {' '.join(cmd)}...")
        result = subprocess.run(cmd)
        if result.returncode != 0:
            sys.exit(result.returncode)