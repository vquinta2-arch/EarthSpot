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
    title: 'Data Collection',
    summary: 'Street-level imagery across 55 countries',
    detail: `[PLACEHOLDER] Describe where and how the dataset was gathered.
    E.g.: Images were sourced from publicly available street-level platforms
    and filtered to include only outdoor, ground-level views. Each image is
    labelled with its country of origin. The final dataset contains
    approximately 150,000 images (~2,700 per country on average).`,
  },
  {
    id: '02',
    icon: '🧹',
    title: 'Preprocessing',
    summary: 'Cleaning, resizing, and augmenting images',
    detail: `[PLACEHOLDER] Detail your preprocessing pipeline.
    E.g.: Images are resized to 224 × 224 pixels and normalised using
    ImageNet mean/std. Augmentation techniques such as random horizontal
    flip, colour jitter, and random crop are applied during training to
    improve generalisation.`,
  },
  {
    id: '03',
    icon: '🧠',
    title: 'Model Architecture',
    summary: 'Deep learning backbone + classifier head',
    detail: `[PLACEHOLDER] Explain your model architecture.
    E.g.: The model uses a [ResNet-50 / EfficientNet / ViT] backbone
    pre-trained on ImageNet. The final fully-connected layer is replaced
    with a custom classification head outputting logits for 55 classes.
    The architecture totals approximately X million parameters.`,
  },
  {
    id: '04',
    icon: '⚡',
    title: 'Training',
    summary: 'Optimiser, loss, schedule, and hardware',
    detail: `[PLACEHOLDER] Describe the training setup.
    E.g.: The model is trained for [N] epochs using [Adam / SGD] with an
    initial learning rate of [LR] and a cosine annealing schedule.
    Cross-entropy loss is used. Training was performed on [hardware] and
    took approximately [X] hours.`,
  },
  {
    id: '05',
    icon: '📊',
    title: 'Evaluation',
    summary: 'Accuracy, Top-3 accuracy, confusion matrix',
    detail: `[PLACEHOLDER] Share your evaluation results.
    E.g.: The model achieves Top-1 accuracy of X% and Top-3 accuracy of
    Y% on the held-out test set. A per-country breakdown and confusion
    matrix are available in the full report.`,
  },
  {
    id: '06',
    icon: '🚀',
    title: 'Deployment',
    summary: 'Backend API + this web interface',
    detail: `[PLACEHOLDER] Describe how the model is served.
    E.g.: The trained model is exported to [TorchScript / ONNX] and
    served via a [FastAPI / Flask] REST endpoint. The React frontend
    on this site sends the uploaded image to the API and displays the
    returned predictions in real time.`,
  },
]

// ── Dataset stats ─────────────────────────────────────────────────────────────
const DATASET_STATS = [
  { label: 'Countries',          value: '55'      },
  { label: 'Total Images',       value: '~150K'   },
  { label: 'Avg. per Country',   value: '~2,700'  },
  { label: 'Image Resolution',   value: '224×224' },
  { label: 'Classes',            value: '55'      },
  { label: 'Train / Val / Test', value: '70/15/15%' },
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
            <br />
            <em style={{ opacity: 0.55, fontSize: '0.85rem' }}>
              [Most content below is a placeholder — update as the project evolves.]
            </em>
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
                <div className="placeholder-diagram__box">Input Image<br/><span>224×224</span></div>
                <div className="placeholder-diagram__arrow">↓</div>
                <div className="placeholder-diagram__box placeholder-diagram__box--accent">
                  Backbone<br/><span>[PLACEHOLDER]</span>
                </div>
                <div className="placeholder-diagram__arrow">↓</div>
                <div className="placeholder-diagram__box">Feature Vector<br/><span>N-dim</span></div>
                <div className="placeholder-diagram__arrow">↓</div>
                <div className="placeholder-diagram__box placeholder-diagram__box--green">
                  Classifier Head<br/><span>55 classes</span>
                </div>
                <div className="placeholder-diagram__arrow">↓</div>
                <div className="placeholder-diagram__box">Top-3 Predictions</div>
              </div>
              <p className="sidebar-card__note">
                [Replace with an actual architecture diagram or image when ready.]
              </p>
            </div>

            {/* Performance metrics placeholder */}
            <div className="glass-card sidebar-card">
              <h3 className="sidebar-card__title">🎯 Performance</h3>
              <div className="perf-bars">
                <PerformanceBar label="Top-1 Accuracy" value={0} placeholder />
                <PerformanceBar label="Top-3 Accuracy" value={0} placeholder />
                <PerformanceBar label="Macro F1-Score" value={0} placeholder />
              </div>
              <p className="sidebar-card__note">
                [Update once model evaluation is complete.]
              </p>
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
