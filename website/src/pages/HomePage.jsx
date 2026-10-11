// HomePage.jsx — Page 1: General Information (What / How / Who)
//
// React concept: This is a "functional component" — just a JavaScript
// function that returns JSX (looks like HTML, but it's actually React).
// JSX gets compiled into JavaScript that builds the real DOM.

import React from 'react'
import { Link } from 'react-router-dom'
import './HomePage.css'

// ── Country data ──────────────────────────────────────────────────────────────
// All 55 countries the model was trained on, with their emoji flags.
// Emoji flags are built from ISO 3166-1 alpha-2 country codes using
// Unicode "regional indicator" characters — no images needed!
const COUNTRIES = [
  { name: 'Argentina',      flag: '🇦🇷', region: 'South America' },
  { name: 'Australia',      flag: '🇦🇺', region: 'Oceania'       },
  { name: 'Austria',        flag: '🇦🇹', region: 'Europe'        },
  { name: 'Bangladesh',     flag: '🇧🇩', region: 'Asia'          },
  { name: 'Belgium',        flag: '🇧🇪', region: 'Europe'        },
  { name: 'Bolivia',        flag: '🇧🇴', region: 'South America' },
  { name: 'Botswana',       flag: '🇧🇼', region: 'Africa'        },
  { name: 'Brazil',         flag: '🇧🇷', region: 'South America' },
  { name: 'Bulgaria',       flag: '🇧🇬', region: 'Europe'        },
  { name: 'Cambodia',       flag: '🇰🇭', region: 'Asia'          },
  { name: 'Canada',         flag: '🇨🇦', region: 'North America' },
  { name: 'Chile',          flag: '🇨🇱', region: 'South America' },
  { name: 'Colombia',       flag: '🇨🇴', region: 'South America' },
  { name: 'Croatia',        flag: '🇭🇷', region: 'Europe'        },
  { name: 'Czechia',        flag: '🇨🇿', region: 'Europe'        },
  { name: 'Denmark',        flag: '🇩🇰', region: 'Europe'        },
  { name: 'Finland',        flag: '🇫🇮', region: 'Europe'        },
  { name: 'France',         flag: '🇫🇷', region: 'Europe'        },
  { name: 'Germany',        flag: '🇩🇪', region: 'Europe'        },
  { name: 'Ghana',          flag: '🇬🇭', region: 'Africa'        },
  { name: 'Greece',         flag: '🇬🇷', region: 'Europe'        },
  { name: 'Hungary',        flag: '🇭🇺', region: 'Europe'        },
  { name: 'India',          flag: '🇮🇳', region: 'Asia'          },
  { name: 'Indonesia',      flag: '🇮🇩', region: 'Asia'          },
  { name: 'Ireland',        flag: '🇮🇪', region: 'Europe'        },
  { name: 'Israel',         flag: '🇮🇱', region: 'Middle East'   },
  { name: 'Italy',          flag: '🇮🇹', region: 'Europe'        },
  { name: 'Japan',          flag: '🇯🇵', region: 'Asia'          },
  { name: 'Kenya',          flag: '🇰🇪', region: 'Africa'        },
  { name: 'Latvia',         flag: '🇱🇻', region: 'Europe'        },
  { name: 'Lithuania',      flag: '🇱🇹', region: 'Europe'        },
  { name: 'Malaysia',       flag: '🇲🇾', region: 'Asia'          },
  { name: 'Mexico',         flag: '🇲🇽', region: 'North America' },
  { name: 'Netherlands',    flag: '🇳🇱', region: 'Europe'        },
  { name: 'New Zealand',    flag: '🇳🇿', region: 'Oceania'       },
  { name: 'Nigeria',        flag: '🇳🇬', region: 'Africa'        },
  { name: 'Norway',         flag: '🇳🇴', region: 'Europe'        },
  { name: 'Peru',           flag: '🇵🇪', region: 'South America' },
  { name: 'Philippines',    flag: '🇵🇭', region: 'Asia'          },
  { name: 'Poland',         flag: '🇵🇱', region: 'Europe'        },
  { name: 'Portugal',       flag: '🇵🇹', region: 'Europe'        },
  { name: 'Romania',        flag: '🇷🇴', region: 'Europe'        },
  { name: 'Russia',         flag: '🇷🇺', region: 'Europe/Asia'   },
  { name: 'Singapore',      flag: '🇸🇬', region: 'Asia'          },
  { name: 'Slovakia',       flag: '🇸🇰', region: 'Europe'        },
  { name: 'South Africa',   flag: '🇿🇦', region: 'Africa'        },
  { name: 'South Korea',    flag: '🇰🇷', region: 'Asia'          },
  { name: 'Spain',          flag: '🇪🇸', region: 'Europe'        },
  { name: 'Sweden',         flag: '🇸🇪', region: 'Europe'        },
  { name: 'Switzerland',    flag: '🇨🇭', region: 'Europe'        },
  { name: 'Taiwan',         flag: '🇹🇼', region: 'Asia'          },
  { name: 'Thailand',       flag: '🇹🇭', region: 'Asia'          },
  { name: 'Turkey',         flag: '🇹🇷', region: 'Europe/Asia'   },
  { name: 'Ukraine',        flag: '🇺🇦', region: 'Europe'        },
  { name: 'United Kingdom', flag: '🇬🇧', region: 'Europe'        },
]

