"""
Shared project paths for EarthSpot. Every script imports this FIRST so all
locations are relative to the EarthSpot folder, wherever Python is launched from.

Layout:
    EarthSpot/
        earthspot_paths.py
        earthSpot_streetclip.py
        earthSpot_eval_moondream.py
        earthSpot.py / earthSpot_pure_ml.py      (baselines)
        Models/                                  scaler, classifier, meta.json
        Data/
            geoguessr_pure_images/               your country folders
            huggingface/                         HF cache (moondream dataset, StreetCLIP weights)
            embeddings/                          cached image embeddings (.npz)
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODELS_DIR = ROOT / "Models"
DATA_DIR = ROOT / "Data"
DATASET_DIR = DATA_DIR / "geoguessr_pure_images"
HF_DIR = DATA_DIR / "huggingface"
EMBED_DIR = DATA_DIR / "embeddings"

for _d in (MODELS_DIR, DATA_DIR, HF_DIR, EMBED_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Point the Hugging Face cache at Data/huggingface. This must happen before
# `transformers` or `datasets` are imported, which is why scripts import this
# module first. Datasets land in HF_HOME/datasets and model weights in HF_HOME/hub.
os.environ["HF_HOME"] = str(HF_DIR)
