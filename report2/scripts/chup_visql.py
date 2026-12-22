"""Take the ViSQL screenshots of chapter 4 from a running demo (headless Google Chrome).

    uv run --no-project --with playwright python report2/scripts/chup_visql.py <out dir> [--url http://127.0.0.1:8770]

The demo must be connected to a real model (docs/van-hanh.md). Nothing is mocked: the
script types the questions, waits for the answers and saves the pictures, the page text
and the raw API responses, so that every number in the chapter can be checked.
"""

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

WAIT = 180_000
SIDE_CHAT = ("student_club", ["Câu lạc bộ có bao nhiêu thành viên?"])
MAIN_CHAT = (
    "superhero",
    [
        "Có bao nhiêu siêu anh hùng có mắt màu xanh dương?",
        "Trong số đó có bao nhiêu người là nữ?",
        "Câu SQL vừa rồi lọc theo những cột nào?",
    ],
)
# bird-dev-00542, the example of Bảng 4.1.
DEV = {
    "db": "codebase_community",
    "question": "Tên hiển thị của người dùng là chủ sở hữu của bài đăng có giá trị cao nhất là gì?",
    "evidence": "bài đăng có giá trị cao nhất tham chiếu tới Max(FavoriteCount)",
}


def chat(page, db, messages):
    page.click("#new-chat")
    page.fill("#database-search", db)
    page.click(".database-card")
    for text in messages:
        page.fill("#question", text)
        with page.expect_response("**/api/chat", timeout=WAIT):
            page.click("#send")
        page.wait_for_timeout(700)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--url", default="http://127.0.0.1:8770")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    log = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1280, "height": 860}, device_scale_factor=2)

        def keep(response):
            if response.request.method == "POST":
                log.append({"url": response.url, "request": response.request.post_data_json,
                            "response": response.json()})

        page.on("response", keep)
        page.goto(args.url)
        page.wait_for_selector(".database-card")
        chat(page, *SIDE_CHAT)
        chat(page, *MAIN_CHAT)
        page.screenshot(path=args.out / "chat.png")
        (args.out / "chat.txt").write_text(page.inner_text("#messages"))
        page.fill("#question", "")
        page.type("#question", "Siêu anh hùng nào cao nhất /")
        page.wait_for_selector("#slash-menu:not([hidden])")
        page.screenshot(path=args.out / "o-chat.png",
                        clip={"x": 270, "y": 480, "width": 1010, "height": 372})

        page.goto(args.url + "/dev")
        page.wait_for_selector("#database:not([disabled])")
        page.select_option("#database", DEV["db"])
        page.wait_for_timeout(1500)
        page.evaluate("document.querySelectorAll('#query-form details').forEach(d => d.open = true)")
        page.fill("#question", DEV["question"])
        page.fill("#evidence", DEV["evidence"])
        page.select_option("#mode", "full")
        page.set_checked("#descriptions", True, force=True)
        page.click("#run-query")
        page.wait_for_selector("#tab-trace:not([disabled])", timeout=WAIT)
        page.wait_for_timeout(700)
        for tab in ("compare", "trace"):
            page.click(f"#tab-{tab}")
            page.wait_for_timeout(300)
            panel = page.locator(f"#view-{tab}").locator("xpath=..")
            panel.screenshot(path=args.out / f"dev-{tab}.png")
            (args.out / f"dev-{tab}.txt").write_text(panel.inner_text())
        browser.close()
    (args.out / "api.json").write_text(json.dumps(log, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
