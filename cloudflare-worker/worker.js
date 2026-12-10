/**
 * 24/7 Serverless Telegram Referral & Vault Gatekeeper Bot (Cloudflare Worker)
 * ============================================================================
 * 100% FREE (100,000 requests/day, no credit card needed, runs 24/7 while your antiX PC is off!)
 *
 * Required Cloudflare Worker Environment Variables (Settings -> Variables) & KV Binding:
 *   - KV Namespace Binding named:  REFERRAL_KV
 *   - BOT_TOKEN                 :  Your @BotFather token
 *   - WEBHOOK_SECRET            :  Any random password string (e.g. my_secret_9921)
 *   - TARGET_CHANNEL_ID         :  Your Channel ID (e.g. -1001234567890)
 *   - TARGET_CHANNEL_USERNAME   :  @YourAIChannel
 *   - REQUIRED_INVITES          :  3
 *   - VAULT_REWARD_URL          :  https://your-github-username.github.io/ai-vault/
 *   - VAULT_REWARD_TITLE        :  The 100+ Free AI Repos & Prompts Vault (2026)
 *
 * One-Time Webhook Setup (Just open this URL in your browser after deploying):
 *   https://<your-worker>.workers.dev/setup-webhook?key=<YOUR_WEBHOOK_SECRET>
 */

/**
 * Resolves TARGET_CHANNEL_ID to a numeric id.
 * Accepts: -1001234567890 | @publicusername | publicusername | https://t.me/publicusername
 * The Bot API accepts @username for public channels, but chat_member join events
 * only carry numeric ids — so we resolve once and cache it in KV.
 */
async function resolveChannelId(env) {
  const raw = String(env.TARGET_CHANNEL_ID || env.TARGET_CHANNEL_USERNAME || "").trim();
  if (!raw) throw new Error("TARGET_CHANNEL_ID / TARGET_CHANNEL_USERNAME is not set");

  if (/^-?\d{5,}$/.test(raw)) return raw; // already numeric

  const cached = await env.REFERRAL_KV.get("resolved:channel_id");
  if (cached) return cached;

  let want = raw;
  const m = raw.match(/(?:t\.me|telegram\.me|telegram\.dog)\/([A-Za-z][A-Za-z0-9_]{3,})/);
  if (m) want = "@" + m[1];
  else if (!want.startsWith("@")) want = "@" + want;

  const res = await tgApi(env.BOT_TOKEN, "getChat", { chat_id: want });
  if (!res.ok || !res.result?.id) {
    throw new Error(
      `Could not resolve channel ${want}: ${res.description || "unknown error"}. ` +
      "Check the username is public and the bot was added to the channel."
    );
  }
  const id = String(res.result.id);
  await env.REFERRAL_KV.put("resolved:channel_id", id);
  return id;
}

