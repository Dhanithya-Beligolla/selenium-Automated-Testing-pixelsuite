from __future__ import annotations

import time
from typing import Iterable, Optional

from selenium.common.exceptions import ElementClickInterceptedException, JavascriptException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement


DEEP_QUERY_SCRIPT = r"""
const selector = arguments[0];
const onlyVisible = !!arguments[1];
const out = [];
const seen = new Set();
function walk(root) {
  if (!root) return;
  let elements = [];
  try { elements = Array.from(root.querySelectorAll(selector)); } catch(e) { elements = []; }
  for (const el of elements) {
    if (seen.has(el)) continue;
    seen.add(el);
    if (onlyVisible) {
      const style = window.getComputedStyle(el);
      const rect = el.getBoundingClientRect();
      if (style.display === 'none' || style.visibility === 'hidden' || rect.width < 1 || rect.height < 1) continue;
    }
    out.push(el);
  }
  let all = [];
  try { all = Array.from(root.querySelectorAll('*')); } catch(e) { all = []; }
  for (const el of all) {
    if (el.shadowRoot) walk(el.shadowRoot);
  }
}
walk(document);
return out;
"""

DEEP_TEXT_CLICKABLES_SCRIPT = r"""
const labels = arguments[0].map(v => String(v).toLowerCase());
const onlyVisible = !!arguments[1];
const out = [];
const seen = new Set();
function matchText(el) {
  const txt = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim().toLowerCase();
  return labels.some(label => txt.includes(label));
}
function isClickable(el) {
  const tag = (el.tagName || '').toLowerCase();
  const role = (el.getAttribute('role') || '').toLowerCase();
  return ['button','a'].includes(tag) || role === 'button' || role === 'link' || typeof el.onclick === 'function';
}
function walk(root) {
  if (!root) return;
  let all = [];
  try { all = Array.from(root.querySelectorAll('*')); } catch(e) { all = []; }
  for (const el of all) {
    if (seen.has(el)) continue;
    seen.add(el);
    if (!matchText(el)) {
      if (el.shadowRoot) walk(el.shadowRoot);
      continue;
    }
    let node = el;
    while (node && !isClickable(node)) node = node.parentElement;
    const target = node || el;
    const style = window.getComputedStyle(target);
    const rect = target.getBoundingClientRect();
    if (!onlyVisible || !(style.display === 'none' || style.visibility === 'hidden' || rect.width < 1 || rect.height < 1)) {
      out.push(target);
    }
    if (el.shadowRoot) walk(el.shadowRoot);
  }
}
walk(document);
return Array.from(new Set(out)).sort((a,b)=>a.getBoundingClientRect().top - b.getBoundingClientRect().top);
"""

FILE_INPUTS_SCRIPT = r"""
const out = [];
const seen = new Set();
function walk(root) {
  if (!root) return;
  let inputs = [];
  try { inputs = Array.from(root.querySelectorAll('input[type="file"]')); } catch(e) { inputs = []; }
  for (const el of inputs) {
    if (seen.has(el)) continue;
    seen.add(el);
    out.push(el);
  }
  let all = [];
  try { all = Array.from(root.querySelectorAll('*')); } catch(e) { all = []; }
  for (const el of all) {
    if (el.shadowRoot) walk(el.shadowRoot);
  }
}
walk(document);
return out;
"""

MEDIA_SIGNATURE_SCRIPT = r"""
const out = [];
const seen = new Set();
function walk(root) {
  if (!root) return;
  let all = [];
  try { all = Array.from(root.querySelectorAll('canvas, img')); } catch(e) { all = []; }
  for (const el of all) {
    if (seen.has(el)) continue;
    seen.add(el);
    const style = window.getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    if (style.display === 'none' || style.visibility === 'hidden' || rect.width < 40 || rect.height < 40) continue;
    out.push({
      tag: el.tagName.toLowerCase(),
      top: Math.round(rect.top),
      left: Math.round(rect.left),
      clientWidth: Math.round(rect.width),
      clientHeight: Math.round(rect.height),
      naturalWidth: el.naturalWidth || el.width || 0,
      naturalHeight: el.naturalHeight || el.height || 0,
      src: el.src ? el.src.slice(0, 80) : '',
      transform: window.getComputedStyle(el).transform || ''
    });
  }
  let nodes = [];
  try { nodes = Array.from(root.querySelectorAll('*')); } catch(e) { nodes = []; }
  for (const el of nodes) if (el.shadowRoot) walk(el.shadowRoot);
}
walk(document);
out.sort((a,b) => (b.clientWidth*b.clientHeight) - (a.clientWidth*a.clientHeight));
return out;
"""

