import json
import ssl_fix  # noqa: F401 — must run before urllib / requests / chromedriver
from time import sleep
from random import randint
from datetime import datetime, timedelta

import requests
# from undetected_chromedriver import Chrome
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException


def get_filtered_dates(days_list: list) -> list:
    result = []
    today = datetime.today()

    for i in range(6):
        current_date = today + timedelta(days=i)
        day_name = current_date.strftime('%A')

        if day_name in days_list:
            formatted_date = f'{current_date.year}-{current_date.month}-{current_date.day}'
            result.append(formatted_date)

    return result


class Automation:
    cookies = {
        'gametime': 'b61728793e2ccbbc03580cb3efc4feb0',
        'request_desktop': '1',
    }

    def __init__(self, file_path: str, headless: bool = False):
        self.token = None
        self.gametime = None
        self.headless = headless
        self.credentials = self.read_json(file_path=file_path)
        self.username = self.credentials.get('username')
        self.password = self.credentials.get('password')
        self.required_dates = get_filtered_dates(days_list=self.credentials.get('required_days', []))
        self.driver = None
        self.login()

    def login(self):
        options = uc.ChromeOptions()
        if self.headless:
            options.add_argument('--headless=new')
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--disable-gpu')
        # options.add_argument("--user-data-dir=./chrome_profile")
        # options.add_argument("--profile-directory=Default")
        self.driver = uc.Chrome(options=options, version_main=148)
        # self.driver = uc.Chrome(options=options, version_main=130)
        self.driver.get('https://nsw.gametime.net')
        if '/auth' in self.driver.current_url:
            self.browser_login()
        else:
            print('already logged in!')

        data = {
            'username': self.username,
            'password': self.password,
        }
        response = requests.post(url='https://nsw.gametime.net/auth/json-index', data=data)
        if token := response.json().get('token'):
            self.token = token
            self.gametime = response.cookies.get('gametime')
            print('Login successful!')

    def browser_login(self):
        self.driver.get(url='https://nsw.gametime.net/auth')
        sleep(randint(a=3, b=5))

        if self.is_element_exist(css_selector='#username'):
            self.driver.find_element(by=By.CSS_SELECTOR, value='#username').send_keys(self.username)
            sleep(randint(a=3, b=5))

        if self.is_element_exist(css_selector='#password'):
            self.driver.find_element(by=By.CSS_SELECTOR, value='#password').send_keys(self.password)
            sleep(randint(a=3, b=5))

        if self.is_element_exist(css_selector='[type="submit"]'):
            self.driver.find_element(by=By.CSS_SELECTOR, value='[type="submit"]').click()
            sleep(randint(a=3, b=5))

        print('Browser login successful!')

    @staticmethod
    def read_json(file_path: str) -> dict:
        with open(file_path, 'r') as file:
            return json.load(file)

    def get_date_details(self, date: str = '2026-06-14'):
        selenium_cookies = self.driver.get_cookies()
        self.cookies = {cookie['name']: cookie['value'] for cookie in selenium_cookies}

        params = {
            'group': '2',
        }
        response = requests.get(url=f'https://nsw.gametime.net/scheduling/index/jsoncourtdata/sport/2/date/{date}',
                                cookies=self.cookies, params=params)
        if rows := response.json().get('e', []):
            required_court_details = next(iter(rows), {})
            booked_courts = required_court_details.get('b', [])
            if len(booked_courts) == 11:
                print(f'All 11 time slots are un-available for date: {date}')
            else:
                list_to_dict_by_t = lambda data: {item['t']: item for item in data if 't' in item}
                booked_courts_in_dicts = list_to_dict_by_t(data=booked_courts)
                # required_courts_time_ids = [1230, 1155]
                # required_courts_time_ids = [1230] # for 8 pm
                # required_courts_time_ids = [1080] # for 6 pm
                required_courts_time_ids = [405] # for testing
                for required_courts_time_id in required_courts_time_ids:
                    if not (booked_courts_in_dicts.get(required_courts_time_id) or {}):
                        self.book_court(court_id=2, date=date, time=required_courts_time_id)
                        break
                    else:
                        print(f'Time slots are available for date: {date} but not for 8 PM time slot')

        all_times = [930, 1230, 780, 855, 480, 1155, 1080, 555, 705, 405, 630]

    def book_court(self, court_id: int = 2, date: str = '2026-6-14', time: int = 1230):
        url = f'https://nsw.gametime.net/scheduling/index/book/sport/2/court/{court_id}/date/{date}/time/{str(time)}'
        print(f'Court found for booking: {url}')

        self.driver.get(url=url)

        if '/scheduling/bookerror/index/sport' in self.driver.current_url:
            sleep(randint(a=3, b=5))
            print('Got error message on the page')
        else:
            if self.is_element_exist(css_selector='[name="players[2][name]"]'):
                self.driver.find_element(by=By.CSS_SELECTOR, value='[name="players[2][name]"]').send_keys('Guest')

            if self.is_element_exist(css_selector='[type="checkbox"][name="players[2][guest]"]'):
                self.driver.find_element(by=By.CSS_SELECTOR,
                                         value='[type="checkbox"][name="players[2][guest]"]').click()

            if self.is_element_exist(css_selector='#btnBook'):
                self.driver.find_element(by=By.CSS_SELECTOR, value='#btnBook').click()
                sleep(randint(a=3, b=5))
                self.driver.save_screenshot('book.png')

    def is_element_exist(self, css_selector='', xpath='', timeout=30):
        # Check whether the Element with the given CSS selector or XPATH exists on the page or not
        select_by = By.XPATH if xpath else By.CSS_SELECTOR
        selector = css_selector if css_selector else xpath
        try:
            WebDriverWait(self.driver, timeout).until(EC.visibility_of_element_located(
                (select_by, selector)))
            return True
        except NoSuchElementException:
            return False
        except TimeoutException:
            return False


def main():
    print('_' * 50)
    automation = Automation(file_path='settings.json')

    # Run for 5 days from today
    target_date = datetime.today() + timedelta(days=5)
    target_date_str = f'{target_date.year}-{target_date.month}-{target_date.day}'
    automation.get_date_details(date=target_date_str)

    print('_' * 50)


if __name__ == '__main__':
    main()
