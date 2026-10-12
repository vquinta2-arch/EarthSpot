// OverviewPage.jsx — Page 2: Model Walkthrough & Detailed Overview
//
// This page presents the model's architecture, dataset, training pipeline,
// and performance. Most content is currently a PLACEHOLDER — fill it in
// as the project develops.
//
// React concept: Components can be broken into smaller pieces.
// Here, each walkthrough "step" is rendered from a data array to keep
// the JSX clean and easy to update.

import React, { useState } from 'react'
import './OverviewPage.css'

// ── Walkthrough steps ─────────────────────────────────────────────────────────
// Add or edit these objects to update the timeline on the right side.
const STEPS = [
  {
    id: '01',
    icon: '📸',
    title: 'Data Collection & Partitioning',
    summary: '25,000 street-level images across 55 countries',
    detail: `The dataset comprises 25,000 real-world Street View images across 55 nations, ranging from 73 images (Ghana, Bangladesh) to 2,673 images (Japan). To prevent class imbalance from
  starving rare nations during validation, we apply a two-stage stratified split: an 80/20 train-val/test split followed by an 87.5/12.5 train/validation split (yielding a 70% Train, 10% Val, 20% Held-
  out Test partition).`,
  },
  {
    id: '02',
    icon: '🧹',
    title: 'Preprocessing & Tensor Conversion',
    summary: 'Hugging Face CLIPProcessor pipeline',
    detail: `Images are processed using Hugging Face's CLIPProcessor. Each image is dynamically loaded via Pillow in RGB format, resized, center-cropped to 224 × 224 pixels, and converted to
  floating-point tensors normalized according to the CLIP vision backbone standards.`,
  },
  {
    id: '03',
    icon: '🧠',
    title: 'Model Architecture: StreetCLIP',
    summary: 'geolocal/StreetCLIP froen vision transformer',
    detail: `We utilize geolocal/StreetCLIP, a specialized vision transformer adapted for worldwide Street View geolocation. We freeze the vision backbone (@torch.no_grad()) and extract pooled, L2-
  normalized 512-dimensional visual embeddings. This leverages broad geographic representations without the prohibitive computational cost of full-parameter fine-tuning.`,
  },
  {
    id: '04',
    icon: '⚡',
    title: 'Feature Caching & Linear Probe',
    summary: 'Cached embeddings (.npz) & C-Sweep validation',
    detail: `Vision embeddings are computed in batches of 64 and cached to disk as .npz files. Feature vectors are standardized using Scikit-Learn's StandardScaler. A multi-class Logistic
  Regression probe is trained using balanced class weighting, with a validation grid sweep over regularization parameter C in [0.001, 0.01, 0.1, 1.0] to find the optimal decision boundary.`,
  },
  {
    id: '05',
    icon: '📊',
    title: 'Evaluation: Zero-Shot vs. Linear Probe',
    summary: 'Top-1 and Weighted/Macro F1-Score',
    detail: `Performance is benchmarked in two modes: (1) Zero-shot baseline via cosine similarity against text prompt embeddings ('A street view photo in {country}.'), and (2) Tuned Linear Probe
  evaluated on the held-out test using Top-1 accuracy, and Macro F1-score across all 55 classes.`,
  },
  {
    id: '06',
    icon: '🚀',
    title: 'Deployment',
    summary: 'Joblib serialization and planned REST serving',
    detail: `The fitted StandardScaler (scaler.joblib), trained Logistic Regression classifier (linear_probe.joblib), and ordered country dictionary (meta.json) are exported to disk. This allows
  the backend inference service to load the pre-computed head into memory and execute predictions very fastly for each request.`,
  },
]

// ── Dataset stats ─────────────────────────────────────────────────────────────
const DATASET_STATS = [
  { label: 'Countries',          value: '55'      },
  { label: 'Total Images',       value: '~25,000'   },
  { label: 'Avg. per Country',   value: '~455'  },
  { label: 'Image Resolution',   value: '224×224' },
  { label: 'Embedding Dimension', value: '512-d'      },
  { label: 'Train / Val / Test', value: '70 / 10 / 20%' },
]

