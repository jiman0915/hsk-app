// HSK4 단어장 — 정적 파일(docs/app) + 진도 동기화 API (Cloudflare KV)
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET,PUT,OPTIONS",
  "Access-Control-Allow-Headers": "content-type",
};
export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname.startsWith("/api/sync/")) {
      if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
      const key = url.pathname.slice("/api/sync/".length).toLowerCase();
      if (!/^[a-z0-9-]{6,40}$/.test(key)) return new Response("bad key", { status: 400, headers: CORS });
      if (req.method === "GET") {
        const v = await env.SYNC.get("p:" + key);
        return new Response(v || "null", { headers: { ...CORS, "content-type": "application/json", "cache-control": "no-store" } });
      }
      if (req.method === "PUT") {
        const body = await req.text();
        if (body.length > 2_000_000) return new Response("too big", { status: 413, headers: CORS });
        try { JSON.parse(body); } catch { return new Response("bad json", { status: 400, headers: CORS }); }
        await env.SYNC.put("p:" + key, body);
        return new Response("ok", { headers: CORS });
      }
      return new Response("method", { status: 405, headers: CORS });
    }
    return env.ASSETS.fetch(req);
  },
};
