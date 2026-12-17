# Cloudflare Worker + KV Setup (Free Visitor Log)

1. Log in to [Cloudflare Dashboard](https://dash.cloudflare.com/) (free account).
2. Go to **Storage & Databases → Workers KV** → **Create a namespace** named `pluo_visitor_kv`.
3. Go to **Compute (Workers) → Workers & Pages → Create → Create Worker**, name it `pluo-visitor-log`, click **Deploy**, then click **Edit code**.
4. Paste the entire contents of `cloudflare/visitor-worker.js` and click **Deploy**.
5. In the Worker's **Settings → Bindings**, click **Add → KV namespace**:
   - Variable name: `VISITOR_KV`
   - KV namespace: `pluo_visitor_kv`
   - Click **Save**.
6. Copy your Worker URL (e.g. `https://pluo-visitor-log.<your-subdomain>.workers.dev`) and put it into `data/profile.json` under `"visitor_api": "https://..."`, then push to GitHub. The minimalist Visitor Log will immediately appear at the bottom of `https://pluo-econ.github.io/`.
