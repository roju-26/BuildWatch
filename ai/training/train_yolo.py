"""Train YOLO and copy the best weights to AI_MODEL_PATH.
    python -m ai.training.train_yolo --data ai/datasets/buildwatch/data.yaml --epochs 50
"""
import argparse
import shutil

from ai.config import AI_MODEL_PATH, REPO_ROOT


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="path to data.yaml")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--base", default="yolov8n.pt", help="pretrained starting weights")
    args = parser.parse_args()

    from ultralytics import YOLO
    model = YOLO(args.base)  # downloads on first use (needs internet)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        project=str(REPO_ROOT / "ai" / "runs"),
        name="buildwatch",
    )
    AI_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(model.trainer.best, AI_MODEL_PATH)
    print(f"Best weights copied to {AI_MODEL_PATH}")


if __name__ == "__main__":
    main()