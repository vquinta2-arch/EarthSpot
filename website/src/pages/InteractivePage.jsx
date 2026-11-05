// InteractivePage.jsx — Page 3: Interactive Web Interface
//
// This page is the main user-facing tool. It is split into two "windows":
//   • LEFT  — User panel: drag-and-drop image upload
//   • RIGHT — Model panel: top-3 country predictions with flags + confidence
//
// React concepts used here:
//   • useState  — to store the uploaded image, predictions, and loading state
//   • useRef    — to programmatically trigger the file <input>
//   • useEffect — (commented, for future API call integration)
//   • Event handling — drag-and-drop + click-to-upload

import React, { useState, useRef, useCallback } from 'react'
import './InteractivePage.css'

// ── Country data (same flags as HomePage, kept local for self-containment) ──
const COUNTRY_FLAGS = {
  Argentina: '🇦🇷', Australia: '🇦🇺', Austria: '🇦🇹', Bangladesh: '🇧🇩',
  Belgium: '🇧🇪', Bolivia: '🇧🇴', Botswana: '🇧🇼', Brazil: '🇧🇷',
  Bulgaria: '🇧🇬', Cambodia: '🇰🇭', Canada: '🇨🇦', Chile: '🇨🇱',
  Colombia: '🇨🇴', Croatia: '🇭🇷', Czechia: '🇨🇿', Denmark: '🇩🇰',
  Finland: '🇫🇮', France: '🇫🇷', Germany: '🇩🇪', Ghana: '🇬🇭',
  Greece: '🇬🇷', Hungary: '🇭🇺', India: '🇮🇳', Indonesia: '🇮🇩',
  Ireland: '🇮🇪', Israel: '🇮🇱', Italy: '🇮🇹', Japan: '🇯🇵',
  Kenya: '🇰🇪', Latvia: '🇱🇻', Lithuania: '🇱🇹', Malaysia: '🇲🇾',
  Mexico: '🇲🇽', Netherlands: '🇳🇱', 'New Zealand': '🇳🇿', Nigeria: '🇳🇬',
  Norway: '🇳🇴', Peru: '🇵🇪', Philippines: '🇵🇭', Poland: '🇵🇱',
  Portugal: '🇵🇹', Romania: '🇷🇴', Russia: '🇷🇺', Singapore: '🇸🇬',
  Slovakia: '🇸🇰', 'South Africa': '🇿🇦', 'South Korea': '🇰🇷',
  Spain: '🇪🇸', Sweden: '🇸🇪', Switzerland: '🇨🇭', Taiwan: '🇹🇼',
  Thailand: '🇹🇭', Turkey: '🇹🇷', Ukraine: '🇺🇦', 'United Kingdom': '🇬🇧',
}

// All countries for the bottom legend strip
const ALL_COUNTRIES = Object.keys(COUNTRY_FLAGS)

// Confidence bar colours for rank 1 / 2 / 3
const RANK_COLORS = ['#3ddc84', '#4fc3f7', '#a78bfa']

// Backend endpoint. Relative on purpose: in production nginx forwards /api/ to
// the FastAPI server; in development the dev-server proxy does (see README).
const API_URL = '/api/predict'
const MAX_UPLOAD_BYTES = 10 * 1024 * 1024 // server rejects anything larger

// The model's country names may differ slightly in spelling/underscores from the
// names used for flags above (e.g. "United_Kingdom"). Match on letters only so the
// flag and display name always line up.
const normalize = (s) => s.toLowerCase().replace(/[^a-z]/g, '')
const CANONICAL = Object.fromEntries(ALL_COUNTRIES.map(c => [normalize(c), c]))
const canonicalName = (name) => CANONICAL[normalize(name)] ?? name

