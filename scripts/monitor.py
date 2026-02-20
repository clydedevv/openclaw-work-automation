#!/usr/bin/env python3
"""
Work Automation Monitor — Scans Telegram + Slack for items needing attention.
=============================================================================
Configurable via monitor-config.json. Outputs a structured priority report.

Prerequisites:
  pip install telethon slack-sdk python-dotenv

Usage:
  python3 monitor.py                              # Scan last 6 hours (default)
  python3 monitor.py --hours 12                    # Scan last 12 hours
  python3 monitor.py --config path/to/config.json  # Custom config
  python3 monitor.py --json                        # JSON output only
"""

import asyncio
import argparse
import json
import os
import sys
from datetime import datetime, timezone, timedelta

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Lazy imports — only import what's configured
def get_telethon():
    from telethon import TelegramClient
    return TelegramClient

def get_slack():
    from slack_sdk import WebClient
    return WebClient


def load_config(config_path):
    if not os.path.exists(config_path):
        print(f"Error: Config file not found: {config_path}")
        print("Copy templates/monitor-config.json and fill in your chat/channel IDs.")
        sys.exit(1)
    with open(config_path) as f:
        return json.load(f)


async def scan_telegram(config, hours_back):
    """Scan configured Telegram chats for activity."""
    tg_config = config.get('telegram', {})
    chats = tg_config.get('chats', {})
    if not chats:
        return []

    session = tg_config.get('session_path', os.environ.get('TELEGRAM_SESSION_NAME', 'my_session'))
    api_id = int(os.environ.get('TELEGRAM_API_ID', 0))
    api_hash = os.environ.get('TELEGRAM_API_HASH', '')

    if not api_id or not api_hash:
        return [{'error': 'TELEGRAM_API_ID / TELEGRAM_API_HASH not set'}]

    TelegramClient = get_telethon()
    client = TelegramClient(session, api_id, api_hash)
    await client.connect()

    if not await client.is_user_authorized():
        await client.disconnect()
        return [{'error': 'Telegram not authenticated. Run telegram-auth.py first.'}]

    your_name = config.get('your_name', '').lower()
    aliases = [a.lower() for a in config.get('your_aliases', [])]
    search_terms = [your_name] + aliases if your_name else aliases

    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours_back)
    report = []

    for name, chat_id in chats.items():
        try:
            messages = await client.get_messages(chat_id, limit=20)
            new_msgs = [m for m in messages if m.date and m.date > cutoff and m.text]

            if not new_msgs:
                continue

            # Check for @mentions
            mentions_you = any(
                any(term in (m.text or '').lower() for term in search_terms)
                for m in new_msgs if not m.out
            ) if search_terms else False

            # Check if you've responded to latest
            latest_other = None
            you_responded = False
            for m in new_msgs:
                if not m.out and not latest_other:
                    latest_other = m
                if m.out and latest_other:
                    you_responded = True
                    break

            has_questions = any('?' in (m.text or '') for m in new_msgs if not m.out)

            priority = 'high' if mentions_you else ('medium' if has_questions and not you_responded else 'low')

            report.append({
                'source': 'telegram',
                'chat': name,
                'new_messages': len(new_msgs),
                'latest_from': getattr(new_msgs[0].sender, 'first_name', '?') if new_msgs[0].sender and not new_msgs[0].out else 'You',
                'latest_text': (new_msgs[0].text or '')[:150],
                'mentions_you': mentions_you,
                'has_questions': has_questions,
                'needs_response': bool(latest_other and not you_responded),
                'priority': priority,
            })
        except Exception as e:
            report.append({'source': 'telegram', 'chat': name, 'error': str(e)})

    await client.disconnect()
    return report


