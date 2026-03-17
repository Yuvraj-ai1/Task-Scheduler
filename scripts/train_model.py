from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.ml_utils import train_and_save_model


def main() -> None:
    metrics = train_and_save_model()
    print(f"Model trained successfully. Accuracy: {metrics['accuracy']:.2%}")


if __name__ == "__main__":
    main()
