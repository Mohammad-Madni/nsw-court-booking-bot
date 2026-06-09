import os

from celery import Celery
from celery.schedules import crontab

# ── Day name → crontab day_of_week number ─────────────────────────────────────
DAY_MAP = {
    'Monday': '1',
    'Tuesday': '2',
    'Wednesday': '3',
    'Thursday': '4',
    'Friday': '5',
    'Saturday': '6',
    'Sunday': '0',
}


def read_days(filepath: str = None) -> str:
    """
    Reads days from details.txt (one day per line, e.g. Monday\\nWednesday\\nSaturday)
    and returns a comma-separated crontab day_of_week string like '1,3,6'.
    """
    if filepath is None:
        filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'details.txt')

    if not os.path.exists(filepath):
        raise FileNotFoundError(f'details.txt not found at: {filepath}')

    with open(filepath, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]

    day_numbers = []
    for day in lines:
        if day not in DAY_MAP:
            raise ValueError(f'Unknown day "{day}" in details.txt. Use full names like Monday, Tuesday ...')
        day_numbers.append(DAY_MAP[day])

    if not day_numbers:
        raise ValueError('details.txt is empty — add at least one day.')

    result = ','.join(day_numbers)
    print(f'Scheduling for days: {", ".join(lines)}  →  crontab day_of_week={result}')
    return result


# ── Celery app ────────────────────────────────────────────────────────────────
app = Celery(
    'court_booking',
    broker='redis://localhost:6379/0',
    backend='redis://localhost:6379/0',
)


# ── Build Beat schedule from details.txt ──────────────────────────────────────
scheduled_days = read_days()

# America/Los_Angeles covers both PST (UTC-8) and PDT (UTC-7) automatically
# This is the correct timezone for Western Canada (Vancouver, BC) as well
app.conf.timezone = 'America/Vancouver'  # identical rules to LA, but semantically clearer
app.conf.enable_utc = True


app.conf.beat_schedule = {
    'book-court-7:59:30pm-pst': {
        'task': 'tasks.book_court_task',
        'schedule': crontab(
            hour=19,
            minute=59,          # fires at 7:59 PM — task sleeps 30s to hit 7:59:30
            day_of_week=scheduled_days,
        ),
        'options': {'expires': 120},
    },
}

@app.task(name='tasks.book_court_task')
def book_court_task():
    import time
    from datetime import datetime, timedelta
    from main import Automation

    start_time = datetime.now()
    end_time = start_time.replace(hour=20, minute=5, second=0, microsecond=0)

    # If somehow already past 8:05, skip
    if datetime.now() >= end_time:
        print("Missed booking window.")
        return

    target = datetime.today() + timedelta(days=6)
    target_str = f'{target.year}-{target.month}-{target.day}'

    print(f'[{datetime.now()}] Start booking attempts for: {target_str}')

    automation = Automation(file_path='settings.json')

    while datetime.now() < end_time:
        try:
            automation.get_date_details(date=target_str)
        except Exception as e:
            print(f'Error: {e}')

        # small delay to avoid hammering server too aggressively
        time.sleep(1)

    automation.driver.close()
    print(f'[{datetime.now()}] Stopped booking attempts at 8:05 PM')
