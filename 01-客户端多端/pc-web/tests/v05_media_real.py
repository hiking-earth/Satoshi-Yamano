#!/usr/bin/env python3
"""v0.5 多模态真实后端失败分支验证（未配置 VISION_MODEL/ASR_MODEL 时应明确报错并可降级）。"""
import json, os, base64
from pathlib import Path
from playwright.sync_api import sync_playwright
BASE=os.environ.get("BASE_URL","http://localhost:5173")
CHROME=r"C:/Program Files/Google/Chrome/Application/chrome.exe"
OUT=Path(os.environ.get("SHOT_DIR", r"C:/Users/lugua/AppData/Local/Temp/syz-v04")); OUT.mkdir(parents=True, exist_ok=True)
PNG=OUT/"gear-test.png"
PNG.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAgAAAAIAQMAAAD+wSzIAAAABlBMVEX///+/v7+jQ3Y5AAAADklEQVQI12P4AIX8EAgALgAD/aNpbtEAAAAASUVORK5CYII="))
res=[]
def check(n,ok,d=""):
    res.append((n,bool(ok))); print(("PASS " if ok else "FAIL ")+n+(f" :: {d}" if d else ""))
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox","--disable-gpu","--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
    ctx=b.new_context(viewport={"width":1440,"height":900}, permissions=["microphone"])
    pg=ctx.new_page(); errs=[]
    pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto(BASE+"/#/pages/index/index", wait_until="domcontentloaded", timeout=90000)
    pg.wait_for_function("() => !!window.__mapStage", timeout=60000)
    pg.wait_for_timeout(1200)
    # 相机：选择图片进入预览
    with pg.expect_file_chooser() as fc:
        pg.locator(".cam-btn").click()
    fc.value.set_files(str(PNG))
    pg.wait_for_selector(".cam-sheet", timeout=15000)
    pg.wait_for_timeout(600)
    txt=pg.inner_text(".cam-sheet")
    check("预览页含隐私说明与开始识别", "图片仅用于识别装备" in txt and "开始识别" in txt, txt[:80])
    pg.screenshot(path=str(OUT/"17-camera-preview.png"))
    pg.locator(".cam-sheet >> text=开始识别").click()
    pg.wait_for_selector(".cam-error-title", timeout=30000)
    et=pg.inner_text(".cam-sheet")
    check("未配置视觉模型时给出明确提示与降级出口", "识别服务" in et and "重试" in et and "手动登记" in et, et.replace("\n"," | ")[:120])
    pg.screenshot(path=str(OUT/"18-camera-unavailable.png"))
    pg.locator(".cam-sheet >> text=取消").click()
    pg.wait_for_timeout(400)
    # 语音：按住 1 秒→录音浮层→松开→后端未配置 503→错误提示，输入框不变
    btn=pg.locator(".voice-btn").bounding_box()
    pg.mouse.move(btn["x"]+btn["width"]/2, btn["y"]+btn["height"]/2)
    pg.mouse.down()
    pg.wait_for_timeout(1100)
    ov=pg.locator(".voice-panel")
    check("录音中显示波形/计时/取消提示", ov.count()==1 and "松开发送" in ov.inner_text(), ov.inner_text().replace("\n"," | ") if ov.count() else "no overlay")
    pg.screenshot(path=str(OUT/"19-voice-recording.png"))
    pg.mouse.up()
    pg.wait_for_timeout(900)
    toast=pg.inner_text("body")
    check("未配置语音模型时明确提示失败且不写入对话", "语音转写暂不可用" in toast or "语音转写失败" in toast, toast[:60])
    msgs=pg.locator(".agent-msg").count()
    check("失败不产生伪转写消息", msgs<=6, f"msgs={msgs}")
    check("无 pageerror", not errs, json.dumps(errs))
    b.close()
print("SUMMARY", len(res), "pass", sum(1 for _,ok in res if ok))
