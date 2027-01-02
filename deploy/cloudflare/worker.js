/**
 * NEXVO MODS — Cloudflare Worker (cron) watchdog / keep-alive
 * ------------------------------------------------------------------
 * Worker ke andar bot engine NAHI chal sakta (UDP socket/threads nahi hote),
 * lekin ye Worker cron par har X minute:
 *   1. tumhare panel/engine server ko ping karta hai  (free host ko sleep se
 *      bachata hai — Render/Fly/Railway ka 15-min idle sleep)
 *   2. panel down ho to Telegram par alert bhejta hai
 *   3. chahe to GitHub Actions ka workflow trigger karta hai (GitHub ke cron
 *      se zyada reliable — cron hamesha time par chalta hai)
 *
 * Deploy:  Cloudflare Dashboard -> Workers & Pages -> Create Worker -> paste
 *          Settings -> Variables (secrets) me ye daalo:
 *            PANEL_URL      https://panel.yourdomain.com      (public, nahi to rha do)
 *            TG_TOKEN       (optional) telegram bot token
 *            TG_CHAT        (optional) telegram chat id
 *            GH_TOKEN       (optional) GitHub PAT (workflow scope)
 *            GH_REPO        (optional) Rushi2013/nexvo-craft-redesign
 *            GH_WORKFLOW    (optional) panel-cron.yml
 *            GH_EVERY_N     (optional) har N-vaan tick par dispatch (default 6)
 *          Triggers -> Cron Triggers -> har 5 min:  *\/5 * * * *
 */

let tick = 0;

async function ping(env) {
  if (!env.PANEL_URL) return { ok: false, reason: "PANEL_URL missing" };
  const t0 = Date.now();
  try {
    const r = await fetch(env.PANEL_URL.replace(/\/+$/, "") + "/", {
      method: "GET",
      headers: { "user-agent": "nexvo-keeper/1.0" },
      cf: { cacheTtl: 0 },
    });
    const ms = Date.now() - t0;
    return { ok: r.ok, status: r.status, ms };
  } catch (e) {
    return { ok: false, reason: String(e).slice(0, 120) };
  }
}

async function telegram(env, text) {
  if (!env.TG_TOKEN || !env.TG_CHAT) return;
  try {
    await fetch(`https://api.telegram.org/bot${env.TG_TOKEN}/sendMessage`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ chat_id: env.TG_CHAT, text, disable_web_page_preview: true }),
    });
  } catch (_) {}
}

async function dispatch(env) {
  if (!env.GH_TOKEN || !env.GH_REPO || !env.GH_WORKFLOW) return;
  const every = Number(env.GH_EVERY_N || 6);
  if (every > 0 && tick % every !== 0) return;
  try {
    const r = await fetch(
      `https://api.github.com/repos/${env.GH_REPO}/actions/workflows/${env.GH_WORKFLOW}/dispatches`,
      {
        method: "POST",
        headers: {
          authorization: `Bearer ${env.GH_TOKEN}`,
          accept: "application/vnd.github+json",
          "user-agent": "nexvo-keeper/1.0",
          "content-type": "application/json",
        },
        body: JSON.stringify({ ref: env.GH_REF || "main" }),
      }
    );
    if (!r.ok) console.log("dispatch fail", r.status, await r.text());
  } catch (e) {
    console.log("dispatch error", String(e));
  }
}

export default {
  async scheduled(event, env, ctx) {
    tick++;
    const r = await ping(env);
    console.log("ping", JSON.stringify(r));
    if (!r.ok) {
      await telegram(env, `⚠️ NEXVO panel DOWN: ${r.reason || "status " + r.status}\n${env.PANEL_URL || ""}`);
    }
    ctx.waitUntil(dispatch(env));
  },

  // manual check: browser me worker URL kholo
  async fetch(request, env) {
    const r = await ping(env);
    return new Response(JSON.stringify({ worker: "nexvo-keeper", tick, ping: r }, null, 2), {
      headers: { "content-type": "application/json" },
    });
  },
};
