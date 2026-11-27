---
name: cover-dance-contest-finder
description: >-
  Search, track, and summarize K-Pop and T-Pop Cover Dance competition news,
  auditions, prize pools, registration deadlines, and event schedules in
  Thailand exclusively from Facebook and Instagram posts, and send HTML email
  notifications via Python SMTP. Use this skill whenever the user asks to find
  cover dance contests (หาข่าวแข่งโคฟเวอร์แดนซ์ / ประกวดเต้น K-Pop / T-Pop /
  Random Play Dance), check upcoming auditions at shopping malls or festivals,
  generate an updated contest tracker table (upcoming_contests.md), or email
  contest alerts.
---

# K-Pop & T-Pop Cover Dance Contest Finder Skill (`cover-dance-contest-finder`)

This skill discovers and summarizes **K-Pop and T-Pop Cover Dance competitions, auditions, and Random Play Dance events in Thailand** exclusively from **Facebook (`site:facebook.com`)** and **Instagram (`site:instagram.com`)**, sorted from newest to oldest, and can send formatted HTML email alerts via Python (`smtplib`).

---

## Workflow

### Step 1: Run the Contest Finder CLI Script
Note that `contest_finder.py` queries live RSS feeds for `site:facebook.com` and `site:instagram.com` (and optionally connects to an SMTP server). Try running in the sandbox first; if network access is blocked inside the sandbox, run with `BypassSandbox: true`.

```powershell
python ".agents/skills/cover-dance-contest-finder/scripts/contest_finder.py" -o "upcoming_contests.md"
```

### Step 2: Send Email Notification via Python (`smtplib`)
If the user wants the contest report sent to their email:
1. Check if `.env` exists in the workspace root (`ALERT_EMAIL_TO`, `SMTP_USER`, `SMTP_PASSWORD`).
2. Run `contest_finder.py` with `--send-email` (or pass `--email-to` and `--smtp-password` directly):

```powershell
python ".agents/skills/cover-dance-contest-finder/scripts/contest_finder.py" `
  -o "upcoming_contests.md" `
  --send-email
```
