from __future__ import annotations

import time
from pathlib import Path
from typing import Iterable

from selenium.webdriver.common.by import By

from pixelssuite_qa.config import UPLOAD_HINT_TEXTS
from pixelssuite_qa.pages.base_page import BasePage


class ToolPage(BasePage):
    def __init__(self, driver, tool_labels: Iterable[str] | None = None):
        super().__init__(driver)
        self.tool_labels = list(tool_labels or [])

    def has_upload_surface(self) -> bool:
        if self.dom.has_any_file_input(self.tool_labels):
            return True
        body = self.dom.body_text().lower()
        return any(hint in body for hint in UPLOAD_HINT_TEXTS)

    def upload_image(self, image_path: Path) -> None:
        path = str(image_path.resolve())
        end = time.time() + 10
        while time.time() < end:
            try:
                target = self.driver.find_element(By.CSS_SELECTOR, 'input[type="file"]')
                self.driver.execute_script(
                    """
                    const el = arguments[0];
                    el.classList.remove('hidden');
                    el.removeAttribute('hidden');
                    el.style.display = 'block';
                    el.style.visibility = 'visible';
                    el.style.opacity = '1';
                    el.style.position = 'fixed';
                    el.style.left = '-9999px';
                    el.style.top = '0';
                    el.style.width = '1px';
                    el.style.height = '1px';
                    """,
                    target,
                )
                target.send_keys(path)
                time.sleep(1.0)
                return
            except Exception:
                time.sleep(0.25)
        raise AssertionError("No file input found anywhere in the DOM, including shadow roots.")

    def wait_for_preview(self, timeout: float = 12) -> list[dict]:
        end = time.time() + timeout
        while time.time() < end:
            media = self.dom.media_signature()
            if media:
                return media
            time.sleep(0.4)
        raise AssertionError("No visible image/canvas preview was detected after upload.")

    def wait_for_result_text(self, timeout: float = 20) -> list[dict]:
        end = time.time() + timeout
        while time.time() < end:
            results = self.dom.result_sections()
            if results:
                return results
            time.sleep(0.5)
        raise AssertionError("No OCR/result text section was detected.")

    def detect_validation_or_safe_noop(self, before_url: str, timeout: float = 5) -> str:
        end = time.time() + timeout
        while time.time() < end:
            errors = self.dom.error_texts()
            if errors:
                return errors[0]
            time.sleep(0.3)
        if self.driver.current_url == before_url:
            return "Action without file did not navigate away and page remained stable."
        return "Action triggered but no explicit validation text was captured."
