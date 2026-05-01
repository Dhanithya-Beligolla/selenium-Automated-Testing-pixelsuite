import html
import json
import webbrowser
from pathlib import Path

from pixelssuite_qa.config import REPORT_TITLE
from pixelssuite_qa.models import TestResult


def build_report(root_dir: Path, results: list[TestResult], open_report: bool) -> Path:
    report_dir = root_dir / "report"
    report_dir.mkdir(parents=True, exist_ok=True)
    screenshots_dir = root_dir / "screenshots"

    summary = {
        "total": len(results),
        "passed": sum(1 for r in results if r.status == "PASS"),
        "failed": sum(1 for r in results if r.status == "FAIL"),
        "results": [r.to_dict() for r in results],
    }

    (report_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    rows = []
    for r in results:
        cls = "pass" if r.status == "PASS" else "fail"
        shot_link = html.escape(f"../{r.screenshot}")
        rows.append(
            f"<tr class='{cls}'>"
            f"<td>{html.escape(r.test_id)}</td>"
            f"<td>{html.escape(r.name)}</td>"
            f"<td><strong>{html.escape(r.status)}</strong></td>"
            f"<td>{r.duration_sec:.2f}s</td>"
            f"<td>{html.escape(r.message)}</td>"
            f"<td><a href='{shot_link}' target='_blank'>Open screenshot</a></td>"
            f"</tr>"
        )

    page = f"""
<!doctype html>
<html lang='en'>
<head>
  <meta charset='utf-8'>
  <title>{html.escape(REPORT_TITLE)}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 24px; color: #1f2937; }}
    .summary {{ display: flex; gap: 16px; margin: 16px 0 24px; }}
    .card {{ padding: 14px 18px; border-radius: 12px; background: #f3f4f6; min-width: 140px; }}
    .pass {{ background: #ecfdf5; }}
    .fail {{ background: #fef2f2; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ padding: 10px 12px; border-bottom: 1px solid #e5e7eb; vertical-align: top; text-align: left; }}
    th {{ background: #111827; color: white; position: sticky; top: 0; }}
    tr.pass td {{ background: #f0fdf4; }}
    tr.fail td {{ background: #fff7ed; }}
    code {{ background: #f3f4f6; padding: 2px 6px; border-radius: 6px; }}
  </style>
</head>
<body>
  <h1>{html.escape(REPORT_TITLE)}</h1>
  <p>Execution artifacts are stored beside this report. Open each screenshot link to inspect test evidence.</p>
  <div class='summary'>
    <div class='card'><div>Total</div><h2>{summary['total']}</h2></div>
    <div class='card pass'><div>Passed</div><h2>{summary['passed']}</h2></div>
    <div class='card fail'><div>Failed</div><h2>{summary['failed']}</h2></div>
  </div>
  <table>
    <thead>
      <tr>
        <th>ID</th>
        <th>Test Case</th>
        <th>Status</th>
        <th>Duration</th>
        <th>Message</th>
        <th>Screenshot</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows)}
    </tbody>
  </table>
</body>
</html>
"""
    report_path = report_dir / "index.html"
    report_path.write_text(page, encoding="utf-8")
    if open_report:
        webbrowser.open(report_path.as_uri())
    return report_path
