import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models.PackageModel import PackageModel

output = ROOT / "data.json"
schema = PackageModel.model_json_schema()

output.write_text(
    json.dumps(schema, indent=2, ensure_ascii=False),
    encoding="utf-8",
)

print(f"Schema exported: {output}")