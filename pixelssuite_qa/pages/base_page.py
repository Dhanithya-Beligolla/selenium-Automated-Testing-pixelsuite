from __future__ import annotations

import time

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

from pixelssuite_qa.config import DEFAULT_TIMEOUT
from pixelssuite_qa.utils.dom import DomHelper


class BasePage:
    def __init__(self, driver: WebDriver):
        self.driver = driver
        self.wait = WebDriverWait(driver, DEFAULT_TIMEOUT)
        self.dom = DomHelper(driver)

    def wait_for_ready(self) -> None:
        self.wait.until(lambda d: d.execute_script("return document.readyState") == "complete")
        time.sleep(0.8)

    def dismiss_common_popups(self) -> None:
        for label in ["Accept", "I Agree", "OK", "Got it", "Close", "No thanks"]:
            try:
                elems = self.dom.deep_clickables_by_text([label], only_visible=True)
                if elems:
                    self.dom.safe_click(elems[0])
                    time.sleep(0.3)
                    return
            except Exception:
                continue

    def open_url(self, url: str) -> None:
        self.driver.get(url)
        self.wait_for_ready()
        self.dismiss_common_popups()
