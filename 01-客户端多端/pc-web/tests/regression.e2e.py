#!/usr/bin/env python3
"""
前端端到端回归测试（tests/regression.e2e.py）
运行：BASE_URL=http://127.0.0.1:8765 python3 tests/regression.e2e.py
依赖：Python 3 + playwright（Chromium），后端服务已启动（可用本地 FastAPI + AUTH_DEV_MODE=1）。
覆盖：共享导航历史（三条路径 + 前进后退）、未知路由兜底（query/尾斜杠/旧链接）、
规划结果标题 0/1/2/3 套与对比控件显隐、移动端 360/390 筛选 chip 不被压成竖排、active 导航滚入可视区。
"""
import json
import os
import sys
import urllib.request
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8765").rstrip("/")
EXE = os.environ.get(
    "CHROMIUM_EXE",
    "/Users/nanyu/Library/Caches/ms-playwright/chromium_headless_shell-1234/chrome-headless-shell-mac-arm64/chrome-headless-shell",
)

failures = []


def check(name, condition, detail=""):
    print(("PASS " if condition else "FAIL ") + name + (f" :: {detail}" if detail else ""))
    if not condition:
        failures.append(f"{name} {detail}")


def launch(p):
    if EXE and os.path.exists(EXE):
        return p.chromium.launch(executable_path=EXE)
    return p.chromium.launch()


