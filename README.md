# OpenClaw Work Automation

Connect your AI agent to the tools where work actually happens.

An installable [OpenClaw](https://github.com/openclaw/openclaw) skill that gives your AI assistant read-only access to **Gmail, Google Calendar, Google Drive (Meet transcripts), Telegram, Slack, and Obsidian** — enabling full situational awareness across your work.

## What This Does

Your AI agent gets context from everywhere:

| Integration | What It Provides |
|---|---|
| **Gmail** | Email threads, partner/client comms |
| **Google Calendar** | Meeting schedule, upcoming events |
| **Google Drive** | Meet transcripts (Gemini notes), shared docs |
| **Telegram** | Group chats, DMs, folder-organized channels |
| **Slack** | Team channels, threads, DMs |
| **Obsidian** | Personal notes, meeting notes (via Git sync) |

**All access is read-only.** Your credentials never leave your server.

## Install

```bash
openclaw skill install clydedevv/openclaw-work-automation
```

Or clone manually:

```bash
git clone https://github.com/clydedevv/openclaw-work-automation.git
```

## What's Included

- **SKILL.md** — Comprehensive setup guide your AI agent can follow step-by-step
- **scripts/** — Self-contained auth & monitoring scripts
  - `google-auth.py` — Google OAuth flow (Gmail + Calendar + Drive)
  - `telegram-auth.py` — Telegram user account auth with nohup-safe pattern
  - `slack-verify.py` — Slack token verification
  - `monitor.py` — Configurable multi-platform activity scanner
- **templates/** — Config templates (`.env.example`, `monitor-config.json`)

## Quick Start

1. Install the skill
2. Tell your AI agent: *"Set up my work integrations using the work automation skill"*
3. Follow the guided setup for each integration
4. Configure monitoring for your key chats and channels

## Example: What It Looks Like

**Morning briefing:**
> 🔍 Scanning last 8h...
> 🔴 NEEDS ATTENTION: Partner Group — 5 new msgs, mentioned you
> 🟡 OPEN QUESTIONS: Client Chat — 3 new msgs, awaiting your reply
> 🟢 QUIET: #general, #engineering, Team Chat

**Before a meeting:**
> Your AI pulls email threads with the attendee, recent Telegram messages, Slack mentions, and your Obsidian notes — generating a briefing automatically.

**After a meeting:**
> Meet transcript lands in Drive → AI extracts action items → cross-references with open threads.

## Who It's For

Anyone running OpenClaw who wants their AI to have real work context — not just what you manually paste in. Works for any role, any team, any company.

## Requirements

- [OpenClaw](https://docs.openclaw.ai) running on a server/VPS
- Python 3.12+
- Google Cloud project (free tier)
- Telegram API credentials (free)
- Slack workspace with a custom app

## Security

- All integrations are **read-only**
- Credentials stored on your server only
- No data exfiltration — all processing is local
- Each person runs their own instance

## Links

- [OpenClaw Documentation](https://docs.openclaw.ai)
- [OpenClaw GitHub](https://github.com/openclaw/openclaw)

---

*Setup time: ~1 hour end-to-end.*
