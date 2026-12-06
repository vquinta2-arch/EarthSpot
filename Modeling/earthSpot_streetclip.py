"""
EarthSpot: StreetCLIP embeddings + Laplace edge detection + zero-shot + linear probe.

Run from anywhere (paths are relative to the EarthSpot folder):
    python earthSpot_streetclip.py
    python earthSpot_streetclip.py --data path/to/other/dataset
    python earthSpot_streetclip.py --model openai/clip-vit-large-patch14
    python earthSpot_streetclip.py --no-edge

Requires: torch, transformers, pillow, opencv-python, scikit-learn, numpy, pandas, joblib
"""
from earthspot_paths import DATASET_DIR, EMBED_DIR, MODELS_DIR  # must come first (sets HF_HOME)

import argparse
import json
from pathlib import Path

import cv2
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

# 8-connected discrete Laplacian kernel normalized by 8 so response stays in [-1, 1]
LAPLACIAN_KERNEL = (
    np.array(
        [
            [1.0, 1.0, 1.0],
            [1.0, -8.0, 1.0],
            [1.0, 1.0, 1.0],
        ],
        dtype=np.float32,
    )
    / 8.0
)
EDGE_ENERGY_DIM = 24  # 6 global stats + 16 (4x4 spatial grid) + 2 regional ratios
EDGE_SCORE_REF = 0.03  # reference mean edge magnitude for adaptive fusion weighting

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


def get_processor_size(processor) -> int:
    """Extracts the target spatial input size from a CLIPProcessor."""
    size_cfg = getattr(processor.image_processor, "size", None)
    if isinstance(size_cfg, dict):
        return int(size_cfg.get("shortest_edge") or size_cfg.get("height") or 336)
    if size_cfg is not None:
        return int(getattr(size_cfg, "shortest_edge", None) or getattr(size_cfg, "height", None) or 336)
    return 336


def resize_shortest_edge(img_rgb: np.ndarray, target_size: int) -> np.ndarray:
    """Resizes an RGB image so its shortest edge equals target_size, preserving aspect ratio."""
    h, w = img_rgb.shape[:2]
    if min(h, w) == target_size:
        return img_rgb
    scale = target_size / float(min(h, w))
    new_w = max(target_size, int(round(w * scale)))
    new_h = max(target_size, int(round(h * scale)))
    interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR
    return cv2.resize(img_rgb, (new_w, new_h), interpolation=interp)