def post_json(path, payload):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def main():
    with sync_playwright() as p:
        browser = launch(p)

        # 1) 历史路径：首页 → 路线库 → 装备，逐次后退/前进
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(BASE + "/", wait_until="networkidle")
        page.wait_for_timeout(400)
        page.locator(".nav-item", has_text="路线库").click()
        page.wait_for_timeout(400)
        page.locator(".nav-item", has_text="装备账本").click()
        page.wait_for_timeout(400)
        check("首页→路线库→装备 当前在装备页", "#/pages/gear/gear" in page.url, page.url)
        page.go_back(); page.wait_for_timeout(450)
        check("后退回到路线库", "#/pages/routes/routes" in page.url, page.url)
        page.go_back(); page.wait_for_timeout(450)
        check("再后退回到首页（非 about:blank）", page.url.endswith("/#/") or "#/pages/index/index" in page.url, page.url)
        page.go_forward(); page.wait_for_timeout(450)
        check("前进回到路线库", "#/pages/routes/routes" in page.url, page.url)
        page.go_forward(); page.wait_for_timeout(450)
        check("再前进回到装备", "#/pages/gear/gear" in page.url, page.url)
        page.close()

        # 深链路线库 → 装备 → 后退
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(BASE + "/#/pages/routes/routes", wait_until="networkidle")
        page.wait_for_timeout(400)
        page.locator(".nav-item", has_text="装备账本").click()
        page.wait_for_timeout(400)
        page.go_back(); page.wait_for_timeout(450)
        check("深链路线库→装备 后退回到路线库", "#/pages/routes/routes" in page.url, page.url)
        page.close()

        # 首页 → 规划 → 后退 + 深链预填参数
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(BASE + "/", wait_until="networkidle")
        page.wait_for_timeout(400)
        page.locator(".app-btn-wrap", has_text="带入规划").first.click()
        page.wait_for_timeout(700)
        check("首页→规划", "#/pages/plan/plan?" in page.url and "routeName=" in page.url, page.url)
        check("规划 URL 查询参数未被二次编码", "%25" not in page.url, page.url)
        prefill = page.locator("textarea").first.input_value()
        check("规划预填路线名正确（无乱码）", "嵩山" in prefill and "%E5" not in prefill, prefill)
        page.go_back(); page.wait_for_timeout(600)
        check("规划后退回首页", page.url.endswith("/#/") or "#/pages/index/index" in page.url, page.url)
        page.close()

        # 断点切换和底部导航应同时适配，详情操作不能被其他元素截获。
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(BASE + "/", wait_until="networkidle")
        page.set_viewport_size({"width": 320, "height": 720})
        page.wait_for_selector(".ap-m-rec")
        check("首页切换手机布局", page.locator(".ap-hero").count() == 0)
        check("七个入口全部可见", page.evaluate("""() => {
            const items = [...document.querySelectorAll('.nav-item')];
            return items.length === 7 && items.every(e => {
                const r = e.getBoundingClientRect();
                return r.left >= 0 && r.right <= innerWidth && e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
            });
        }"""))
        page.locator(".ap-m-rec").click()
        page.wait_for_selector(".sticky-cta")
        check("手机详情按钮可点击", page.evaluate("""() => {
            const items = [...document.querySelectorAll('.sticky-cta .app-btn-wrap')];
            return items.length === 2 && items.every(e => {
                const r = e.getBoundingClientRect();
                return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
            });
        }"""))
        page.close()

        # 首页提交只触发一次规划，刷新不会再次提交。
        page = browser.new_page(viewport={"width": 390, "height": 844})
        requests = []
        page.on("request", lambda req: requests.append(req.post_data_json.get("hours")) if req.url.endswith("/api/plan") else None)
        page.goto(BASE + "/", wait_until="networkidle")
        page.locator(".ap-ask-input input").fill("周末徒步半天，新手，预算500")
        page.locator(".ap-go").click()
        page.wait_for_selector(".result-flow")
        check("周末半天按 4 小时规划", requests == [4], str(requests))
        page.reload(wait_until="networkidle")
        check("首页生成一次且刷新不重发", len(requests) == 1, str(requests))
        check("手机仅显示一个生成按钮", page.locator(".app-btn-wrap:visible", has_text="生成方案").count() == 1)
        page.close()

        # 2) 未知路由兜底：query、尾斜杠、旧链接；真实详情 404 空态不被破坏
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        for label, url in [
            ("未知路由+query", "/#/pages/not-exist/index?x=1"),
            ("未知路由+尾斜杠", "/#/pages/not-exist/index/"),
            ("旧链接", "/#/legacy-old-link"),
        ]:
            page.goto(BASE + url, wait_until="networkidle")
            page.wait_for_timeout(500)
            body = page.inner_text("body")
            check(f"{label} 显示 NotFound 与公共导航", "页面不存在" in body and "山野智途" in body, page.url)
            check(f"{label} 有返回首页/进入路线库入口", "返回首页" in body and "进入路线库" in body)
        page.goto(BASE + "/#/pages/not-exist/index?x=1", wait_until="networkidle")
        page.wait_for_timeout(400)
        page.locator(".page-header-actions .app-btn-wrap", has_text="进入路线库").click()
        page.wait_for_timeout(500)
        check("NotFound 进入路线库可用", "#/pages/routes/routes" in page.url, page.url)
        page.goto(BASE + "/#/pages/route/detail?id=__missing__", wait_until="networkidle")
        page.locator(".app-empty").wait_for(state="visible")
        body = page.inner_text("body")
        check("路线详情无效 id 仍显示详情空态", "路线不存在或已下线" in body and "页面不存在" not in body)
        page.close()

        # 3) 规划结果标题 0/1/2/3 套与对比控件
        one = post_json("/api/plan", {"query": "嵩山徒步"})
        three = post_json("/api/plan", {"query": "周末想去爬山，新手，朋友同行，预算500"})
        check("接口基线：嵩山 1 套 / 通用 3 套", len(one.get("options", [])) == 1 and len(three.get("options", [])) == 3)
        for n in (0, 1, 2, 3):
            data = json.loads(json.dumps(three))
            if n == 0:
                data["options"] = []
            elif n == 1:
                data = json.loads(json.dumps(one))
            elif n == 2:
                data["options"] = data["options"][:2]
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            pg = ctx.new_page()
            body = json.dumps(data)
            pg.route("**/api/plan", lambda route, request=None, body=body: route.fulfill(
                status=200, content_type="application/json", body=body))
            pg.goto(BASE + "/#/pages/plan/plan", wait_until="networkidle")
            pg.wait_for_timeout(300)
            pg.locator("textarea").first.fill("周末想去爬山，新手，朋友同行，预算500")
            pg.locator(".form-actions .app-btn-wrap").first.click()
            pg.wait_for_timeout(900)
            sections = pg.evaluate("() => [...document.querySelectorAll('.result-flow .ui-section-title')].map(e => e.innerText.trim())")
            option_cards = pg.locator(".option-card").count()
            empty_count = pg.locator(".result-flow .app-empty").count()
            detail_cards = pg.locator(".detail-card").count()
            if n == 0:
                check("0 套显示空态且无对比/详情卡", empty_count == 1 and option_cards == 0 and detail_cards == 0, str(sections))
            elif n == 1:
                check("1 套标题为方案详情且无对比控件", any("方案详情" in s for s in sections) and not any("对比" in s for s in sections) and option_cards == 0 and detail_cards == 1, str(sections))
            else:
                check(f"{n} 套显示对比 {n} 套方案", f"对比 {n} 套方案" in sections and option_cards == n and detail_cards == 1, str(sections))
            ctx.close()

        # 4) 移动端 360/390 路线筛选 chip + active 导航可见
        for width in (360, 390):
            ctx = browser.new_context(viewport={"width": width, "height": 800})
            pg = ctx.new_page()
            pg.goto(BASE + "/#/pages/routes/routes", wait_until="networkidle")
            pg.wait_for_timeout(600)
            pg.get_by_text("展开筛选", exact=True).click()
            pg.wait_for_selector(".filter-row .app-chip")
            chips = pg.evaluate("""() => [...document.querySelectorAll('.filter-row .app-chip')].map(e => {
                const r = e.getBoundingClientRect();
                const cs = getComputedStyle(e);
                return {t: e.innerText.replace('✓','').trim(), w: Math.round(r.width), h: Math.round(r.height), shrink: cs.flexShrink, ov: document.documentElement.scrollWidth - window.innerWidth};
            })""")
            bad = [c for c in chips if c["h"] > 56 or c["shrink"] != "0"]
            check(f"{width}px 筛选 chip 不逐字竖排", len(bad) == 0, str(bad[:3]))
            check(f"{width}px 无横向溢出", all(c["ov"] <= 1 for c in chips))
            # 筛选计数：全部 11 / 徒步登山 5 / +风险中 3
            def chip(label):
                pg.evaluate("(l) => { const e=[...document.querySelectorAll('.filter-row .app-chip')].find(x => x.innerText.replace('✓','').trim()===l); if(e) e.click(); }", label)
                pg.wait_for_timeout(180)
            chip("徒步登山"); c1 = pg.locator(".route-card").count()
            chip("中"); c2 = pg.locator(".route-card").count()
            check(f"{width}px 筛选计数 徒步登山 5 / 风险中 3", c1 == 5 and c2 == 3, f"{c1}/{c2}")
            ctx.close()

        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        pg = ctx.new_page()
        pg.goto(BASE + "/#/pages/account/account", wait_until="networkidle")
        pg.wait_for_timeout(700)
        nav = pg.evaluate("""() => {
            const s = document.querySelector('.nav-scroll .uni-scroll-view-scrollbar-hidden') || document.querySelector('.nav-scroll .uni-scroll-view');
            const a = document.querySelector('.nav-item.on');
            if (!s || !a) return null;
            const sr = s.getBoundingClientRect(), ar = a.getBoundingClientRect();
            return {visible: ar.left >= sr.left - 1 && ar.right <= sr.right + 1, current: a.getAttribute('aria-current'), sl: Math.round(s.scrollLeft)};
        }""")
        check("390px 账号页 active 导航自动进入可视区且 aria-current=page", bool(nav and nav["visible"] and nav["current"] == "page"), str(nav))
        ctx.close()
        # 从绘制结果反查实际点击位置，避免只验证数学投影却漏掉画布缩放偏差。
        for width in (390, 1440):
            mobile = width == 390
            ctx = browser.new_context(viewport={"width": width, "height": 900},
                                      has_touch=mobile, reduced_motion="reduce")
            pg = ctx.new_page()
            pg.goto(BASE + "/", wait_until="networkidle")
            pg.wait_for_timeout(500)
            name = pg.locator(".hud-name,.ap-m-rec-title")
            previous = name.inner_text()
            point = pg.evaluate("""() => {
                const c = document.querySelector('.globe-canvas canvas'), r = c.getBoundingClientRect();
                const pixels = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
                for (let i = 0; i < pixels.length; i += 4) {
                    if (pixels[i] === 255 && pixels[i+1] === 107 && pixels[i+2] === 58 && pixels[i+3] > 240)
                        return [r.x + i/4 % c.width * r.width / c.width,
                                r.y + Math.floor(i/4 / c.width) * r.height / c.height + 3];
                }
            }""")
            if point:
                (pg.touchscreen.tap if mobile else pg.mouse.click)(*point)
                pg.wait_for_timeout(350)
            check(f"{width}px 地球锚点切换路线", bool(point and previous != name.inner_text()))
            pg.goto(BASE + "/#/pages/route/detail?id=songshan-sanhuangzhai", wait_until="networkidle")
            plot = pg.locator(".elevation")
            plot.evaluate("el => el.scrollIntoView({block:'center'})")
            pg.wait_for_timeout(400)
            rect = plot.bounding_box()
            (pg.touchscreen.tap if mobile else pg.mouse.move)(rect["x"] + 25, rect["y"] + 75)
            pg.wait_for_timeout(200)
            check(f"{width}px 海拔图可选起点", plot.inner_text().strip().startswith("0 km"))
            plot.focus()
            pg.keyboard.press("ArrowRight")
            pg.wait_for_timeout(150)
            check(f"{width}px 方向键切换海拔节点", plot.inner_text().strip().startswith("3 km"))
            ctx.close()
        browser.close()

    if failures:
        print(f"\nFAILED {len(failures)} checks")
        sys.exit(1)
    print("\nALL E2E REGRESSION CHECKS PASSED")


if __name__ == "__main__":
    main()
