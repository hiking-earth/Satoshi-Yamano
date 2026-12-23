#!/usr/bin/env python3
"""v0.5 多模态演示模式成功流程验证（tests/v05_media_demo.py）

需以演示模式启动 dev server（不设置 VITE_DEMO=0），验证：拍照→预览→识别→确认卡（低置信请核对/默认不勾选）→
勾选调整→批量入库→对话出现已入库 gear-scan 卡片；语音按住录音→松手转写→文本回填输入框且不自动发送。
"""
import base64
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE_URL", "http://localhost:5173")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUT = Path(os.environ.get("SHOT_DIR", r"C:\Users\lugua\AppData\Local\Temp\syz-v04"))
OUT.mkdir(parents=True, exist_ok=True)
PNG = OUT / "gear-demo.png"
PNG.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAgAAAAIAQMAAAD+wSzIAAAABlBMVEX///+/v7+jQ3Y5AAAADklEQVQI12P4AIX8EAgALgAD/aNpbtEAAAAASUVORK5CYII="))
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f" :: {detail}" if detail else ""))


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-gpu", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, permissions=["microphone"])
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:300] + ' || ' + (e.stack or '')[:500]))
    pg.goto(BASE + "/#/pages/index/index", wait_until="domcontentloaded", timeout=120000)
    pg.wait_for_function("() => !!window.__mapStage", timeout=90000)
    pg.wait_for_timeout(1500)
    body = pg.inner_text("body")
    initial_msgs = pg.locator(".agent-msg").count()
    check("演示模式徽标可见", "演示数据" in body or "本地演示数据" in body, body[:120].replace("\n", " "))

    # 拍照识别 → 确认卡
    with pg.expect_file_chooser() as fc:
        pg.locator(".cam-btn").click()
    fc.value.set_files(str(PNG))
    pg.wait_for_selector(".cam-sheet", timeout=15000)
    pg.wait_for_timeout(500)
    pg.locator(".cam-sheet >> text=开始识别").click()
    pg.wait_for_selector(".scan-item", timeout=20000)
    pg.wait_for_timeout(500)
    items = pg.locator(".scan-item")
    check("识别确认卡出现 2 件装备", items.count() == 2, f"count={items.count()}")
    sheet = pg.inner_text(".cam-sheet")
    check("低置信条目显示请核对与说明", "请核对" in sheet and "置信度较低" in sheet)
    checks = pg.locator(".scan-item .scan-check")
    first_on = "on" in (checks.nth(0).get_attribute("class") or "")
    second_on = "on" in (checks.nth(1).get_attribute("class") or "")
    check("高置信默认勾选、低置信默认不勾选", first_on and not second_on, f"first={first_on} second={second_on}")
    pg.screenshot(path=str(OUT / "20-camera-confirm.png"))
    # 勾选低置信项再取消，模拟「取消勾选一项后入库 N-1」
    checks.nth(1).click()
    pg.wait_for_timeout(200)
    check("勾选后按钮计数为 2 件", "全部入库（2 件）" in pg.inner_text(".cam-actions"))
    checks.nth(1).click()
    pg.wait_for_timeout(200)
    pg.screenshot(path=str(OUT / "21-camera-confirm-selected1.png"))
    pg.locator(".cam-actions >> text=全部入库（1 件）").click()
    pg.wait_for_selector(".cam-done", timeout=15000)
    pg.wait_for_timeout(600)
    check("入库完成卡显示已入库 1 件", "已入库 1 件装备" in pg.inner_text(".cam-sheet"))
    pg.screenshot(path=str(OUT / "22-camera-done.png"))
    pg.locator(".cam-done >> text=完成").click()
    pg.wait_for_timeout(500)
    scan_card = pg.locator(".scan-card")
    check("对话流插入 gear-scan 卡片并显示已入库", scan_card.count() == 1 and "已入库 1 件" in scan_card.first.inner_text(), scan_card.first.inner_text()[:60] if scan_card.count() else "no card")
    check("识别流程只新增 1 条对话卡、无伪造转写消息", pg.locator(".agent-msg").count() == initial_msgs + 1, f"{initial_msgs} -> {pg.locator('.agent-msg').count()}")

    # 语音：按住 1.2 秒 → 松手 → 转写回填输入框（不自动发送）
    before_msgs = pg.locator(".agent-msg").count()
    box = pg.locator(".voice-btn").bounding_box()
    pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    pg.mouse.down()
    pg.wait_for_timeout(1300)
    ov = pg.locator(".voice-panel")
    check("录音浮层显示波形与计时", ov.count() == 1 and "00:0" in ov.inner_text() and "松开发送" in ov.inner_text(), ov.inner_text().replace("\n", " | ") if ov.count() else "")
    pg.screenshot(path=str(OUT / "23-voice-recording.png"))
    pg.mouse.up()
    pg.wait_for_timeout(1400)
    field = pg.locator(".agent-input input").first
    val = field.input_value() if field.count() else ""
    check("转写文本回填输入框", "周末想在北京周边徒步半天" in val, val[:60])
    check("转写后不自动发送（消息数不变）", pg.locator(".agent-msg").count() == before_msgs, f"{before_msgs} -> {pg.locator('.agent-msg').count()}")
    pg.screenshot(path=str(OUT / "24-voice-filled.png"))
    check("无 pageerror", not errs, json.dumps(errs[:3], ensure_ascii=False))
    b.close()

print("SUMMARY", len(results), "pass", sum(1 for _, ok in results if ok))
