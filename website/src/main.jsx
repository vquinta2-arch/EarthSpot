// main.jsx — Entry point
// React 18's createRoot API mounts the app into the <div id="root"> in index.html.

import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App.jsx'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    {/* BrowserRouter enables client-side routing across all three pages */}
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>
)
