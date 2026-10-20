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
    COUNTRIES = [c.replace("_", " ") for c in json.load(f)["countries"]]
SCALER = joblib.load(MODELS_DIR / "scaler.joblib")
CLF = joblib.load(MODELS_DIR / "linear_probe.joblib")
PROCESSOR = CLIPImageProcessor.from_pretrained(MODELS_DIR / "StreetCLIP")
MODEL = CLIPVisionModelWithProjection.from_pretrained(MODELS_DIR / "StreetCLIP").eval()
LOCK = threading.Lock()  # one inference at a time keeps RAM predictable

app = FastAPI(title="EarthSpot")

origins = [o for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o]
if origins:  # only needed if the React app is served from a different origin than the API
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["POST"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"status": "ok", "countries": len(COUNTRIES)}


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
    # Same path as training: vision encoder -> projection -> L2 normalize
    with LOCK, torch.inference_mode():
        emb = MODEL.visual_projection(MODEL.vision_model(pixel_values=px).pooler_output)
        emb = emb / emb.norm(dim=-1, keepdim=True)
    probs = CLF.predict_proba(SCALER.transform(emb.numpy()))[0]

    order = np.argsort(-probs)[:TOP_K]
    return {
        "predictions": [
            {"country": COUNTRIES[int(CLF.classes_[i])], "probability": float(probs[i])} for i in order
        ]
    }