// Group countries by region for the legend
const REGIONS = [...new Set(COUNTRIES.map(c => c.region))]

// ── Region colour mapping for the legend badges
const REGION_COLORS = {
  'Europe':        '#4a90d9',
  'Asia':          '#e8a838',
  'Africa':        '#d44f3a',
  'South America': '#3ddc84',
  'North America': '#8e6de8',
  'Oceania':       '#4fc3f7',
  'Middle East':   '#f0a500',
  'Europe/Asia':   '#a78bfa',
}

// ── Stat chips shown in the hero
const STATS = [
  { value: '55',    label: 'Countries' },
  { value: '~150K', label: 'Images'   },
  { value: 'Top-3', label: 'Guesses'  },
]

// ── "What / How / Who" info cards
const INFO_CARDS = [
  {
    icon: '🔍',
    heading: 'What is EarthSpot?',
    body: `[PLACEHOLDER — Describe your project here. E.g.: EarthSpot is a
    deep-learning model trained to identify the country depicted in a
    street-level photograph. Upload any image and the model returns its
    top three country predictions along with confidence scores.]`,
  },
  {
    icon: '⚙️',
    heading: 'How does it work?',
    body: `[PLACEHOLDER — Briefly explain the technical pipeline. E.g.: The
    model extracts visual features from the image using a convolutional
    neural network backbone, then classifies those features into one of
    55 country classes. Visit the Model Overview page for a deep-dive
    into the architecture and training process.]`,
  },
  {
    icon: '👤',
    heading: 'Who built it?',
    body: `[PLACEHOLDER — Add your team / individual info here. E.g.: EarthSpot
    AI was built by [Your Name] as part of the Senior Capstone Project at
    [Your University], advised by [Professor Name]. The dataset was
    assembled from publicly available street-level imagery.]`,
  },
]

