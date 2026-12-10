// One Worker for all apps: the address path (e.g. /nameyar) selects the data set.
export default {
  async fetch(req, env) {
    if (!env.TOKEN || req.headers.get("Authorization") !== `Bearer ${env.TOKEN}`)
      return new Response("unauthorized", { status: 401 });
    const app = new URL(req.url).pathname.slice(1);
    if (!/^[a-z]{2,20}$/.test(app)) return new Response("use /appname", { status: 404 });
    if (req.method === "GET") {
      const row = await env.DB.prepare("SELECT version, data FROM stores WHERE app = ?").bind(app).first();
      return Response.json(row ?? { version: 0, data: null });
    }
    if (req.method === "PUT") {
      const { version, data } = await req.json();
      if (!Number.isInteger(version) || typeof data !== "string" || data.length > 900000)
        return new Response("bad request", { status: 400 });
      const result = version === 0
        ? await env.DB.prepare("INSERT OR IGNORE INTO stores (app, version, data) VALUES (?, 1, ?)").bind(app, data).run()
        : await env.DB.prepare("UPDATE stores SET version = version + 1, data = ? WHERE app = ? AND version = ?").bind(data, app, version).run();
      if (!result.meta.changes) return new Response("conflict", { status: 409 });
      return Response.json({ version: version + 1 });
    }
    return new Response("method not allowed", { status: 405 });
  },
};