RESULT_CONTENT_SCRIPT = r"""
const areas = [];
const seen = new Set();
function walk(root) {
  if (!root) return;
  let all = [];
  try { all = Array.from(root.querySelectorAll('textarea, pre, code, [contenteditable="true"], [class*="result"], [id*="result"]')); } catch(e) { all = []; }
  for (const el of all) {
    if (seen.has(el)) continue;
    seen.add(el);
    const style = window.getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    const text = (el.value || el.innerText || '').trim();
    if (style.display !== 'none' && style.visibility !== 'hidden' && rect.width > 50 && rect.height > 10 && text.length >= 3) {
      areas.push({text: text.slice(0, 120), top: rect.top, tag: el.tagName.toLowerCase()});
    }
  }
  let nodes = [];
  try { nodes = Array.from(root.querySelectorAll('*')); } catch(e) { nodes = []; }
  for (const el of nodes) if (el.shadowRoot) walk(el.shadowRoot);
}
walk(document);
return areas.sort((a,b)=>a.top-b.top);
"""

ERROR_TEXT_SCRIPT = r"""
const out = [];
const seen = new Set();
function walk(root) {
  if (!root) return;
  let all = [];
  try { all = Array.from(root.querySelectorAll('[role="alert"], .error, .alert, .warning, [class*="error"], [class*="alert"], [class*="warning"]')); } catch(e) { all = []; }
  for (const el of all) {
    if (seen.has(el)) continue;
    seen.add(el);
    const style = window.getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    const text = (el.innerText || '').trim();
    if (style.display !== 'none' && style.visibility !== 'hidden' && rect.width > 20 && rect.height > 8 && text) out.push(text);
  }
  let nodes = [];
  try { nodes = Array.from(root.querySelectorAll('*')); } catch(e) { nodes = []; }
  for (const el of nodes) if (el.shadowRoot) walk(el.shadowRoot);
}
walk(document);
return out;
"""


