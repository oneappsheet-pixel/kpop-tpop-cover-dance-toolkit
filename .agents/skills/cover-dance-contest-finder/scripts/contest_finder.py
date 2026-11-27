#!/usr/bin/env python3
"""
K-Pop & T-Pop Cover Dance Contest Finder (Facebook & Instagram Edition + Python Email Notifier)
Queries Google News RSS specifically indexed from `site:facebook.com` and `site:instagram.com`
for K-Pop & T-Pop Cover Dance competitions, auditions, and event announcements in Thailand,
sorts newest first, exports a structured Markdown report (upcoming_contests.md),
and optionally sends a formatted HTML email alert via Python `smtplib`.
"""

import argparse
import datetime
import html
import os
import re
import smtplib
import ssl
import sys
import time
import urllib.parse
from email.message import EmailMessage
from typing import Any, Dict, List

import feedparser
import requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "th-TH,th;q=0.9,en-US;q=0.8,en;q=0.7",
}

DEFAULT_FB_QUERIES = [
    'site:facebook.com "Cover Dance" 2026',
    'site:facebook.com "Cover Dance" รับสมัคร OR ประกวด',
    'site:facebook.com "Cover Dance Contest"',
    'site:facebook.com "T-Pop" "Cover Dance"',
]

DEFAULT_IG_QUERIES = [
    'site:instagram.com "Cover Dance"',
    'site:instagram.com "Cover Dance" ประกวด OR รับสมัคร',
    'site:instagram.com "Cover Dance Contest"',
    'site:instagram.com "K-Pop" "Cover Dance" Thailand',
]


def load_dotenv_file(dotenv_path: str = ".env") -> None:
    """Lightweight .env file loader (no external dependency required)."""
    if not os.path.exists(dotenv_path):
        return
    with open(dotenv_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v


def fetch_social_rss(query: str, platform: str, max_items: int = 15) -> List[Dict[str, Any]]:
    """Query Google News RSS for `site:facebook.com` or `site:instagram.com` posts."""
    encoded = urllib.parse.quote(query)
    url = f"https://news.google.com/rss/search?q={encoded}&hl=th&gl=TH&ceid=TH:th"
    results: List[Dict[str, Any]] = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=12)
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)
        for entry in feed.entries:
            title = html.unescape(entry.get("title", "")).strip()
            link = entry.get("link", "").strip()
            published = entry.get("published", "").strip()
            pub_parsed = entry.get("published_parsed")
            ts = time.mktime(pub_parsed) if pub_parsed else 0.0

            source = platform
            if " - " in title:
                title_part, src_part = title.rsplit(" - ", 1)
                if src_part.strip().lower() in ("facebook", "instagram", "meta"):
                    title = title_part.strip()
                    source = src_part.strip()

            title = re.sub(r"\s+", " ", title).strip()
            if not title:
                continue

            results.append(
                {
                    "title": title,
                    "platform": platform,
                    "source": source,
                    "published": published,
                    "timestamp": ts,
                    "url": link,
                    "query": query,
                }
            )
            if len(results) >= max_items:
                break
    except Exception as exc:
        print(f"[WARN] RSS search failed for '{query}': {exc}", file=sys.stderr)
    return results


