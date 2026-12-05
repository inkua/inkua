# Website

The public InkuA website — a thin **view** over this repository's own files.

There is no CMS and no database. The site reads:

| Source | Becomes |
| ------ | ------- |
| `areas/*/*/PROJECT.md` + `README.md` | the Projects index and each project page |
| `about/*.md` | the institutional pages (fallback: the root `README.md`) |
| `news/published/**/*.md` | the News room |

Edit a markdown file, and the website reflects it. See
`../docs/website-architecture.md` for the full rationale.

## Run locally

```bash
cd website
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
reflex run
```

Then open http://localhost:3000.

## Build for production

```bash
reflex export --frontend-only --no-zip   # static build in .web/build/client
```

By default, `rxconfig.py` binds the backend to `127.0.0.1` and sets
`deploy_url="https://inkua.eu"` for hosting behind a Cloudflare Tunnel
(override via `INKUA_BACKEND_HOST` and `INKUA_DEPLOY_URL`).

## Layout

```
website/
├── rxconfig.py            # Reflex config
├── requirements.txt
└── inkua_site/
    ├── content.py         # reads areas/, about/, news/ from the repo
    └── inkua_site.py      # the Reflex app and pages
```