// ─────────────────────────────────────────────────────────────────────────────
export default function HomePage() {
  // useState lets a component "remember" a value between renders.
  // Here we track which region the user has selected in the filter.
  const [activeRegion, setActiveRegion] = React.useState('All')

  // Filter the country list based on the selected region
  const visibleCountries =
    activeRegion === 'All'
      ? COUNTRIES
      : COUNTRIES.filter(c => c.region === activeRegion)

  return (
    <div className="home">
      {/* ════════════════════════════════════════════
          HERO SECTION
      ════════════════════════════════════════════ */}
      <section className="hero">
        <div className="hero__inner">
          <p className="section-label">Senior Project · AI / Computer Vision</p>
          <h1 className="hero__headline">
            Can an AI tell where&nbsp;you&nbsp;are<br />
            just from a&nbsp;<span className="hero__highlight">photo?</span>
          </h1>
          <p className="hero__sub">
            EarthSpot analyses a street-level image and predicts the country —
            choosing from <strong>55 nations</strong> across 6&nbsp;continents.
          </p>

          {/* Quick-stat chips */}
          <div className="hero__stats">
            {STATS.map(s => (
              <div key={s.label} className="hero__stat glass-card">
                <span className="hero__stat-value">{s.value}</span>
                <span className="hero__stat-label">{s.label}</span>
              </div>
            ))}
          </div>

          {/* CTA buttons */}
          <div className="hero__ctas">
            <Link to="/interact" className="btn-primary">
              🚀 Try the Model
            </Link>
            <Link to="/overview" className="btn-secondary">
              Learn how it works →
            </Link>
          </div>
        </div>

        {/* Decorative globe emoji as a visual anchor */}
        <div className="hero__globe-wrap" aria-hidden="true">
          <div className="hero__globe-ring" />
          <span className="hero__globe-emoji">🌍</span>
        </div>
      </section>

      {/* ════════════════════════════════════════════
          WHAT / HOW / WHO CARDS
      ════════════════════════════════════════════ */}
      <section className="info-section page-wrapper">
        <p className="section-label" style={{ textAlign: 'center' }}>About the project</p>
        <div className="divider" style={{ margin: '8px auto 40px' }} />

        <div className="info-grid">
          {/* React concept: .map() loops over an array and returns JSX for each item */}
          {INFO_CARDS.map(card => (
            <article key={card.heading} className="info-card glass-card">
              <span className="info-card__icon">{card.icon}</span>
              <h2 className="info-card__heading">{card.heading}</h2>
              <p className="info-card__body section-body">{card.body}</p>
            </article>
          ))}
        </div>
      </section>

      {/* ════════════════════════════════════════════
          COUNTRIES & FLAGS SECTION
      ════════════════════════════════════════════ */}
      <section className="countries-section page-wrapper">
        <p className="section-label">Dataset Coverage</p>
        <h2 className="section-title">55 Countries the Model Knows</h2>
        <div className="divider" />
        <p className="section-body" style={{ marginBottom: '32px' }}>
          The model was trained on street-level images from the following countries.
          Filter by region to explore coverage.
        </p>

        {/* ── Region filter pills ── */}
        <div className="region-filters">
          {/* "All" button */}
          <button
            className={`region-pill ${activeRegion === 'All' ? 'region-pill--active' : ''}`}
            onClick={() => setActiveRegion('All')}
          >
            🌐 All ({COUNTRIES.length})
          </button>

          {/* One button per region */}
          {REGIONS.map(r => (
            <button
              key={r}
              className={`region-pill ${activeRegion === r ? 'region-pill--active' : ''}`}
              style={activeRegion === r ? { borderColor: REGION_COLORS[r], color: REGION_COLORS[r] } : {}}
              onClick={() => setActiveRegion(r)}
            >
              {r} ({COUNTRIES.filter(c => c.region === r).length})
            </button>
          ))}
        </div>

        {/* ── Country grid ── */}
        <div className="country-grid">
          {visibleCountries.map(country => (
            <div key={country.name} className="country-card glass-card">
              <span className="country-card__flag">{country.flag}</span>
              <span className="country-card__name">{country.name}</span>
              <span
                className="country-card__region"
                style={{ color: REGION_COLORS[country.region] }}
              >
                {country.region}
              </span>
            </div>
          ))}
        </div>

        {/* ── Region colour legend ── */}
        <div className="legend glass-card">
          <p className="legend__title">Region Legend</p>
          <div className="legend__items">
            {REGIONS.map(r => (
              <div key={r} className="legend__item">
                <span className="legend__dot" style={{ background: REGION_COLORS[r] }} />
                <span className="legend__label">{r}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ════════════════════════════════════════════
          FOOTER CTA
      ════════════════════════════════════════════ */}
      <section className="home-footer-cta">
        <div className="glass-card home-footer-cta__card">
          <h2>Ready to test the model?</h2>
          <p className="section-body">
            Upload a street-level photo and see EarthSpot's top&nbsp;3 predictions.
          </p>
          <Link to="/interact" className="btn-primary" style={{ marginTop: '20px' }}>
            Open Interactive Interface →
          </Link>
        </div>
      </section>
    </div>
  )
}