def deduplicate_and_sort(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Deduplicate items by normalized title prefix and sort newest first."""
    seen = set()
    unique = []
    for item in items:
        norm = re.sub(r"\W+", "", item["title"].lower())[:45]
        if not norm or norm in seen:
            continue
        seen.add(norm)
        unique.append(item)
    unique.sort(key=lambda x: x.get("timestamp", 0.0), reverse=True)
    return unique


def format_date_short(item: Dict[str, Any]) -> str:
    """Format timestamp as YYYY-MM-DD if available."""
    ts = item.get("timestamp", 0.0)
    if ts > 0:
        return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
    return item.get("published", "-")


def format_markdown_report(fb_items: List[Dict[str, Any]], ig_items: List[Dict[str, Any]]) -> str:
    """Format discovered Facebook & Instagram Cover Dance posts into Markdown."""
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    lines = [
        "# ตารางข่าวแข่ง K-Pop & T-Pop Cover Dance (เฉพาะ Facebook & Instagram)",
        f"> อัปเดตข้อมูลล่าสุดเมื่อ: `{now_str}` (กรองเฉพาะโพสต์จาก **Facebook** และ **Instagram** และเรียงจากใหม่สุดไปเก่าสุด)",
        "",
        f"## 1. โพสต์รับสมัครและงานแข่งบน Facebook (`{len(fb_items)}` รายการ)",
        "",
    ]

    if not fb_items:
        lines.append("_ไม่พบโพสต์ Facebook จากคำค้นหาปัจจุบัน_")
    else:
        lines.append("| ลำดับ | วันที่โพสต์ | รายละเอียดโพสต์รับสมัคร / งานแข่ง (Facebook) | ลิงก์โพสต์ |")
        lines.append("| :---: | :---: | :--- | :---: |")
        for idx, it in enumerate(fb_items, 1):
            t = it["title"].replace("|", "\\|")
            if len(t) > 180:
                t = t[:177] + "..."
            d = format_date_short(it)
            u = it["url"]
            lines.append(f"| {idx} | `{d}` | **{t}** | [เปิดดู FB]({u}) |")

    lines.extend(
        [
            "",
            "---",
            "",
            f"## 2. โพสต์และ Reels งานแข่งบน Instagram (`{len(ig_items)}` รายการ)",
            "",
        ]
    )

    if not ig_items:
        lines.append("_ไม่พบโพสต์ Instagram จากคำค้นหาปัจจุบัน_")
    else:
        lines.append("| ลำดับ | วันที่โพสต์ | รายละเอียดโพสต์รับสมัคร / งานแข่ง (Instagram) | ลิงก์โพสต์ |")
        lines.append("| :---: | :---: | :--- | :---: |")
        for idx, it in enumerate(ig_items, 1):
            t = it["title"].replace("|", "\\|")
            if len(t) > 180:
                t = t[:177] + "..."
            d = format_date_short(it)
            u = it["url"]
            lines.append(f"| {idx} | `{d}` | **{t}** | [เปิดดู IG]({u}) |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. ลิงก์ค้นหาฟีดสดบนแอป Facebook & Instagram (Real-Time Search Shortcuts)",
            "- **Facebook (กดเพื่อดูโพสต์ล่าสุดในแอป/เว็บ Facebook):**",
            "  - [ค้นหาโพสต์: รับสมัคร Cover Dance 2026](https://www.facebook.com/search/posts/?q=%E0%B8%A3%E0%B8%B1%E0%B8%9A%E0%B8%AA%E0%B8%A1%E0%B8%B1%E0%B8%84%E0%B8%A3%20Cover%20Dance%202026)",
            "  - [ค้นหาโพสต์: ประกวด Cover Dance ชิงเงินรางวัล](https://www.facebook.com/search/posts/?q=%E0%B8%9B%E0%B8%A3%E0%B8%B0%E0%B8%81%E0%B8%A7%E0%B8%94%20Cover%20Dance%20%E0%B8%8A%E0%B8%B4%E0%B8%87%E0%B9%80%E0%B8%87%E0%B8%B4%E0%B8%99%E0%B8%A3%E0%B8%B2%E0%B8%87%E0%B8%A7%E0%B8%B1%E0%B8%A5)",
            "  - [ค้นหาโพสต์: T-Pop Cover Dance Contest](https://www.facebook.com/search/posts/?q=T-Pop%20Cover%20Dance%20Contest)",
            "- **Instagram (กดเพื่อดูแฮชแท็กงานแข่งใน IG):**",
            "  - [#ประกวดcoverdance](https://www.instagram.com/explore/tags/%E0%B8%9B%E0%B8%A3%E0%B8%B0%E0%B8%81%E0%B8%A7%E0%B8%94coverdance/)",
            "  - [#coverdancecontest](https://www.instagram.com/explore/tags/coverdancecontest/)",
            "  - [#kpopcoverdancethailand](https://www.instagram.com/explore/tags/kpopcoverdancethailand/)",
            "",
        ]
    )
    return "\n".join(lines)


def format_html_email(fb_items: List[Dict[str, Any]], ig_items: List[Dict[str, Any]]) -> str:
    """Build a responsive HTML email table with clickable Facebook & Instagram links."""
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    def build_rows(items: List[Dict[str, Any]], btn_label: str, btn_color: str) -> str:
        if not items:
            return '<tr><td colspan="4" style="padding:10px;text-align:center;">ไม่พบรายการ</td></tr>'
        rows = []
        for idx, it in enumerate(items, 1):
            t = html.escape(it["title"][:180])
            d = html.escape(format_date_short(it))
            u = html.escape(it["url"])
            rows.append(
                f"<tr>"
                f'<td style="padding:8px;border:1px solid #ddd;text-align:center;">{idx}</td>'
                f'<td style="padding:8px;border:1px solid #ddd;white-space:nowrap;">{d}</td>'
                f'<td style="padding:8px;border:1px solid #ddd;">{t}</td>'
                f'<td style="padding:8px;border:1px solid #ddd;text-align:center;">'
                f'<a href="{u}" style="background:{btn_color};color:#fff;padding:5px 10px;'
                f'text-decoration:none;border-radius:4px;display:inline-block;font-size:12px;">{btn_label}</a>'
                f"</td></tr>"
            )
        return "\n".join(rows)

    fb_rows = build_rows(fb_items, "เปิด FB", "#1877F2")
    ig_rows = build_rows(ig_items, "เปิด IG", "#E1306C")

    return f"""<!DOCTYPE html>
<html>
<body style="font-family:'Segoe UI',Tahoma,sans-serif;color:#222;line-height:1.5;max-width:850px;margin:0 auto;padding:16px;">
  <h2 style="color:#d63384;margin-bottom:4px;">💃 แจ้งเตือนข่าวแข่ง K-Pop &amp; T-Pop Cover Dance (Facebook &amp; IG)</h2>
  <p style="color:#666;font-size:13px;margin-top:0;">อัปเดตล่าสุดเมื่อ: <strong>{now_str}</strong></p>

  <h3 style="color:#1877F2;border-bottom:2px solid #1877F2;padding-bottom:4px;">1. โพสต์รับสมัครและงานแข่งบน Facebook ({len(fb_items)} รายการ)</h3>
  <table style="border-collapse:collapse;width:100%;font-size:13px;margin-bottom:24px;">
    <thead>
      <tr style="background:#f1f5f9;">
        <th style="padding:8px;border:1px solid #ddd;width:45px;">#</th>
        <th style="padding:8px;border:1px solid #ddd;width:95px;">วันที่โพสต์</th>
        <th style="padding:8px;border:1px solid #ddd;text-align:left;">รายละเอียดโพสต์</th>
        <th style="padding:8px;border:1px solid #ddd;width:85px;">ลิงก์</th>
      </tr>
    </thead>
    <tbody>
      {fb_rows}
    </tbody>
  </table>

  <h3 style="color:#E1306C;border-bottom:2px solid #E1306C;padding-bottom:4px;">2. โพสต์และ Reels งานแข่งบน Instagram ({len(ig_items)} รายการ)</h3>
  <table style="border-collapse:collapse;width:100%;font-size:13px;margin-bottom:20px;">
    <thead>
      <tr style="background:#fdf2f8;">
        <th style="padding:8px;border:1px solid #ddd;width:45px;">#</th>
        <th style="padding:8px;border:1px solid #ddd;width:95px;">วันที่โพสต์</th>
        <th style="padding:8px;border:1px solid #ddd;text-align:left;">รายละเอียดโพสต์</th>
        <th style="padding:8px;border:1px solid #ddd;width:85px;">ลิงก์</th>
      </tr>
    </thead>
    <tbody>
      {ig_rows}
    </tbody>
  </table>
</body>
</html>"""


def send_email_alert(
    fb_items: List[Dict[str, Any]],
    ig_items: List[Dict[str, Any]],
    report_md: str,
    email_to: str,
    email_from: str,
    smtp_password: str,
    smtp_host: str = "smtp.gmail.com",
    smtp_port: int = 587,
) -> None:
    """Send the cover dance contest report via Python smtplib (STARTTLS or SSL)."""
    now_date = datetime.datetime.now().strftime("%Y-%m-%d")
    msg = EmailMessage()
    msg["Subject"] = f"[Cover Dance Alert] อัปเดตข่าวแข่ง K-Pop & T-Pop ล่าสุด ({now_date})"
    msg["From"] = email_from
    msg["To"] = email_to

    msg.set_content(report_md)
    html_body = format_html_email(fb_items, ig_items)
    msg.add_alternative(html_body, subtype="html")

    # Gmail App Passwords are shown with spaces ("abcd efgh ijkl mnop"); strip them and stray whitespace
    smtp_password = "".join(smtp_password.split())
    email_from = email_from.strip()

    def _send_ssl() -> None:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(smtp_host, 465, context=context, timeout=30) as server:
            server.login(email_from, smtp_password)
            server.send_message(msg)

    def _send_starttls() -> None:
        context = ssl.create_default_context()
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(email_from, smtp_password)
            server.send_message(msg)

    attempts = [_send_ssl] if smtp_port == 465 else [_send_starttls, _send_ssl]
    last_exc: Exception = RuntimeError("No SMTP attempt made")
    for attempt in attempts:
        try:
            attempt()
            print(f"[OK] Sent email notification successfully to: {email_to}")
            return
        except smtplib.SMTPAuthenticationError as exc:
            raise SystemExit(
                f"[ERROR] Gmail rejected the login for {email_from}: {exc}. "
                "Use a 16-character Gmail App Password (not your normal password) "
                "from https://myaccount.google.com/apppasswords"
            )
        except (smtplib.SMTPServerDisconnected, OSError) as exc:
            print(f"[WARN] SMTP attempt '{attempt.__name__}' failed: {exc}", file=sys.stderr)
            last_exc = exc

    raise SystemExit(
        f"[ERROR] Could not send email via {smtp_host}: {last_exc}. "
        f"Check that SMTP_PASSWORD is a valid 16-character App Password for {email_from} "
        f"(password length after removing spaces: {len(smtp_password)})."
    )


def main() -> None:
    load_dotenv_file(".env")

    parser = argparse.ArgumentParser(description="Find K-Pop & T-Pop Cover Dance Contests on Facebook & Instagram")
    parser.add_argument(
        "--fb-queries",
        nargs="+",
        default=DEFAULT_FB_QUERIES,
        help="Facebook search queries (site:facebook.com)",
    )
    parser.add_argument(
        "--ig-queries",
        nargs="+",
        default=DEFAULT_IG_QUERIES,
        help="Instagram search queries (site:instagram.com)",
    )
    parser.add_argument(
        "-o", "--output",
        default="upcoming_contests.md",
        help="Output Markdown file path (default: upcoming_contests.md)",
    )
    parser.add_argument(
        "--max-per-platform",
        type=int,
        default=20,
        help="Maximum items to include per platform (default: 20)",
    )
    # Email notification options
    parser.add_argument(
        "--send-email",
        action="store_true",
        help="Send an HTML email notification with the discovered contests",
    )
    parser.add_argument(
        "--email-to",
        default=os.environ.get("ALERT_EMAIL_TO", ""),
        help="Recipient email address (or set ALERT_EMAIL_TO in .env)",
    )
    parser.add_argument(
        "--email-from",
        default=os.environ.get("SMTP_USER", ""),
        help="Sender SMTP email address (or set SMTP_USER in .env; defaults to --email-to)",
    )
    parser.add_argument(
        "--smtp-password",
        default=os.environ.get("SMTP_PASSWORD", ""),
        help="SMTP password or Gmail App Password (or set SMTP_PASSWORD in .env)",
    )
    parser.add_argument(
        "--smtp-host",
        default=os.environ.get("SMTP_HOST", "smtp.gmail.com"),
        help="SMTP server hostname (default: smtp.gmail.com)",
    )
    parser.add_argument(
        "--smtp-port",
        type=int,
        default=int(os.environ.get("SMTP_PORT", "587")),
        help="SMTP server port (default: 587 for TLS, or 465 for SSL)",
    )
    args = parser.parse_args()

    fb_raw: List[Dict[str, Any]] = []
    for q in args.fb_queries:
        fb_raw.extend(fetch_social_rss(q, platform="Facebook", max_items=15))

    ig_raw: List[Dict[str, Any]] = []
    for q in args.ig_queries:
        ig_raw.extend(fetch_social_rss(q, platform="Instagram", max_items=15))

    fb_items = deduplicate_and_sort(fb_raw)[: args.max_per_platform]
    ig_items = deduplicate_and_sort(ig_raw)[: args.max_per_platform]

    report_md = format_markdown_report(fb_items, ig_items)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(report_md)

    print(f"[OK] Saved {len(fb_items)} Facebook posts and {len(ig_items)} Instagram posts to: {args.output}")

    if args.send_email or args.email_to:
        recipient = args.email_to
        sender = args.email_from or recipient
        password = args.smtp_password
        if not recipient or not password:
            print(
                "[ERROR] To send email via Python, provide --email-to and --smtp-password "
                "(or set ALERT_EMAIL_TO, SMTP_USER, and SMTP_PASSWORD in .env).",
                file=sys.stderr,
            )
            sys.exit(1)
        send_email_alert(
            fb_items=fb_items,
            ig_items=ig_items,
            report_md=report_md,
            email_to=recipient,
            email_from=sender,
            smtp_password=password,
            smtp_host=args.smtp_host,
            smtp_port=args.smtp_port,
        )


if __name__ == "__main__":
    main()
