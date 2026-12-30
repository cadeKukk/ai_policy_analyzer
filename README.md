# AI Policy Analyzer

A Python pipeline and Flask web app for studying the National Artificial Intelligence Initiative Act (NAIIA) and related AI governance frameworks. It scrapes policy pages, runs text, similarity and network analysis on what it collects, and shows the results in a small web interface.

## Sample-data preview

![AI Policy Analyzer overview running the bundled demo](docs/screenshots/overview.png)

The screenshot shows `/overview` with the sample data from [run_demo.py](run_demo.py), captured on 2026-09-12. The bundled text and numbers are demonstration content, not results from a fresh scrape.

After installing the dependencies (see [Installation](#installation)), run the demo from the repository root:

```sh
python run_demo.py
```

Open `http://localhost:5000/overview` or inspect `http://localhost:5000/api/results`. The script writes its fixtures into `data/raw` and `data/processed`, replacing files with the same names. Use a fresh clone if you already have collected data.

### If port 5000 is taken (macOS)

On a Mac with AirPlay Receiver switched on, macOS already listens on port 5000, and the demo stops with `Address already in use`. Either switch AirPlay Receiver off in System Settings, or write the sample data and start the app on another port:

```sh
python -c "import run_demo; run_demo.setup_sample_data()"
flask --app frontend run --port 5050
```

Then open `http://localhost:5050/overview`. `python main.py --serve` uses port 5000 too.

`start.sh` (macOS/Linux) and `start.bat` (Windows) do the same in one step: they create a `venv`, install `requirements.txt` into it and run the demo.

### The other pages

| Home (`/`) | Sources (`/sources`) |
| --- | --- |
| ![Home page: the project title, View Findings and Explore Sources buttons, and three feature cards](docs/screenshots/home.png) | ![Sources page: category filter buttons above cards for the listed US government sources, each with a link to the official site](docs/screenshots/sources.png) |

Both were captured on 2026-11-22 from the same sample data, in headless Chrome at 1440x900. The Sources page lists every entry in `DATA_SOURCES`, including the ones with no scraper yet (see [Data sources](#data-sources)).

## How it works

```mermaid
flowchart LR
    S["scrapers/<br/>NAIIA, NIST AI RMF"] -->|JSON + HTML| R[("data/raw/")]
    R --> T["text_analysis<br/>key terms, LDA topics"]
    R --> C["comparative_analysis<br/>TF-IDF similarity, themes"]
    R --> N["network_analysis<br/>citations, clusters"]
    C -->|similarity scores| N
    T --> P[("data/processed/")]
    C --> P
    N --> P
    P --> F["Flask app<br/>frontend/"]
```

`main.py` runs the stages. Each one reads and writes JSON files under `data/`, so they can be run separately.

## Data sources

[`scrapers/__init__.py`](scrapers/__init__.py) lists 14 sources in `DATA_SOURCES`, and the `/sources` page shows all of them. Two have scrapers so far, and neither completes at the moment (see [Known issues](#known-issues)):

| Scraper | Pages it fetches |
| --- | --- |
| [`naiia_scraper.py`](scrapers/naiia_scraper.py) | ai.gov's NAIIA page: overview, sections, key provisions and related resources |
| [`nist_ai_scraper.py`](scrapers/nist_ai_scraper.py) | NIST's AI Risk Management Framework pages: overview, core framework, resources and news |

The others (NAIIO, NAIRR Task Force, NITRD, NSF AI Institutes, DOE AITO, OSTP, OECD.AI, GPAI, UNESCO, the EU AI Act, WEF and Stanford HAI) are listed but not scraped. Any module in `scrapers/` whose name ends in `_scraper` and that defines `run_scraper()` is picked up automatically and run in parallel.

### Where the links lead now

Some of the listed addresses have moved since the list was written. Checked on 2026-12-30:

| Listed address | What it opens |
| --- | --- |
| `ai.gov`, `ai.gov/naiia`, `ai.gov/nairrtf` (NAIIO, NAIIA, NAIRR Task Force) | All three redirect to the si.gov home page |
| `energy.gov/ai/artificial-intelligence-technology-office` (DOE AITO) | Page not found (404) |
| `gpai.ai` (GPAI) | Redirects to OECD.AI |
| `beta.nsf.gov/...`, `en.unesco.org/...` (NSF AI Institutes, UNESCO) | Redirect to the matching pages on nsf.gov and unesco.org |
| `weforum.org/...` (WEF) | Refused the script's request (403), so not checked |

The other six open at the listed address. The text of the Act itself is Division E of [Public Law 116-283](https://www.govinfo.gov/content/pkg/PLAW-116publ283/html/PLAW-116publ283.htm), sections 5001 to 5501.

## What the analysis does

- **Text analysis** ([`analysis/text_analysis.py`](analysis/text_analysis.py)): tokenizes and lemmatizes the scraped text with NLTK, ranks key terms per source and overall, and fits an LDA topic model (scikit-learn).
- **Comparative analysis** ([`analysis/comparative_analysis.py`](analysis/comparative_analysis.py)): TF-IDF cosine similarity between sources, shared policy themes, and the terms that set each source apart.
- **Network analysis** ([`analysis/network_analysis.py`](analysis/network_analysis.py)): finds which sources mention each other and groups similar sources into clusters.
- **Web interface** ([`frontend/`](frontend/)): Home, Overview and Sources pages, plus `/api/results` and `/api/visualizations` JSON endpoints.

## Installation

```bash
git clone https://github.com/cadeKukk/ai_policy_analyzer.git
cd ai_policy_analyzer

python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

pip install -r requirements.txt
```

The versions pinned in `requirements.txt` date from 2023 and don't install on Python 3.13 or newer (pandas 2.1.3 has no wheels there). On a current Python, install the packages the code imports instead:

```bash
pip install flask requests beautifulsoup4 pandas scikit-learn nltk
```

That set was checked with Python 3.14 on 2026-11-03: the demo serves its pages, and the analysis stage runs on the sample data once the first issue under [Known issues](#known-issues) is fixed.

## Usage

```bash
python main.py --scrape    # fetch the sources into data/raw/
python main.py --analyze   # write analysis results to data/processed/
python main.py --serve     # start the web interface on http://localhost:5000
python main.py --all       # all three in order
```

Running `python main.py` with no flags is the same as `--all`. Each run also writes a `logs_YYYYMMDD.log` file in the repository root. The text analysis downloads the NLTK data it needs on first run.

## Known issues

- `--analyze` (and so `--all` and a bare `python main.py`) stops with `ModuleNotFoundError: No module named 'analysis.visualization'`: [`analysis/__init__.py`](analysis/__init__.py) imports `generate_visualizations` from the analysis package, but it lives in [`frontend/visualization.py`](frontend/visualization.py).
- `analyze_all_data()` runs network analysis before comparative analysis, so network analysis uses the similarity scores from the previous run (none on the first run).
- The Analysis and Compare pages (`/analysis`, `/compare`) return a 500 error: their templates (`analysis.html`, `compare.html`) are not in `frontend/templates/`. The "View Analysis" buttons on the Sources page link to `/compare`, so they fail the same way.
- `--scrape` saves no usable data, because the pages it reads have moved (checked 2026-12-30). The NAIIA scraper is redirected to si.gov and stops with an `AttributeError`; the NIST scraper stops on a 404 for the framework core page. `main.py` still ends with "Data scraping completed", so look for `ERROR` lines above it. The demo doesn't scrape and isn't affected. [Pull request #2](https://github.com/cadeKukk/ai_policy_analyzer/pull/2) moves both scrapers to pages that work.

## Project structure

```
main.py                  command-line entry point (--scrape, --analyze, --serve, --all)
run_demo.py              writes sample data and starts the web interface
start.sh, start.bat      set up a venv and run the demo
scrapers/                base scraper, source list and the two scrapers
analysis/                text, comparative and network analysis
frontend/                Flask app, templates and visualization data
Manim GL Animations/     ManimGL scenes on AI policy (see below)
docs/                    README images: screenshots/ (web app), manim/ (scene previews)
```

`data/` is created at runtime and is not committed.

### Manim GL Animations

Seven [ManimGL](https://github.com/3b1b/manim) scenes, separate from the analyzer.

![NationalAIInitiativeAct: the title "National AI Initiative Act of 2020" writes in, three goals appear as bullets (research and development advancement, ethics and governance framework, U.S. global competitiveness), and a yellow box highlights each in turn](docs/manim/national-ai-initiative-act.gif)

| `AIGovernanceStructure` | `ModelsByCountryChart` |
| --- | --- |
| ![Government AI assessment structure: Federal Oversight above four offices, Regulatory Agencies above the FTC, FDA, DOJ, SEC and CFPB, and Assessment Frameworks above three framework types](docs/manim/ai-governance-structure.png) | ![Bar chart of notable machine learning models by country in 2023: United States 61, China 15, France 8, Germany 5, Canada 4](docs/manim/models-by-country.png) |

All three were rendered on 2026-12-11 with ManimGL 1.7.2 (Python 3.11, 1280x720). The text and figures are the scripts' own. The GIF is the whole 20-second scene at 800 px and 12 fps.

| File | Scene | Length | Renders in ManimGL 1.7.2 |
| --- | --- | --- | --- |
| `nationalAI.py` | `NationalAIInitiativeAct` | 20 s | Yes |
| `AIact.py` | `AIGovernanceStructure` | 32 s | Yes |
| `AIadvance.py` | `AIInvestmentGraph` | 27 s | Yes; the "AI Advancement Score" label runs off the left edge and into the title |
| `AIper.py` | `ModelsByCountryChart` | 14 s | Yes; the flag emoji under the country names don't draw (ManimGL logs "Unsupported element type") |
| `eff.py` | `ComputationalPowerComparison` | 23 s | Yes; the ChatGPT line runs past the top of the chart |
| `AIset.py` | `AIResearchCenters` | | No: stops at `Create`, a Manim Community name (ManimGL calls it `ShowCreation`), and `GrowFromLeft` after it |
| `ters.py` | `AISourcesScene` | | No: needs `AISET.png`, which isn't in the repository |

None of the scenes use `Tex`, so LaTeX isn't needed. With ManimGL installed, render one from the repository root:

```sh
manimgl "Manim GL Animations/nationalAI.py" NationalAIInitiativeAct -w -m
```

`-w` writes the video to `videos/NationalAIInitiativeAct.mp4` instead of opening a window, and `-m` renders at 720p. To remake the GIF from that video:

```sh
ffmpeg -i videos/NationalAIInitiativeAct.mp4 -vf "fps=12,scale=800:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" docs/manim/national-ai-initiative-act.gif
```

## Extending the application

### Adding a data source

1. Add the source to `DATA_SOURCES` in [`scrapers/__init__.py`](scrapers/__init__.py).
2. Create `scrapers/<name>_scraper.py` following the existing scrapers (subclass `BaseScraper` from [`base_scraper.py`](scrapers/base_scraper.py)).
3. Give the module a `run_scraper()` function.

### Adding an analysis method

1. Create a module in [`analysis/`](analysis/).
2. Call it from `analyze_all_data()` in [`analysis/__init__.py`](analysis/__init__.py).
