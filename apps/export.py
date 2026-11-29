"""Export the Suite schema using the SDK installed in the selected image."""

import json
import sys
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    from src.models.PackageModel import PackageModel

    output = root / "data.json"
    output.write_text(json.dumps(PackageModel.model_json_schema(), indent=2, ensure_ascii=False),
                      encoding="utf-8")
    print(f"Schema exported: {output}")


if __name__ == "__main__":
    main()
