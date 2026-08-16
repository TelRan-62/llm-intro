import sys
from pathlib import Path

# Add the repo root to sys.path so imports work correctly
repo_root = Path(__file__).parent.absolute()
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))
