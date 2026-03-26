import json
import os
import requests
from datetime import datetime, timedelta
import pytz

# =====================================================
# CONFIGURATION (Loaded from GitHub Secrets)
# =====================================================
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
DB_FILE = "calendar_db.json"
TIMEZONE = pytz.timezone("Asia/Kolkata")

def send_telegram(text):
    """Fires a message to your phone via Telegram API."""
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "Markdown"}
    try:
        response = requests.post(url, json=payload, timeout=15)
        return response.status_code == 200
    except Exception as e:
        print(f"Error sending Telegram: {e}")
        return False

def run_reminder_check():
    """
    Scans the JSON for events exactly 30 minutes away.
    Runs every 5 mins on GitHub Actions.
    """
    if not os.path.exists(DB_FILE):
        print("Database file not found. Skipping.")
        return False

    with open(DB_FILE, "r") as f:
        db = json.load(f)

    # Current time in IST (Match your laptop's timezone)
    now = datetime.now(TIMEZONE)
    any_updated = False

    for eid, info in db.items():
        try:
            # 1. Parse Event Time
            event_time_str = f"{info['date']} {info['time']}"
            event_dt = datetime.strptime(event_time_str, "%Y-%m-%d %H:%M")
            event_dt = TIMEZONE.localize(event_dt)

            # 2. Check if already notified
            if info.get("notified", False):
                continue

            # 3. Logic: Trigger if we are in the 30-35 minute window before the event
            # This window covers the 5-minute cron delay of GitHub Actions
            time_diff = event_dt - now
            minutes_remaining = time_diff.total_seconds() / 60

            if 25 <= minutes_remaining <= 35:
                print(f"🚀 Triggering notification for: {info['title']}")
                
                msg = (
                    f"🔔 *REMINDER*: {info['title']}\n"
                    f"⏰ Starts in ~30 minutes ({info['time']})\n"
                    f"📝 {info.get('description', 'No description provided.')}"
                )
                
                if send_telegram(msg):
                    db[eid]["notified"] = True
                    any_updated = True
        
        except Exception as e:
            print(f"Error processing event {eid}: {e}")

    # 4. If we notified someone, save the state back to Git
    if any_updated:
        with open(DB_FILE, "w") as f:
            json.dump(db, f, indent=4)
        return True
    
    return False

if __name__ == "__main__":
    updated = run_reminder_check()
    # If updated is True, the GitHub Action YAML will commit and push the JSON
    if updated:
        print("STATE_UPDATED")
