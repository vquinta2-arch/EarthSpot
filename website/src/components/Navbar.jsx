// Navbar.jsx — Top navigation bar with liquid-glass styling.
// NavLink from react-router-dom automatically adds an "active" class
// when its href matches the current URL.

import React, { useState, useEffect } from 'react'
import { NavLink } from 'react-router-dom'
import './Navbar.css'

export default function Navbar() {
  // Add a subtle "scrolled" style when the user scrolls down
  const [scrolled, setScrolled] = useState(false)

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20)
    window.addEventListener('scroll', onScroll)
    return () => window.removeEventListener('scroll', onScroll) // cleanup on unmount
  }, [])

  return (
    <nav className={`navbar ${scrolled ? 'navbar--scrolled' : ''}`}>
      {/* Brand / Logo */}
      <NavLink to="/" className="navbar__brand">
        <span className="navbar__globe">🌍</span>
        <span className="navbar__title">Earth<span className="navbar__ai">Spot</span></span>
      </NavLink>

      {/* Navigation links */}
      <ul className="navbar__links">
        <li>
          <NavLink to="/" end className="navbar__link">
            Home
          </NavLink>
        </li>
        <li>
          <NavLink to="/overview" className="navbar__link">
            Model Overview
          </NavLink>
        </li>
        <li>
          <NavLink to="/interact" className="navbar__link navbar__link--cta">
            Try It →
          </NavLink>
        </li>
      </ul>
    </nav>
  )
}
