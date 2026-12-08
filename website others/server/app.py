"""
EarthSpot inference API.

    uvicorn app:app --host 127.0.0.1 --port 8000     (one worker only)

POST /predict   multipart form field "file" (an image)
GET  /health

Edge preprocessing below mirrors earthSpot_streetclip.py. If you change it there,
change it here too.
"""
import io
import json
import os
import threading
from pathlib import Path

import cv2
import joblib
import numpy as np
import torch
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, UnidentifiedImageError
from transformers import CLIPImageProcessor, CLIPVisionModelWithProjection

BASE = Path(__file__).resolve().parent
MODELS_DIR = Path(os.environ.get("EARTHSPOT_MODELS", BASE / "Models"))
MAX_BYTES = 10 * 1024 * 1024
TOP_K = 5

torch.set_num_threads(os.cpu_count() or 1)
Image.MAX_IMAGE_PIXELS = 50_000_000  # reject decompression bombs

with open(MODELS_DIR / "meta.json") as f:
    META = json.load(f)
# Classifier labels (may include an "Unknown" class)
COUNTRIES = [c.replace("_", " ") for c in META["countries"]]
EDGE = META.get("edge_detection", {"enabled": False})

SCALER = joblib.load(MODELS_DIR / "scaler.joblib")
CLF = joblib.load(MODELS_DIR / "linear_probe.joblib")
PROCESSOR = CLIPImageProcessor.from_pretrained(MODELS_DIR / "StreetCLIP")
MODEL = CLIPVisionModelWithProjection.from_pretrained(MODELS_DIR / "StreetCLIP").eval()

# Zero-shot text embeddings: country prompts first, then the non-street-view prompts
TEXT_EMB = np.load(MODELS_DIR / "text_embeddings.npy")
NUM_TEXT_COUNTRIES = len(TEXT_EMB) - len(META["other_prompts"])

# Fail at startup, with a clear message, if the model files don't match
expected = MODEL.config.projection_dim + (EDGE["edge_energy_dim"] if EDGE["enabled"] else 0)
if SCALER.n_features_in_ != expected:
    raise RuntimeError(f"Scaler expects {SCALER.n_features_in_} features, app builds {expected}.")

LAPLACIAN_KERNEL = np.array([[1, 1, 1], [1, -8, 1], [1, 1, 1]], dtype=np.float32) / 8.0
EDGE_SCORE_REF = 0.03

LOCK = threading.Lock()  # one inference at a time keeps RAM predictable

app = FastAPI(title="EarthSpot")

origins = [o for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["POST"], allow_headers=["*"])


def resize_shortest_edge(rgb, target):
    h, w = rgb.shape[:2]
    if min(h, w) == target:
        return rgb
    scale = target / float(min(h, w))
    new_w = max(target, int(round(w * scale)))
    new_h = max(target, int(round(h * scale)))
    interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR
    return cv2.resize(rgb, (new_w, new_h), interpolation=interp)


