import json
import os
import sys
import threading
import time
from datetime import datetime, timedelta
from typing import Callable, Optional

import requests

from main import Automation

# time_id = minutes from midnight (same values as main.py all_times)
ANY_SLOT_LABEL = 'Any available slot'

TIME_SLOTS = {
    405: '6:45 AM',
    480: '8:00 AM',
    555: '9:15 AM',
    630: '10:30 AM',
    705: '11:45 AM',
    780: '1:00 PM',
    855: '2:15 PM',
    930: '3:30 PM',
    1080: '6:00 PM',
    1155: '7:15 PM',
    1230: '8:30 PM',
}


def time_slot_label(time_id: int) -> str:
    label = TIME_SLOTS.get(time_id)
    return f'{label} (id {time_id})' if label else f'id {time_id}'


def get_app_dir() -> str:
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def get_settings_path() -> str:
    return os.path.join(get_app_dir(), 'settings.json')


def load_settings() -> dict:
    path = get_settings_path()
    if not os.path.exists(path):
        default = {
            'username': '',
            'password': '',
            'retry_interval_seconds': 2,
            'monitor_duration_minutes': 5,
            'target_days_ahead': 5,
            'court_id': 2,
            'time_slot_id': 1230,
            'book_any_slot': False,
            'headless': False,
            'scheduled_start': None,
        }
        save_settings(default)
        return default

    with open(path, 'r', encoding='utf-8') as file:
        return json.load(file)


def save_settings(settings: dict) -> None:
    path = get_settings_path()
    with open(path, 'w', encoding='utf-8') as file:
        json.dump(settings, file, indent=2)


