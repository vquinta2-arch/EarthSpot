import os
os.environ["OMP_NUM_THREADS"] = "4"

from earthspot_paths import DATASET_DIR

import cv2
import numpy as np
import pandas as pd
from pathlib import Path
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
import torchvision.transforms as transforms
import timm
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support
)
from sklearn.linear_model import LogisticRegression


def load_dataset(dataset_dir: str) -> tuple[pd.DataFrame, dict]:
    """
    Args:
        dataset_dir (str): Path to the root dataset directory (e.g., geoguessr_pure_images).
        
    Returns:
        tuple[pd.DataFrame, dict]: 
            - DataFrame containing image paths and corresponding country labels.
            - Dictionary mapping country names to numeric class indices.
    """
    dataset_path = Path(dataset_dir)
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset directory not found: {dataset_dir}")

    image_records = []
    country_to_label = {}
    
    # Iterate through country folders in the dataset directory
    country_folders = sorted([f for f in dataset_path.iterdir() if f.is_dir() and not f.name.startswith('.')])
    
    for label_idx, country_folder in enumerate(country_folders):
        country_name = country_folder.name
        country_to_label[country_name] = label_idx
        
        # Load all image paths inside the country folder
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


class EarthSpotDataset(Dataset):
    """
    PyTorch Dataset wrapper for EarthSpot image data.
    """
    def __init__(self, dataframe: pd.DataFrame, transform=None):
        self.dataframe = dataframe.reset_index(drop=True)
        self.transform = transform

    def __len__(self) -> int:
        return len(self.dataframe)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, int]:
        row = self.dataframe.iloc[idx]
        image_path = row["image_path"]
        label = int(row["label"])

        # Read image with OpenCV (BGR -> RGB)
        image_bgr = cv2.imread(image_path)
        if image_bgr is None:
            raise IOError(f"Could not read image at {image_path}")
        image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)

        if self.transform:
            image_tensor = self.transform(image_rgb)
        else:
            image_tensor = transforms.ToTensor()(image_rgb)

        return image_tensor, label


def extract_features(
    dataframe: pd.DataFrame,
    batch_size: int = 64,
    model_name: str = "resnet18"
) -> tuple[np.ndarray, np.ndarray]:
    """
    Uses a pretrained CNN backbone as a feature extractor to convert images into embedding vectors.
    """
    print(f"\nExtracting deep feature embeddings using pretrained {model_name}...")
    
    device = torch.device("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Using device for feature extraction: {device}")

    transform = transforms.Compose([
        transforms.ToPILImage(),
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    dataset = EarthSpotDataset(dataframe=dataframe, transform=transform)
    dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=False, num_workers=2)

    # Load pretrained backbone with num_classes=0 to get pooling/embedding features
    model = timm.create_model(model_name, pretrained=True, num_classes=0)
    model = model.to(device)
    model.eval()

    features_list = []
    labels_list = []

    with torch.no_grad():
        for batch_idx, (images, labels) in enumerate(dataloader):
            images = images.to(device)
            embeddings = model(images)
            
            features_list.append(embeddings.cpu().numpy())
            labels_list.append(labels.numpy())

            if (batch_idx + 1) % 50 == 0:
                print(f"Processed batch [{batch_idx+1}/{len(dataloader)}]")

    X = np.vstack(features_list)
    y = np.concatenate(labels_list)
    print(f"Feature extraction complete. Embedding shape: {X.shape}, Labels shape: {y.shape}")
    return X, y


def train_classifier_model(X_train: np.ndarray, y_train: np.ndarray) -> LogisticRegression:
    """
    Trains a robust Logistic Regression classifier on the extracted image feature embeddings.
    """
    print("\nTraining Logistic Regression classifier...")
    print(f"Training data shape: X={X_train.shape}, y={y_train.shape}")
    
    classifier = LogisticRegression(
        max_iter=1000,
        random_state=42
    )

    classifier.fit(X_train, y_train)
    print("Classifier training completed successfully!")
    return classifier


def evaluate_model(
    model: LogisticRegression,
    X_test: np.ndarray,
    y_test: np.ndarray,
    country_to_label: dict
) -> pd.DataFrame:
    """
    Evaluates the model on test features and generates a structured analysis table
    containing Accuracy, Precision, Recall, F1, correct guesses count, and target details.
    """
    print("\nEvaluating model performance...")

    y_pred = model.predict(X_test)

    total_samples = len(y_test)
    correct_guesses = int(np.sum(y_test == y_pred))
    accuracy = accuracy_score(y_test, y_pred)
    
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, y_pred, average='weighted', zero_division=0
    )

    # Construct structured analysis table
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
    return analysis_df, y_test, y_pred


def main():
    dataset_directory = str(DATASET_DIR)
    
    # 1. Load dataset
    dataset_df, country_mapping = load_dataset(dataset_directory)
    
    # 2. Train-test split on dataframe paths (80% train, 20% test)
    train_df, test_df = train_test_split(dataset_df, test_size=0.2, random_state=42)
    print(f"\nTraining samples: {len(train_df)} | Test samples: {len(test_df)}")

    # 3. Extract deep feature embeddings for training and test sets
    X_train, y_train = extract_features(train_df, batch_size=64, model_name="resnet18")
    X_test, y_test = extract_features(test_df, batch_size=64, model_name="resnet18")

    # 4. Train classifier model on features
    classifier_model = train_classifier_model(X_train, y_train)

    # 5. Evaluate model and generate structured analysis table
    analysis_table, y_true, y_pred = evaluate_model(
        model=classifier_model,
        X_test=X_test,
        y_test=y_test,
        country_to_label=country_mapping
    )

    print("\n==============================================")
    print("      EARTHSPOT CLASSIFIER PERFORMANCE        ")
    print("==============================================")
    print(analysis_table.to_string(index=False))
    print("==============================================")


if __name__ == "__main__":
    main()