// ─────────────────────────────────────────────────────────────────────────────
export default function InteractivePage() {
  // ── State ──────────────────────────────────────────────────────────────────
  const [imageFile, setImageFile]       = useState(null)   // raw File object
  const [imageURL, setImageURL]         = useState(null)   // object URL for preview
  const [isDragging, setIsDragging]     = useState(false)  // drag-over highlight
  const [isAnalyzing, setIsAnalyzing]   = useState(false)  // loading spinner
  const [predictions, setPredictions]   = useState(null)   // array of {country, confidence}
  const [error, setError]               = useState(null)   // error message string

  // useRef gives us a handle to the hidden <input type="file"> element
  const fileInputRef = useRef(null)

  // ── File handling ──────────────────────────────────────────────────────────
  // useCallback memoises the function so it isn't re-created on every render
  const processFile = useCallback((file) => {
    if (!file || !file.type.startsWith('image/')) {
      setError('Please upload a valid image file (JPEG, PNG, WEBP …).')
      return
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setError('That image is larger than 10 MB. Please choose a smaller one.')
      return
    }

    // Revoke any previous object URL to free memory
    if (imageURL) URL.revokeObjectURL(imageURL)

    setError(null)
    setPredictions(null)
    setImageFile(file)
    setImageURL(URL.createObjectURL(file)) // create a temporary local URL for preview
  }, [imageURL])

  // ── Drag & drop handlers ───────────────────────────────────────────────────
  const handleDragOver  = (e) => { e.preventDefault(); setIsDragging(true)  }
  const handleDragLeave = ()  => setIsDragging(false)
  const handleDrop      = (e) => {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files?.[0]
    if (file) processFile(file)
  }

  // ── Click-to-upload ────────────────────────────────────────────────────────
  const handleFileChange = (e) => {
    const file = e.target.files?.[0]
    if (file) processFile(file)
    // Reset the input value so the same file can be re-selected after clearing
    e.target.value = ''
  }

  // ── Reset / clear ──────────────────────────────────────────────────────────
  const handleClear = () => {
    if (imageURL) URL.revokeObjectURL(imageURL) // free memory
    setImageFile(null)
    setImageURL(null)
    setPredictions(null)
    setError(null)
    setIsAnalyzing(false)
  }

  // ── Analyse (send to model) ────────────────────────────────────────────────
  // Sends the image to the FastAPI backend as multipart form data (field "file").
  // The API returns { predictions: [{ country, probability }, ...] } (top 5, best
  // first); we keep the top 3 and rename probability -> confidence for the UI.
  const handleAnalyze = async () => {
    if (!imageFile) return
    setIsAnalyzing(true)
    setPredictions(null)
    setError(null)

    try {
      const formData = new FormData()
      formData.append('file', imageFile)

      let res
      try {
        res = await fetch(API_URL, { method: 'POST', body: formData })
      } catch {
        throw new Error('Failed to contact the model API. Make sure the backend is running.')
      }

      if (!res.ok) {
        // FastAPI errors look like { detail: "..." }
        const body = await res.json().catch(() => ({}))
        throw new Error(
          typeof body.detail === 'string' ? body.detail : `The model API returned an error (${res.status}).`
        )
      }

      const data = await res.json()
      setPredictions(
        data.predictions.slice(0, 3).map(p => ({
          country: canonicalName(p.country),
          confidence: p.probability,
        }))
      )
    } catch (err) {
      setError(err.message)
    } finally {
      setIsAnalyzing(false)
    }
  }

  // ─────────────────────────────────────────────────────────────────────────
  return (
    <div className="interact">
      <div className="page-wrapper">

        {/* ── Page header ── */}
        <header className="interact__header">
          <h1 className="section-title">Try EarthSpot</h1>
          <div className="divider" />
          <p className="section-body">
            Upload a street-level photo the model will return its top&nbsp;3
            country guesses. The image is never stored on our servers.
          </p>
        </header>

        {/* ════════════════════════════════════════════
            TWO-WINDOW LAYOUT
        ════════════════════════════════════════════ */}
        <div className="windows-layout">

          {/* ── WINDOW 1: User upload panel ── */}
          <section className="window glass-card">
            {/* Window chrome (macOS-style traffic lights) */}
            <div className="window__chrome">
              <span className="window__dot window__dot--red"   />
              <span className="window__dot window__dot--yellow"/>
              <span className="window__dot window__dot--green" />
              <span className="window__chrome-title">Your Image</span>
            </div>

            <div className="window__body">
              {/* ── Drop zone ── */}
              <div
                className={`dropzone ${isDragging ? 'dropzone--active' : ''} ${imageURL ? 'dropzone--has-image' : ''}`}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                onClick={() => !imageURL && fileInputRef.current?.click()}
                role="button"
                tabIndex={0}
                onKeyDown={e => e.key === 'Enter' && !imageURL && fileInputRef.current?.click()}
                aria-label="Upload image area"
              >
                {imageURL ? (
                  /* Show preview when image is loaded */
                  <img
                    src={imageURL}
                    alt="Uploaded preview"
                    className="dropzone__preview"
                  />
                ) : (
                  /* Empty state */
                  <div className="dropzone__placeholder">
                    <span className="dropzone__icon">📁</span>
                    <p className="dropzone__hint">
                      Drag & drop an image here<br />
                      <span>or click to browse</span>
                    </p>
                    <p className="dropzone__formats">JPEG · PNG · WEBP</p>
                  </div>
                )}
              </div>

              {/* Hidden file input — triggered by dropzone click */}
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                className="visually-hidden"
                onChange={handleFileChange}
                aria-hidden="true"
              />

              {/* Error message */}
              {error && <p className="interact__error">{error}</p>}

              {/* Action buttons */}
              <div className="upload-actions">
                {imageURL && (
                  <button className="btn-ghost" onClick={handleClear}>
                    🗑 Clear
                  </button>
                )}
                <button
                  className="btn-primary"
                  onClick={handleAnalyze}
                  disabled={!imageURL || isAnalyzing}
                >
                  {isAnalyzing ? '⏳ Analysing…' : '🔍 Analyse Image'}
                </button>
              </div>

              {/* Privacy note */}
              <p className="privacy-note">
                🔒 Images are processed in memory only and deleted immediately after inference.
              </p>
            </div>
          </section>

          {/* ── WINDOW 2: Model result panel ── */}
          <section className="window glass-card">
            <div className="window__chrome">
              <span className="window__dot window__dot--red"   />
              <span className="window__dot window__dot--yellow"/>
              <span className="window__dot window__dot--green" />
              <span className="window__chrome-title">Model Predictions</span>
            </div>

            <div className="window__body">
              {/* ── Idle state ── */}
              {!isAnalyzing && !predictions && (
                <div className="results-idle">
                  <span className="results-idle__icon">🌍</span>
                  <p>Upload an image and press <strong>Analyse Image</strong> to see predictions.</p>
                </div>
              )}

              {/* ── Loading spinner ── */}
              {isAnalyzing && (
                <div className="results-loading">
                  <div className="spinner" />
                  <p>The model is thinking…</p>
                </div>
              )}

              {/* ── Prediction cards ── */}
              {predictions && (
                <div className="predictions">
                  <p className="predictions__subtitle">Top 3 predictions</p>

                  {predictions.map((pred, idx) => (
                    <div key={pred.country} className="pred-card glass-card">
                      {/* Rank badge */}
                      <div
                        className="pred-card__rank"
                        style={{ background: RANK_COLORS[idx] + '22', borderColor: RANK_COLORS[idx] + '66', color: RANK_COLORS[idx] }}
                      >
                        #{idx + 1}
                      </div>

                      {/* Flag */}
                      <span className="pred-card__flag">
                        {COUNTRY_FLAGS[pred.country] ?? '🏳'}
                      </span>

                      {/* Country name + bar */}
                      <div className="pred-card__info">
                        <span className="pred-card__name">{pred.country}</span>
                        <div className="pred-card__bar-track">
                          <div
                            className="pred-card__bar-fill"
                            style={{
                              width: `${pred.confidence * 100}%`,
                              background: RANK_COLORS[idx],
                            }}
                          />
                        </div>
                      </div>

                      {/* Confidence % */}
                      <span className="pred-card__pct" style={{ color: RANK_COLORS[idx] }}>
                        {(pred.confidence * 100).toFixed(1)}%
                      </span>
                    </div>
                  ))}

                  {/* Analyse another image */}
                  <button
                    className="btn-ghost"
                    style={{ marginTop: '16px', width: '100%' }}
                    onClick={handleClear}
                  >
                    ↩ Try another image
                  </button>
                </div>
              )}
            </div>
          </section>
        </div>

        {/* ════════════════════════════════════════════
            FLAGS LEGEND STRIP — all 55 countries
        ════════════════════════════════════════════ */}
        <section className="flags-legend glass-card">
          <p className="flags-legend__title">
            🗺 Countries the model can identify ({ALL_COUNTRIES.length} total)
          </p>
          <div className="flags-legend__grid">
            {ALL_COUNTRIES.map(country => (
              <div key={country} className="flags-legend__item" title={country}>
                <span className="flags-legend__flag">{COUNTRY_FLAGS[country]}</span>
                <span className="flags-legend__name">{country}</span>
              </div>
            ))}
          </div>
        </section>

      </div>
    </div>
  )
}
