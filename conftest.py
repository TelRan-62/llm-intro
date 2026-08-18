import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Ensure the import-time API key guards in services/weather.py and
# services/currency.py don't block test collection on a clean clone that
# has no .env file and no real keys in the environment. setdefault() keeps
# any real key already present (from a real .env or the real environment)
# untouched.
os.environ.setdefault("WEATHER_API_KEY", "test-key")
os.environ.setdefault("FIXER_API_KEY", "test-key")
os.environ.setdefault("COUNTRY_API_KEY", "test-key")

# Add the repo root to sys.path so imports work correctly
repo_root = Path(__file__).parent.absolute()
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))
