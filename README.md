![Banner](./assets/logo.svg)

# TrendScope 🐙

Real-time GitHub trending dashboard — crawls [github.com/trending](https://github.com/trending) live (no API key needed),
visualises the data with **Streamlit**, and serves it publicly from Google Colab via **ngrok**.

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Plotly](https://img.shields.io/badge/Plotly-charts-3F4F75?style=flat-square&logo=plotly&logoColor=white)](https://plotly.com/)
[![BeautifulSoup](https://img.shields.io/badge/BeautifulSoup4-crawler-59B75C?style=flat-square)](https://www.crummy.com/software/BeautifulSoup/)
[![ngrok](https://img.shields.io/badge/ngrok-tunnel-1F1E37?style=flat-square&logo=ngrok&logoColor=white)](https://ngrok.com/)
[![License](https://img.shields.io/badge/License-MIT-ff7a1a?style=flat-square&logo=opensourceinitiative&logoColor=white)](LICENSE)

---

## Overview

| File | Purpose |
|---|---|
| `TrendScope.ipynb` | End-to-end Colab notebook — install, crawl, launch |
| `crawler.py` | Scrapes `github.com/trending` → returns a tidy `pandas.DataFrame` |
| `app.py` | Streamlit dashboard — filters, KPIs, 5 chart tabs, sortable table |
| `.streamlit/config.toml` | Dark-orange theme (written automatically by the notebook) |

**Dashboard features**

- **Terminal-style hero** — echoes the active filters as a live command line
- **KPI chips** — repos shown · total stars · stars gained · top language
- **5 chart tabs** — Top movers (bar) · Language mix (pie) · Distribution (box) · Composition (treemap) · Stars vs forks (scatter)
- **Sidebar controls** — trending period (daily / weekly / monthly), language filter, free-text search, manual refresh
- **Sortable table** — rank · repository · language · stars · forks · +stars (progress bar) · description · link
- **10-minute cache** with graceful CSV fallback if the live crawl fails

---

## Prerequisites

- A Google account (to run the Colab notebook)
- A **free** [ngrok account](https://dashboard.ngrok.com/signup) + authtoken (one-time setup, ~1 min)
- No API key or paid service required

> **Running locally instead of Colab?** You need Python 3.10+ and to install dependencies manually — see [Local run](#local-run) below.

---

## Quick Start — Google Colab

Open **`TrendScope.ipynb`** in Colab and run the cells top to bottom.

### One-time ngrok setup

1. Sign up at <https://dashboard.ngrok.com/signup>
2. Copy your token from <https://dashboard.ngrok.com/get-started/your-authtoken>
3. In Colab, click the **🔑 key icon** in the left sidebar → **Add new secret**

| Field | Value |
|---|---|
| Name | `NGROK_AUTH_TOKEN` |
| Value | *(paste your token)* |
| Notebook access | **ON** |

The notebook reads it automatically — nothing to hardcode.

---

## Workflow

### Step 1 — Install dependencies

```bash
!pip install -q beautifulsoup4 requests pandas plotly streamlit pyngrok
```

### Step 2 — Upload `crawler.py` and `app.py`

```python
from google.colab import files
uploaded = files.upload()   # select both files
for name, data in uploaded.items():
    print(f"[OK] {name} ({len(data):,} bytes)")
```

### Step 3 — Create `.streamlit/config.toml`

The notebook writes the dark-orange theme file automatically — no manual upload needed.

```
[theme]
base                  = "dark"
primaryColor          = "#ff7a1a"
backgroundColor       = "#0d1117"
secondaryBackgroundColor = "#161b22"
textColor             = "#e6edf3"
```

### Step 4 — Run the crawler once

Sanity-checks the scraper and saves a CSV snapshot (`data/github_trending.csv`) that the dashboard falls back to if a live crawl ever fails.

```python
df = crawler.crawl_github_trending(since="daily")
df.to_csv("data/github_trending.csv", index=False)
```

### Step 5 — Launch the dashboard

```python
# Kills any leftover Streamlit / ngrok process first
os.system("pkill -f streamlit")
ngrok.kill()

streamlit_process = subprocess.Popen(
    ["streamlit", "run", "app.py", "--server.port", "8501", "--server.headless", "true"],
    ...
)
public_url = ngrok.connect(8501, "http")
print(f"Dashboard live at: {public_url.public_url}")
```

Open the printed `https://...ngrok-free.app` URL in any browser.

### Step 6 — Stop everything

```python
ngrok.kill()
streamlit_process.terminate()
```

> **Troubleshooting — blank page on launch?** Wait a few seconds and refresh. If it persists, check `streamlit_log.txt`:
> ```bash
> !tail -n 60 streamlit_log.txt
> ```

---

## Local Run

```bash
git clone https://github.com/GTRe5/TrendScope.git
cd TrendScope

pip install -r requirements.txt
streamlit run app.py
```

The dashboard opens at `http://localhost:8501`. No ngrok needed for local use.

---

## Project Structure

```
TrendScope/
├── TrendScope.ipynb          # Colab notebook (install → crawl → launch)
├── app.py                    # Streamlit dashboard
├── crawler.py                # GitHub trending scraper
├── requirements.txt
├── README.md
│
├── .streamlit/
│   └── config.toml           # Dark-orange theme (auto-created by notebook)
│
└── data/                     # Created on first crawl
    └── github_trending.csv   # CSV fallback snapshot
```

---

## Data Source

**[github.com/trending](https://github.com/trending)** — GitHub's public trending page.

- No API key or authentication required
- One page fetched per crawl (polite / low-volume)
- Data refreshes automatically every 10 minutes while the dashboard is running

Crawled fields returned by `crawler.py`:

| Field | Description |
|---|---|
| `rank` | Position on the trending page (1–25) |
| `owner` | Repository owner / organisation |
| `name` | Repository name |
| `full_name` | `owner/name` |
| `description` | Repository description |
| `language` | Primary language (or `Unknown`) |
| `stars` | Total star count |
| `forks` | Total fork count |
| `stars_gained` | Stars added in the selected period |
| `since` | Trending window (`daily` / `weekly` / `monthly`) |
| `url` | Full GitHub URL |
| `crawled_at` | UTC timestamp of the crawl |

---

## Where to Go from Here

- **Different data source** — write a new `crawl_*` function (Hacker News, Product Hunt, a crypto API) and swap the import in `app.py`.
- **Permanent URL** — push to GitHub and deploy free on [Streamlit Community Cloud](https://streamlit.io/cloud).
- **History tracking** — append each crawl to a timestamped CSV/Parquet instead of overwriting, then plot trends over time with `px.line`.
- **Auto re-crawl** — wrap the crawler in a `time.sleep` loop or use `APScheduler` to refresh the snapshot every N minutes even when no one has the dashboard open.

---

## License

This project is released under the [MIT License](LICENSE).

---

*Created by **GTRe5***