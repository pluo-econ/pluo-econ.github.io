/**
 * Privacy-friendly Visitor Log Worker for https://pluo-econ.github.io/
 * Uses Cloudflare native `request.cf.country` + free Workers KV (`VISITOR_KV`).
 * Never stores raw IP addresses (only truncated SHA-256 hashes for unique-visitor dedup).
 *
 * Bind a KV namespace named `VISITOR_KV` in Cloudflare Workers Settings -> Bindings.
 */

const ALLOWED_ORIGINS = new Set([
  "https://pluo-econ.github.io",
  "http://localhost:8765",
  "http://127.0.0.1:8765",
]);

function corsHeaders(origin) {
  const allow = ALLOWED_ORIGINS.has(origin) ? origin : "https://pluo-econ.github.io";
  return {
    "Access-Control-Allow-Origin": allow,
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
  };
}

async function shortHash(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(buf)).slice(0, 8).map(b => b.toString(16).padStart(2, "0")).join("");
}

function emptyBucket() {
  return { visits: 0, visitors: 0, countries: {}, seen: [] };
}

function summarize(allData, dailyList) {
  const buildView = (bucket) => {
    const rows = Object.entries(bucket.countries || {})
      .map(([code, v]) => ({ code, visitors: v.visitors || 0, visits: v.visits || 0 }))
      .sort((a, b) => b.visitors - a.visitors || b.visits - a.visits);
    return {
      visitors: bucket.visitors || 0,
      visits: bucket.visits || 0,
      country_count: rows.length,
      countries: rows,
    };
  };

  // Aggregate last 30 days
  const d30 = { visits: 0, visitors: 0, countries: {} };
  const seen30 = new Set();
  for (const day of dailyList) {
    d30.visits += day.visits || 0;
    for (const h of (day.seen || [])) seen30.add(h);
    for (const [code, v] of Object.entries(day.countries || {})) {
      if (!d30.countries[code]) d30.countries[code] = { visitors: 0, visits: 0 };
      d30.countries[code].visits += v.visits || 0;
      d30.countries[code].visitors += v.visitors || 0;
    }
  }
  d30.visitors = seen30.size;

  return {
    since: allData.since || new Date().toISOString().slice(0, 7),
    all_time: buildView(allData),
    last_30d: buildView(d30),
  };
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    const headers = corsHeaders(origin);
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers });
    }

    const url = new URL(request.url);
    const today = new Date().toISOString().slice(0, 10);
    const kv = env.VISITOR_KV;
    if (!kv) {
      return new Response(JSON.stringify({ error: "VISITOR_KV binding missing" }), { status: 500, headers });
    }

    const allData = (await kv.get("all_time", "json")) || { ...emptyBucket(), since: today.slice(0, 7) };
    const dayKey  = `day:${today}`;
    const dayData = (await kv.get(dayKey, "json")) || emptyBucket();

    if (request.method === "POST" && url.pathname === "/hit") {
      const country = (request.cf && request.cf.country) || "XX";
      const ip      = request.headers.get("CF-Connecting-IP") || "0.0.0.0";
      const ua      = (request.headers.get("User-Agent") || "").slice(0, 120);
      const vidAll  = await shortHash(`all|${ip}|${ua}`);
      const vidDay  = await shortHash(`${today}|${ip}|${ua}`);

      // Update all-time
      allData.visits += 1;
      if (!allData.countries[country]) allData.countries[country] = { visitors: 0, visits: 0 };
      allData.countries[country].visits += 1;
      if (!allData.seen.includes(vidAll)) {
        allData.seen.push(vidAll);
        if (allData.seen.length > 50000) allData.seen = allData.seen.slice(-50000);
        allData.visitors += 1;
        allData.countries[country].visitors += 1;
      }

      // Update today (TTL 35 days)
      dayData.visits += 1;
      if (!dayData.countries[country]) dayData.countries[country] = { visitors: 0, visits: 0 };
      dayData.countries[country].visits += 1;
      if (!dayData.seen.includes(vidDay)) {
        dayData.seen.push(vidDay);
        dayData.visitors += 1;
        dayData.countries[country].visitors += 1;
      }

      await Promise.all([
        kv.put("all_time", JSON.stringify(allData)),
        kv.put(dayKey, JSON.stringify(dayData), { expirationTtl: 35 * 86400 }),
      ]);
    }

    // Load last 30 days
    const dailyPromises = [];
    for (let i = 0; i < 30; i++) {
      const d = new Date(Date.now() - i * 86400000).toISOString().slice(0, 10);
      dailyPromises.push(d === today ? Promise.resolve(dayData) : kv.get(`day:${d}`, "json"));
    }
    const dailyList = (await Promise.all(dailyPromises)).filter(Boolean);

    return new Response(JSON.stringify(summarize(allData, dailyList)), { status: 200, headers });
  },
};
