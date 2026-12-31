/**
 * 24/7 Serverless Telegram Referral & Vault Gatekeeper Bot — PRODUCTION CORE
 * ==========================================================================
 * This file is the SOURCE. `build_worker.py` injects the Vault page into it and
 * writes the deployable `worker.js`. Edit this file, then run:
 *     python3 build_worker.py
 *
 * Cloudflare Worker settings required (Settings -> Variables and Secrets):
 *   Binding : KV namespace         -> variable name REFERRAL_KV   (required)
 *   Text    : TARGET_CHANNEL_ID    -> -1005976225416  (or @publicusername)
 *   Text    : TARGET_CHANNEL_USERNAME -> @yourairadar
 *   Text    : REQUIRED_INVITES     -> 3
 *   Text    : VAULT_REWARD_TITLE   -> The Ultimate Free AI Vault (132 tools)
 *   Text    : VAULT_REWARD_URL     -> optional. If unset, defaults to <this worker>/vault
 *   Secret  : BOT_TOKEN            -> your BotFather token
 *   Secret  : WEBHOOK_SECRET       -> random string you also pass to /setup-webhook
 *
 * Routes:
 *   /                 status page + config health summary
 *   /vault            the 132-tool Vault page (public, no secrets)
 *   /health           JSON config audit — use this to prove nothing is missing
 *   /setup-webhook    register the Telegram webhook: /setup-webhook?key=WEBHOOK_SECRET
 *   /webhook          Telegram updates (POST, secret header verified)
 */

const BUILD = "1.10.10";   // bump when you paste a new worker.js — visible at /health
const ROUTES = ["/", "/vault", "/health", "/selftest", "/setup-webhook", "/webhook", "/cron-selftest", "/cron-run"];

const VAULT_HTML = __VAULT_HTML__;

/* ---------------------------------------------------------------- helpers */

function isNumericId(value) {
  return /^-?\d{5,}$/.test(String(value || "").trim());
}

function channelHandle(env) {
  const raw = String(env.TARGET_CHANNEL_USERNAME || "").trim().replace(/^@/, "");
  return raw;
}

function channelUrl(env) {
  const handle = channelHandle(env);
  return handle ? `https://t.me/${handle}` : "";
}

/** Every static misconfiguration we can detect without calling Telegram. */
function configIssues(env) {
  const issues = [];
  const token = String(env.BOT_TOKEN || "").trim();
  if (!token) {
    issues.push("BOT_TOKEN is missing (add it as a Secret)");
  } else if (!/^\d{6,}:[A-Za-z0-9_-]{20,}$/.test(token)) {
    issues.push("BOT_TOKEN does not look like a BotFather token (expected 123456789:AAH...)");
  }

  if (!String(env.WEBHOOK_SECRET || "").trim()) {
    issues.push("WEBHOOK_SECRET is missing (any random string)");
  }

  const target = String(env.TARGET_CHANNEL_ID || env.TARGET_CHANNEL_USERNAME || "").trim();
  if (!target) {
    issues.push("TARGET_CHANNEL_ID is missing (numeric -100... id or @username)");
  }

  const handle = channelHandle(env);
  if (handle && /YourAIChannel/i.test(handle)) {
    issues.push("TARGET_CHANNEL_USERNAME still holds the example value");
  }

  const required = String(env.REQUIRED_INVITES ?? "").trim();
  if (required && !/^\d+$/.test(required)) {
    issues.push("REQUIRED_INVITES must be a whole number");
  }

  if (!env.REFERRAL_KV) {
    issues.push("KV binding REFERRAL_KV is missing (Settings -> Bindings)");
  }

  return issues;
}

