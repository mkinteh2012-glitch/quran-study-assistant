"""Build the static GitHub Pages version of the app.

GitHub Pages can't run Python, so stlite (Streamlit on WebAssembly) runs this same code
inside the visitor's browser. Progress is stored in that browser (IndexedDB), per device.

index.html and 404.html are written to the repo root and committed, so Pages works with either
source setting: "Deploy from a branch" serves the repo itself (.nojekyll stops GitHub from
rendering the README instead), and "GitHub Actions" deploys the site/ folder built here.
Re-run this and commit after adding, renaming or removing a file in app/ or pages/.

Usage:
    python scripts/build_pages.py
    python -m http.server 8600 --directory site   # preview at http://localhost:8600
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
STLITE = "https://cdn.jsdelivr.net/npm/@stlite/browser@1.14.0/build"
ENTRY = "Dashboard.py"
# Supabase is left out on purpose: its key must never be shipped to a browser.
REQUIREMENTS = ["pandas", "plotly", "requests"]
CONFIG = {
    "client.toolbarMode": "viewer",
    "theme.base": "light",
    "theme.primaryColor": "#1f7a5a",
}

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#1f7a5a">
<meta name="description" content="Read, listen to and memorize the Quran: daily ayah, tracker, quizzes and search.">
<title>Quran Study Assistant</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>📖</text></svg>">
<link rel="stylesheet" href="__STLITE__/stlite.css">
<style>
  body { margin: 0; }
  #loading { position: fixed; inset: 0; z-index: 2147483647; display: grid; place-content: center; text-align: center; gap: .5rem;
             padding: 1.5rem; font-family: system-ui, sans-serif; color: #1f7a5a; background: #fffdf6; }
  #loading p { margin: 0; color: #555; max-width: 22rem; }
</style>
</head>
<body>
<div id="root"></div>
<div id="loading"><h1>📖 Quran Study Assistant</h1>
  <p id="msg">Starting up. The first visit downloads the app and can take up to a minute.</p></div>
<script type="module">
  const fail = (e) => { console.error(e);
    document.getElementById("msg").textContent = "The app couldn't start. Check your connection and reload the page."; };
  try {
    const { mount } = await import("__STLITE__/stlite.js");
    const url = (p) => ({ url: new URL(p, document.baseURI).href });
    const files = Object.fromEntries(__FILES__.map((p) => [p, url(p)]));
    mount({ entrypoint: "__ENTRY__", files, requirements: __REQS__, streamlitConfig: __CONFIG__,
            idbfsMountpoints: ["/progress"], disableProgressToasts: true, disableModuleAutoLoadToasts: true }, document.getElementById("root"));
    // Keep the loading screen until a page has drawn (or shown an error). After two minutes
    // step aside anyway, so any stlite error message becomes visible.
    const started = Date.now();
    const timer = setInterval(() => {
      if (document.querySelector('[data-testid="stHeading"], [data-testid="stException"]') || Date.now() - started > 120000) {
        clearInterval(timer); document.getElementById("loading").remove();
      }
    }, 200);
  } catch (e) { fail(e); }
</script>
</body>
</html>
"""

# In-app navigation changes the address to e.g. /quran-study-assistant/Quiz, which isn't a real
# file. Reloading there lands on this page, which goes back to the app's own folder.
NOT_FOUND = """<!DOCTYPE html><meta charset="utf-8"><title>Quran Study Assistant</title>
<script>location.replace("/" + location.pathname.split("/")[1] + "/");</script>
"""


def app_files() -> list[str]:
    files = [ENTRY, "data/quran.json"]
    return files + [p.relative_to(ROOT).as_posix() for d in ("app", "pages") for p in sorted((ROOT / d).glob("*.py"))]


def render() -> dict[str, str]:
    """The generated pages, by file name."""
    page = PAGE
    for key, value in {"__STLITE__": STLITE, "__ENTRY__": ENTRY, "__FILES__": json.dumps(app_files()),
                       "__REQS__": json.dumps(REQUIREMENTS), "__CONFIG__": json.dumps(CONFIG)}.items():
        page = page.replace(key, value)
    return {"index.html": page, "404.html": NOT_FOUND}


def main() -> None:
    shutil.rmtree(SITE, ignore_errors=True)
    for f in app_files():
        dest = SITE / f
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / f, dest)
    for name, text in render().items():
        for folder in (ROOT, SITE):
            (folder / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"Built {SITE} ({len(app_files())} app files)")


if __name__ == "__main__":
    main()
