/**
 * Privacy-friendly Visitor Log Edge Function for https://pluo-econ.github.io/
 * Runs on Netlify Edge Functions (free tier, *.netlify.app reachable directly from mainland China).
 * Uses native Netlify `context.geo.country.code` + built-in Netlify Blobs KV.
 */

import type { Context } from "https://edge.netlify.com";
import { getStore } from "https://esm.sh/@netlify/blobs@8";

const ALLOWED_ORIGINS = new Set([
  "https://pluo-econ.github.io",
  "https://pluo-econ-github-io.netlify.app",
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

export default async (request: Request, context: Context) => {
  const origin = request.headers.get("Origin") || "";
  const headers = corsHeaders(origin);
  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers });
  }

  const url = new URL(request.url);
  if (url.pathname === "/geo") {
    const country = context.geo?.country?.code || "XX";
    return new Response(JSON.stringify({ country }), { status: 200, headers });
  }
  const today = new Date().toISOString().slice(0, 10);
  const store = getStore("visitor-log");

  const allData: Bucket =
    ((await store.get("all_time", { type: "json" })) as Bucket | null) || {
      ...emptyBucket(),
      since: today.slice(0, 7),
    };
  const dayKey = `day_${today}`;
  const dayData: Bucket =
    ((await store.get(dayKey, { type: "json" })) as Bucket | null) || emptyBucket();

  // One-time idempotent migration of prior Cloudflare Worker stats (2026-12-17)
  const cfMigrated = await store.get("cf_migrated_v1");
  if (!cfMigrated) {
    const cfCounts: Record<string, CountryStat> = {
      US: { visitors: 7, visits: 40 },
      NL: { visitors: 1, visits: 1 },
      SG: { visitors: 1, visits: 1 },
    };
    const cfDayKey = "day_2026-12-17";
    const cfDay: Bucket =
      cfDayKey === dayKey
        ? dayData
        : ((await store.get(cfDayKey, { type: "json" })) as Bucket | null) || emptyBucket();
    for (const [code, v] of Object.entries(cfCounts)) {
      allData.visits += v.visits;
      allData.visitors += v.visitors;
      if (!allData.countries[code]) allData.countries[code] = { visitors: 0, visits: 0 };
      allData.countries[code].visits += v.visits;
      allData.countries[code].visitors += v.visitors;

      cfDay.visits += v.visits;
      cfDay.visitors += v.visitors;
      if (!cfDay.countries[code]) cfDay.countries[code] = { visitors: 0, visits: 0 };
      cfDay.countries[code].visits += v.visits;
      cfDay.countries[code].visitors += v.visitors;
    }
    for (let i = 0; i < 9; i++) {
      if (!cfDay.seen.includes(`cf_${i}`)) cfDay.seen.push(`cf_${i}`);
      if (!allData.seen.includes(`cf_${i}`)) allData.seen.push(`cf_${i}`);
    }
    const writes = [
      store.setJSON("all_time", allData),
      store.setJSON(cfDayKey, cfDay),
      store.set("cf_migrated_v1", "1"),
    ];
    await Promise.all(writes);
  }

  if (request.method === "POST" && url.pathname === "/hit") {
    const country = context.geo?.country?.code || "XX";
    const ip = context.ip || request.headers.get("x-nf-client-connection-ip") || "0.0.0.0";
    const ua = (request.headers.get("User-Agent") || "").slice(0, 120);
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
      store.setJSON("all_time", allData),
      store.setJSON(dayKey, dayData),
    ]);
  }

  const dailyPromises: Promise<Bucket | null>[] = [];
  for (let i = 0; i < 30; i++) {
    const d = new Date(Date.now() - i * 86400000).toISOString().slice(0, 10);
    dailyPromises.push(
      d === today
        ? Promise.resolve(dayData)
        : (store.get(`day_${d}`, { type: "json" }) as Promise<Bucket | null>)
    );
  }
  const dailyList = (await Promise.all(dailyPromises)).filter((x): x is Bucket => Boolean(x));

  return new Response(JSON.stringify(summarize(allData, dailyList)), { status: 200, headers });
};