function escapeHtml(str = "") {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function tgApi(botToken, method, body) {
  let resp;
  try {
    resp = await fetch(`https://api.telegram.org/bot${botToken}/${method}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch (err) {
    // A DNS/TLS/network failure must look like a normal API failure, otherwise
    // the whole command dies before the user gets any reply.
    // Never include err.message: it contains the bot-token URL.
    return { ok: false, description: `network error calling ${method}` };
  }
  try {
    return await resp.json();
  } catch {
    return { ok: false, description: `HTTP ${resp.status}` };
  }
}

/**
 * Resolves the channel to a numeric id.
 * Accepts: -1001234567890 | @publicusername | publicusername | https://t.me/publicusername
 * The Bot API accepts @username for public channels, but chat_member events only
 * carry numeric ids — so we resolve once and cache it in KV.
 */
async function resolveChannelId(env) {
  const raw = String(env.TARGET_CHANNEL_ID || env.TARGET_CHANNEL_USERNAME || "").trim();
  if (!raw) throw new Error("TARGET_CHANNEL_ID / TARGET_CHANNEL_USERNAME is not set");

  if (isNumericId(raw)) return raw; // already numeric, nothing to look up

  const cached = await env.REFERRAL_KV?.get("resolved:channel_id");
  if (cached) return cached;

  let want = raw;
  const m = raw.match(/(?:t\.me|telegram\.me|telegram\.dog)\/([A-Za-z][A-Za-z0-9_]{3,})/);
  if (m) want = "@" + m[1];
  else if (!want.startsWith("@")) want = "@" + want;

  const res = await tgApi(env.BOT_TOKEN, "getChat", { chat_id: want });
  if (!res.ok || !res.result?.id) {
    throw new Error(
      `Could not resolve channel ${want}: ${res.description || "unknown error"}. ` +
        "Check the username is public and that the bot was added to the channel."
    );
  }
  const id = String(res.result.id);
  await env.REFERRAL_KV?.put("resolved:channel_id", id);
  return id;
}

/** Vault link used in messages: explicit env value, else this worker's own /vault page. */
function vaultUrlFor(env, origin, strict = true) {
  const explicit = String(env.VAULT_REWARD_URL || "").trim();
  if (explicit && !/(example\.com|your-username|your-github-username)/i.test(explicit)) {
    return explicit;
  }
  if (strict && explicit && /(example\.com|your-username|your-github-username)/i.test(explicit)) {
    // A placeholder URL would send users nowhere useful; fall back to the built-in page.
    return `${origin}/vault`;
  }
  return `${origin}/vault`;
}

/* ------------------------------------------------------------- status page */

function statusPage(env, origin) {
  const issues = configIssues(env);
  const rows = issues.length
    ? issues.map((i) => `<li style="color:#ff8b7a">${escapeHtml(i)}</li>`).join("")
    : `<li style="color:#4ade9b">All required settings present</li>`;
  return `<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>AI Radar Bot — Status</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
 body{margin:0;background:#07090f;color:#e8edf7;font-family:ui-sans-serif,system-ui,sans-serif;
      display:grid;place-items:center;min-height:100vh;padding:24px}
 .card{max-width:620px;width:100%;background:#101623;border:1px solid #1e2738;border-radius:16px;padding:26px 28px}
 h1{margin:0 0 4px;font-size:1.25rem} p{color:#8b98ad;margin:0 0 18px;font-size:14px}
 code{background:#0b1220;border:1px solid #1e2738;border-radius:6px;padding:2px 6px;font-size:12.5px}
 ul{padding-left:20px;margin:0 0 18px;font-size:13.5px;line-height:1.8}
 a{color:#7cc4ff;text-decoration:none} a:hover{text-decoration:underline}
 .ok{color:#4ade9b;font-weight:700}
</style></head><body>
 <div class="card">
  <h1>🚀 AI Radar Referral Bot</h1>
  <p>Engine 2 is deployed and reachable at <code>${escapeHtml(origin)}</code><br>
     build <b>${BUILD}</b> · routes: ${ROUTES.map((r) => `<code>${escapeHtml(r)}</code>`).join(" ")}</p>
  <ul>${rows}</ul>
  <p>
    <a href="/vault">📂 Open the Vault page</a> ·
    <a href="/health">🩺 /health JSON</a> ·
    <a href="/selftest?key=WEBHOOK_SECRET&chat=YOUR_USER_ID">🧪 /selftest</a> ·
    <a href="${escapeHtml(channelUrl(env) || "#")}">📢 Channel</a>
  </p>
  <p style="margin-top:16px">${issues.length ? "⚠️ Finish the settings above, then compare with <code>/health</code>." : '<span class="ok">Ready.</span> Register the webhook once: <code>/setup-webhook?key=YOUR_WEBHOOK_SECRET</code>'}</p>
 </div>
</body></html>`;
}


/* ----------------------------------------------------------------- cron dispatch
 * GitHub's own `schedule:` trigger has never fired for this repo, and even when
 * it works it drifts 5-20 minutes. This Worker's cron trigger fires on time, so
 * it dispatches the workflow itself:
 *
 *   Cloudflare cron  ->  POST /repos/{repo}/actions/workflows/{file}/dispatches
 *                    ->  GitHub runs auto_radar.yml immediately
 *
 * Needs: var GITHUB_DISPATCH_REPO ("owner/repo"), optional GITHUB_WORKFLOW_FILE
 * (default auto_radar.yml), optional GITHUB_REF (default main), and secret
 * GITHUB_DISPATCH_TOKEN (fine-grained PAT, Actions: write).
 * ---------------------------------------------------------------- */

function cronConfig(env) {
  return {
    repo: String(env.GITHUB_DISPATCH_REPO || "").trim(),
    workflow: String(env.GITHUB_WORKFLOW_FILE || "auto_radar.yml").trim(),
    ref: String(env.GITHUB_REF || "main").trim(),
    token: String(env.GITHUB_DISPATCH_TOKEN || "").trim(),
  };
}

function cronIssues(env) {
  const c = cronConfig(env);
  const issues = [];
  if (!c.repo || !/^[\w.-]+\/[\w.-]+$/.test(c.repo)) issues.push('GITHUB_DISPATCH_REPO must look like "owner/repo"');
  if (!c.token) issues.push("GITHUB_DISPATCH_TOKEN secret is missing (needs Actions: write)");
  if (!c.workflow.endsWith(".yml") && !c.workflow.endsWith(".yaml")) issues.push("GITHUB_WORKFLOW_FILE should end in .yml");
  return issues;
}

async function dispatchWorkflow(env, note = "", mode = "auto") {
  const c = cronConfig(env);
  const issues = cronIssues(env);
  if (issues.length) return { ok: false, error: issues.join("; ") };

  const res = await fetch(
    `https://api.github.com/repos/${c.repo}/actions/workflows/${encodeURIComponent(c.workflow)}/dispatches`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${c.token}`,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "airadar-cron",
        "Content-Type": "application/json",
      },
      // `inputs` only when needed: a workflow without declared inputs rejects
      // any payload containing them (HTTP 422).
      body: JSON.stringify(mode === "digest" ? { ref: c.ref, inputs: { mode: "digest" } } : { ref: c.ref }),
    },
  );

  if (res.status === 204) return { ok: true, status: 204, repo: c.repo, workflow: c.workflow, ref: c.ref, mode, note };
  let detail = "";
  try { detail = (await res.text()).slice(0, 300); } catch (e) { detail = ""; }
  return { ok: false, status: res.status, error: dispatchHint(res.status, detail), detail };
}

function dispatchHint(status, detail) {
  if (status === 401) return "PAT rejected — regenerate it (expired or wrong token)";
  if (status === 403) return "PAT lacks permission — fine-grained token needs Actions: write on this repo";
  if (status === 404) return "repo/workflow not found, or the token cannot see it (private repo needs repo access)";
  if (status === 422) return "ref not found — check GITHUB_REF matches your default branch";
  return `HTTP ${status} ${detail}`.trim();
}

/* ------------------------------------------------------------------ worker */

export default {
  /* Cloudflare Cron Trigger entry point — see [triggers] in wrangler.toml */
  async scheduled(event, env, ctx) {
    if (env.AIRADAR_CRON_ENABLED === "false") {
      console.log("[cron] disabled by AIRADAR_CRON_ENABLED=false");
      return;
    }
    // the Sunday-digest cron needs inputs.mode=digest; workflow_dispatch carries
    // no `github.event.schedule`, so the workflow cannot tell on its own
    const digestCron = String(env.GITHUB_DIGEST_CRON || "23 17 * * 0").trim();
    const isDigest = String(event.cron || "").trim() === digestCron;
    const out = await dispatchWorkflow(env, `cron ${event.cron || "?"}`, isDigest ? "digest" : "auto");
    if (out.ok) console.log(`[cron] dispatched ${out.repo}/${out.workflow}@${out.ref} (${event.cron})`);
    else console.error(`[cron] dispatch failed: ${out.error}`);
  },

  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, "") || "/";

    /* ---- public Vault page (no secrets, safe to share) ------------------ */
    if (path === "/vault" || path === "/vault/index.html") {
      const chUrl = channelUrl(env) || "https://t.me/yourairadar";
      const chHandle = channelHandle(env) ? "@" + channelHandle(env) : "@yourairadar";
      const html = VAULT_HTML
        .split("__CHANNEL_URL__").join(chUrl)
        .split("__CHANNEL_HANDLE__").join(chHandle)
        .split("https://t.me/yourairadar").join(chUrl)
        .split("@yourairadar").join(chHandle);
      return new Response(html, {
        headers: {
          "Content-Type": "text/html; charset=utf-8",
          "Cache-Control": "public, max-age=300",
        },
      });
    }

    if (path === "/robots.txt") {
      return new Response(
        `User-agent: *\nAllow: /vault\nDisallow: /webhook\nDisallow: /selftest\nDisallow: /setup-webhook\nDisallow: /cron-run\nSitemap: ${url.origin}/sitemap.xml\n`,
        { headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "public, max-age=3600" } }
      );
    }

    if (path === "/sitemap.xml") {
      const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <url><loc>${escapeHtml(url.origin)}/vault</loc><changefreq>daily</changefreq><priority>1.0</priority></url>\n</urlset>\n`;
      return new Response(xml, {
        headers: { "Content-Type": "application/xml; charset=utf-8", "Cache-Control": "public, max-age=3600" },
      });
    }

    /* ---- which build is actually live? --------------------------------- */
    if (path === "/version") {
      return new Response(JSON.stringify({ build: BUILD, routes: ROUTES }, null, 2), {
        headers: { "Content-Type": "application/json" },
      });
    }

    /* ---- is the cron dispatcher wired up? (fires nothing) -------------- */
    if (path === "/cron-selftest") {
      const issues = cronIssues(env);
      const c = cronConfig(env);
      return new Response(JSON.stringify({
        ok: issues.length === 0,
        build: BUILD,
        repo: c.repo || "(missing)",
        workflow: c.workflow,
        ref: c.ref,
        token: c.token ? "set" : "missing",
        issues,
        fires: env.AIRADAR_CRON_ENABLED === "false" ? "DISABLED by AIRADAR_CRON_ENABLED=false" : "enabled",
        note: "This endpoint never dispatches. Use POST /cron-run (with ?key=WEBHOOK_SECRET) to test a real dispatch.",
      }, null, 2), { headers: { "Content-Type": "application/json" } });
    }

    /* ---- fire the workflow once, by hand (auth required) --------------- */
    if (path === "/cron-run") {
      if (url.searchParams.get("key") !== env.WEBHOOK_SECRET) {
        return new Response(JSON.stringify({ ok: false, error: "unauthorized" }), {
          status: 401, headers: { "Content-Type": "application/json" },
        });
      }
      const out = await dispatchWorkflow(env, "manual");
      return new Response(JSON.stringify(out, null, 2), {
        status: out.ok ? 200 : 502, headers: { "Content-Type": "application/json" },
      });
    }

    /* ---- config health audit ------------------------------------------- */
    if (path === "/health") {
      const issues = configIssues(env);
      const report = {
        ok: issues.length === 0,
        build: BUILD,
        routes: ROUTES,
        issues,
        settings: {
          target_channel_id: env.TARGET_CHANNEL_ID ? "set" : "missing",
          target_channel_username: channelHandle(env) ? "@" + channelHandle(env) : "missing",
          required_invites: String(env.REQUIRED_INVITES || "3 (default)"),
          vault_reward_url: vaultUrlFor(env, url.origin, false),
          note: String(env.VAULT_REWARD_URL || "").match(/example\.com|your-username|your-github-username/i)
            ? "VAULT_REWARD_URL looks like a placeholder — messages will use the built-in /vault page instead"
            : undefined,
          deployed_at_hint: "if 'build' is missing from this response, an OLD worker.js is live",
          kv_binding: env.REFERRAL_KV ? "bound" : "missing",
          bot_token: String(env.BOT_TOKEN || "") ? "set" : "missing",
          cron_dispatch: cronIssues(env).length === 0 ? "ready" : cronIssues(env).join("; "),
          webhook_secret: env.WEBHOOK_SECRET ? "set" : "missing",
        },
      };
      if (env.REFERRAL_KV && issues.length === 0) {
        try {
          report.settings.resolved_channel_id = await resolveChannelId(env);
        } catch (err) {
          report.ok = false;
          report.issues = [...issues, err.message];
        }
      }
      return new Response(JSON.stringify(report, null, 2), {
        status: report.ok ? 200 : 503,
        headers: { "Content-Type": "application/json" },
      });
    }

    /* ---- self-test: exercise the exact /start path, step by step -------- */
    if (path === "/selftest") {
      if (!env.WEBHOOK_SECRET || url.searchParams.get("key") !== env.WEBHOOK_SECRET) {
        return new Response("Unauthorized — pass ?key=YOUR_WEBHOOK_SECRET", { status: 401 });
      }
      const chat = (url.searchParams.get("chat") || "").trim();
      const steps = [];

      let channelId = null;
      try {
        channelId = await resolveChannelId(env);
        steps.push({ step: "resolve channel", ok: true, channel_id: channelId });
      } catch (err) {
        steps.push({ step: "resolve channel", ok: false, error: err.message });
      }

      if (channelId) {
        const inv = await tgApi(env.BOT_TOKEN, "createChatInviteLink", {
          chat_id: channelId,
          name: `selftest_${Date.now()}`,
        });
        steps.push({
          step: "createChatInviteLink (the /start step that usually fails)",
          ok: Boolean(inv.ok),
          description: inv.description,
          link_created: inv.result?.invite_link || null,
        });
        if (inv.ok && inv.result?.invite_link) {
          const del = await tgApi(env.BOT_TOKEN, "revokeChatInviteLink", {
            chat_id: channelId,
            invite_link: inv.result.invite_link,
          });
          steps.push({ step: "revoked the test link (keeps channel tidy)", ok: Boolean(del.ok), description: del.description });
        }
      }

      try {
        await env.REFERRAL_KV.put("selftest", "1");
        const v = await env.REFERRAL_KV.get("selftest");
        steps.push({ step: "KV write + read", ok: v === "1" });
      } catch (err) {
        steps.push({ step: "KV write + read", ok: false, error: err.message });
      }

      if (chat) {
        const dm = await tgApi(env.BOT_TOKEN, "sendMessage", {
          chat_id: chat,
          text: "✅ selftest: the exact /start code path can message you. Nothing is blocked.",
        });
        steps.push({ step: "sendMessage to your chat", ok: Boolean(dm.ok), description: dm.description });
      } else {
        steps.push({ step: "sendMessage to your chat", ok: null, note: "add &chat=YOUR_USER_ID (e.g. 7641647208) to test this" });
      }

      const failed = steps.filter((s) => s.ok === false);
      return new Response(
        JSON.stringify({ ok: failed.length === 0, verdict: failed.length ? failed[0] : "all steps passed", steps }, null, 2),
        { status: failed.length ? 500 : 200, headers: { "Content-Type": "application/json" } }
      );
    }

    /* ---- one-click webhook registration -------------------------------- */
    if (path === "/setup-webhook") {
      if (!env.WEBHOOK_SECRET || url.searchParams.get("key") !== env.WEBHOOK_SECRET) {
        return new Response(
          "Unauthorized — open /setup-webhook?key=YOUR_WEBHOOK_SECRET using the WEBHOOK_SECRET you set in the Worker.",
          { status: 401 }
        );
      }

      const issues = configIssues(env);
      if (issues.length) {
        return new Response(
          JSON.stringify({ ok: false, error: "Fix these settings first", issues }, null, 2),
          { status: 400, headers: { "Content-Type": "application/json" } }
        );
      }

      let channelCheck;
      try {
        channelCheck = { ok: true, numeric_id: await resolveChannelId(env) };
      } catch (err) {
        channelCheck = { ok: false, error: err.message };
      }

      const webhookUrl = `${url.origin}/webhook`;
      const res = await tgApi(env.BOT_TOKEN, "setWebhook", {
        url: webhookUrl,
        secret_token: env.WEBHOOK_SECRET,
        allowed_updates: ["message", "chat_member"],
        drop_pending_updates: true,
      });

      return new Response(
        JSON.stringify(
          {
            ok: Boolean(res.ok) && channelCheck.ok,
            webhookUrl,
            channel: channelCheck,
            vault_url: vaultUrlFor(env, url.origin, false),
            telegram_response: res,
          },
          null,
          2
        ),
        {
          status: res.ok && channelCheck.ok ? 200 : 400,
          headers: { "Content-Type": "application/json" },
        }
      );
    }

    /* ---- unknown path: say so instead of pretending --------------------- */
    if (!ROUTES.includes(path) ) {
      return new Response(
        JSON.stringify({
          build: BUILD,
          error: `unknown route ${path}`,
          routes: ROUTES,
          hint: "If you expected /selftest or /version here, the DEPLOYED worker.js is older than this build. Paste the new file and click Deploy.",
        }, null, 2),
        { status: 404, headers: { "Content-Type": "application/json" } }
      );
    }

    /* ---- webhook receiver ---------------------------------------------- */
    if (path !== "/webhook" || request.method !== "POST") {
      return new Response(statusPage(env, url.origin), {
        headers: { "Content-Type": "text/html; charset=utf-8" },
      });
    }

    const headerSecret = request.headers.get("X-Telegram-Bot-Api-Secret-Token");
    if (env.WEBHOOK_SECRET && headerSecret !== env.WEBHOOK_SECRET) {
      return new Response("Forbidden", { status: 403 });
    }

    const issues = configIssues(env);
    if (issues.length) {
      return new Response(`Config error: ${issues.join("; ")}`, { status: 500 });
    }

    let update;
    try {
      update = await request.json();
    } catch {
      return new Response("invalid JSON", { status: 400 });
    }
    // JSON.parse("null") / "5" / "\"str\"" all succeed but are not updates.
    if (!update || typeof update !== "object" || Array.isArray(update)) {
      return new Response("ignored: not an update object", { status: 200 });
    }

    try {
      return await handleUpdate(update, env, url);
    } catch (err) {
      // Log it, but answer 200. A 5xx makes Telegram re-deliver the same
      // update, so one blocked user / one 429 becomes an endless retry storm.
      console.error("update handler failed:", err && err.stack ? err.stack : err);
      // Do NOT echo err.message: a failed fetch puts the bot-token URL in it.
      return new Response("ok: error logged", { status: 200 });
    }
  },
};

/* --------------------------------------------------------- update handling */
async function handleUpdate(update, env, url) {
    const needed = parseInt(env.REQUIRED_INVITES || "3", 10);
    const vaultTitle = env.VAULT_REWARD_TITLE || "The Ultimate Free AI Vault";
    const vaultUrl = vaultUrlFor(env, url.origin);
    const handle = channelHandle(env);

    async function reply(chatId, payload) {
      const res = await tgApi(env.BOT_TOKEN, "sendMessage", { chat_id: chatId, ...payload });
      if (!res.ok) {
        // Loud on purpose: a silent failure is why /start can appear to do nothing.
        // Throwing here makes Telegram show the reason in getWebhookInfo.last_error_message.
        throw new Error(`sendMessage failed for ${chatId}: ${res.description || "unknown"} (${res.error_code || "?"})`);
      }
      return res;
    }

    /* =====================================================================
       A. /start, /stats, /leaderboard
       ===================================================================== */
    if (update.message && update.message.text) {
      const msg = update.message;
      const text = msg.text.trim();
      const user = msg.from;
      if (!user || user.is_bot) return new Response("ok");
      if (msg.chat?.type !== "private") return new Response("ok");

      const userKey = `user:${user.id}`;
      let userData = await env.REFERRAL_KV.get(userKey, { type: "json" });
      if (!userData) {
        userData = {
          user_id: user.id,
          first_name: user.first_name || "Builder",
          username: user.username || "",
          invite_link: "",
          invites_count: 0,
          vault_unlocked: false,
        };
      }
      // A legacy/garbage KV value (string, number, array) would make the next
      // property assignment throw and 500 every command this user ever sends.
      if (typeof userData !== "object" || Array.isArray(userData) || userData === null) {
        userData = {
          user_id: user.id,
          first_name: user.first_name || "Builder",
          username: user.username || "",
          invite_link: "",
          invites_count: 0,
          vault_unlocked: false,
        };
      } else {
        userData.first_name = user.first_name || userData.first_name;
        userData.username = user.username || userData.username;
      }

      if (text.startsWith("/start")) {
        const targetChannelId = await resolveChannelId(env);

        if (!userData.invite_link) {
          const linkRes = await tgApi(env.BOT_TOKEN, "createChatInviteLink", {
            chat_id: targetChannelId,
            name: `ref_${user.id}`,
            creates_join_request: false,
          });
          if (linkRes.ok && linkRes.result?.invite_link) {
            userData.invite_link = linkRes.result.invite_link;
            await env.REFERRAL_KV.put(`link:${userData.invite_link}`, String(user.id));
          }
        }
        await env.REFERRAL_KV.put(userKey, JSON.stringify(userData));

        const count = userData.invites_count;
        const bar = "🟩".repeat(Math.min(count, needed)) + "⬜".repeat(Math.max(needed - count, 0));
        const linkDisplay =
          userData.invite_link || "⚠️ Could not create a link — make the bot a channel admin.";

        const keyboard = [];
        if (count >= needed) {
          keyboard.push([{ text: "🔓 OPEN YOUR UNLOCKED AI VAULT", url: vaultUrl }]);
        }
        if (userData.invite_link) {
          const shareUrl = `https://t.me/share/url?url=${encodeURIComponent(
            userData.invite_link
          )}&text=${encodeURIComponent(
            "Daily free AI GitHub repos, local LLM tools & free API drops 🔥"
          )}`;
          keyboard.push([{ text: "🚀 Share Link With Friends (1-Tap)", url: shareUrl }]);
        }
        if (handle) {
          keyboard.push([{ text: "📢 Open Main AI Channel", url: `https://t.me/${handle}` }]);
        } else {
          keyboard.push([{ text: "📂 Open the Free AI Vault", url: vaultUrl }]);
        }

        await reply(msg.chat.id, {
          parse_mode: "HTML",
          disable_web_page_preview: true,
          text:
            `👋 <b>Welcome, ${escapeHtml(userData.first_name)}!</b>\n\n` +
            `Want instant access to <b>${escapeHtml(vaultTitle)}</b>?\n` +
            `<i>(curated free AI repos, free LLM API tiers, local AI tools &amp; prompt libraries)</i>\n\n` +
            `🎯 <b>Your Mission:</b> Invite <b>${needed} friends</b> using your personal link:\n` +
            `<code>${escapeHtml(linkDisplay)}</code>\n\n` +
            `📊 <b>Progress:</b> ${bar} (<b>${count}/${needed}</b> joined)\n\n` +
            `Commands: /stats | /leaderboard`,
          reply_markup: { inline_keyboard: keyboard },
        });
      } else if (text.startsWith("/stats")) {
        const count = userData.invites_count;
        const statusLine =
          count >= needed
            ? `✅ <b>UNLOCKED!</b> <a href="${escapeHtml(vaultUrl)}">Open ${escapeHtml(vaultTitle)}</a>`
            : `🔒 Invite <b>${needed - count}</b> more friend(s) to unlock the Vault!`;

        await reply(msg.chat.id, {
          parse_mode: "HTML",
          disable_web_page_preview: true,
          text:
            `📊 <b>Your Referral Stats</b>\n\n` +
            `• Verified invites: <b>${count}</b>\n` +
            `• Your link: <code>${escapeHtml(userData.invite_link || "Send /start first")}</code>\n\n` +
            statusLine,
        });
      } else if (text.startsWith("/leaderboard")) {
        const board = (await env.REFERRAL_KV.get("leaderboard", { type: "json" })) || [];
        if (!board.length) {
          await reply(msg.chat.id, {
            text: "🏆 No referrals yet — send /start and take the #1 spot!",
          });
        } else {
          const medals = ["🥇", "🥈", "🥉"];
          const lines = board.slice(0, 10).map((r, i) => {
            const badge = medals[i] || `<b>#${i + 1}</b>`;
            return `${badge} ${escapeHtml(r.name)} — <b>${r.count}</b> invites`;
          });
          await reply(msg.chat.id, {
            parse_mode: "HTML",
            text: `🏆 <b>Top Community Builders</b>\n\n` + lines.join("\n"),
          });
        }
      } else if (text.startsWith("/id")) {
        await reply(msg.chat.id, {
          text: `Your user id: ${user.id}\nChannel: ${channelUrl(env) || "(no username)"}`,
        });
      }
      return new Response("ok");
    }

    /* =====================================================================
       B. channel join tracking
       ===================================================================== */
    if (update.chat_member) {
      const ev = update.chat_member;
      const targetChannelId = await resolveChannelId(env);
      if (String(ev.chat?.id) !== String(targetChannelId)) return new Response("ok");

      const oldStatus = ev.old_chat_member?.status;
      const newStatus = ev.new_chat_member?.status;
      const joinedUser = ev.new_chat_member?.user;
      const usedLink = ev.invite_link?.invite_link;

      const joined =
        ["left", "kicked"].includes(oldStatus) &&
        ["member", "administrator"].includes(newStatus) &&
        joinedUser &&
        !joinedUser.is_bot &&
        usedLink;

      if (!joined) return new Response("ok");

      const referrerId = await env.REFERRAL_KV.get(`link:${usedLink}`);
      if (!referrerId || String(referrerId) === String(joinedUser.id)) return new Response("ok");

      // Anti-cheat: each invited account counts at most once, ever
      const joinKey = `joined:${joinedUser.id}`;
      if (await env.REFERRAL_KV.get(joinKey)) return new Response("ok");
      await env.REFERRAL_KV.put(joinKey, String(referrerId));

      const refUserKey = `user:${referrerId}`;
      const refData = await env.REFERRAL_KV.get(refUserKey, { type: "json" });
      if (!refData) return new Response("ok");

      refData.invites_count = (refData.invites_count || 0) + 1;

      let board = (await env.REFERRAL_KV.get("leaderboard", { type: "json" })) || [];
      board = board.filter((x) => String(x.user_id) !== String(referrerId));
      board.push({
        user_id: referrerId,
        name: refData.first_name || refData.username || "Builder",
        count: refData.invites_count,
      });
      board.sort((a, b) => b.count - a.count);
      await env.REFERRAL_KV.put("leaderboard", JSON.stringify(board.slice(0, 25)));

      if (refData.invites_count >= needed && !refData.vault_unlocked) {
        refData.vault_unlocked = true;
        await env.REFERRAL_KV.put(refUserKey, JSON.stringify(refData));
        await reply(referrerId, {
          parse_mode: "HTML",
          text:
            `🎉 <b>BOOM! Goal reached (${refData.invites_count}/${needed} invites)!</b>\n\n` +
            `You unlocked <b>${escapeHtml(vaultTitle)}</b>:\n` +
            `👉 <a href="${escapeHtml(vaultUrl)}">Open your AI Vault now</a>`,
        });
      } else {
        await env.REFERRAL_KV.put(refUserKey, JSON.stringify(refData));
        const left = Math.max(needed - refData.invites_count, 0);
        await reply(referrerId, {
          parse_mode: "HTML",
          text: `🙌 Someone just joined via your link! Progress: <b>${refData.invites_count}/${needed}</b> (${left} left to unlock the Vault).`,
        });
      }
      return new Response("ok");
    }

    return new Response("ok");
}
