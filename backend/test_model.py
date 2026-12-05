import sys

from app.ml.model_loader import ModelArtifactError, predict_category

SAMPLE_RESUME = (
    "Python developer with experience in machine learning,artificial "
    "intelligence,pandas,NumPy,SQL,data preprocessing,and classification models."
)


def main() -> int:
    try:
        category = predict_category(SAMPLE_RESUME)
    except (FileNotFoundError, ModelArtifactError) as exc:
        print("Model loading status: failed")
        print(f"Error encountered: {type(exc).__name__}: {exc}")
        return 1

    print("Model loading status: successful")
    print(f"Predicted job category: {category}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