def scan_slack(config, hours_back):
    """Scan configured Slack channels for activity."""
    slack_config = config.get('slack', {})
    channels = slack_config.get('channels', {})
    if not channels:
        return []

    token = os.environ.get('SLACK_USER_TOKEN', '')
    if not token:
        return [{'error': 'SLACK_USER_TOKEN not set'}]

    WebClient = get_slack()
    client = WebClient(token=token)

    your_name = config.get('your_name', '').lower()
    aliases = [a.lower() for a in config.get('your_aliases', [])]
    search_terms = [your_name] + aliases if your_name else aliases

    cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours_back)).timestamp()
    report = []

    for name, channel_id in channels.items():
        try:
            result = client.conversations_history(channel=channel_id, oldest=str(cutoff), limit=20)
            messages = result.get('messages', [])

            if not messages:
                continue

            mention_count = sum(
                1 for m in messages
                if any(term in m.get('text', '').lower() for term in search_terms)
            ) if search_terms else 0

            priority = 'high' if mention_count else ('medium' if len(messages) > 5 else 'low')

            report.append({
                'source': 'slack',
                'channel': name,
                'new_messages': len(messages),
                'mentions_you': mention_count,
                'latest_text': (messages[0].get('text', ''))[:150],
                'priority': priority,
            })
        except Exception as e:
            report.append({'source': 'slack', 'channel': name, 'error': str(e)})

    return report


def print_report(tg_report, slack_report, hours):
    """Print a human-readable report."""
    print(f"🔍 Work Monitor — scanning last {hours}h")
    print(f"⏰ {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")

    for label, report, name_key in [
        ("📱 TELEGRAM", tg_report, 'chat'),
        ("💼 SLACK", slack_report, 'channel'),
    ]:
        print(f"\n{label}")
        print("-" * 40)

        high = [r for r in report if r.get('priority') == 'high']
        medium = [r for r in report if r.get('priority') == 'medium']
        low = [r for r in report if r.get('priority') == 'low']
        errors = [r for r in report if 'error' in r]

        if errors:
            for r in errors:
                print(f"  ⚠️  {r.get(name_key, '?')}: {r['error']}")

        if high:
            print("\n  🔴 NEEDS ATTENTION:")
            for r in high:
                print(f"    {r[name_key]} — {r['new_messages']} new msgs, mentioned you")
                if r.get('latest_text'):
                    print(f"      Latest: {r['latest_text'][:100]}")

        if medium:
            print("\n  🟡 ACTIVE / OPEN QUESTIONS:")
            for r in medium:
                needs = "⚠️ awaiting reply" if r.get('needs_response') else "FYI"
                print(f"    {r[name_key]} — {r['new_messages']} new msgs ({needs})")
                if r.get('latest_text'):
                    print(f"      Latest: {r['latest_text'][:100]}")

        if low:
            names = ', '.join(r[name_key] for r in low)
            print(f"\n  🟢 QUIET: {names}")

        if not any([high, medium, low]) and not errors:
            print("  No new activity")

    # Summary
    all_items = tg_report + slack_report
    print(f"\n📊 SUMMARY")
    print("-" * 40)
    print(f"🔴 Needs attention: {sum(1 for r in all_items if r.get('priority') == 'high')}")
    print(f"🟡 Active threads:  {sum(1 for r in all_items if r.get('priority') == 'medium')}")
    print(f"🟢 Quiet:           {sum(1 for r in all_items if r.get('priority') == 'low')}")


async def main():
    parser = argparse.ArgumentParser(description='Work Automation Monitor')
    parser.add_argument('--hours', type=int, default=6, help='Hours to look back (default: 6)')
    parser.add_argument('--config', type=str, default='templates/monitor-config.json', help='Config file path')
    parser.add_argument('--json', action='store_true', help='Output JSON only')
    parser.add_argument('--output', type=str, default='latest-scan.json', help='JSON output path')
    args = parser.parse_args()

    config = load_config(args.config)
    hours = args.hours or config.get('hours_back', 6)

    tg_report = await scan_telegram(config, hours)
    slack_report = scan_slack(config, hours)

    full_report = {
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'hours_scanned': hours,
        'telegram': tg_report,
        'slack': slack_report,
    }

    # Save JSON
    output_path = config.get('report_output', args.output)
    with open(output_path, 'w') as f:
        json.dump(full_report, f, indent=2, default=str)

    if args.json:
        print(json.dumps(full_report, indent=2, default=str))
    else:
        print_report(tg_report, slack_report, hours)
        print(f"\n📄 Full report saved to {output_path}")


if __name__ == '__main__':
    asyncio.run(main())