def edge_energy_features(gray_lap):
    """24-dim Laplacian edge-energy descriptor."""
    mag = np.abs(gray_lap)
    energy = gray_lap * gray_lap
    mean_energy = float(energy.mean())
    mean_mag = float(mag.mean())
    stats = [
        mean_energy,
        float(energy.std()),
        mean_mag,
        float(np.percentile(mag, 90)),
        float(np.percentile(mag, 99)),
        float(np.mean(mag > (mean_mag + float(mag.std())))),
    ]

    h, w = energy.shape
    grid = [
        float(energy[(r * h) // 4 : ((r + 1) * h) // 4, (c * w) // 4 : ((c + 1) * w) // 4].mean())
        / (mean_energy + 1e-8)
        for r in range(4)
        for c in range(4)
    ]

    upper = float(energy[: h // 2].mean())
    lower = float(energy[h // 2 :].mean())
    upper_lower = (upper - lower) / (upper + lower + 1e-8)

    r0, r1, c0, c1 = h // 4, (3 * h) // 4, w // 4, (3 * w) // 4
    center = energy[r0:r1, c0:c1]
    center_e = float(center.mean())
    border_area = max(1, h * w - (r1 - r0) * (c1 - c0))
    border_e = max(0.0, float(energy.sum()) - float(center.sum())) / border_area
    center_border = (center_e - border_e) / (center_e + border_e + 1e-8)

    return np.array(stats + grid + [upper_lower, center_border], dtype=np.float32)


def laplacian_edges(img, target, alpha):
    """Returns (edge-sharpened PIL image, 24-dim edge features)."""
    rgb = resize_shortest_edge(np.asarray(img, dtype=np.uint8), target)
    rgb_f = rgb.astype(np.float32) / 255.0
    smooth = cv2.GaussianBlur(rgb_f, (3, 3), 0.8)
    lap = cv2.filter2D(smooth, cv2.CV_32F, LAPLACIAN_KERNEL)

    sharp = np.clip(rgb_f - alpha * lap, 0.0, 1.0)
    sharp_img = Image.fromarray((sharp * 255.0).round().astype(np.uint8))

    h, w = lap.shape[:2]
    top, left = max(0, (h - target) // 2), max(0, (w - target) // 2)
    crop = lap[top : top + target, left : left + target]
    gray = crop @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    return sharp_img, edge_energy_features(gray)


def fuse(emb_rgb, emb_sharp, edge_np, edge_weight):
    if edge_weight <= 0.0:
        return emb_rgb
    mean_mag = edge_np[:, 2]
    scores = (mean_mag / (mean_mag + EDGE_SCORE_REF))[:, None]
    w = np.clip(edge_weight * (0.2 + 0.8 * scores), 0.0, 1.0).astype(np.float32)
    fused = (1.0 - w) * emb_rgb + w * emb_sharp
    return fused / np.maximum(np.linalg.norm(fused, axis=-1, keepdims=True), 1e-8)


def encode(img):
    px = PROCESSOR(images=img, return_tensors="pt")["pixel_values"]
    emb = MODEL(pixel_values=px).image_embeds
    return (emb / emb.norm(dim=-1, keepdim=True)).numpy()


def zero_shot_gate(image_embedding):
    """
    Stage 1: Compare image against all text prompts (countries + other).
    Returns (is_street_view, other_probability).
    """
    logits = 100.0 * image_embedding @ TEXT_EMB.T
    probs = np.exp(logits - logits.max(axis=1, keepdims=True))
    probs /= probs.sum(axis=1, keepdims=True)
    probs = probs[0]

    country_total = probs[:NUM_TEXT_COUNTRIES].sum()
    other_total = probs[NUM_TEXT_COUNTRIES:].sum()

    return country_total > other_total, float(other_total)


@app.get("/health")
def health():
    return {"status": "ok", "countries": len(COUNTRIES), "edge_detection": EDGE["enabled"]}


@app.post("/predict")
def predict(file: UploadFile = File(...)):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Image too large (max 10 MB).")
    try:
        img = Image.open(io.BytesIO(data)).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(400, "Could not read that file as an image.")

    with LOCK, torch.inference_mode():
        emb = encode(img)
        features = emb
        if EDGE["enabled"]:
            sharp, edge_vec = laplacian_edges(img, PROCESSOR.size["shortest_edge"], EDGE["edge_alpha"])
            edge_np = edge_vec[None, :]
            emb = fuse(emb, encode(sharp), edge_np, EDGE["edge_weight"])
            features = np.hstack([emb, edge_np])

    # Stage 1: Zero-shot CLIP gate — does the image look like a street view at all?
    is_street, other_prob = zero_shot_gate(emb)
    if not is_street:
        return {"predictions": [{"country": "Unknown / Other", "probability": round(other_prob, 4)}]}

    # Stage 2: Linear probe — which country is it?
    probs = CLF.predict_proba(SCALER.transform(features))[0]
    order = np.argsort(-probs)[:TOP_K]
    return {
        "predictions": [
            {"country": COUNTRIES[int(CLF.classes_[i])], "probability": float(probs[i])}
            for i in order
        ]
    }
