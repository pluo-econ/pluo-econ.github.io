/**
 * Privacy-friendly Visitor Log API for https://pluo-econ.github.io/
 * Runs on Deno Deploy (free tier, reachable directly from mainland China).
 * Uses built-in Deno KV; never stores raw IP addresses (only truncated SHA-256 hashes).
 */

const ALLOWED_ORIGINS = new Set([
  "https://pluo-econ.github.io",
  "http://localhost:8765",
  "http://127.0.0.1:8765",
]);

function corsHeaders(origin: string): Record<string, string> {
  const allow = ALLOWED_ORIGINS.has(origin) ? origin : "https://pluo-econ.github.io";
  return {
    "Access-Control-Allow-Origin": allow,
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
  };
}

async function shortHash(text: string): Promise<string> {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(buf))
    .slice(0, 8)
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

type CountryStat = { visitors: number; visits: number };
type Bucket = {
  since?: string;
  visits: number;
  visitors: number;
  countries: Record<string, CountryStat>;
  seen: string[];
};

function emptyBucket(): Bucket {
  return { visits: 0, visitors: 0, countries: {}, seen: [] };
}

function summarize(allData: Bucket, dailyList: Bucket[]) {
  const buildView = (bucket: Bucket) => {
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

  const d30: Bucket = { visits: 0, visitors: 0, countries: {}, seen: [] };
  const seen30 = new Set<string>();
  for (const day of dailyList) {
    d30.visits += day.visits || 0;
    for (const h of day.seen || []) seen30.add(h);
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

async function resolveCountry(kv: Deno.Kv, req: Request, ip: string): Promise<string> {
  const hdr =
    req.headers.get("cf-ipcountry") ||
    req.headers.get("x-vercel-ip-country") ||
    req.headers.get("x-country-code");
  if (hdr && /^[A-Z]{2}$/.test(hdr.trim().toUpperCase())) {
    return hdr.trim().toUpperCase();
  }
  if (!ip || ip === "0.0.0.0" || ip === "127.0.0.1" || ip === "::1") return "XX";

  const ipHash = await shortHash(`geo|${ip}`);
  const cached = await kv.get<string>(["geo", ipHash]);
  if (cached.value) return cached.value;

  let code = "XX";
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 2000);
    const resp = await fetch(`https://api.country.is/${encodeURIComponent(ip)}`, {
      signal: ctrl.signal,
    });
    clearTimeout(timer);
    if (resp.ok) {
      const data = await resp.json();
      if (data && typeof data.country === "string" && /^[A-Z]{2}$/.test(data.country)) {
        code = data.country;
      }
    }
  } catch {
    // Keep fallback "XX" on timeout
  }
  if (code !== "XX") {
    await kv.set(["geo", ipHash], code, { expireIn: 30 * 86400 * 1000 });
  }
  return code;
}

const kv = await Deno.openKv();

Deno.serve(async (request: Request, info: Deno.ServeHandlerInfo) => {
  const origin = request.headers.get("Origin") || "";
  const headers = corsHeaders(origin);
  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers });
  }

  const url = new URL(request.url);
  const today = new Date().toISOString().slice(0, 10);

  const allEntry = await kv.get<Bucket>(["visitor", "all_time"]);
  const dayEntry = await kv.get<Bucket>(["visitor", "day", today]);
  const allData: Bucket = allEntry.value || { ...emptyBucket(), since: today.slice(0, 7) };
  const dayData: Bucket = dayEntry.value || emptyBucket();

  if (request.method === "POST" && url.pathname === "/hit") {
    const xff = (request.headers.get("x-forwarded-for") || "").split(",")[0].trim();
    const remoteIp = info?.remoteAddr && "hostname" in info.remoteAddr ? info.remoteAddr.hostname : "";
    const ip = xff || remoteIp || "0.0.0.0";
    const ua = (request.headers.get("User-Agent") || "").slice(0, 120);
    const country = await resolveCountry(kv, request, ip);

    const vidAll = await shortHash(`all|${ip}|${ua}`);
    const vidDay = await shortHash(`${today}|${ip}|${ua}`);

    allData.visits += 1;
    if (!allData.countries[country]) allData.countries[country] = { visitors: 0, visits: 0 };
    allData.countries[country].visits += 1;
    if (!allData.seen.includes(vidAll)) {
      allData.seen.push(vidAll);
      if (allData.seen.length > 50000) allData.seen = allData.seen.slice(-50000);
      allData.visitors += 1;
      allData.countries[country].visitors += 1;
    }

    dayData.visits += 1;
    if (!dayData.countries[country]) dayData.countries[country] = { visitors: 0, visits: 0 };
    dayData.countries[country].visits += 1;
    if (!dayData.seen.includes(vidDay)) {
      dayData.seen.push(vidDay);
      dayData.visitors += 1;
      dayData.countries[country].visitors += 1;
    }

    await Promise.all([
      kv.set(["visitor", "all_time"], allData),
      kv.set(["visitor", "day", today], dayData, { expireIn: 35 * 86400 * 1000 }),
    ]);
  }

  const dailyPromises: Promise<Bucket | null>[] = [];
  for (let i = 0; i < 30; i++) {
    const d = new Date(Date.now() - i * 86400000).toISOString().slice(0, 10);
    dailyPromises.push(
      d === today
        ? Promise.resolve(dayData)
        : kv.get<Bucket>(["visitor", "day", d]).then((e) => e.value)
    );
  }
  const dailyList = (await Promise.all(dailyPromises)).filter((x): x is Bucket => Boolean(x));

  return new Response(JSON.stringify(summarize(allData, dailyList)), { status: 200, headers });
});
