"""
EarthSpot: StreetCLIP embeddings + zero-shot baseline + tuned linear probe.

Run from anywhere (paths are relative to the EarthSpot folder):
    python earthSpot_streetclip.py
    python earthSpot_streetclip.py --data path/to/other/dataset
    python earthSpot_streetclip.py --model openai/clip-vit-large-patch14

Requires: torch, transformers, pillow, scikit-learn, numpy, pandas, joblib
"""
from earthspot_paths import DATASET_DIR, EMBED_DIR, MODELS_DIR  # must come first (sets HF_HOME)

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, Dataset
from transformers import CLIPModel, CLIPProcessor

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}

# Negative list of prompts for the model to detect non-street-view scenes.
OTHER_PROMPTS = [
    "An aerial photo of a city from above.",
    "An aerial or satellite photo of earth from above.",
    "An image of outer space, astronomy, stars, planets, or the cosmos.",
    "A photo of the ocean, sea, open water with no land visible, or underwater.",
    "A wild desert with no roads or street view.",
    "A dense wild forest with no roads or street view.",
    "A mountain peak with no roads or street view.",
    "A wild river or stream with no roads or street view.",
    "A photo of an indoor room, interior architecture, interior design, or furniture.",
    "A generic non-street view photo, close-up object, or unidentifiable location.",
]


def load_dataset(dataset_dir):
    root = Path(dataset_dir)
    if not root.exists():
        raise FileNotFoundError(
            f"Dataset directory not found: {root}\n"
            f"Place your country folders inside {DATASET_DIR} or pass --data."
        )
    records, countries = [], []
    folders = sorted(f for f in root.iterdir() if f.is_dir() and not f.name.startswith("."))
    for label, folder in enumerate(folders):
        countries.append(folder.name)
        for p in folder.iterdir():
            if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
                records.append({"image_path": str(p), "label": label})
    df = pd.DataFrame(records)
    print(f"Loaded {len(df)} images across {len(countries)} countries.")
    return df, countries


class ImageDS(Dataset):
    def __init__(self, paths, processor):
        self.paths, self.processor = paths, processor

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, i):
        img = Image.open(self.paths[i]).convert("RGB")
        return self.processor(images=img, return_tensors="pt")["pixel_values"][0]


@torch.no_grad()
def embed_images(model, processor, paths, device, batch_size=64):
    loader = DataLoader(ImageDS(paths, processor), batch_size=batch_size, num_workers=2)
    out = []
    for i, px in enumerate(loader):
        # Version-proof: encoder -> pooled output -> projection
        # (get_image_features returns a tensor in old transformers, an output object in new ones)
        pooled = model.vision_model(pixel_values=px.to(device)).pooler_output
        emb = model.visual_projection(pooled)
        emb = emb / emb.norm(dim=-1, keepdim=True)  # L2-normalize
        out.append(emb.cpu().numpy())
        if (i + 1) % 20 == 0:
            print(f"  batch {i + 1}/{len(loader)}")
    return np.vstack(out)


@torch.no_grad()
def embed_country_text(model, processor, countries, device):
    names = [c.replace("_", " ") for c in countries]
    country_prompts = [f"A street view photo in {n}." for n in names]
    # Add negative prompts to the country prompts.
    all_prompts = country_prompts + OTHER_PROMPTS
    tok = processor(text=all_prompts, return_tensors="pt", padding=True).to(device)
    pooled = model.text_model(**tok).pooler_output
    emb = model.text_projection(pooled)
    emb = emb / emb.norm(dim=-1, keepdim=True)
    return emb.cpu().numpy()

def compute_zero_shot_probs(image_features, text_embeddings, num_countries):
    logits = 100.0 * image_features @ text_embeddings.T
    probs = np.exp(logits - logits.max(1, keepdims=True))
    probs /= probs.sum(1, keepdims=True)
    
    if text_embeddings.shape[0] > num_countries:
        country_probs = probs[:, :num_countries]
        # Sum all non-street prompts probabilities into a single "Unknown/Other" probability.
        other_prob = probs[:, num_countries:].sum(axis=1, keepdims=True)
        return np.hstack([country_probs, other_prob])
    return probs



def topk_acc(probs, y, k):
    top = np.argsort(-probs, axis=1)[:, :k]
    return float(np.mean([yy in row for yy, row in zip(y, top)]))


def report(name, probs, y, num_countries=None):
    pred = probs.argmax(1)
    if num_countries is not None and probs.shape[1] > num_countries:
        unknown_idx = num_countries
        n_unknown = int(np.sum(pred == unknown_idx))
        print(f"\n{name}")
        print(f"  Flagged as Unknown/Other: {n_unknown}/{len(y)} ({n_unknown / len(y) * 100:.2f}%)")
        valid_mask = pred != unknown_idx
        if np.any(valid_mask):
            acc_valid = accuracy_score(y[valid_mask], pred[valid_mask])
            print(f"  Accuracy on accepted street views: {acc_valid * 100:.2f}% (Coverage: {valid_mask.mean() * 100:.2f}%)")
    else:
        print(f"\n{name}")

    p, r, f1, _ = precision_recall_fscore_support(y, pred, average="weighted", zero_division=0)
    print(f"  Top-1: {accuracy_score(y, pred) * 100:.2f}%   Top-5: {topk_acc(probs, y, 5) * 100:.2f}%")
    print(f"  Weighted P/R/F1: {p:.4f} / {r:.4f} / {f1:.4f}")
    macro = precision_recall_fscore_support(y, pred, average="macro", zero_division=0)[2]
    print(f"  Macro F1: {macro:.4f}")


