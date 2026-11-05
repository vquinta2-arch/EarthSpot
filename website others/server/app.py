"""
EarthSpot inference API.

    uvicorn app:app --host 127.0.0.1 --port 8000     (one worker only)

POST /predict   multipart form field "file" (an image)
GET  /health
"""
import io
import json
import os
import threading
from pathlib import Path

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
COUNTRIES = [c.replace("_", " ") for c in META["countries"]]
NUM_COUNTRIES = len(COUNTRIES)

SCALER = joblib.load(MODELS_DIR / "scaler.joblib")
CLF = joblib.load(MODELS_DIR / "linear_probe.joblib")
PROCESSOR = CLIPImageProcessor.from_pretrained(MODELS_DIR / "StreetCLIP")
MODEL = CLIPVisionModelWithProjection.from_pretrained(MODELS_DIR / "StreetCLIP").eval()

# Zero-shot text embeddings: 55 country prompts + 10 OTHER_PROMPTS
# Shape: (65, 768). First 55 rows = countries, last 10 rows = non-street-view.
TEXT_EMB = np.load(MODELS_DIR / "text_embeddings.npy")

LOCK = threading.Lock()  # one inference at a time keeps RAM predictable

app = FastAPI(title="EarthSpot")

origins = [o for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["POST"], allow_headers=["*"])


def zero_shot_gate(image_embedding):
    """
    Stage 1: Compare image against all 65 text prompts (55 countries + 10 other).
    Returns (is_street_view, other_probability).
    """
    logits = 100.0 * image_embedding @ TEXT_EMB.T
    probs = np.exp(logits - logits.max(axis=1, keepdims=True))
    probs /= probs.sum(axis=1, keepdims=True)
    probs = probs[0]

    country_total = probs[:NUM_COUNTRIES].sum()
    other_total = probs[NUM_COUNTRIES:].sum()

    return country_total > other_total, float(other_total)


@app.get("/health")
def health():
    return {"status": "ok", "countries": NUM_COUNTRIES}


@app.post("/predict")
def predict(file: UploadFile = File(...)):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Image too large (max 10 MB).")
    try:
        img = Image.open(io.BytesIO(data)).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(400, "Could not read that file as an image.")

    px = PROCESSOR(images=img, return_tensors="pt")["pixel_values"]
    with LOCK, torch.inference_mode():
        emb = MODEL.visual_projection(MODEL.vision_model(pixel_values=px).pooler_output)
        emb = emb / emb.norm(dim=-1, keepdim=True)
    emb_np = emb.numpy()

    # Stage 1: Zero-shot CLIP gate — does the image look like a street view at all?
    is_street, other_prob = zero_shot_gate(emb_np)

    if not is_street:
        return {
            "predictions": [
                {
                    "country": "Unknown / Other",
                    "probability": round(other_prob, 4),
                }
            ]
        }

    # Stage 2: Linear probe — which country is it?
    probs = CLF.predict_proba(SCALER.transform(emb_np))[0]
    order = np.argsort(-probs)[:TOP_K]
    return {
        "predictions": [
            {"country": COUNTRIES[int(CLF.classes_[i])], "probability": float(probs[i])}
            for i in order
        ]
    }
