import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_kariyerlens.db")
os.environ["LLM_API_KEY"] = ""

SAMPLES = ROOT.parent / "samples"
