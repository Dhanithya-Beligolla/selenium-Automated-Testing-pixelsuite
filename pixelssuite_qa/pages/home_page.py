from __future__ import annotations

import time
from selenium.webdriver.common.by import By

from pixelssuite_qa.config import BASE_URL, HOME_TOOL_LABELS
from pixelssuite_qa.pages.base_page import BasePage


class HomePage(BasePage):
    def open(self) -> None:
        self.open_url(BASE_URL)

    def verify_home_loaded(self) -> bool:
        title = self.driver.title.lower()
        return "pixel" in title or self.dom.page_contains_any_text(["PixelsSuite", "Rotate", "Image"])

    def visible_tool_groups(self) -> list[str]:
        found: list[str] = []
        for group in HOME_TOOL_LABELS:
            if self.dom.deep_clickables_by_text(group, only_visible=True):
                found.append(group[0])
        return found

    def open_tool(self, labels: list[str]) -> None:
        if self.driver.current_url != BASE_URL:
            self.open()
        text_variants = list(dict.fromkeys(labels))
        for text in text_variants:
            try:
                buttons = self.driver.find_elements(By.XPATH, f"//button[contains(normalize-space(.), {self.dom._xpath_literal(text)})]")
            except Exception:
                buttons = []
            if not buttons:
                continue
            self.dom.safe_click(buttons[-1])
            break
        else:
            self.dom.click_by_text(labels, prefer_last=True, timeout=10)

        self.wait_for_ready()
        end = time.time() + 12
        while time.time() < end:
            current_url = self.driver.current_url
            if current_url != BASE_URL and len(self.dom.file_inputs()) > 0:
                return
            time.sleep(0.3)
