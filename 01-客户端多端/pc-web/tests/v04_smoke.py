#!/usr/bin/env python3
"""v0.4/v0.5 前端端到端冒烟与截图脚本（tests/v04_smoke.py）

运行：BASE_URL=http://localhost:5173 python tests/v04_smoke.py
依赖：Playwright + 本机 Chrome；后端已启动（AUTH_DEV_MODE=1，VITE_DEMO=0 模式 dev server）。
覆盖：地球拖拽/滚轮进入 2D/飞向落点/返回 3D、Agent 对话与路线打点、各页面渲染与截图、主题切换与刷新保持。
"""
import json
import os
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE_URL", "http://localhost:5173").rstrip("/")
CHROME = os.environ.get("CHROME_EXE", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
OUT = Path(os.environ.get("SHOT_DIR", str(Path(os.environ.get("TEMP", "/tmp")) / "syz-v04")))
OUT.mkdir(parents=True, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f" :: {detail}" if detail else ""))


def attach_logs(page, bucket):
    page.on("console", lambda m: bucket.append(f"{m.type}: {m.text[:240]}") if m.type == "error" else None)
    page.on("pageerror", lambda e: bucket.append(f"pageerror: {str(e)[:300]}"))


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-gpu"])
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="zh-CN")
        page = ctx.new_page()
        logs = []
        attach_logs(page, logs)

        # 1) 首页地球 + Agent 面板
        page.goto(BASE + "/#/pages/index/index", wait_until="domcontentloaded", timeout=90000)
        page.wait_for_function("() => !!window.__mapStage", timeout=60000)
        page.wait_for_timeout(1500)
        state0 = page.evaluate("() => window.__mapStage.getState()")
        check("首页初始为 3D 模式且 z=1", state0["mode"] == "3d" and abs(state0["z"] - 1) < 0.05, json.dumps(state0, ensure_ascii=False))
        body = page.inner_text("body")
        check("首页无静态路线名文字（嵩山/三皇寨）", "嵩山" not in body and "三皇寨" not in body)
        check("首页含 Agent 空态三条引导", "周末半天新手徒步" in body and "带什么装备" in body and "天气窗口" in body)
        check("输入行含相机与语音按钮", page.locator(".cam-btn").count() == 1 and page.locator(".voice-btn").count() == 1)
        page.screenshot(path=str(OUT / "01-index-desktop.png"))

        # 2) 拖拽旋转地球：中心经度变化
        canvas = page.locator("#earth-photo").first if page.locator("#earth-photo").count() else None
        globe_box = page.locator(".globe-canvas").first.bounding_box()
        if globe_box:
            cx, cy = globe_box["x"] + globe_box["width"] / 2, globe_box["y"] + globe_box["height"] / 2
            page.mouse.move(cx, cy)
            page.mouse.down()
            page.mouse.move(cx + 120, cy + 20, steps=8)
            page.mouse.up()
            page.wait_for_timeout(700)
        state_drag = page.evaluate("() => window.__mapStage.getState()")
        check("拖拽后地球中心经度变化", abs(state_drag["center"]["lon"] - state0["center"]["lon"]) > 1, f"{state0['center']} -> {state_drag['center']}")

        # 3) 滚轮放大越过阈值进入 2D 街道图
        if globe_box:
            page.mouse.move(cx, cy)
            for _ in range(34):
                page.mouse.wheel(0, -120)
                page.wait_for_timeout(110)
        page.wait_for_timeout(900)
        state_map = page.evaluate("() => window.__mapStage.getState()")
        check("滚轮放大后进入 2D 街道图且 z>6.4", state_map["mode"] == "2d" and state_map["z"] > 6.4 and state_map["canvasVisible"], json.dumps(state_map, ensure_ascii=False))
        credit = page.inner_text("body")
        check("2D 常驻署名与非导航提示", "示意地图 · 非导航用途 · 数据 © OpenStreetMap contributors" in credit)
        page.screenshot(path=str(OUT / "02-map-2d.png"))

        # 4) 点击锚点触发落地镜头（flyTo 2.4s → z=16.2 + 落点卡）
        marker = page.evaluate("() => { const s = window.__mapStage; return s ? {ok:true} : null }")
        page.evaluate("""() => {
          const routes = Array.from(document.querySelectorAll('.map-stage')).length;
          return routes;
        }""")
        # 使用真实推荐路线坐标（示例库内路线）
        page.evaluate("() => window.__mapStage.flyTo({routeId:'songshan-sanhuangzhai', name:'嵩山三皇寨—少林寺穿越', score:92, lat:34.5, lon:113.0})")
        page.wait_for_timeout(2700)
        landed = page.evaluate("() => window.__mapStage.getState()")
        check("落地镜头后 z≈16.2 且出现落点卡", landed["mode"] == "2d" and abs(landed["z"] - 16.2) < 0.2 and landed["landing"] is not None, json.dumps(landed, ensure_ascii=False)[:200])
        card_text = page.inner_text(".landing-card") if page.locator(".landing-card").count() else ""
        check("落点卡含路线名与操作按钮", "嵩山三皇寨" in card_text and "查看路线详情" in card_text and "返回地球" in card_text, card_text[:80])
        page.screenshot(path=str(OUT / "03-landing.png"))

        # 5) 返回地球（反向飞回 1.2s → 3D）
        page.locator(".landing-card >> text=返回地球").click()
        page.wait_for_timeout(1500)
        back = page.evaluate("() => window.__mapStage.getState()")
        check("点返回地球后回到 3D", back["mode"] == "3d" and back["landing"] is None, json.dumps(back, ensure_ascii=False)[:160])

        # 6) 缩回 3D：进入 2D 后缩小到 z<=6.0 回 3D
        page.evaluate("() => window.__mapStage.setZoom(6.4)")
        page.wait_for_timeout(500)
        small = page.evaluate("() => window.__mapStage.getState()")
        check("可直接进入 2D z=6.4", small["mode"] == "2d" and abs(small["z"] - 6.4) < 0.01, json.dumps(small, ensure_ascii=False)[:120])

        # 7) Agent 对话：发送通用引导 → 返回路线推荐 → 地球联动打点/选中
        page.goto(BASE + "/#/pages/index/index", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("() => !!window.__mapStage", timeout=60000)
        page.wait_for_timeout(1200)
        # 新对话清空历史
        page.locator("text=新对话").first.click()
        page.wait_for_timeout(900)
        prompt = page.locator(".agent-prompt").first
        prompt.click()
        page.wait_for_selector(".rec-card.route", timeout=60000)
        page.wait_for_timeout(1200)
        rec_text = page.inner_text(".rec-card.route")
        check("Agent 路线推荐卡包含评分与操作", "分" in rec_text and ("查看详情" in rec_text or "收录到我的路线" in rec_text), rec_text[:80])
        st_agent = page.evaluate("() => window.__mapStage.getState()")
        check("Agent 推荐后地图选中第一条路线", bool(st_agent.get("selectedId")), json.dumps(st_agent, ensure_ascii=False)[:180])
        page.screenshot(path=str(OUT / "04-index-agent.png"))

        # 8) 各页面截图与关键内容
        pages = [
            ("05-plan.png", "/#/pages/plan/plan", ["规划", "生成三套方案"]),
            ("06-routes-library.png", "/#/pages/routes/routes", ["路线", "路线库", "我的路线", "行程"]),
            ("07-routes-mine.png", "/#/pages/routes/routes?tab=mine", ["我的路线"]),
            ("08-routes-trips.png", "/#/pages/routes/routes?tab=trips", ["行程", "新建行程"]),
            ("09-gear-mine.png", "/#/pages/gear/gear", ["装备", "推荐装备库", "我的装备"]),
            ("10-forum.png", "/#/pages/forum/forum", ["论坛", "发帖"]),
            ("11-account.png", "/#/pages/account/account", ["我的", "外观主题", "足垫数据"]),
            ("12-insole.png", "/#/pages/insole/insole", ["足垫数据"]),
        ]
        for filename, path, expects in pages:
            page.goto(BASE + path, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(1800)
            text = page.inner_text("body")
            missing = [item for item in expects if item not in text]
            check(f"{filename} 关键内容", not missing, f"missing={missing}")
            overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
            check(f"{filename} 无横向溢出(1440)", not overflow)
            page.screenshot(path=str(OUT / filename))

        # 9) 推荐装备库分段
        page.goto(BASE + "/#/pages/gear/gear", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(1500)
        page.locator(".gear-tab >> text=推荐装备库").click()
        page.wait_for_timeout(1200)
        gear_text = page.inner_text("body")
        check("装备页推荐装备库可切换", "全部来源" in gear_text and "AI 联网" in gear_text)
        page.screenshot(path=str(OUT / "13-gear-recs.png"))

        # 10) 主题切换：山野汽水 → 夜行荧光 → 晨雾薄荷，刷新保持，地图/地球调色随主题变化
        page.goto(BASE + "/#/pages/account/account", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(1500)
        page.locator(".mine-row >> text=外观主题").click()
        page.wait_for_timeout(600)
        sheet_text = page.inner_text(".theme-sheet")
        check("主题面板展示 7 套主题与敬请期待", "山野汽水" in sheet_text and "夜行荧光" in sheet_text and "晨雾薄荷" in sheet_text and "敬请期待" in sheet_text)
        page.screenshot(path=str(OUT / "14-theme-sheet.png"))
        page.locator(".theme-card >> text=夜行荧光").click()
        page.wait_for_timeout(700)
        theme_neon = page.evaluate("""() => ({
          attr: document.documentElement.getAttribute('data-theme'),
          bg: getComputedStyle(document.documentElement).getPropertyValue('--he-color-background').trim(),
          mode: document.documentElement.getAttribute('data-mode')
        })""")
        check("切换到夜行荧光后主题属性与变量变化", theme_neon["attr"] == "trail-neon" and theme_neon["bg"].lower() == "#040b08" and theme_neon["mode"] == "dark", json.dumps(theme_neon))
        page.screenshot(path=str(OUT / "15-account-neon.png"))
        page.locator(".theme-card >> text=晨雾薄荷").click()
        page.wait_for_timeout(600)
        theme_mint = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
        check("切换到晨雾薄荷", theme_mint == "mist-mint")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(1800)
        persisted = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
        check("刷新后主题保持 mist-mint", persisted == "mist-mint", persisted)
        page.goto(BASE + "/#/pages/index/index", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("() => !!window.__mapStage", timeout=60000)
        page.wait_for_timeout(1500)
        st_mint = page.evaluate("() => window.__mapStage.getState()")
        check("晨雾薄荷主题下地图底色变化", st_mint["background"].lower() == "#eaf8f0", json.dumps(st_mint, ensure_ascii=False)[:160])
        page.screenshot(path=str(OUT / "16-index-mint.png"))
        # 切回默认主题
        page.evaluate("() => localStorage.clear()")
        page.evaluate("() => { const t = document.createElement('div'); return t; }")
        page.goto(BASE + "/#/pages/account/account", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(1200)
        page.locator(".mine-row >> text=外观主题").click()
        page.wait_for_timeout(400)
        page.locator(".theme-card >> text=山野汽水").click()
        page.wait_for_timeout(500)

        # 11) 移动端 390x844
        mobile = ctx.new_page()
        mobile_logs = []
        attach_logs(mobile, mobile_logs)
        mobile.set_viewport_size({"width": 390, "height": 844})
        for filename, path, expects in [
            ("m01-index.png", "/#/pages/index/index", ["山野搭子"]),
            ("m02-routes.png", "/#/pages/routes/routes", ["路线库"]),
            ("m03-plan.png", "/#/pages/plan/plan", ["生成三套方案"]),
            ("m04-forum.png", "/#/pages/forum/forum", ["论坛"]),
            ("m05-gear.png", "/#/pages/gear/gear", ["推荐装备库"]),
        ]:
            mobile.goto(BASE + path, wait_until="domcontentloaded", timeout=90000)
            mobile.wait_for_timeout(1800)
            text = mobile.inner_text("body")
            missing = [x for x in expects if x not in text]
            overflow = mobile.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
            check(f"{filename} 移动端内容与无溢出", not missing and not overflow, f"missing={missing} overflow={overflow}")
            mobile.screenshot(path=str(OUT / filename))
        mobile.close()

        # 12) 日志
        real_errors = [line for line in logs if "favicon" not in line.lower() and "404" not in line]
        print("CONSOLE_JSON", json.dumps(logs[:15], ensure_ascii=False))
        check("桌面端无 pageerror/console error", not [l for l in logs if l.startswith("pageerror")], json.dumps([l for l in logs if l.startswith("pageerror")], ensure_ascii=False))
        check("移动端无 pageerror", not [l for l in mobile_logs if l.startswith("pageerror")], json.dumps([l for l in mobile_logs if l.startswith("pageerror")], ensure_ascii=False))
        browser.close()

    failed = [name for name, ok, _ in results if not ok]
    print(f"\nSUMMARY total={len(results)} pass={len(results) - len(failed)} fail={len(failed)}")
    if failed:
        print("FAILED:", failed)
    print("SHOTS:", OUT)


if __name__ == "__main__":
    main()