def center_crop_square(img: np.ndarray, size: int) -> np.ndarray:
    """Center-crops an array to (size, size) to match CLIP's spatial crop."""
    h, w = img.shape[:2]
    top = max(0, (h - size) // 2)
    left = max(0, (w - size) // 2)
    return img[top : top + size, left : left + size]


def extract_edge_energy_features(gray_lap: np.ndarray) -> np.ndarray:
    """
    Computes a 24-dim Laplacian edge-energy descriptor capturing sign/text density,
    architectural patterns, and spatial distribution of high-frequency structure.
    """
    edge_mag = np.abs(gray_lap)
    edge_energy = gray_lap * gray_lap

    mean_energy = float(edge_energy.mean())
    std_energy = float(edge_energy.std())
    mean_mag = float(edge_mag.mean())
    p90_mag = float(np.percentile(edge_mag, 90))
    p99_mag = float(np.percentile(edge_mag, 99))
    high_edge_density = float(np.mean(edge_mag > (mean_mag + float(edge_mag.std()))))

    # 4x4 spatial grid of relative edge energy (normalizes out global brightness/contrast)
    h, w = edge_energy.shape
    grid_vals = []
    denom = mean_energy + 1e-8
    for r in range(4):
        r0, r1 = (r * h) // 4, ((r + 1) * h) // 4
        for c in range(4):
            c0, c1 = (c * w) // 4, ((c + 1) * w) // 4
            grid_vals.append(float(edge_energy[r0:r1, c0:c1].mean()) / denom)

    # Upper-vs-lower (signs/architecture vs road surface) and center-vs-border ratios
    upper = float(edge_energy[: h // 2, :].mean())
    lower = float(edge_energy[h // 2 :, :].mean())
    upper_lower_ratio = (upper - lower) / (upper + lower + 1e-8)

    ch0, ch1 = h // 4, (3 * h) // 4
    cw0, cw1 = w // 4, (3 * w) // 4
    center_e = float(edge_energy[ch0:ch1, cw0:cw1].mean())
    total_sum = float(edge_energy.sum())
    center_area = (ch1 - ch0) * (cw1 - cw0)
    border_area = max(1, h * w - center_area)
    border_e = max(0.0, total_sum - float(edge_energy[ch0:ch1, cw0:cw1].sum())) / border_area
    center_border_ratio = (center_e - border_e) / (center_e + border_e + 1e-8)

    return np.array(
        [mean_energy, std_energy, mean_mag, p90_mag, p99_mag, high_edge_density]
        + grid_vals
        + [upper_lower_ratio, center_border_ratio],
        dtype=np.float32,
    )


def apply_laplacian_edge_detection(
    img: Image.Image, target_size: int = 336, edge_alpha: float = 0.6
) -> tuple[Image.Image, np.ndarray]:
    """
    Applies Gaussian-smoothed Laplace edge detection to produce:
      1) An edge-sharpened RGB PIL image (enhancing signs, scripts, architectural edges).
      2) A 24-dim Laplacian edge-energy feature vector from the center-cropped frame.
    """
    rgb = resize_shortest_edge(np.asarray(img, dtype=np.uint8), target_size)
    rgb_f = rgb.astype(np.float32) / 255.0

    # Light Gaussian smoothing suppresses JPEG artifacts before 2nd-derivative Laplacian
    rgb_smooth = cv2.GaussianBlur(rgb_f, (3, 3), 0.8)
    lap_rgb = cv2.filter2D(rgb_smooth, cv2.CV_32F, LAPLACIAN_KERNEL)

    # Subtracting the negative-center Laplacian boosts high-frequency edges without shifting color
    sharp_f = np.clip(rgb_f - edge_alpha * lap_rgb, 0.0, 1.0)
    sharp_img = Image.fromarray((sharp_f * 255.0).round().astype(np.uint8))

    # Luminance Laplacian on the exact CLIP center crop for edge-energy quantification
    lap_crop = center_crop_square(lap_rgb, target_size)
    gray_lap = lap_crop @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    edge_vec = extract_edge_energy_features(gray_lap)
    return sharp_img, edge_vec


def compute_edge_energy_scores(edge_features: np.ndarray) -> np.ndarray:
    """Maps mean Laplacian edge magnitude to a smooth [0, 1) confidence weight."""
    mean_mag = edge_features[:, 2]
    return mean_mag / (mean_mag + EDGE_SCORE_REF)


def fuse_clip_embeddings(
    X_rgb: np.ndarray,
    X_sharp: np.ndarray,
    edge_features: np.ndarray,
    edge_weight: float = 0.5,
) -> np.ndarray:
    """
    Adaptively blends original RGB and Laplacian-sharpened CLIP embeddings using each
    image's edge energy, then re-normalizes onto the unit hypersphere.
    """
    if edge_weight <= 0.0:
        return X_rgb
    scores = compute_edge_energy_scores(edge_features)[:, None]
    weights = np.clip(edge_weight * (0.2 + 0.8 * scores), 0.0, 1.0).astype(np.float32)
    fused = (1.0 - weights) * X_rgb + weights * X_sharp
    norms = np.linalg.norm(fused, axis=-1, keepdims=True)
    return fused / np.maximum(norms, 1e-8)


class ImageDS(Dataset):
    def __init__(self, paths, processor, use_edge=True, edge_alpha=0.6, compute_rgb=True):
        self.paths = paths
        self.processor = processor
        self.use_edge = use_edge
        self.edge_alpha = edge_alpha
        self.compute_rgb = compute_rgb
        self.target_size = get_processor_size(processor)

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, i):
        img = Image.open(self.paths[i]).convert("RGB")
        if not self.use_edge:
            return self.processor(images=img, return_tensors="pt")["pixel_values"][0]

        sharp_img, edge_vec = apply_laplacian_edge_detection(
            img, target_size=self.target_size, edge_alpha=self.edge_alpha
        )
        px_sharp = self.processor(images=sharp_img, return_tensors="pt")["pixel_values"][0]
        edge_tensor = torch.from_numpy(edge_vec)
        if not self.compute_rgb:
            return px_sharp, edge_tensor
        px_rgb = self.processor(images=img, return_tensors="pt")["pixel_values"][0]
        return px_rgb, px_sharp, edge_tensor


def _encode_pixel_batch(model, px, device):
    # Version-proof: encoder -> pooled output -> projection
    # (get_image_features returns a tensor in old transformers, an output object in new ones)
    pooled = model.vision_model(pixel_values=px.to(device)).pooler_output
    emb = model.visual_projection(pooled)
    emb = emb / emb.norm(dim=-1, keepdim=True)  # L2-normalize
    return emb.cpu().numpy()


@torch.no_grad()
def embed_images(
    model,
    processor,
    paths,
    device,
    batch_size=64,
    num_workers=2,
    use_edge=True,
    edge_alpha=0.6,
    compute_rgb=True,
):
    ds = ImageDS(
        paths,
        processor,
        use_edge=use_edge,
        edge_alpha=edge_alpha,
        compute_rgb=compute_rgb,
    )
    loader = DataLoader(ds, batch_size=batch_size, num_workers=num_workers)
    rgb_out, sharp_out, edge_out = [], [], []
    for i, batch in enumerate(loader):
        if not use_edge:
            rgb_out.append(_encode_pixel_batch(model, batch, device))
        elif compute_rgb:
            px_rgb, px_sharp, edge_vec = batch
            rgb_out.append(_encode_pixel_batch(model, px_rgb, device))
            sharp_out.append(_encode_pixel_batch(model, px_sharp, device))
            edge_out.append(edge_vec.numpy())
        else:
            px_sharp, edge_vec = batch
            sharp_out.append(_encode_pixel_batch(model, px_sharp, device))
            edge_out.append(edge_vec.numpy())
        if (i + 1) % 20 == 0:
            print(f"  batch {i + 1}/{len(loader)}")

    if not use_edge:
        return np.vstack(rgb_out), None, None
    X_rgb = np.vstack(rgb_out) if compute_rgb else None
    return X_rgb, np.vstack(sharp_out), np.vstack(edge_out)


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


def get_features(
    model,
    processor,
    df,
    device,
    tag,
    split,
    use_edge=True,
    edge_alpha=0.6,
):
    n = len(df)
    rgb_cache = EMBED_DIR / f"emb_{tag}_{split}.npz"
    alpha_tag = f"{edge_alpha:.2f}".replace(".", "p")
    edge_cache = EMBED_DIR / f"emb_{tag}_laplacian_a{alpha_tag}_{split}.npz"

    X_rgb = None
    if rgb_cache.exists():
        loaded_rgb = np.load(rgb_cache)["X"]
        if len(loaded_rgb) == n:
            print(f"Using cached RGB embeddings: {rgb_cache.name}")
            X_rgb = loaded_rgb

    if not use_edge:
        if X_rgb is None:
            X_rgb, _, _ = embed_images(
                model, processor, df["image_path"].tolist(), device, use_edge=False
            )
            np.savez(rgb_cache, X=X_rgb)
        return X_rgb, None, None

    X_sharp, E = None, None
    if edge_cache.exists():
        data = np.load(edge_cache)
        if len(data["X_sharp"]) == n and data["E"].shape == (n, EDGE_ENERGY_DIM):
            print(f"Using cached Laplacian features: {edge_cache.name}")
            X_sharp, E = data["X_sharp"], data["E"]

    if X_rgb is None or X_sharp is None or E is None:
        compute_rgb = X_rgb is None
        print(
            f"Extracting {'RGB + ' if compute_rgb else ''}Laplacian edge features for {split} ({n} images)..."
        )
        new_rgb, X_sharp, E = embed_images(
            model,
            processor,
            df["image_path"].tolist(),
            device,
            use_edge=True,
            edge_alpha=edge_alpha,
            compute_rgb=compute_rgb,
        )
        if compute_rgb:
            X_rgb = new_rgb
            np.savez(rgb_cache, X=X_rgb)
        np.savez(edge_cache, X_sharp=X_sharp, E=E)

    return X_rgb, X_sharp, E


@torch.no_grad()
def predict_single_image(
    model,
    processor,
    image_path,
    text_embeddings,
    countries,
    device,
    top_k=5,
    use_edge=True,
    edge_alpha=0.6,
    edge_weight=0.5,
):
    img = Image.open(image_path).convert("RGB")
    px_rgb = processor(images=img, return_tensors="pt")["pixel_values"]
    emb_rgb = _encode_pixel_batch(model, px_rgb, device)

    edge_score_msg = ""
    if use_edge:
        target_size = get_processor_size(processor)
        sharp_img, edge_vec = apply_laplacian_edge_detection(
            img, target_size=target_size, edge_alpha=edge_alpha
        )
        px_sharp = processor(images=sharp_img, return_tensors="pt")["pixel_values"]
        emb_sharp = _encode_pixel_batch(model, px_sharp, device)
        edge_batch = edge_vec[None, :]
        emb = fuse_clip_embeddings(emb_rgb, emb_sharp, edge_batch, edge_weight=edge_weight)
        edge_score = float(compute_edge_energy_scores(edge_batch)[0])
        edge_score_msg = f" [Laplacian edge energy score: {edge_score:.3f}]"
    else:
        emb = emb_rgb

    probs = compute_zero_shot_probs(emb, text_embeddings, len(countries))[0]
    labels = countries + ["Unknown/Other"]

    top_idx = np.argsort(-probs)[:top_k]
    print(f"\nPredictions for '{image_path}'{edge_score_msg}:")
    for idx in top_idx:
        print(f"  {labels[idx]:<25}: {probs[idx] * 100:.2f}%")
    return labels[top_idx[0]], probs[top_idx[0]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(DATASET_DIR))
    ap.add_argument("--model", default="geolocal/StreetCLIP")
    ap.add_argument("--test-image", default=None, help="Path to a single image to test (e.g. ocean, space, aerial view)")
    ap.add_argument("--no-edge", action="store_true", help="Disable Laplace edge detection and edge-energy features")
    ap.add_argument("--edge-alpha", type=float, default=0.6, help="Laplacian edge sharpening strength")
    ap.add_argument("--edge-weight", type=float, default=0.5, help="Max blend weight for edge-enhanced CLIP embedding")
    args = ap.parse_args()

    use_edge = not args.no_edge

    if torch.cuda.is_available():
        device = torch.device("cuda")
    elif torch.backends.mps.is_available():
        device = torch.device("mps")
    else:
        device = torch.device("cpu")
    print(f"Device: {device}")
    if use_edge:
        print(f"Laplace edge detection: ON (alpha={args.edge_alpha}, edge_weight={args.edge_weight})")
    else:
        print("Laplace edge detection: OFF")

    df, countries = load_dataset(args.data)

    # Stratified train/val/test so rare countries appear in every split.
    train_val, test = train_test_split(df, test_size=0.2, random_state=42, stratify=df["label"])
    train, val = train_test_split(train_val, test_size=0.125, random_state=42, stratify=train_val["label"])
    print(f"Train {len(train)} | Val {len(val)} | Test {len(test)}")

    model = CLIPModel.from_pretrained(args.model).to(device).eval()
    processor = CLIPProcessor.from_pretrained(args.model)
    tag = args.model.replace("/", "_")

    X_tr_rgb, X_tr_sharp, E_tr = get_features(
        model, processor, train, device, tag, "train", use_edge=use_edge, edge_alpha=args.edge_alpha
    )
    X_va_rgb, X_va_sharp, E_va = get_features(
        model, processor, val, device, tag, "val", use_edge=use_edge, edge_alpha=args.edge_alpha
    )
    X_te_rgb, X_te_sharp, E_te = get_features(
        model, processor, test, device, tag, "test", use_edge=use_edge, edge_alpha=args.edge_alpha
    )
    y_train, y_val, y_test = train["label"].values, val["label"].values, test["label"].values

    if use_edge:
        X_train_clip = fuse_clip_embeddings(X_tr_rgb, X_tr_sharp, E_tr, edge_weight=args.edge_weight)
        X_val_clip = fuse_clip_embeddings(X_va_rgb, X_va_sharp, E_va, edge_weight=args.edge_weight)
        X_test_clip = fuse_clip_embeddings(X_te_rgb, X_te_sharp, E_te, edge_weight=args.edge_weight)
    else:
        X_train_clip, X_val_clip, X_test_clip = X_tr_rgb, X_va_rgb, X_te_rgb

    # 1) Zero-shot: image-vs-country-name similarity with Unknown/Other rejection
    T = embed_country_text(model, processor, countries, device)
    if use_edge:
        zs_base = compute_zero_shot_probs(X_te_rgb, T, len(countries))
        report("Zero-shot baseline (RGB only)", zs_base, y_test, num_countries=len(countries))
        zs_edge = compute_zero_shot_probs(X_test_clip, T, len(countries))
        report("Zero-shot + Laplacian edge enhancement", zs_edge, y_test, num_countries=len(countries))
    else:
        zs = compute_zero_shot_probs(X_test_clip, T, len(countries))
        report("Zero-shot (text prompts + Unknown/Other)", zs, y_test, num_countries=len(countries))

    if args.test_image:
        predict_single_image(
            model,
            processor,
            args.test_image,
            T,
            countries,
            device,
            use_edge=use_edge,
            edge_alpha=args.edge_alpha,
            edge_weight=args.edge_weight,
        )

    # 2) Linear probe: CLIP embeddings + Laplacian edge-energy features -> country labels
    if use_edge:
        X_train = np.hstack([X_train_clip, E_tr])
        X_val = np.hstack([X_val_clip, E_va])
        X_test = np.hstack([X_test_clip, E_te])
    else:
        X_train, X_val, X_test = X_train_clip, X_val_clip, X_test_clip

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
    probe_label = (
        f"Linear probe + Laplacian edge energy (C={best_c})"
        if use_edge
        else f"Linear probe (C={best_c})"
    )
    report(probe_label, clf.predict_proba(Xte), y_test)

    # Save everything needed to reuse this model later (e.g. eval on another dataset)
    joblib.dump(scaler, MODELS_DIR / "scaler.joblib")
    joblib.dump(clf, MODELS_DIR / "linear_probe.joblib")
    with open(MODELS_DIR / "meta.json", "w") as f:
        json.dump(
            {
                "backbone": args.model,
                "countries": countries,
                "best_c": best_c,
                "other_prompts": OTHER_PROMPTS,
                "edge_detection": {
                    "enabled": use_edge,
                    "edge_alpha": args.edge_alpha,
                    "edge_weight": args.edge_weight,
                    "edge_energy_dim": EDGE_ENERGY_DIM if use_edge else 0,
                },
            },
            f,
            indent=2,
        )
    print(f"\nSaved scaler, classifier, and metadata to {MODELS_DIR}")


if __name__ == "__main__":
    main()