// ─────────────────────────────────────────────────────────────────────────────
export default function OverviewPage() {
  // Track which step is "expanded" in the timeline accordion.
  // null means nothing is expanded.
  const [activeStep, setActiveStep] = useState(null)

  const toggleStep = (id) => {
    // If the clicked step is already open, close it; otherwise open it.
    setActiveStep(prev => (prev === id ? null : id))
  }

  return (
    <div className="overview">
      <div className="page-wrapper">

        {/* ── Page header ── */}
        <header className="overview__header">
          <p className="section-label">Technical Deep-Dive</p>
          <h1 className="section-title">Model Overview</h1>
          <div className="divider" />
          <p className="section-body overview__intro">
            This page walks through the full pipeline — from raw data collection
            to the deployed web interface. Click any step to expand its details.
            {/* Here Could have a indentation error */}
          </p>
        </header>

        {/* ── Main layout: timeline + sidebar ── */}
        <div className="overview__layout">

          {/* ── LEFT: vertical timeline ── */}
          <section className="timeline">
            {STEPS.map((step) => {
              const isOpen = activeStep === step.id
              return (
                <article
                  key={step.id}
                  className={`timeline__item glass-card ${isOpen ? 'timeline__item--open' : ''}`}
                  onClick={() => toggleStep(step.id)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={e => e.key === 'Enter' && toggleStep(step.id)}
                  aria-expanded={isOpen}
                >
                  {/* Step header — always visible */}
                  <div className="timeline__header">
                    <div className="timeline__icon-wrap">
                      <span className="timeline__step-num">{step.id}</span>
                    </div>
                    <div className="timeline__text">
                      <div className="timeline__icon-emoji">{step.icon}</div>
                      <div>
                        <h3 className="timeline__title">{step.title}</h3>
                        <p className="timeline__summary">{step.summary}</p>
                      </div>
                    </div>
                    {/* Chevron indicator */}
                    <span className={`timeline__chevron ${isOpen ? 'timeline__chevron--open' : ''}`}>
                      ›
                    </span>
                  </div>

                  {/* Detail panel — shown only when expanded */}
                  {isOpen && (
                    <div className="timeline__detail">
                      <p className="timeline__detail-text section-body">{step.detail}</p>
                    </div>
                  )}
                </article>
              )
            })}
          </section>

          {/* ── RIGHT: sidebar with dataset stats + architecture placeholder ── */}
          <aside className="overview__sidebar">

            {/* Dataset stats card */}
            <div className="glass-card sidebar-card">
              <h3 className="sidebar-card__title">📦 Dataset At a Glance</h3>
              <div className="stat-grid">
                {DATASET_STATS.map(s => (
                  <div key={s.label} className="stat-cell">
                    <span className="stat-cell__value">{s.value}</span>
                    <span className="stat-cell__label">{s.label}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Architecture diagram placeholder */}
            <div className="glass-card sidebar-card">
              <h3 className="sidebar-card__title">🧩 Architecture Diagram</h3>
              <div className="placeholder-diagram">
                <div className="placeholder-diagram__box">Input Image<br/><span>224×224 RGB</span></div>
                <div className="placeholder-diagram__arrow">↓</div>
                <div className="placeholder-diagram__box placeholder-diagram__box--accent">
                  StreetCLIP Backbone<br/><span>Frozen Vision Transformer</span>
                </div>
                <div className="placeholder-diagram__arrow">↓</div>
                <div className="placeholder-diagram__box">Standard Scaler<br/><span>scaler.joblib</span></div>
                <div className="placeholder-diagram__arrow">↓</div>
                <div className="placeholder-diagram__box placeholder-diagram__box--green">
                  Linear Probe Head<br/><span>Logistic Regression</span>
                </div>
                <div className="placeholder-diagram__arrow">↓</div>
                <div className="placeholder-diagram__box">Top-3 Predictions</div>
              </div>
              <p className="sidebar-card__note">
                Two-Stage pipeline: Frozen deep representations + tuned linear probe
              </p>
            </div>

            {/* Performance metrics placeholder */}
            <div className="glass-card sidebar-card">
              <h3 className="sidebar-card__title">🎯 Performance</h3>
              <div className="perf-bars">
                <PerformanceBar label="Top-1 Accuracy" value={88.89} placeholder />
                <PerformanceBar label="Top-5 Accuracy" value={99.09} placeholder />
                <PerformanceBar label="Macro F1-Score" value={83.20} placeholder />
              </div>
            </div>
          </aside>
        </div>
      </div>
    </div>
  )
}

// ── PerformanceBar sub-component ─────────────────────────────────────────────
// A small component for displaying a metric with a progress bar.
// "placeholder" prop shows a greyed-out bar with a "TBD" label.
function PerformanceBar({ label, value, placeholder }) {
  return (
    <div className="perf-bar">
      <div className="perf-bar__header">
        <span className="perf-bar__label">{label}</span>
        <span className="perf-bar__value">
          {placeholder ? 'TBD' : `${(value * 100).toFixed(1)}%`}
        </span>
      </div>
      <div className="perf-bar__track">
        <div
          className="perf-bar__fill"
          style={{
            width: placeholder ? '0%' : `${value * 100}%`,
            background: placeholder ? 'rgba(255,255,255,0.1)' : undefined,
          }}
        />
      </div>
    </div>
  )
}