class DomHelper:
    def __init__(self, driver: WebDriver):
        self.driver = driver

    def short_sleep(self, seconds: float = 0.6) -> None:
        time.sleep(seconds)

    def deep_query(self, selector: str, only_visible: bool = False) -> list[WebElement]:
        return self.driver.execute_script(DEEP_QUERY_SCRIPT, selector, only_visible) or []

    def deep_clickables_by_text(self, labels: Iterable[str], only_visible: bool = True) -> list[WebElement]:
        labels = [str(v) for v in labels]
        return self.driver.execute_script(DEEP_TEXT_CLICKABLES_SCRIPT, labels, only_visible) or []

    def body_text(self) -> str:
        return self.driver.find_element(By.TAG_NAME, "body").text

    def page_contains_any_text(self, labels: Iterable[str]) -> bool:
        body = self.body_text().lower().replace("→", " ")
        return any(label.lower().replace("→", " ").strip() in body for label in labels)

    def safe_click(self, element: WebElement) -> None:
        try:
            self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
            self.short_sleep(0.2)
            element.click()
        except (ElementClickInterceptedException, WebDriverException):
            try:
                self.driver.execute_script("arguments[0].click();", element)
            except JavascriptException as exc:
                raise AssertionError(f"Could not click element: {exc}") from exc

    def click_by_text(self, labels: Iterable[str], prefer_last: bool = False, timeout: float = 8) -> WebElement:
        end = time.time() + timeout
        last_error: Optional[Exception] = None
        while time.time() < end:
            try:
                elems = self.deep_clickables_by_text(labels, only_visible=True)
                if elems:
                    elem = elems[-1] if prefer_last else elems[0]
                    self.safe_click(elem)
                    self.short_sleep(0.8)
                    return elem
            except Exception as exc:  # noqa: BLE001
                last_error = exc
            self.short_sleep(0.3)
        raise AssertionError(f"Could not locate clickable text for labels: {list(labels)}") from last_error

    def _dedupe_elements(self, elems: Iterable[WebElement]) -> list[WebElement]:
        out: list[WebElement] = []
        seen: set[str] = set()
        for el in elems:
            try:
                key = el.id
            except Exception:
                continue
            if key in seen:
                continue
            seen.add(key)
            out.append(el)
        return out

    def _xpath_literal(self, value: str) -> str:
        if '"' not in value:
            return f'"{value}"'
        if "'" not in value:
            return f"'{value}'"
        parts = value.split('"')
        return 'concat(' + ', ' .join([f'"{p}"' if i == 0 else '"\"", ' + f'"{p}"' for i, p in enumerate(parts)]) + ')'

    def file_inputs(self) -> list[WebElement]:
        elems: list[WebElement] = []
        try:
            elems.extend(self.driver.find_elements(By.CSS_SELECTOR, "input[type='file']"))
        except Exception:
            pass
        try:
            elems.extend(self.driver.execute_script(FILE_INPUTS_SCRIPT) or [])
        except Exception:
            pass
        
        # Also try to find all input elements and check their type attribute
        try:
            all_inputs = self.driver.find_elements(By.TAG_NAME, "input")
            for inp in all_inputs:
                try:
                    input_type = inp.get_attribute("type") or ""
                    if input_type.lower() == "file":
                        if inp not in elems:
                            elems.append(inp)
                except Exception:
                    continue
        except Exception:
            pass
        
        elems = self._dedupe_elements(elems)
        image_inputs = []
        for el in elems:
            try:
                accept = (el.get_attribute('accept') or '').lower()
                if 'image' in accept or accept in ('', '*/*'):
                    image_inputs.append(el)
            except Exception:
                continue
        return image_inputs or elems

    def file_inputs_near_labels(self, labels: Iterable[str]) -> list[WebElement]:
        found: list[WebElement] = []
        for label in labels:
            safe = self._xpath_literal(str(label))
            xpaths = [
                f"(.//*[contains(normalize-space(.), {safe})])[1]/following::input[@type='file'][1]",
                f"(.//*[contains(normalize-space(.), {safe})])[1]/ancestor::div[1]//input[@type='file']",
            ]
            for xp in xpaths:
                try:
                    found.extend(self.driver.find_elements(By.XPATH, xp))
                except Exception:
                    pass
        return self._dedupe_elements(found)

    def has_any_file_input(self, labels: Iterable[str] | None = None) -> bool:
        if labels:
            scoped = self.file_inputs_near_labels(labels)
            if scoped:
                return True
        return len(self.file_inputs()) > 0

    def _click_upload_trigger(self, labels: Iterable[str] | None = None) -> None:
        """Click the upload button/area to trigger file input appearance."""
        # Try clicking buttons with common upload labels
        upload_labels = [
            ["Select image"],
            ["Select"],
            ["Choose file"],
            ["Choose"],
            ["Browse"],
            ["Upload"],
        ]
        
        for attempt_labels in upload_labels:
            try:
                elems = self.deep_clickables_by_text(attempt_labels, only_visible=True)
                if elems:
                    for elem in elems:
                        try:
                            self.safe_click(elem)
                            time.sleep(0.8)
                            return
                        except Exception:
                            continue
            except Exception:
                continue
        
        # Fallback: try to find hidden file inputs in the DOM
        try:
            # Try to find all inputs and make them visible
            result = self.driver.execute_script("""
                const inputs = document.querySelectorAll('input[type="file"]');
                for (let inp of inputs) {
                    inp.style.display = 'block';
                    inp.style.visibility = 'visible';
                    inp.style.opacity = '1';
                }
                return inputs.length;
            """)
            if result > 0:
                time.sleep(0.5)
                return
        except Exception:
            pass

    def first_usable_file_input(self, labels: Iterable[str] | None = None, timeout: float = 8) -> WebElement:
        end = time.time() + timeout
        while time.time() < end:
            try:
                candidates: list[WebElement] = []
                try:
                    candidates.extend(self.driver.find_elements(By.CSS_SELECTOR, 'input[type="file"]'))
                except Exception:
                    pass
                try:
                    candidates.extend(self.file_inputs())
                except Exception:
                    pass
                candidates = self._dedupe_elements(candidates)
                if candidates:
                    return candidates[0]
            except Exception:
                pass
            time.sleep(0.25)
        raise AssertionError("No file input found anywhere in the DOM, including shadow roots.")

    def upload_file(self, path: str, labels: Iterable[str] | None = None) -> None:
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
                self.short_sleep(1.0)
                return
            except Exception:
                time.sleep(0.25)

        raise AssertionError("No file input found anywhere in the DOM, including shadow roots.")

    def media_signature(self) -> list[dict]:
        return self.driver.execute_script(MEDIA_SIGNATURE_SCRIPT) or []

    def result_sections(self) -> list[dict]:
        return self.driver.execute_script(RESULT_CONTENT_SCRIPT) or []

    def error_texts(self) -> list[str]:
        texts = self.driver.execute_script(ERROR_TEXT_SCRIPT) or []
        return [str(t).strip() for t in texts if str(t).strip()]

    def visible_button_count(self, labels: Iterable[str]) -> int:
        return len(self.deep_clickables_by_text(labels, only_visible=True))
