"""
EarthSpot: Pure Machine Learning Baseline (No Backbone Features)
Trains Logistic Regression directly on flattened raw image pixels.
"""

import os
os.environ["OMP_NUM_THREADS"] = "4"

from earthspot_paths import DATASET_DIR

import cv2
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support
)
from sklearn.linear_model import LogisticRegression


def load_dataset(dataset_dir: str) -> tuple[pd.DataFrame, dict]:
    """
    Loads the GeoGuessr dataset from a root directory containing subfolders for each country.
    """
    dataset_path = Path(dataset_dir)
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset directory not found: {dataset_dir}")

    image_records = []
    country_to_label = {}
    
    country_folders = sorted([f for f in dataset_path.iterdir() if f.is_dir() and not f.name.startswith('.')])
    
    for label_idx, country_folder in enumerate(country_folders):
        country_name = country_folder.name
        country_to_label[country_name] = label_idx
        
        image_extensions = {".jpg", ".jpeg", ".png", ".webp"}
        image_files = [
            file_path for file_path in country_folder.iterdir()
            if file_path.is_file() and file_path.suffix.lower() in image_extensions
        ]
        
        for image_path in image_files:
            image_records.append({
                "image_path": str(image_path),
                "country": country_name,
                "label": label_idx
            })
            
    dataset_df = pd.DataFrame(image_records)
    print(f"Successfully loaded dataset with {len(dataset_df)} images across {len(country_to_label)} countries.")
    return dataset_df, country_to_label


def extract_pixel_features(
    dataframe: pd.DataFrame,
    image_size: tuple[int, int] = (32, 32)
) -> tuple[np.ndarray, np.ndarray]:
    """
    Loads images, resizes them to a small resolution, normalizes pixels to [0, 1],
    and flattens them into 1D feature vectors for pure ML baseline models.
    """
    print(f"\nLoading and flattening raw image pixels to {image_size} resolution...")
    
    features_list = []
    labels_list = []

    for idx, row in dataframe.iterrows():
        image_path = row["image_path"]
        label = row["label"]

        image_bgr = cv2.imread(image_path)
        if image_bgr is None:
            continue
        
        # Resize to small dimensions for pixel-based ML
        image_resized = cv2.resize(image_bgr, image_size, interpolation=cv2.INTER_AREA)
        # Convert BGR to RGB and normalize pixels to [0, 1]
        image_rgb = cv2.cvtColor(image_resized, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        
        # Flatten into 1D feature vector
        flattened_pixels = image_rgb.flatten()
        
        features_list.append(flattened_pixels)
        labels_list.append(label)

        if (idx + 1) % 5000 == 0:
            print(f"Processed {idx + 1} / {len(dataframe)} images")

    X = np.array(features_list)
    y = np.array(labels_list)
    print(f"Pixel feature extraction complete. Feature matrix shape: {X.shape}, Labels shape: {y.shape}")
    return X, y


def train_logistic_regression(X_train: np.ndarray, y_train: np.ndarray) -> LogisticRegression:
    """
    Trains Logistic Regression on raw pixel features.
    """
    print("\nTraining Logistic Regression on raw pixels...")
    lr_model = LogisticRegression(max_iter=1000, random_state=42)
    lr_model.fit(X_train, y_train)
    print("Logistic Regression training completed successfully!")
    return lr_model


def evaluate_model(
    model_name: str,
    model,
    X_test: np.ndarray,
    y_test: np.ndarray
) -> pd.DataFrame:
    """
    Evaluates a model on test pixel features and generates a structured analysis table.
    """
    print(f"\nEvaluating {model_name} performance...")

    y_pred = model.predict(X_test)

    total_samples = len(y_test)
    correct_guesses = int(np.sum(y_test == y_pred))
    accuracy = accuracy_score(y_test, y_pred)
    
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, y_pred, average='weighted', zero_division=0
    )

    metrics_summary = {
        "Metric": [
            "Accuracy",
            "Precision (Weighted)",
            "Recall (Weighted)",
            "F1-Score (Weighted)",
            "Correct Guesses / Total Samples",
            "Target Classes (Unique y)"
        ],
        "Value": [
            f"{accuracy * 100:.2f}%",
            f"{precision:.4f}",
            f"{recall:.4f}",
            f"{f1:.4f}",
            f"{correct_guesses} / {total_samples}",
            f"{len(np.unique(y_test))}"
        ]
    }

    analysis_df = pd.DataFrame(metrics_summary)
    return analysis_df


def main():
    dataset_directory = str(DATASET_DIR)
    
    # 1. Load dataset
    dataset_df, country_mapping = load_dataset(dataset_directory)
    
    # 2. Train-test split (80% train, 20% test)
    train_df, test_df = train_test_split(dataset_df, test_size=0.2, random_state=42)
    print(f"\nTraining samples: {len(train_df)} | Test samples: {len(test_df)}")

    # 3. Extract raw pixel features (32x32x3 = 3,072 features per image)
    X_train, y_train = extract_pixel_features(train_df, image_size=(32, 32))
    X_test, y_test = extract_pixel_features(test_df, image_size=(32, 32))

    # 4. Train Logistic Regression
    lr_model = train_logistic_regression(X_train, y_train)

    # 5. Evaluate and print structured analysis table
    analysis_table = evaluate_model("Logistic Regression", lr_model, X_test, y_test)
    
    print(f"\n==============================================")
    print(f"   EARTHSPOT LOGISTIC REGRESSION PIXEL BASELINE ")
    print(f"==============================================")
    print(analysis_table.to_string(index=False))
    print("==============================================")


if __name__ == "__main__":
    main()
