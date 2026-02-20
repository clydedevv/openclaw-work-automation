#!/usr/bin/env python3
"""
Slack Token Verification for OpenClaw Work Automation
=====================================================
Verifies a Slack User OAuth Token (xoxp-...) and lists accessible channels.

Prerequisites:
  1. Create a Slack App at https://api.slack.com/apps
  2. Add User Token Scopes: channels:history, channels:read, groups:history,
     groups:read, im:history, im:read, users:read
  3. Install to workspace → copy User OAuth Token
  4. pip install slack-sdk python-dotenv

Usage:
  python3 slack-verify.py                          # Uses SLACK_USER_TOKEN env var
  python3 slack-verify.py --token xoxp-your-token  # Pass token directly
"""

import argparse
import os
import sys

try:
    from slack_sdk import WebClient
    from slack_sdk.errors import SlackApiError
except ImportError:
    print("Missing dependencies. Install with:")
    print("  pip install slack-sdk python-dotenv")
    sys.exit(1)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def verify_slack(token):
    client = WebClient(token=token)

    # Auth test
    try:
        auth = client.auth_test()
    except SlackApiError as e:
        print(f"❌ Auth failed: {e.response['error']}")
        sys.exit(1)

    print(f"✅ Authenticated as {auth['user']} @ {auth['team']}")
    print(f"   User ID: {auth['user_id']}")
    print(f"   Team ID: {auth['team_id']}")

    # List channels
    print("\n📋 Accessible Channels:")
    print("-" * 40)
    try:
        result = client.conversations_list(
            types='public_channel,private_channel', limit=100)
        channels = sorted(result['channels'], key=lambda c: c['name'])
        for ch in channels:
            icon = '🔒' if ch.get('is_private') else '#'
            member = '✓' if ch.get('is_member') else ' '
            print(f"  [{member}] {icon} {ch['name']} (ID: {ch['id']})")
        print(f"\n  Total: {len(channels)} channels")
    except SlackApiError as e:
        print(f"  Could not list channels: {e.response['error']}")

    # Test reading a message
    print("\n💡 Copy the channel IDs you want to monitor into monitor-config.json")


def main():
    parser = argparse.ArgumentParser(description='Slack Token Verification')
    parser.add_argument('--token', type=str, help='Slack User OAuth Token (xoxp-...)')
    args = parser.parse_args()

    token = args.token or os.environ.get('SLACK_USER_TOKEN', '')
    if not token:
        print("Error: No token provided.")
        print("Set SLACK_USER_TOKEN env var or pass --token")
        sys.exit(1)

    if not token.startswith('xoxp-'):
        print("Warning: Token doesn't start with 'xoxp-'. Make sure you're using a User OAuth Token.")

    verify_slack(token)


if __name__ == '__main__':
    main()
