# EarthSpot — Website

Earth-themed React website for the EarthSpot Senior Project.

---

## Project Structure

```
website/
├── src/                    ← React source code (YOUR work lives here)
│   ├── pages/
│   │   ├── HomePage.jsx        Page 1 — What / How / Who + Country flags
│   │   ├── OverviewPage.jsx    Page 2 — Model walkthrough & technical details
│   │   └── InteractivePage.jsx Page 3 — Upload image, get predictions
│   ├── components/
│   │   └── Navbar.jsx          Floating navigation bar
│   ├── App.jsx             Root component + routing
│   ├── index.css           Global styles (liquid glass, earth palette)
│   └── main.jsx            React entry point
│
├── index.html              HTML shell
├── vite.config.js          Build configuration (local use only)
├── package.json            Dependency list (local use only)
└── node_modules/           Installed packages (local only, never upload)
```

---

## Workflow

### 1 — Install dependencies (once, on your machine)
```bash
npm install
```

### 2 — Build the site for production
```bash
npm run build
```
This creates a `dist/` folder containing plain HTML + CSS + JS — **this is what goes on the Droplet**.

### 3 — Upload `dist/` to the Droplet
Copy the contents of `dist/` to your Droplet's nginx web root, e.g.:
```bash
scp -r dist/ user@your-droplet-ip:/var/www/geosense/
```

### 4 — Preview locally before uploading (optional)
```bash
npm run preview   # serves the built dist/ at http://localhost:4173
```

> **Note:** Nothing from this folder (Vite, node_modules, src/) runs on the Droplet.
> The Droplet only needs nginx to serve the static `dist/` files.

---

## What's a placeholder?

Look for `[PLACEHOLDER]` text in the `.jsx` files — those are spots to fill in
as the project develops (model description, team info, performance metrics, API URL).

### Connecting the real model (InteractivePage.jsx)
Find the `handleAnalyze` function and replace the mock section with:
```js
const formData = new FormData()
formData.append('image', imageFile)
const res  = await fetch('http://YOUR_DROPLET_IP:PORT/predict', {
  method: 'POST',
  body: formData,
})
const data = await res.json()   // { predictions: [{country, confidence}, ...] }
setPredictions(data.predictions)
```
