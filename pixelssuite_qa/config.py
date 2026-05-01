from pathlib import Path

BASE_URL = "https://www.pixelssuite.com/"
WINDOW_SIZE = "1600,1100"
DEFAULT_TIMEOUT = 20
SHORT_WAIT = 0.6

HOME_TOOL_LABELS = [
    ["Rotate"],
    ["Flip"],
    ["Meme"],
    ["Color Picker"],
    ["Image → Text", "Image to Text", "Image Text", "OCR"],
]

IMAGE_TO_TEXT_LABELS = ["Image → Text", "Image to Text", "Image Text", "OCR"]
ROTATE_IMAGE_LABELS = ["Rotate Image", "Rotate", "Rotate image"]

IMAGE_TO_TEXT_ACTIONS = [
    "Extract Text",
    "Extract",
    "Convert",
    "Process",
    "Run",
    "Start",
    "Generate",
]
ROTATE_ACTIONS = ["Rotate", "Apply", "Process", "Run", "Start"]
UPLOAD_HINT_TEXTS = [
    "upload",
    "choose file",
    "browse",
    "drag",
    "drop",
    "select image",
]

REPORT_TITLE = "PixelsSuite Selenium Automation Summary"
ARTIFACT_DIR_PREFIX = "pixelssuite_run"

TEST_CASES = [
    ("SEL_001", "Launch Pixelssuite home page"),
    ("SEL_002", "Verify main tool cards/sections visible"),
    ("SEL_003", "Open Image to Text tool"),
    ("SEL_004", "Open Rotate Image tool"),
    ("SEL_005", "Verify navigation between tools does not break state"),
    ("SEL_006", "Upload valid image to Image to Text"),
    ("SEL_007", "Verify OCR result/output section is shown"),
    ("SEL_008", "Upload valid image to Rotate Image"),
    ("SEL_009", "Apply rotate action successfully"),
    ("SEL_010", "Trigger action without selecting a file"),
]
