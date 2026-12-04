"""Count SUBMISSION.md using a reproducible whitespace-token rule."""
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "SUBMISSION.md"
count = len(path.read_text(encoding="utf-8").split())
print(f"{count} words (whitespace-delimited)")