function escapeHtml(str = "") {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function tgApi(botToken, method, body) {
  const resp = await fetch(`https://api.telegram.org/bot${botToken}/${method}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return resp.json();
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    // 1-Click Browser Route to Register Telegram Webhook (including chat_member join events!)
    if (url.pathname === "/setup-webhook") {
      if (url.searchParams.get("key") !== env.WEBHOOK_SECRET) {
        return new Response("Unauthorized: pass ?key=YOUR_WEBHOOK_SECRET", { status: 401 });
      }
      const webhookUrl = `${url.origin}/webhook`;
      let channelCheck;
      try {
        channelCheck = { ok: true, numeric_id: await resolveChannelId(env) };
      } catch (err) {
        channelCheck = { ok: false, error: err.message };
      }
      const res = await tgApi(env.BOT_TOKEN, "setWebhook", {
        url: webhookUrl,
        secret_token: env.WEBHOOK_SECRET,
        allowed_updates: ["message", "chat_member"],
      });
      return new Response(
        JSON.stringify({ ok: true, webhookUrl, channel: channelCheck, telegram_response: res }, null, 2),
        {
        headers: { "Content-Type": "application/json" },
        }
      );
    }

    if (url.pathname !== "/webhook" || request.method !== "POST") {
      return new Response("🚀 AI Radar 24/7 Serverless Referral Bot is ONLINE.");
    }

    // Verify request genuinely came from Telegram
    const headerSecret = request.headers.get("X-Telegram-Bot-Api-Secret-Token");
    if (env.WEBHOOK_SECRET && headerSecret !== env.WEBHOOK_SECRET) {
      return new Response("Forbidden", { status: 403 });
    }

    const update = await request.json();
    let targetChannelId;
    try {
      targetChannelId = await resolveChannelId(env);
    } catch (err) {
      return new Response(`⚠️ ${err.message}`, { status: 500 });
    }
    const needed = parseInt(env.REQUIRED_INVITES || "3", 10);
    const channelUsername = env.TARGET_CHANNEL_USERNAME || "@YourAIChannel";
    const vaultTitle = env.VAULT_REWARD_TITLE || "The 100+ Secret AI Repos & Prompts Vault";
    const vaultUrl = env.VAULT_REWARD_URL || "https://github.com/trending";

    // =========================================================================
    // A. Handle /start, /stats, /leaderboard in Private Chat
    // =========================================================================
    if (update.message && update.message.text) {
      const msg = update.message;
      const text = msg.text.trim();
      const user = msg.from;
      if (!user || user.is_bot) return new Response("ok");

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
      } else {
        userData.first_name = user.first_name || userData.first_name;
        userData.username = user.username || userData.username;
      }

      if (text.startsWith("/start")) {
        // Generate personal tracked invite link if not created yet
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
        const linkDisplay = userData.invite_link || `(Make sure Bot is Admin in ${channelUsername}!)`;
        const shareUrl = `https://t.me/share/url?url=${encodeURIComponent(
          linkDisplay
        )}&text=${encodeURIComponent(
          "Found an awesome Telegram channel dropping daily free AI GitHub repos & local LLM tools 🔥"
        )}`;

        const keyboard = [
          [{ text: "🚀 Share Link With Friends (1-Tap)", url: shareUrl }],
          [{ text: "📢 Open Main AI Channel", url: `https://t.me/${channelUsername.replace("@", "")}` }],
        ];
        if (count >= needed) {
          keyboard.unshift([{ text: "🔓 OPEN YOUR UNLOCKED AI VAULT", url: vaultUrl }]);
        }

        await tgApi(env.BOT_TOKEN, "sendMessage", {
          chat_id: msg.chat.id,
          parse_mode: "HTML",
          disable_web_page_preview: true,
          text:
            `👋 <b>Welcome, ${escapeHtml(userData.first_name)}!</b>\n\n` +
            `Want instant access to <b>${escapeHtml(vaultTitle)}</b>?\n` +
            `<i>(100+ curated free AI repos, free LLM API keys, local AI tools &amp; system prompts)</i>\n\n` +
            `🎯 <b>Your Mission:</b> Invite <b>${needed} friends</b> using your unique link:\n` +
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

        await tgApi(env.BOT_TOKEN, "sendMessage", {
          chat_id: msg.chat.id,
          parse_mode: "HTML",
          disable_web_page_preview: true,
          text:
            `📊 <b>Your Referral Stats</b>\n\n` +
            `• Verified Invites: <b>${count}</b>\n` +
            `• Personal Link: <code>${escapeHtml(userData.invite_link || "Send /start first")}</code>\n\n` +
            statusLine,
        });
      } else if (text.startsWith("/leaderboard")) {
        const board = (await env.REFERRAL_KV.get("leaderboard", { type: "json" })) || [];
        if (!board.length) {
          await tgApi(env.BOT_TOKEN, "sendMessage", {
            chat_id: msg.chat.id,
            text: "🏆 No referrals yet — send /start and take the #1 spot!",
          });
        } else {
          const medals = ["🥇", "🥈", "🥉"];
          const lines = board.slice(0, 10).map((r, i) => {
            const badge = medals[i] || `<b>#${i + 1}</b>`;
            return `${badge} ${escapeHtml(r.name)} — <b>${r.count}</b> invites`;
          });
          await tgApi(env.BOT_TOKEN, "sendMessage", {
            chat_id: msg.chat.id,
            parse_mode: "HTML",
            text: `🏆 <b>Top Community Builders</b>\n\n` + lines.join("\n"),
          });
        }
      }
    }

    // =========================================================================
    // B. Track Real Channel Joins Automatically (24/7 via Webhook!)
    // =========================================================================
    if (update.chat_member) {
      const ev = update.chat_member;
      if (String(ev.chat?.id) !== String(targetChannelId)) {
        return new Response("ok");
      }

      const oldStatus = ev.old_chat_member?.status;
      const newStatus = ev.new_chat_member?.status;
      const joinedUser = ev.new_chat_member?.user;
      const usedLink = ev.invite_link?.invite_link;

      if (
        ["left", "kicked"].includes(oldStatus) &&
        ["member", "administrator"].includes(newStatus) &&
        joinedUser &&
        !joinedUser.is_bot &&
        usedLink
      ) {
        const referrerId = await env.REFERRAL_KV.get(`link:${usedLink}`);
        if (!referrerId || String(referrerId) === String(joinedUser.id)) {
          return new Response("ok");
        }

        // Anti-cheat: ensure each invited user is only ever counted once
        const joinKey = `joined:${joinedUser.id}`;
        const alreadyCounted = await env.REFERRAL_KV.get(joinKey);
        if (alreadyCounted) return new Response("ok");

        await env.REFERRAL_KV.put(joinKey, String(referrerId));

        const refUserKey = `user:${referrerId}`;
        const refData = await env.REFERRAL_KV.get(refUserKey, { type: "json" });
        if (!refData) return new Response("ok");

        refData.invites_count = (refData.invites_count || 0) + 1;

        // Update top-25 leaderboard in KV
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
          await tgApi(env.BOT_TOKEN, "sendMessage", {
            chat_id: referrerId,
            parse_mode: "HTML",
            text:
              `🎉 <b>BOOM! Goal Reached (${refData.invites_count}/${needed} invites)!</b>\n\n` +
              `You unlocked <b>${escapeHtml(vaultTitle)}</b>:\n` +
              `👉 <a href="${escapeHtml(vaultUrl)}">Click Here to Access the Full AI Vault</a>`,
          });
        } else {
          await env.REFERRAL_KV.put(refUserKey, JSON.stringify(refData));
          const left = Math.max(needed - refData.invites_count, 0);
          await tgApi(env.BOT_TOKEN, "sendMessage", {
            chat_id: referrerId,
            parse_mode: "HTML",
            text: `🙌 Someone just joined via your link! Progress: <b>${refData.invites_count}/${needed}</b> (${left} left to unlock the Vault).`,
          });
        }
      }
    }

    return new Response("ok");
  },
};
