# 🚀 Launch Kit — Your Ai Radar is live, now get members

Everything technical is done. This is the human-facing half: what to paste in the channel, how
to test the referral loop, and what to do in the first 7 days.

---

## 1. Verify the referral loop (2 minutes, do this first)

The bot works — but referral *credit* is a separate mechanism and it's the one that can quietly
misbehave. Test it now, while you remember the setup:

| Step | Where | Expected |
|---|---|---|
| 1 | Account A (pretty ari) → `@yourairadarbot` → `/start` | Progress bar `0/3` + your personal `t.me/+…` link + 2 buttons |
| 2 | Copy that link → open in Account B (or a friend's phone) | Joins the channel |
| 3 | Back in Account A | DM: *"🙌 Someone just joined via your link! 1/3 (2 left…)"* |
| 4 | Account A → `/leaderboard` | `🥇 pretty ari — 1 invites` |
| 5 | Account B → join/leave/join again | **No second DM** (anti-cheat: each account counts once) |
| 6 | Account A → `/stats` | `Verified invites: 1` |

If step 3 never arrives, the bot isn't an admin with **Invite users via link** — that's the only
permission join tracking depends on.

---

## 2. Channel bio (copy-paste)

Telegram bio limit is 120 characters for usernames/bios — keep it under:

```
Daily free AI repos, local LLM tools & free API keys. No fluff, no paywall.
🎁 Free 132-tool AI Vault → @yourairadarbot
```

---

## 3. Pinned post (pin this, it's your funnel)

> **📌 Welcome to Your Ai Radar**
>
> Every day I post **free AI tools, trending GitHub repos and free API keys** — the stuff people
> normally charge $29/mo newsletters for. No affiliate spam, no "buy my course".
>
> **🎁 Free for members: The Ultimate Free AI Vault**
> 132 hand-picked resources — local LLM runtimes, free LLM API tiers, agent frameworks, prompt
> libraries, self-hosted tools and free 24/7 hosting.
>
> **How to unlock it (free):**
> 1. Open 👉 @yourairadarbot and press **Start**
> 2. Share your personal invite link with **3 friends**
> 3. Get the Vault link instantly — forever
>
> Already a builder? Reply to any post with what you're building. I read everything.

Why this works: it converts passive readers into referrers using a reward you already finished
building, and it costs you nothing per unlock.

---

## 4. First post (announce the bot, then let automation take over)

> 🔥 **Your Ai Radar is live**
>
> I'm curating free AI repos daily — and giving away a vault of 132 free AI resources.
>
> Today's example: `magnitudedev/magnitude` — an inference engine that spreads models across your
> GPU, RAM and SSD so they run on a normal laptop. 15k stars, +1.6k today.
>
> 👉 Unlock the Vault: @yourairadarbot

After this, Engine 1 posts a fresh repo **every 4 hours** on its own. Don't announce more; let the
stream do the work.

---

## 5. First 7 days

| Day | Task | Why |
|---|---|---|
| 1 | Pin the post, set bio, test the referral loop | converts the traffic you already have |
| 1 | Post the announcement | gives the bot a reason to exist publicly |
| 2 | Add the channel to **3 Telegram directories** (tgstat.com, telemetr.io, telegramchannels.me) | free discovery, 10 min |
| 3 | Answer 5 questions in 2 AI/Dev communities — link the channel only when relevant | the Engine 3 listener was built for this; do it by hand first |
| 4 | Ask your first 10 subscribers: *"what tool do you wish existed?"* | content that gets shared, and your first product idea |
| 5 | Post a "free API keys, ranked" thread | highest-saving format in this niche |
| 6 | Cross-post today's best repo to X/Reddit (r/LocalLLaMA) with the Vault as the hook | external traffic source |
| 7 | Check numbers: subs, `/start` count, referral completion | see §7 before changing anything |

---

## 6. When to switch monetization on

In this order — each step needs the previous one to be true:

| Trigger | Enable | How |
|---|---|---|
| 100+ subs | **Affiliate button** on posts | GitHub secret `AFFILIATE_URL` + `AFFILIATE_BUTTON_TEXT`. Only a link you've confirmed works (the code refuses `example.com`). |
| 500+ subs | **Free → Pro Vault** ($9–19) | Put a Gumroad/Lemon Squeezy link at the top of `vault/index.html`, rebuild with `python3 build_worker.py`, redeploy |
| 1,000+ subs | **Telegram ad revenue** | Channel Settings → Monetization |
| 2,500+ subs | **Sponsored posts** ($40–150) | Rate card in the bio; list on Telega.io / Collaborator.pro |
| any size | **Done-for-you builds** | "I'll set up your Telegram growth bot" — $150–500 each. You now know how; this is the fastest money. |

Don't do all five at once. The first one that pays is usually the last one.

---

## 7. Numbers that actually matter

Look at these weekly, not daily:

| Metric | Healthy | If it's bad |
|---|---|---|
| Subs/day | +5–20 in month 1 | posting cadence or niche too broad |
| `/start` ÷ channel views | 2–5% | pinned post isn't clear, or Vault hook is weak |
| Referrals ÷ `/start` | 10–30% | 3 invites is too many — drop `REQUIRED_INVITES` to 2 |
| Vault unlocks | ≈ referrals ÷ 3 | links broken, or the reward isn't desirable |
| Unsubscribes per post | < 0.3% | too many posts — change cron from `*/4` to `*/8` |

`REQUIRED_INVITES` lives in the Worker's variables; changing it takes one edit + Deploy.

---

## 8. Housekeeping (2 min, once)

- [ ] Update your local `.env` with the **current** token (`./set_secrets.sh`) — it still holds the revoked one, so `airadar start` would fail locally
- [ ] Push the newest files to your repo: `./sync_into_repo.sh <unzipped-suite>` then `git push`
- [ ] Rotate `WEBHOOK_SECRET` eventually — it's in this chat's history (harmless: it can only re-register *your own* webhook)
- [ ] Keep the channel's admin settings unchanged — `Invite users via link` is what makes referrals countable
