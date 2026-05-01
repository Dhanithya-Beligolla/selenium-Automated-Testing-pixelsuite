from __future__ import annotations

import argparse
import json
import time
import traceback
from datetime import datetime
from pathlib import Path

from pixelssuite_qa.config import (
    ARTIFACT_DIR_PREFIX,
    IMAGE_TO_TEXT_ACTIONS,
    IMAGE_TO_TEXT_LABELS,
    ROTATE_ACTIONS,
    ROTATE_IMAGE_LABELS,
)
from pixelssuite_qa.models import TestResult
from pixelssuite_qa.pages.home_page import HomePage
from pixelssuite_qa.pages.tool_page import ToolPage
from pixelssuite_qa.utils.browser import build_driver
from pixelssuite_qa.utils.files import create_test_assets
from pixelssuite_qa.utils.reporting import build_report


class PixelsSuiteAutomationRunner:
    def __init__(self, headless: bool = False, open_report: bool = False):
        self.headless = headless
        self.open_report = open_report
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.root_dir = Path.cwd() / f"{ARTIFACT_DIR_PREFIX}_{ts}"
        self.screenshots_dir = self.root_dir / "screenshots"
        self.testdata_dir = self.root_dir / "testdata"
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.driver = None
        self.results: list[TestResult] = []
        self.test_files = create_test_assets(self.testdata_dir)

    def start(self) -> None:
        self.driver = build_driver(self.headless)

    def stop(self) -> None:
        if self.driver:
            self.driver.quit()
            self.driver = None

    def now_iso(self) -> str:
        return datetime.now().isoformat(timespec="seconds")

    def screenshot(self, slug: str) -> str:
        safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in slug)
        path = self.screenshots_dir / f"{safe}.png"
        self.driver.save_screenshot(str(path))
        return str(path.relative_to(self.root_dir))

    def report_assert(self, condition: bool, message: str) -> None:
        if not condition:
            raise AssertionError(message)

    def run_case(self, test_id: str, name: str, callback) -> None:
        started = self.now_iso()
        t0 = time.perf_counter()
        status = "PASS"
        message = "Completed successfully."
        try:
            returned = callback()
            if returned:
                message = returned
        except Exception as exc:  # noqa: BLE001
            status = "FAIL"
            message = f"{type(exc).__name__}: {exc}"
            print(f"[{test_id}] FAILED\n{traceback.format_exc()}")
        duration = round(time.perf_counter() - t0, 2)
        screenshot = self.screenshot(f"{test_id}_{status.lower()}")
        finished = self.now_iso()
        self.results.append(
            TestResult(
                test_id=test_id,
                name=name,
                status=status,
                duration_sec=duration,
                message=message,
                screenshot=screenshot,
                started_at=started,
                finished_at=finished,
            )
        )
        print(f"[{test_id}] {status} - {message}")

    # ---------- tests ----------
    def test_launch_home_page(self) -> str:
        page = HomePage(self.driver)
        page.open()
        self.report_assert(page.verify_home_loaded(), "Home page did not look like PixelsSuite.")
        return f"Home page loaded: {self.driver.current_url}"

    def test_verify_main_tool_cards_sections_visible(self) -> str:
        page = HomePage(self.driver)
        page.open()
        found = page.visible_tool_groups()
        self.report_assert(len(found) >= 4, f"Expected at least 4 tool groups, found {len(found)}.")
        return f"Visible tool groups: {', '.join(found)}"

    def test_open_image_to_text_tool(self) -> str:
        home = HomePage(self.driver)
        home.open()
        home.open_tool(IMAGE_TO_TEXT_LABELS)
        tool = ToolPage(self.driver, IMAGE_TO_TEXT_LABELS)
        self.report_assert(tool.has_upload_surface(), "Image to Text did not expose any upload-like surface.")
        return "Opened Image to Text and found upload-related UI."

    def test_open_rotate_image_tool(self) -> str:
        home = HomePage(self.driver)
        home.open()
        home.open_tool(ROTATE_IMAGE_LABELS)
        tool = ToolPage(self.driver, ROTATE_IMAGE_LABELS)
        self.report_assert(tool.has_upload_surface(), "Rotate Image did not expose any upload-like surface.")
        return "Opened Rotate Image and found upload-related UI."

    def test_verify_navigation_between_tools_does_not_break_state(self) -> str:
        home = HomePage(self.driver)
        home.open()
        home.open_tool(IMAGE_TO_TEXT_LABELS)
        tool = ToolPage(self.driver, IMAGE_TO_TEXT_LABELS)
        self.report_assert(tool.has_upload_surface(), "Image to Text was not interactive before navigation.")
        home.open_tool(ROTATE_IMAGE_LABELS)
        rotate_tool = ToolPage(self.driver, ROTATE_IMAGE_LABELS)
        self.report_assert(rotate_tool.has_upload_surface(), "Rotate Image was not interactive after navigation.")
        home.open_tool(IMAGE_TO_TEXT_LABELS)
        image_tool = ToolPage(self.driver, IMAGE_TO_TEXT_LABELS)
        self.report_assert(image_tool.has_upload_surface(), "Image to Text was not interactive after navigating back.")
        return "Navigation between tools remained stable."

    def test_upload_valid_image_to_image_to_text(self) -> str:
        home = HomePage(self.driver)
        home.open()
        home.open_tool(IMAGE_TO_TEXT_LABELS)
        tool = ToolPage(self.driver, IMAGE_TO_TEXT_LABELS)
        baseline_media = len(tool.dom.media_signature())
        tool.upload_image(self.test_files["valid_image"])
        after_media = len(tool.dom.media_signature())
        self.report_assert(tool.dom.has_any_file_input(), "No file input remained reachable after upload.")
        return f"Uploaded valid image to Image to Text. Media count before/after: {baseline_media}/{after_media}"

    def test_verify_ocr_result_output_section_is_shown(self) -> str:
        home = HomePage(self.driver)
        home.open()
        home.open_tool(IMAGE_TO_TEXT_LABELS)
        tool = ToolPage(self.driver, IMAGE_TO_TEXT_LABELS)
        tool.upload_image(self.test_files["valid_image"])
        try:
            # Prefer a lower button because the home navigation also contains text labels.
            tool.dom.click_by_text(IMAGE_TO_TEXT_ACTIONS, prefer_last=True, timeout=5)
        except AssertionError:
            pass
        results = tool.wait_for_result_text(timeout=18)
        first = results[0]
        return f"OCR result section appeared in <{first['tag']}> with sample text: {first['text']}"

    def test_upload_valid_image_to_rotate_image(self) -> str:
        home = HomePage(self.driver)
        home.open()
        home.open_tool(ROTATE_IMAGE_LABELS)
        tool = ToolPage(self.driver, ROTATE_IMAGE_LABELS)
        tool.upload_image(self.test_files["valid_image"])
        media = tool.wait_for_preview(timeout=12)
        first = media[0]
        return f"Uploaded valid image to Rotate Image. Preview detected: {first['tag']} {first['clientWidth']}x{first['clientHeight']}"

    def test_apply_rotate_action_successfully(self) -> str:
        home = HomePage(self.driver)
        home.open()
        home.open_tool(ROTATE_IMAGE_LABELS)
        tool = ToolPage(self.driver, ROTATE_IMAGE_LABELS)
        tool.upload_image(self.test_files["valid_image"])
        before = tool.wait_for_preview(timeout=12)
        tool.dom.click_by_text(["+90°", "-90°"], prefer_last=True, timeout=6)
        end = time.time() + 12
        while time.time() < end:
            after = tool.dom.media_signature()
            if after != before:
                return "Rotate action changed the preview/output state successfully."
            time.sleep(0.5)
        raise AssertionError("Rotate action did not produce a detectable preview change.")

    def test_trigger_action_without_selecting_a_file(self) -> str:
        home = HomePage(self.driver)
        home.open()
        home.open_tool(IMAGE_TO_TEXT_LABELS)
        tool = ToolPage(self.driver, IMAGE_TO_TEXT_LABELS)
        before_url = self.driver.current_url
        try:
            tool.dom.click_by_text(IMAGE_TO_TEXT_ACTIONS, prefer_last=True, timeout=4)
        except AssertionError:
            try:
                tool.dom.click_by_text(ROTATE_ACTIONS, prefer_last=True, timeout=4)
            except AssertionError:
                return "No standalone action button is exposed before file selection, which safely blocks invalid execution."
        return tool.detect_validation_or_safe_noop(before_url, timeout=5)

    def run_all(self) -> Path:
        self.start()
        try:
            self.run_case("SEL_001", "Launch Pixelssuite home page", self.test_launch_home_page)
            self.run_case("SEL_002", "Verify main tool cards/sections visible", self.test_verify_main_tool_cards_sections_visible)
            self.run_case("SEL_003", "Open Image to Text tool", self.test_open_image_to_text_tool)
            self.run_case("SEL_004", "Open Rotate Image tool", self.test_open_rotate_image_tool)
            self.run_case("SEL_005", "Verify navigation between tools does not break state", self.test_verify_navigation_between_tools_does_not_break_state)
            self.run_case("SEL_006", "Upload valid image to Image to Text", self.test_upload_valid_image_to_image_to_text)
            self.run_case("SEL_007", "Verify OCR result/output section is shown", self.test_verify_ocr_result_output_section_is_shown)
            self.run_case("SEL_008", "Upload valid image to Rotate Image", self.test_upload_valid_image_to_rotate_image)
            self.run_case("SEL_009", "Apply rotate action successfully", self.test_apply_rotate_action_successfully)
            self.run_case("SEL_010", "Trigger action without selecting a file", self.test_trigger_action_without_selecting_a_file)
            report_path = build_report(self.root_dir, self.results, self.open_report)
            return report_path
        finally:
            self.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="PixelsSuite Selenium automation runner.")
    parser.add_argument("--headless", action="store_true", help="Run Chrome in headless mode.")
    parser.add_argument("--open-report", action="store_true", help="Open the generated HTML report in the browser.")
    args = parser.parse_args()

    runner = PixelsSuiteAutomationRunner(headless=args.headless, open_report=args.open_report)
    report_path = runner.run_all()
    print(f"Run artifacts saved to: {runner.root_dir}")
    print(f"HTML report: {report_path}")


if __name__ == "__main__":
    main()
