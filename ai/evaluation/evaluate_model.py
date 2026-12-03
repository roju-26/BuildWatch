"""Precision / recall / mAP evaluation on the test split.
    python -m ai.evaluation.evaluate_model --data ai/datasets/buildwatch/data.yaml
Report ONLY the numbers this script produces. Never quote accuracy from memory."""
import argparse
import json
from pathlib import Path

from ai.config import AI_MODEL_PATH
from ai.errors import ModelNotFoundError

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def evaluate(data_yaml: str, split: str = "test") -> dict:
    if not AI_MODEL_PATH.is_file():
        raise ModelNotFoundError(f"No weights at {AI_MODEL_PATH}")
    from ultralytics import YOLO
    metrics = YOLO(str(AI_MODEL_PATH)).val(data=data_yaml, split=split)
    return {
        "split": split,
        "precision": round(float(metrics.box.mp), 4),
        "recall": round(float(metrics.box.mr), 4),
        "mAP50": round(float(metrics.box.map50), 4),
        "mAP50_95": round(float(metrics.box.map), 4),
        "per_class_mAP50_95": {
            metrics.names[i]: round(float(v), 4) for i, v in enumerate(metrics.box.maps)
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--split", default="test")
    args = parser.parse_args()

    result = evaluate(args.data, args.split)
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()