def parse_scheduled_start(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def format_scheduled_start(dt: datetime) -> str:
    return dt.replace(second=0, microsecond=0).isoformat(timespec='seconds')


def sync_session_cookies(automation: Automation) -> dict:
    selenium_cookies = automation.driver.get_cookies()
    cookies = {cookie['name']: cookie['value'] for cookie in selenium_cookies}
    automation.cookies = cookies
    return cookies


def fetch_booked_times(cookies: dict, date: str) -> dict:
    response = requests.get(
        url=f'https://nsw.gametime.net/scheduling/index/jsoncourtdata/sport/2/date/{date}',
        cookies=cookies,
        params={'group': '2'},
        timeout=15,
    )
    response.raise_for_status()

    rows = response.json().get('e', [])
    if not rows:
        return {}

    booked_courts = next(iter(rows), {}).get('b', [])
    return {item['t']: item for item in booked_courts if 't' in item}


def is_slot_available(booked_by_time: dict, time_slot_id: int) -> bool:
    if len(booked_by_time) >= 11:
        return False
    return not booked_by_time.get(time_slot_id)


def find_any_available_slot(booked_by_time: dict) -> Optional[int]:
    if len(booked_by_time) >= 11:
        return None
    for time_slot_id in sorted(TIME_SLOTS.keys()):
        if not booked_by_time.get(time_slot_id):
            return time_slot_id
    return None


def booking_failed(automation: Automation) -> bool:
    url = automation.driver.current_url.lower()
    if '/scheduling/bookerror/' in url:
        return True

    page_lower = automation.driver.page_source.lower()
    error_phrases = (
        'oh no!',
        'there seems to have been a problem',
        'please try again at a later time',
    )
    return any(phrase in page_lower for phrase in error_phrases)


def is_booking_successful(automation: Automation) -> bool:
    if booking_failed(automation):
        return False
    if automation.is_element_exist(css_selector='#btnBook', timeout=3):
        return False
    return True


class BookingSession:
    def __init__(self, on_log: Optional[Callable[[str], None]] = None):
        self.on_log = on_log or print
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._scheduler_thread: Optional[threading.Thread] = None
        self._automation: Optional[Automation] = None
        self._scheduled_start: Optional[datetime] = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    @property
    def scheduled_start(self) -> Optional[datetime]:
        return self._scheduled_start

    def log(self, message: str) -> None:
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.on_log(f'[{timestamp}] {message}')

    def start_now(self) -> bool:
        if self.is_running:
            self.log('Bot is already running.')
            return False

        settings = load_settings()
        self._start_booking_thread(settings)
        return True

    def schedule(self, run_at: datetime) -> None:
        if run_at <= datetime.now():
            raise ValueError('Scheduled time must be in the future.')

        self._scheduled_start = run_at.replace(second=0, microsecond=0)
        settings = load_settings()
        settings['scheduled_start'] = format_scheduled_start(self._scheduled_start)
        save_settings(settings)

        if self._scheduler_thread and self._scheduler_thread.is_alive():
            self._stop_event.set()
            self._scheduler_thread.join(timeout=2)
            self._stop_event.clear()

        self._scheduler_thread = threading.Thread(
            target=self._wait_for_schedule,
            args=(self._scheduled_start,),
            daemon=True,
        )
        self._scheduler_thread.start()
        self.log(f'Scheduled to start at {self._scheduled_start.strftime("%Y-%m-%d %I:%M %p")}')

    def clear_schedule(self) -> None:
        self._scheduled_start = None
        settings = load_settings()
        settings['scheduled_start'] = None
        save_settings(settings)
        self.log('Schedule cleared.')

    def restore_schedule(self) -> None:
        settings = load_settings()
        scheduled = parse_scheduled_start(settings.get('scheduled_start'))
        if scheduled and scheduled > datetime.now():
            self._scheduled_start = scheduled
            self._scheduler_thread = threading.Thread(
                target=self._wait_for_schedule,
                args=(scheduled,),
                daemon=True,
            )
            self._scheduler_thread.start()
            self.log(
                f'Restored schedule for {scheduled.strftime("%Y-%m-%d %I:%M %p")}'
            )
        elif scheduled:
            settings['scheduled_start'] = None
            save_settings(settings)

    def stop(self) -> None:
        self._stop_event.set()
        self.log('Stop requested...')

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=30)

        if self._automation and self._automation.driver:
            try:
                self._automation.driver.quit()
            except Exception:
                pass

        self._automation = None
        self._thread = None
        self._stop_event.clear()
        self.log('Bot stopped.')

    def _wait_for_schedule(self, run_at: datetime) -> None:
        self.log(f'Waiting until {run_at.strftime("%Y-%m-%d %I:%M %p")}...')

        while not self._stop_event.is_set():
            remaining = (run_at - datetime.now()).total_seconds()
            if remaining <= 0:
                break
            time.sleep(min(1, remaining))

        if self._stop_event.is_set():
            return

        settings = load_settings()
        settings['scheduled_start'] = None
        save_settings(settings)
        self._scheduled_start = None

        if not self.is_running:
            self.log('Scheduled time reached — starting bot.')
            self._start_booking_thread(settings)

    def _start_booking_thread(self, settings: dict) -> None:
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_booking_loop,
            args=(settings,),
            daemon=True,
        )
        self._thread.start()

    def _run_booking_loop(self, settings: dict) -> None:
        retry_interval = int(settings.get('retry_interval_seconds', 2))
        monitor_minutes = int(settings.get('monitor_duration_minutes', 5))
        days_ahead = int(settings.get('target_days_ahead', 5))
        court_id = int(settings.get('court_id', 2))
        book_any_slot = bool(settings.get('book_any_slot', False))
        headless = bool(settings.get('headless', False))
        time_slot_id = int(settings.get('time_slot_id', 1230))

        target_date = datetime.today() + timedelta(days=days_ahead)
        target_date_str = f'{target_date.year}-{target_date.month}-{target_date.day}'
        end_time = datetime.now() + timedelta(minutes=monitor_minutes)

        self.log(f'Target booking date: {target_date_str} ({days_ahead} days ahead)')
        if book_any_slot:
            self.log(f'Court #{court_id} — book any available slot')
        else:
            self.log(f'Court #{court_id} — slot {time_slot_label(time_slot_id)}')
        browser_mode = 'headless' if headless else 'headful'
        self.log(
            f'Browser: {browser_mode}. Login once, then poll API every {retry_interval}s '
            f'for up to {monitor_minutes} min (same session).'
        )

        booked = False

        try:
            settings_path = get_settings_path()
            self.log('Logging in once and opening browser...')
            self._automation = Automation(file_path=settings_path, headless=headless)
            cookies = sync_session_cookies(self._automation)
            self.log('Session ready — monitoring API for available slots.')

            while datetime.now() < end_time and not self._stop_event.is_set() and not booked:
                try:
                    booked_by_time = fetch_booked_times(cookies=cookies, date=target_date_str)
                except requests.RequestException as exc:
                    self.log(f'API error: {exc} — refreshing session cookies.')
                    cookies = sync_session_cookies(self._automation)
                    self._interruptible_sleep(retry_interval)
                    continue

                slot_to_book: Optional[int] = None
                if book_any_slot:
                    slot_to_book = find_any_available_slot(booked_by_time)
                    if slot_to_book is None:
                        self.log(
                            f'No slots available on court #{court_id} for {target_date_str}.'
                        )
                    else:
                        self.log(
                            f'Found open slot: {time_slot_label(slot_to_book)} on court #{court_id}.'
                        )
                elif is_slot_available(booked_by_time, time_slot_id):
                    slot_to_book = time_slot_id
                    self.log(
                        f'{time_slot_label(time_slot_id)} is available on court #{court_id} — booking now.'
                    )
                else:
                    self.log(
                        f'{time_slot_label(time_slot_id)} is not available on court #{court_id} '
                        f'for {target_date_str}.'
                    )

                if slot_to_book is not None:
                    self._automation.book_court(
                        court_id=court_id,
                        date=target_date_str,
                        time=slot_to_book,
                    )
                    if is_booking_successful(self._automation):
                        booked = True
                        self.log(
                            f'Court #{court_id} booked at {time_slot_label(slot_to_book)}!'
                        )
                    else:
                        if booking_failed(self._automation):
                            self.log(
                                'Booking failed (server error or slot taken) — will retry.'
                            )
                        else:
                            self.log(
                                'Booking did not complete — will retry.'
                            )
                        cookies = sync_session_cookies(self._automation)

                if booked or self._stop_event.is_set():
                    break

                self.log(f'Next API check in {retry_interval}s...')
                self._interruptible_sleep(retry_interval)

            if booked:
                self.log('Booking complete.')
            elif self._stop_event.is_set():
                self.log('Monitoring stopped by user.')
            else:
                self.log(f'{monitor_minutes}-minute monitoring window ended without a booking.')
        except Exception as exc:
            self.log(f'Fatal error: {exc}')
        finally:
            if self._automation and self._automation.driver:
                try:
                    self._automation.driver.quit()
                except Exception:
                    pass
            self._automation = None
            self._thread = None

    def _interruptible_sleep(self, seconds: float) -> None:
        end = time.time() + seconds
        while time.time() < end:
            if self._stop_event.is_set():
                return
            time.sleep(0.2)
