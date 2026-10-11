// App.jsx — Root component
// This component owns the animated background and renders the correct
// page based on the current URL, using React Router v6's <Routes>.

import React from 'react'
import { Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import HomePage from './pages/HomePage'
import OverviewPage from './pages/OverviewPage'
import InteractivePage from './pages/InteractivePage'

export default function App() {
  return (
    <>
      {/* ── Animated background scene (stays fixed on all pages) ── */}
      <div className="bg-scene" aria-hidden="true">
        <div className="bg-blob bg-blob-1" />
        <div className="bg-blob bg-blob-2" />
        <div className="bg-blob bg-blob-3" />
      </div>

      {/* ── Navigation bar (always visible) ── */}
      <Navbar />

      {/* ── Page router — each <Route> renders a different page ── */}
      <main>
        <Routes>
          <Route path="/"         element={<HomePage />}      />
          <Route path="/overview" element={<OverviewPage />}  />
          <Route path="/interact" element={<InteractivePage />} />
        </Routes>
      </main>
    </>
  )
}
