from pathlib import Path
import sys

API_ROOT = Path(__file__).resolve().parents[2]
api_root = str(API_ROOT)

if api_root not in sys.path:
    sys.path.insert(0, api_root)
