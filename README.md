# luopan.com — Personal Academic Homepage & Financial Econometrics Literature Radar

A fast, zero-dependency bilingual (EN / 中文) static academic website with an automated daily **Financial Econometrics & Risk Modeling Literature Radar** (`/radar/`).

## Structure
- `index.html` — Bilingual personal academic homepage (reads content from `data/profile.json`)
- `radar/index.html` — Interactive Literature Radar covering **29 journals** and **20 followed scholars** (2010–present)
- `data/profile.json` — Edit your bio, affiliation, email, CV link, publications, working papers, and code links here
- `config/journals.json` & `config/scholars.json` — Tracked 29 journals (print + electronic ISSNs) and 20 scholars (OpenAlex IDs + homepages)
- `scripts/daily_update.py` — Pure-Python standard-library incremental updater (last 30 days, deduplicated against `data/baseline.json`)
- `.github/workflows/daily-radar.yml` — GitHub Actions cron running daily at **13:00 Beijing Time (05:00 UTC)**

## Local Preview
```bash
cd /Users/luopan/.gemini/antigravity/scratch/luopan-site
python3 -m http.server 8080
```
Then open:
- Homepage: `http://localhost:8080/`
- Literature Radar: `http://localhost:8080/radar/`

## Deploying to `luopan.com` (GitHub Pages)
1. Create a GitHub repository (e.g., `luopan-site` or `<username>.github.io`) and push this folder.
2. In GitHub **Settings → Pages**, set Source to **Deploy from a branch** (`main`, `/ (root)`). `CNAME` is already set to `luopan.com`.
3. In your domain registrar DNS settings for `luopan.com`, add GitHub Pages `A` records (`185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`) and a `CNAME` record for `www` pointing to `<username>.github.io`.
4. Enable **Actions** in the repository: the daily 13:00 Beijing Time workflow will automatically fetch new papers, generate daily Markdown + RIS digests in `data/daily/`, update `data/radar.json`, and redeploy `luopan.com/radar/`.
