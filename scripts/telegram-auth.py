#!/usr/bin/env python3
"""
Telegram User Account Auth for OpenClaw Work Automation
========================================================
Authenticates your personal Telegram account using Telethon.
Uses a file-based code exchange pattern safe for nohup/background execution.

Prerequisites:
  1. Get API credentials at https://my.telegram.org → API development tools
  2. pip install telethon python-dotenv

⚠️  CRITICAL: Telegram blocks login codes that appear in any Telegram message.
    If you paste the code in a TG chat (even Saved Messages), the login attempt
    will be blocked with "this code was previously shared by your account."
    
    Solutions:
    - Spell the code in words and convert ("seven one five three nine" → 71539)
    - Use the file-based exchange below (write to auth_code.txt)
    - Add an offset (+1 to last digit) and communicate that

Usage (interactive):
  python3 telegram-auth.py

Usage (nohup / background — recommended for OpenClaw):
  nohup python3 telegram-auth.py --background &
  # Wait for status.txt to say "waiting"
  cat status.txt
  # Write the code you received (DO NOT share via Telegram!)
  echo "71539" > auth_code.txt
  # Check result
  cat status.txt

Environment (or edit values below):
  TELEGRAM_API_ID        Your API ID
  TELEGRAM_API_HASH      Your API hash
  TELEGRAM_PHONE         Phone number with country code
  TELEGRAM_SESSION_NAME  Session file name (default: my_session)
"""

import asyncio
import argparse
import os
import sys

try:
    from telethon import TelegramClient
    from telethon.tl.functions.messages import GetDialogFiltersRequest
except ImportError:
    print("Missing dependencies. Install with:")
    print("  pip install telethon python-dotenv")
    sys.exit(1)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

API_ID = os.environ.get('TELEGRAM_API_ID', '')
API_HASH = os.environ.get('TELEGRAM_API_HASH', '')
PHONE = os.environ.get('TELEGRAM_PHONE', '')
SESSION = os.environ.get('TELEGRAM_SESSION_NAME', 'my_session')


def check_config():
    missing = []
    if not API_ID:
        missing.append('TELEGRAM_API_ID')
    if not API_HASH:
        missing.append('TELEGRAM_API_HASH')
    if not PHONE:
        missing.append('TELEGRAM_PHONE')
    if missing:
        print(f"Error: Missing config: {', '.join(missing)}")
        print("Set them as environment variables or in a .env file.")
        sys.exit(1)


async def list_chats_and_folders(client):
    """List Telegram folders and recent chats."""
    print("\n📁 Telegram Folders:")
    print("-" * 40)
    try:
        result = await client(GetDialogFiltersRequest())
        for f in result.filters:
            title = getattr(f, 'title', None)
            if title:
                t = getattr(title, 'text', title)
                peers = getattr(f, 'include_peers', [])
                print(f"  📂 {t} ({len(peers)} chats)")
    except Exception as e:
        print(f"  Could not list folders: {e}")

    print("\n💬 Recent Chats (last 20):")
    print("-" * 40)
    async for dialog in client.iter_dialogs(limit=20):
        icon = '👤' if dialog.is_user else ('📢' if dialog.is_channel else '👥')
        print(f"  {icon} {dialog.name} (ID: {dialog.id})")


async def interactive_auth():
    """Standard interactive authentication."""
    check_config()
    client = TelegramClient(SESSION, int(API_ID), API_HASH)
    await client.connect()

    if await client.is_user_authorized():
        me = await client.get_me()
        print(f"✅ Already authenticated as {me.first_name} (@{me.username})")
        await list_chats_and_folders(client)
        await client.disconnect()
        return

    result = await client.send_code_request(PHONE)
    print("📲 Login code sent to your Telegram app.")
    print()
    print("⚠️  DO NOT share this code via any Telegram message!")
    print("    Telegram will detect it and block the login.")
    print()
    code = input("Enter the code: ").strip()

    try:
        await client.sign_in(PHONE, code, phone_code_hash=result.phone_code_hash)
    except Exception as e:
        if 'two-step' in str(e).lower() or '2fa' in str(e).lower():
            password = input("2FA password required: ").strip()
            await client.sign_in(password=password)
        else:
            raise

    me = await client.get_me()
    print(f"\n✅ Authenticated as {me.first_name} (@{me.username})")
    print(f"Session saved to {SESSION}.session")

    await list_chats_and_folders(client)
    await client.disconnect()


async def background_auth():
    """File-based auth for nohup/background execution."""
    check_config()
    client = TelegramClient(SESSION, int(API_ID), API_HASH)
    await client.connect()

    if await client.is_user_authorized():
        me = await client.get_me()
        with open('status.txt', 'w') as f:
            f.write(f'OK: Already authenticated as {me.first_name} (@{me.username})')
        await client.disconnect()
        return

    result = await client.send_code_request(PHONE)

    # Signal that we're waiting for the code
    with open('status.txt', 'w') as f:
        f.write('waiting')

    # Remove any stale code file
    if os.path.exists('auth_code.txt'):
        os.remove('auth_code.txt')

    # Poll for auth_code.txt (up to 3 minutes)
    code = None
    for i in range(180):
        if os.path.exists('auth_code.txt'):
            with open('auth_code.txt') as f:
                code = f.read().strip()
            os.remove('auth_code.txt')
            break
        await asyncio.sleep(1)

    if not code:
        with open('status.txt', 'w') as f:
            f.write('ERROR: Timed out waiting for auth_code.txt (3 min)')
        await client.disconnect()
        return

    try:
        await client.sign_in(PHONE, code, phone_code_hash=result.phone_code_hash)
    except Exception as e:
        with open('status.txt', 'w') as f:
            f.write(f'ERROR: {e}')
        await client.disconnect()
        return

    me = await client.get_me()
    with open('status.txt', 'w') as f:
        f.write(f'OK: {me.first_name} (@{me.username})')

    await client.disconnect()


def main():
    parser = argparse.ArgumentParser(description='Telegram Auth for OpenClaw')
    parser.add_argument('--background', action='store_true',
                        help='Background mode: file-based code exchange (for nohup)')
    args = parser.parse_args()

    if args.background:
        asyncio.run(background_auth())
    else:
        asyncio.run(interactive_auth())


if __name__ == '__main__':
    main()
