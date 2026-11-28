# Runet Rising

A seven-page history of the internet in Russia (Runet) built for CM1040 —
plain HTML, CSS and vanilla JavaScript. **No frameworks, no libraries, no
build step.** Chapter content is rendered dynamically from JSON data files
through a small template engine, and every data file is checked by a custom
JSON validator before anything reaches the page.

## Quick start (pick one)

### Option A — VS Code Live Server (as covered in the module)
1. Open this folder in VS Code.
2. Install the **Live Server** extension (Ritwick Dey) if needed.
3. Right-click `index.html` → **Open with Live Server**.
4. Browse to `http://127.0.0.1:5500/index.html`.

### Option B — Python static server
```
python3 -m http.server 8080
# open http://localhost:8080
```

### Option C — REST API mode (extension, recommended)
```
python3 api-server.py
# open http://localhost:8000
```
The page detects the API automatically (open DevTools → Console to see
"data mode: REST API (extension)"). With the API running, visitor
contributions are shared between browsers; without it, everything still
works and contributions are kept in localStorage.

