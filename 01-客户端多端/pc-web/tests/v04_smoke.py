#!/usr/bin/env python3
"""v0.4 历史能力回归脚本（tests/v04_smoke.py · v0.8 已按新信息架构更新）

运行：BASE_URL=http://localhost:5173 python tests/v04_smoke.py
保留回归：地球拖拽旋转 / 滚轮放大进入 2D 街道图 / 落地镜头与落点卡 / 返回 3D / 2D 署名；
多主题切换（夜行荧光→晨雾薄荷→留白→山野汽水）与刷新保持、2D 地图底色；桌面与移动端页面无溢出/无报错；
移动端底栏 7 项全部同屏可见。
说明：v0.8 起 Agent 对话迁至规划页，相关用例见 tests/v08_smoke.py。
"""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE_URL", "http://localhost:5173").rstrip("/")
CHROME = os.environ.get("CHROME_EXE", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
OUT = Path(os.environ.get("SHOT_DIR", r"C:\Users\lugua\AppData\Local\Temp\syz-v04")); OUT.mkdir(parents=True, exist_ok=True)
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f" :: {detail}" if detail else ""))


def attach(page, bucket):
    page.on("console", lambda m: bucket.append(f"{m.type}: {m.text[:240]}") if m.type == "error" else None)
    page.on("pageerror", lambda e: bucket.append(f"pageerror: {str(e)[:300]}"))


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-gpu"])
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="zh-CN")
        page = ctx.new_page(); logs = []
        attach(page, logs)

        # 1) 首页地球初始 3D
        page.goto(BASE + "/#/pages/index/index", wait_until="domcontentloaded", timeout=90000)
        page.wait_for_function("() => !!window.__mapStage", timeout=60000); page.wait_for_timeout(1600)
        st0 = page.evaluate("() => window.__mapStage.getState()")
        check("首页初始为 3D 模式且 z=1", st0["mode"] == "3d" and abs(st0["z"] - 1) < 0.05, json.dumps(st0, ensure_ascii=False))
        check("底栏 7 项顺序为 地球/规划/路线/装备/足垫/论坛/我的", page.evaluate("() => [...document.querySelectorAll('.nav-item')].map(e => e.getAttribute('data-tab'))") == ["index", "plan", "routes", "gear", "insole", "forum", "account"])
        page.screenshot(path=str(OUT / "01-index-desktop.png"))

        # 2) 拖拽旋转
        globe_box = page.locator(".globe-canvas").first.bounding_box()
        check("地球画布可见", bool(globe_box))
        if globe_box:
            cx, cy = globe_box["x"] + globe_box["width"] / 2, globe_box["y"] + globe_box["height"] / 2
            page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx + 120, cy + 20, steps=8); page.mouse.up()
            page.wait_for_timeout(700)
            st_drag = page.evaluate("() => window.__mapStage.getState()")
            check("拖拽后地球中心经度变化", abs(st_drag["center"]["lon"] - st0["center"]["lon"]) > 1, f"{st0['center']} -> {st_drag['center']}")
            page.mouse.move(cx, cy)
            for _ in range(34):
                page.mouse.wheel(0, -120); page.wait_for_timeout(110)
            page.wait_for_timeout(900)
            st_map = page.evaluate("() => window.__mapStage.getState()")
            check("滚轮放大进入 2D 街道图且 z>6.4", st_map["mode"] == "2d" and st_map["z"] > 6.4 and st_map["canvasVisible"], json.dumps(st_map, ensure_ascii=False)[:160])
            check("2D 常驻署名与非导航提示", "示意地图 · 非导航用途 · 数据 © OpenStreetMap contributors" in page.inner_text("body"))
            page.screenshot(path=str(OUT / "02-map-2d.png"))

        # 3) 落地镜头 flyTo 2.4s → z≈16.2 + 落点卡 → 返回地球
        page.evaluate("() => window.__mapStage.flyTo({routeId:'songshan-sanhuangzhai', name:'嵩山三皇寨—少林寺穿越', score:92, lat:34.5, lon:113.0})")
        page.wait_for_timeout(2800)
        landed = page.evaluate("() => window.__mapStage.getState()")
        check("落地镜头后 z≈16.2 且出现落点卡", landed["mode"] == "2d" and abs(landed["z"] - 16.2) < 0.2 and landed["landing"] is not None, json.dumps(landed, ensure_ascii=False)[:180])
        card_text = page.inner_text(".landing-card") if page.locator(".landing-card").count() else ""
        check("落点卡含路线名与操作按钮", "嵩山三皇寨" in card_text and "查看路线详情" in card_text and "返回地球" in card_text, card_text[:60])
        page.screenshot(path=str(OUT / "03-landing.png"))
        page.locator(".landing-card >> text=返回地球").click(); page.wait_for_timeout(1500)
        back = page.evaluate("() => window.__mapStage.getState()")
        check("点返回地球后回到 3D", back["mode"] == "3d" and back["landing"] is None, json.dumps(back, ensure_ascii=False)[:140])

        # 4) 主题切换：8 套面板 → 夜行荧光 → 晨雾薄荷刷新保持 → 留白 → 山野汽水
        page.goto(BASE + "/#/pages/account/account", wait_until="domcontentloaded", timeout=60000); page.wait_for_timeout(1500)
        page.locator(".mine-row", has_text="外观主题").click(); page.wait_for_timeout(600)
        sheet = page.inner_text(".theme-sheet")
        check("主题面板 8 套（含留白与敬请期待）", page.locator(".theme-card").count() == 8 and "留白" in sheet and "敬请期待" in sheet)
        page.locator(".theme-card", has_text="夜行荧光").click(); page.wait_for_timeout(700)
        neon = page.evaluate("() => ({attr: document.documentElement.getAttribute('data-theme'), bg: getComputedStyle(document.documentElement).getPropertyValue('--he-color-background').trim(), mode: document.documentElement.getAttribute('data-mode')})")
        check("夜行荧光主题生效（#040b08 / dark）", neon["attr"] == "trail-neon" and neon["bg"].lower() == "#040b08" and neon["mode"] == "dark", json.dumps(neon))
        page.locator(".theme-card", has_text="晨雾薄荷").click(); page.wait_for_timeout(600)
        page.reload(wait_until="domcontentloaded"); page.wait_for_timeout(1600)
        check("刷新后保持 mist-mint", page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "mist-mint")
        page.goto(BASE + "/#/pages/index/index", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("() => !!window.__mapStage", timeout=60000); page.wait_for_timeout(1400)
        st_mint = page.evaluate("() => window.__mapStage.getState()")
        check("晨雾薄荷主题下地图底色变化", st_mint["background"].lower() == "#eaf8f0", json.dumps(st_mint, ensure_ascii=False)[:140])
        page.screenshot(path=str(OUT / "04-index-mint.png"))
        page.goto(BASE + "/#/pages/account/account", wait_until="domcontentloaded", timeout=60000); page.wait_for_timeout(1400)
        page.locator(".mine-row", has_text="外观主题").click(); page.wait_for_timeout(500)
        page.locator(".theme-card", has_text="留白").click(); page.wait_for_timeout(700)
        check("留白主题生效", page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "air-white")
        page.locator(".theme-card", has_text="山野汽水").click(); page.wait_for_timeout(600)
        check("切回山野汽水生效", page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "alpine-pop")
        page.locator(".theme-close").click(); page.wait_for_timeout(300)

        # 5) 各页面关键内容（桌面）
        pages = [
            ("05-plan.png", "/#/pages/plan/plan", ["规划", "AI 推荐", "手动规划"]),
            ("06-plan-manual.png", "/#/pages/plan/plan?mode=manual", ["规划", "生成三套方案"]),
            ("07-routes.png", "/#/pages/routes/routes", ["路线", "路线库", "我的路线", "推荐路线"]),
            ("08-routes-mine.png", "/#/pages/routes/routes?tab=mine", ["我的路线", "登记我的路线", "行程与复盘"]),
            ("09-routes-rec.png", "/#/pages/routes/routes?tab=recommended", ["季推荐榜", "综合推荐分"]),
            ("10-gear.png", "/#/pages/gear/gear", ["装备", "装备库", "我的装备", "推荐装备"]),
            ("11-gear-mine.png", "/#/pages/gear/gear?tab=mine", ["我的装备", "拍照入库"]),
            ("12-forum.png", "/#/pages/forum/forum", ["论坛", "发帖"]),
            ("13-account.png", "/#/pages/account/account", ["我的", "外观主题", "足垫数据", "行程与复盘"]),
            ("14-insole.png", "/#/pages/insole/insole", ["足垫数据", "徒步 walk", "滑雪 ski"]),
            ("15-trips.png", "/#/pages/trips/trips", ["行程与复盘", "新建行程"]),
        ]
        for filename, path, expects in pages:
            page.goto(BASE + path, wait_until="domcontentloaded", timeout=60000); page.wait_for_timeout(1600)
            text = page.inner_text("body")
            missing = [item for item in expects if item not in text]
            overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
            check(f"{filename} 关键内容且无横向溢出", not missing and not overflow, f"missing={missing} overflow={overflow}")
            page.screenshot(path=str(OUT / filename))

        # 6) 移动端 390×844
        mobile = ctx.new_page(); mlogs = []
        attach(mobile, mlogs)
        mobile.set_viewport_size({"width": 390, "height": 844})
        for filename, path, expects in [
            ("m01-index.png", "/#/pages/index/index", ["路线推荐", "装备推荐"]),
            ("m02-routes.png", "/#/pages/routes/routes", ["路线库", "推荐路线"]),
            ("m03-plan.png", "/#/pages/plan/plan", ["AI 推荐", "手动规划"]),
            ("m04-gear.png", "/#/pages/gear/gear", ["装备库", "推荐装备"]),
            ("m05-insole.png", "/#/pages/insole/insole", ["足垫数据", "滑雪 ski"]),
        ]:
            mobile.goto(BASE + path, wait_until="domcontentloaded", timeout=90000); mobile.wait_for_timeout(1700)
            if filename == "m01-index.png":
                mobile.wait_for_function("() => !!window.__mapStage", timeout=30000)
            text = mobile.inner_text("body")
            missing = [x for x in expects if x not in text]
            overflow = mobile.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
            check(f"{filename} 移动端内容且无溢出", not missing and not overflow, f"missing={missing} overflow={overflow}")
            mobile.screenshot(path=str(OUT / filename))
        nav = mobile.evaluate("() => [...document.querySelectorAll('.nav-item')].map(e => { const r = e.getBoundingClientRect(); return { key: e.getAttribute('data-tab'), inView: r.left >= -1 && r.right <= innerWidth + 1 && r.height >= 44 }; })")
        check("移动端底栏 7 项全部同屏且命中≥44px", len(nav) == 7 and all(x["inView"] for x in nav), json.dumps(nav, ensure_ascii=False))
        mobile.close()

        check("桌面端无 pageerror/console error", not [l for l in logs if l.startswith(("pageerror", "error:"))], json.dumps(logs[:4], ensure_ascii=False))
        check("移动端无 pageerror/console error", not [l for l in mlogs if l.startswith(("pageerror", "error:"))], json.dumps(mlogs[:4], ensure_ascii=False))
        browser.close()

    failed = [name for name, ok, _ in results if not ok]
    print(f"\nSUMMARY total={len(results)} pass={len(results) - len(failed)} fail={len(failed)}")
    if failed:
        print("FAILED:", failed)
    print("SHOTS:", OUT)


if __name__ == "__main__":
    main()