def get_features(model, processor, df, device, cache_file):
    cache = EMBED_DIR / cache_file
    if cache.exists():
        print(f"Using cached embeddings: {cache.name}")
        return np.load(cache)["X"]
    X = embed_images(model, processor, df["image_path"].tolist(), device)
    np.savez(cache, X=X)
    return X


@torch.no_grad()
def predict_single_image(model, processor, image_path, text_embeddings, countries, device, top_k=5):
    img = Image.open(image_path).convert("RGB")
    px = processor(images=img, return_tensors="pt")["pixel_values"].to(device)
    pooled = model.vision_model(pixel_values=px).pooler_output
    emb = model.visual_projection(pooled)
    emb = (emb / emb.norm(dim=-1, keepdim=True)).cpu().numpy()

    probs = compute_zero_shot_probs(emb, text_embeddings, len(countries))[0]
    labels = countries + ["Unknown/Other"]

    top_idx = np.argsort(-probs)[:top_k]
    print(f"\nPredictions for '{image_path}':")
    for idx in top_idx:
        print(f"  {labels[idx]:<25}: {probs[idx] * 100:.2f}%")
    return labels[top_idx[0]], probs[top_idx[0]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(DATASET_DIR))
    ap.add_argument("--model", default="geolocal/StreetCLIP")
    ap.add_argument("--test-image", default=None, help="Path to a single image to test (e.g. ocean, space, aerial view)")
    args = ap.parse_args()

    if torch.cuda.is_available():
        device = torch.device("cuda")
    elif torch.backends.mps.is_available():
        device = torch.device("mps")
    else:
        device = torch.device("cpu")
    print(f"Device: {device}")

    df, countries = load_dataset(args.data)

    # Stratified train/val/test so rare countries appear in every split.
    train_val, test = train_test_split(df, test_size=0.2, random_state=42, stratify=df["label"])
    train, val = train_test_split(train_val, test_size=0.125, random_state=42, stratify=train_val["label"])
    print(f"Train {len(train)} | Val {len(val)} | Test {len(test)}")

    model = CLIPModel.from_pretrained(args.model).to(device).eval()
    processor = CLIPProcessor.from_pretrained(args.model)
    tag = args.model.replace("/", "_")

    X_train = get_features(model, processor, train, device, f"emb_{tag}_train.npz")
    X_val = get_features(model, processor, val, device, f"emb_{tag}_val.npz")
    X_test = get_features(model, processor, test, device, f"emb_{tag}_test.npz")
    y_train, y_val, y_test = train["label"].values, val["label"].values, test["label"].values

    # 1) Zero-shot: image-vs-country-name similarity with Unknown/Other rejection
    T = embed_country_text(model, processor, countries, device)
    zs = compute_zero_shot_probs(X_test, T, len(countries))
    report("Zero-shot (text prompts + Unknown/Other)", zs, y_test, num_countries=len(countries))

    if args.test_image:
        predict_single_image(model, processor, args.test_image, T, countries, device)

    # 2) Linear probe with scaling + C sweep chosen on the validation set
    scaler = StandardScaler().fit(X_train)
    Xtr, Xva, Xte = scaler.transform(X_train), scaler.transform(X_val), scaler.transform(X_test)

    best_c, best_acc = None, -1
    for C in [0.001, 0.01, 0.1, 1.0]:
        clf = LogisticRegression(C=C, max_iter=2000, class_weight="balanced")
        clf.fit(Xtr, y_train)
        acc = accuracy_score(y_val, clf.predict(Xva))
        print(f"  C={C:<6} val acc={acc * 100:.2f}%")
        if acc > best_acc:
            best_c, best_acc = C, acc

    # Refit on train+val with the best C, evaluate once on test
    clf = LogisticRegression(C=best_c, max_iter=2000, class_weight="balanced")
    clf.fit(np.vstack([Xtr, Xva]), np.concatenate([y_train, y_val]))
    report(f"Linear probe (C={best_c})", clf.predict_proba(Xte), y_test)

    # Save everything needed to reuse this model later (e.g. eval on another dataset)
    joblib.dump(scaler, MODELS_DIR / "scaler.joblib")
    joblib.dump(clf, MODELS_DIR / "linear_probe.joblib")
    with open(MODELS_DIR / "meta.json", "w") as f:
        json.dump({
            "backbone": args.model,
            "countries": countries,
            "best_c": best_c,
            "other_prompts": OTHER_PROMPTS
        }, f, indent=2)
    print(f"\nSaved scaler, classifier, and metadata to {MODELS_DIR}")


if __name__ == "__main__":
    main()
