#!/usr/bin/env python3
"""
Google OAuth Setup for OpenClaw Work Automation
================================================
Authenticates with Gmail, Calendar, and Drive (read-only).
Saves token.json for persistent access.

Prerequisites:
  1. Create a Google Cloud project at https://console.cloud.google.com
  2. Enable Gmail API, Google Calendar API, Google Drive API
  3. Create OAuth2 Desktop credentials → download as credentials.json
  4. pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client

Usage:
  python3 google-auth.py                        # Interactive: generates URL, prompts for redirect URL
  python3 google-auth.py --url-only              # Just print the auth URL
  python3 google-auth.py --exchange "http://..."  # Exchange a redirect URL for tokens
  python3 google-auth.py --verify                # Verify existing token.json works

Environment:
  GOOGLE_CREDENTIALS_FILE  Path to credentials.json (default: credentials.json)
  GOOGLE_TOKEN_FILE        Path to save token.json (default: token.json)
"""

import argparse
import json
import os
import sys

# CRITICAL: Must set before importing google libs.
# The redirect URI is http://localhost (not https), which triggers InsecureTransportError without this.
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

try:
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
except ImportError:
    print("Missing dependencies. Install with:")
    print("  pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client")
    sys.exit(1)

SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/calendar.readonly',
    'https://www.googleapis.com/auth/drive.readonly',
]

CREDS_FILE = os.environ.get('GOOGLE_CREDENTIALS_FILE', 'credentials.json')
TOKEN_FILE = os.environ.get('GOOGLE_TOKEN_FILE', 'token.json')


def get_flow():
    if not os.path.exists(CREDS_FILE):
        print(f"Error: {CREDS_FILE} not found.")
        print("Download OAuth2 Desktop credentials from Google Cloud Console.")
        sys.exit(1)
    flow = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)
    flow.redirect_uri = 'http://localhost'
    return flow


def generate_auth_url():
    flow = get_flow()
    auth_url, _ = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent'
    )
    print("Open this URL in your browser:")
    print()
    print(auth_url)
    print()
    print("After authorizing, you'll be redirected to http://localhost/?code=...")
    print("The page won't load — that's expected.")
    print("Copy the FULL URL from your browser's address bar.")
    return flow


def exchange_code(flow, redirect_url):
    flow.fetch_token(authorization_response=redirect_url)
    creds = flow.credentials
    token_data = {
        'token': creds.token,
        'refresh_token': creds.refresh_token,
        'token_uri': creds.token_uri,
        'client_id': creds.client_id,
        'client_secret': creds.client_secret,
        'scopes': list(creds.scopes),
    }
    with open(TOKEN_FILE, 'w') as f:
        json.dump(token_data, f, indent=2)
    print(f"Token saved to {TOKEN_FILE}")
    return creds


def verify():
    if not os.path.exists(TOKEN_FILE):
        print(f"Error: {TOKEN_FILE} not found. Run auth first.")
        sys.exit(1)

    creds = Credentials.from_authorized_user_file(TOKEN_FILE)

    # Gmail
    gmail = build('gmail', 'v1', credentials=creds)
    profile = gmail.users().getProfile(userId='me').execute()
    print(f"✅ Gmail: {profile['emailAddress']} ({profile.get('messagesTotal', '?')} messages)")

    # Calendar
    cal = build('calendar', 'v3', credentials=creds)
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    events = cal.events().list(calendarId='primary', timeMin=now, maxResults=5, singleEvents=True, orderBy='startTime').execute()
    print(f"✅ Calendar: {len(events.get('items', []))} upcoming events")
    for ev in events.get('items', [])[:3]:
        start = ev['start'].get('dateTime', ev['start'].get('date'))
        print(f"   - {start}: {ev.get('summary', '(no title)')}")

    # Drive
    drive = build('drive', 'v3', credentials=creds)
    files = drive.files().list(pageSize=5, orderBy='modifiedTime desc', fields='files(id,name,mimeType,modifiedTime)').execute()
    print(f"✅ Drive: {len(files.get('files', []))} recent files")
    for f in files.get('files', [])[:3]:
        print(f"   - {f['name']} ({f['mimeType'].split('.')[-1]})")

    print("\nAll integrations working! 🎉")


def main():
    parser = argparse.ArgumentParser(description='Google OAuth for OpenClaw Work Automation')
    parser.add_argument('--url-only', action='store_true', help='Just print the auth URL')
    parser.add_argument('--exchange', type=str, help='Exchange a redirect URL for tokens')
    parser.add_argument('--verify', action='store_true', help='Verify existing token.json')
    args = parser.parse_args()

    if args.verify:
        verify()
    elif args.url_only:
        generate_auth_url()
    elif args.exchange:
        flow = get_flow()
        # Regenerate URL to initialize flow state
        flow.authorization_url(access_type='offline', include_granted_scopes='true', prompt='consent')
        exchange_code(flow, args.exchange)
        verify()
    else:
        # Interactive mode
        flow = generate_auth_url()
        print()
        redirect_url = input("Paste the full redirect URL here: ").strip()
        exchange_code(flow, redirect_url)
        print()
        verify()


if __name__ == '__main__':
    main()
