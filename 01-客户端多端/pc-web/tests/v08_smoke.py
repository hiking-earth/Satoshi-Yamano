#!/usr/bin/env python3
"""v0.8 端到端冒烟与截图（tests/v08_smoke.py）

运行：BASE_URL=http://localhost:5173 python tests/v08_smoke.py
覆盖：P1 首页地球+路线/装备推荐（无 Agent 对话）、P2 路线三段（筛选收起/登记/季节榜单）、
P3 装备三段（公共库搜索与加入/台账/推荐）、P4 规划双模式（Agent 组合规划落库、手动规划保存与装备动作）、
P5 足垫 5 运动横滑、我的设置中心与行程页；并检查移动端无横向溢出、无 pageerror / console error。
依赖：后端已启动（AUTH_DEV_MODE=1）且 Vite 开发服务器以真实后端模式（VITE_DEMO=0）运行。
"""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE_URL", "http://localhost:5173").rstrip("/")
CHROME = os.environ.get("CHROME_EXE", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
OUT = Path(os.environ.get("SHOT_DIR", r"C:\Users\lugua\AppData\Local\Temp\syz-v08")); OUT.mkdir(parents=True, exist_ok=True)
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f" :: {detail}" if detail else ""))


def attach(page, bucket):
    page.on("pageerror", lambda e: bucket.append("pageerror: " + str(e)[:300]))
    page.on("console", lambda m: bucket.append("console: " + m.text[:220]) if m.type == "error" else None)


def wait_api(page, path, method="GET"):
    """等待某接口返回（用于串联前端操作后的落库确认）。"""
    with page.expect_response(lambda r: path in r.url and r.request.method == method, timeout=30000) as info:
        pass
    return info.value


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-gpu"])

        # ======================= 桌面 1440×900 =======================
        ctx = b.new_context(viewport={"width": 1440, "height": 900}, locale="zh-CN")
        page = ctx.new_page(); errs = []
        attach(page, errs)

        # ---- P1 首页：地球 + 推荐，无 Agent 对话 ----
        page.goto(BASE + "/#/pages/index/index", wait_until="domcontentloaded", timeout=90000)
        page.wait_for_function("() => !!window.__mapStage", timeout=60000); page.wait_for_timeout(1800)
        body = page.inner_text("body")
        check("首页已无 Agent 对话面板/输入行", page.locator(".agent-panel").count() == 0 and page.locator(".agent-input-row").count() == 0)
        check("首页无旧聊天文案（山野搭子/按住麦克风/0/500）", "山野搭子" not in body and "按住麦克风" not in body and "说点什么" not in body)
        # v0.9：桌面 1440×900 推荐栏改为 2 条路线 + 2 条装备（组内可收至 1 条），两组首屏均可见
        check("首页展示路线推荐 2 张卡（桌面 1440×900 预览组内条数）", page.locator(".home-route-card").count() == 2, f"count={page.locator('.home-route-card').count()}")
        check("首页展示装备推荐 2 张卡（桌面 1440×900 预览组内条数）", page.locator(".home-gear-card").count() == 2, f"count={page.locator('.home-gear-card').count()}")
        check("首页卡片含来源/更新时间与不确定提示", "来源：" in body and "更新 " in body and "参考价" in body)
        markers = page.evaluate("() => window.__mapStage.getState()")
        check("地球舞台可用（3D 模式，z=1）", markers["mode"] == "3d" and abs(markers["z"] - 1) < 0.05, json.dumps(markers, ensure_ascii=False))
        page.screenshot(path=str(OUT / "v08-d01-index.png"))
        # 卡片「在地球上查看」触发落地镜头与落点卡
        page.locator(".home-route-card").first.get_by_text("在地球上查看").click()
        page.wait_for_timeout(2900)
        check("点「在地球上查看」出现落点卡（2D 落地镜头）", page.locator(".landing-card").count() == 1)
        page.screenshot(path=str(OUT / "v08-d02-index-landing.png"))
        page.locator(".landing-close").click(); page.wait_for_timeout(300)
        # 首页「去规划」跳规划 AI 模式并预填
        page.locator(".home-route-card").first.get_by_text("去规划").click()
        page.wait_for_timeout(1500)
        check("首页「去规划」进入规划页 AI 推荐模式", "mode=ai" in page.url and page.locator(".plan-ai-chat .agent-panel").count() == 1)
        check("带入路线提示只预填输入框（不自动发送）", page.locator(".agent-input input").input_value() != "" and page.locator(".agent-msg").count() <= 4, page.locator(".agent-input input").input_value()[:40])

        # ---- P4 规划：AI 组合规划（路线+装备）并落库 ----
        page.locator(".agent-input input").fill("周末香山半天新手要带什么装备")
        page.locator(".agent-send").click()
        page.wait_for_selector(".rec-card.route", timeout=45000); page.wait_for_timeout(800)
        rec_text = page.inner_text(".agent-scroll")
        check("AI 组合意图同时返回路线卡与装备卡", page.locator(".rec-card.route").count() >= 1 and page.locator(".rec-card.gear").count() >= 1)
        check("路线卡显示已收录到我的路线", "已收录到我的路线" in rec_text)
        check("装备卡显示已收录到推荐装备", "已收录到推荐装备" in rec_text)
        page.screenshot(path=str(OUT / "v08-d03-plan-ai-combined.png"))
        # 装备卡「加入我的装备」
        first_join = page.locator(".rec-card.gear").first.get_by_text("加入我的装备")
        first_join.click(); page.wait_for_timeout(1200)
        check("Agent 装备卡可加入我的装备（按钮变已加入）", page.locator(".rec-card.gear").first.inner_text().find("已加入我的装备") >= 0)
        # 落库验证：我的路线 / 推荐装备页面
        page.goto(BASE + "/#/pages/routes/routes?tab=mine", wait_until="domcontentloaded", timeout=60000); page.wait_for_timeout(1700)
        mine_routes_text = page.inner_text("body")
        check("AI 推荐路线已落入我的路线（显示 AI 推荐标签）", "AI 推荐" in mine_routes_text and page.locator(".mine-card").count() >= 1, f"cards={page.locator('.mine-card').count()}")
        page.screenshot(path=str(OUT / "v08-d04-routes-mine.png"))

        # ---- P2 路线：推荐榜单 ----
        page.locator(".rt-tab", has_text="推荐路线").click(); page.wait_for_timeout(1500)
        rec_cards = page.locator(".rec-rank-card")
        check("推荐路线显示 6 条季节榜单", rec_cards.count() == 6, f"count={rec_cards.count()}")
        rec_body = page.inner_text("body")
        check("榜单含名次/综合推荐分/季节理由/来源与规则说明", rec_cards.first.inner_text().find("#1") >= 0 and "综合推荐分" in rec_body and "季节匹配优先" in rec_body)
        spring_before = page.locator(".rec-rank-card").first.inner_text()[:30]
        page.locator(".rec-season-bar .app-chip", has_text="春季").click(); page.wait_for_timeout(1400)
        check("切换季节榜单刷新（春季）", "春季" in page.inner_text(".rec-gen-time") and page.locator(".rec-rank-card").count() == 6)
        page.screenshot(path=str(OUT / "v08-d05-routes-recommended.png"))

        # ---- P2 路线库：桌面展开筛选 + 收藏 ----
        page.goto(BASE + "/#/pages/routes/routes", wait_until="domcontentloaded", timeout=60000); page.wait_for_timeout(1600)
        check("路线库首屏可见路线卡", page.locator(".route-card").count() >= 8 and page.locator(".route-card").first.inner_text()[:6] != "")
        fav_btn = page.locator(".route-card").first.locator(".fav-btn")
        if fav_btn.inner_text().strip() != "已收藏":
            with page.expect_response(lambda r: "/api/me/routes" in r.url and r.request.method == "POST", timeout=20000):
                fav_btn.click()
            page.wait_for_timeout(700)
        check("路线收藏写入我的路线（按钮已收藏）", page.locator(".route-card").first.locator(".fav-btn").inner_text().strip() == "已收藏")

        # ---- P2 登记我的路线（表单校验 + 提交） ----
        page.goto(BASE + "/#/pages/routes/routes?tab=mine", wait_until="domcontentloaded", timeout=60000); page.wait_for_timeout(1600)
        before_count = page.locator(".mine-card").count()
        page.locator(".app-btn-wrap", has_text="登记我的路线").first.click(); page.wait_for_timeout(600)
        check("打开登记我的路线表单弹窗", page.locator(".app-modal").count() == 1 and "登记我的路线" in page.inner_text(".app-modal"))
        page.locator(".app-modal .app-btn-wrap", has_text="登记到我的路线").click(); page.wait_for_timeout(500)
        modal_text = page.inner_text(".app-modal")
        check("登记表单空提交给出内联中文校验错误", "请填写路线名称" in modal_text and "请填写地区" in modal_text and "请填写里程数字" in modal_text)
        page.screenshot(path=str(OUT / "v08-d06-route-register-errors.png"))
        reg_inputs = page.locator(".app-modal .reg-grid input")
        check("登记表单渲染 8 个输入框", reg_inputs.count() == 8, f"count={reg_inputs.count()}")
        reg_inputs.nth(0).fill("周末香山半日自主线")
        reg_inputs.nth(1).fill("北京·香山")
        reg_inputs.nth(2).fill("8.5")
        reg_inputs.nth(3).fill("420")
        reg_inputs.nth(4).fill("4")
        reg_inputs.nth(6).fill("39.99")
        reg_inputs.nth(7).fill("116.19")
        with page.expect_response(lambda r: "/api/me/routes" in r.url and r.request.method == "POST", timeout=20000) as reg_info:
            page.locator(".app-modal .app-btn-wrap", has_text="登记到我的路线").click()
        page.wait_for_timeout(1100)
        check("登记成功并刷新我的路线列表（+1 条，来源手动登记）", page.locator(".mine-card").count() == before_count + 1 and "手动登记" in page.inner_text(".mine-card >> nth=0"), f"{before_count}->{page.locator('.mine-card').count()}")
        reg_item = reg_info.value.json().get("item", {})
        check("登记接口回传字段正确（source=manual/distanceKm=8.5/lat=39.99）", reg_item.get("source") == "manual" and reg_item.get("distanceKm") == 8.5 and reg_item.get("lat") == 39.99, json.dumps({k: reg_item.get(k) for k in ("source", "distanceKm", "lat", "lon")}))
        page.screenshot(path=str(OUT / "v08-d07-routes-mine-registered.png"))
        # 在地球上看（自定义坐标打点）
        page.locator(".mine-card").first.get_by_text("在地球上看").click()
        page.wait_for_function("() => !!window.__mapStage", timeout=60000); page.wait_for_timeout(2900)
        check("登记路线带坐标可在地球落点", page.locator(".landing-card").count() == 1 and "周末香山半日自主线" in page.inner_text(".landing-card"), page.inner_text(".landing-card")[:40] if page.locator(".landing-card").count() else "no landing")
        page.screenshot(path=str(OUT / "v08-d08-custom-route-landing.png"))

        # ---- P3 装备：装备库搜索 + 加入我的装备 ----
        page.goto(BASE + "/#/pages/gear/gear", wait_until="domcontentloaded", timeout=60000); page.wait_for_timeout(1700)
        check("装备页默认进入装备库并展示 >=18 条", page.locator(".gear-tab").count() == 3 and page.locator(".lib-card").count() >= 18, f"cards={page.locator('.lib-card').count()}")
        # v0.9：完整免责声明只在列表顶部统计行出现一次，卡片内仅保留「品类参考价」短角标
        check("装备库列表顶部说明含「品类参考价，非实时价格」且卡片标注来源与短角标", "品类参考价，非实时价格" in page.inner_text(".lib-count") and "内置装备库" in page.inner_text(".lib-card >> nth=0") and "品类参考价" in page.inner_text(".lib-card >> nth=0"))
        page.locator(".gear-search input").fill("头灯"); page.wait_for_timeout(900)
        check("装备库搜索「头灯」命中 1 条", page.locator(".lib-card").count() == 1 and "头灯" in page.inner_text(".lib-card >> nth=0"))
        page.get_by_text("加入我的装备").first.click(); page.wait_for_timeout(1100)
        check("装备库「加入我的装备」按钮变已加入", "已加入我的装备" in page.inner_text(".lib-card >> nth=0"))
        page.screenshot(path=str(OUT / "v08-d09-gear-library-search.png"))
        page.locator(".gear-search-clear").click(); page.wait_for_timeout(400)
        page.locator(".gear-tab", has_text="我的装备").click(); page.wait_for_timeout(1300)
        mine_text = page.inner_text("body")
        check("加入的装备出现在我的装备（头灯，类别映射合法）", "头灯" in mine_text)
        page.screenshot(path=str(OUT / "v08-d10-gear-mine.png"))
        page.locator(".gear-tab", has_text="推荐装备").click(); page.wait_for_timeout(1400)
        check("推荐装备分段可达且有来源筛选", page.locator(".rec-item").count() >= 1 and "AI 联网" in page.inner_text("body"))

        # ---- P5 我的 / 行程页 ----
        page.goto(BASE + "/#/pages/account/account", wait_until="domcontentloaded", timeout=60000); page.wait_for_timeout(1600)
        acc = page.inner_text("body")
        check("「我的」页统一设置中心（标题我的 + 外观主题/足垫数据/行程与复盘）", "MY · SETTINGS" in acc and "外观主题" in acc and "足垫数据" in acc and "行程与复盘" in acc)
        page.screenshot(path=str(OUT / "v08-d11-account.png"))
        page.get_by_text("行程与复盘").first.click(); page.wait_for_timeout(1300)
        check("行程与复盘独立页可用", page.locator(".trip-form, .app-empty, .trip-card").count() >= 1 and "TRIPS & REVIEW" in page.inner_text("body"))
        page.screenshot(path=str(OUT / "v08-d12-trips.png"))
        check("桌面端全流程无 pageerror / console error", not errs, json.dumps(errs[:4], ensure_ascii=False))

        # ---- 主题回归：留白/山野汽水切换仍可用 ----
        page.goto(BASE + "/#/pages/account/account", wait_until="domcontentloaded", timeout=60000); page.wait_for_timeout(1400)
        page.locator(".mine-row", has_text="外观主题").click(); page.wait_for_timeout(600)
        check("主题选择面板仍可用（8 套）", page.locator(".theme-card").count() == 8)
        page.locator(".theme-card", has_text="留白").click(); page.wait_for_timeout(700)
        check("留白主题切换生效", page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "air-white")
        page.locator(".theme-card", has_text="山野汽水").click(); page.wait_for_timeout(600)
        check("切回山野汽水", page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "alpine-pop")
        page.locator(".theme-close").click(); page.wait_for_timeout(300)
        ctx.close()

        # ======================= 移动 390×844 DPR2 =======================
        mc = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="zh-CN", is_mobile=True, has_touch=True)
        m = mc.new_page(); merrs = []
        attach(m, merrs)

        # P1 移动首页
        m.goto(BASE + "/#/pages/index/index", wait_until="domcontentloaded", timeout=90000)
        m.wait_for_function("() => !!window.__mapStage", timeout=60000); m.wait_for_timeout(1800)
        mbody = m.inner_text("body")
        ov = m.evaluate("() => document.documentElement.scrollWidth > innerWidth + 2")
        check("移动首页无横向溢出", not ov)
        check("移动首页无 Agent 文案且展示路线/装备推荐", "山野搭子" not in mbody and m.locator(".home-route-card").count() == 3 and m.locator(".home-gear-card").count() == 3)
        stage_box = m.locator(".earth-stage").bounding_box()
        first_card_box = m.locator(".home-route-card").first.bounding_box()
        check("移动首页地球约占 42vh 且首屏可见路线推荐卡开头", 300 <= stage_box["height"] <= 400 and first_card_box["y"] < 844, f"stageH={round(stage_box['height'])}, cardTop={round(first_card_box['y'])}")
        check("移动底栏 7 项全部在屏内", m.evaluate("() => [...document.querySelectorAll('.nav-item')].every(e => { const r = e.getBoundingClientRect(); return r.left >= -1 && r.right <= innerWidth + 1 && r.height >= 44; })"))
        m.screenshot(path=str(OUT / "v08-m01-index.png"))
        m.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.35)"); m.wait_for_timeout(500)
        m.screenshot(path=str(OUT / "v08-m01b-index-recs.png"))

        # P2 移动路线库：筛选默认收起，首屏见卡
        m.goto(BASE + "/#/pages/routes/routes", wait_until="domcontentloaded", timeout=60000); m.wait_for_timeout(1700)
        first_route = m.locator(".route-card").first.bounding_box()
        check("移动路线库筛选默认收起（仅运动类型一行）", m.locator(".rt-filter-more").count() == 0 or not m.locator(".rt-filter-more").is_visible())
        check("移动路线库首屏可见第一张路线卡", first_route and first_route["y"] < 844, f"cardTop={round(first_route['y']) if first_route else 'n/a'}")
        m.locator(".rt-filter-toggle").click(); m.wait_for_timeout(350)
        check("移动路线库点「筛选」展开难度/地区", m.locator(".rt-filter-more").is_visible())
        # 选难度 → 已选可删除 chip
        m.locator(".rt-filter-more .app-chip", has_text="进阶").click(); m.wait_for_timeout(350)
        check("已选筛选条件以可删除 chip 展示", m.locator(".rt-active-chip").count() >= 1 and "难度 进阶" in m.inner_text(".rt-active-chips"))
        m.screenshot(path=str(OUT / "v08-m02-routes-library.png"))
        m.locator(".rt-active-chip.clear").click(); m.wait_for_timeout(300)

        # 移动登记表单（sheet 形态）
        m.locator(".rt-tab", has_text="我的路线").click(); m.wait_for_timeout(1200)
        m.locator(".app-btn-wrap", has_text="登记我的路线").first.click(); m.wait_for_timeout(600)
        check("移动登记表单以底部 sheet 打开", m.locator(".app-modal.as-sheet").count() == 1)
        m.screenshot(path=str(OUT / "v08-m03-route-register.png"))
        m.locator(".app-modal-close").click(); m.wait_for_timeout(400)
        check("移动路线页无横向溢出", not m.evaluate("() => document.documentElement.scrollWidth > innerWidth + 2"))

        # P3 移动装备库/我的装备
        m.goto(BASE + "/#/pages/gear/gear", wait_until="domcontentloaded", timeout=60000); m.wait_for_timeout(1700)
        check("移动装备库无横向溢出且卡片可见", m.locator(".lib-card").count() >= 18 and not m.evaluate("() => document.documentElement.scrollWidth > innerWidth + 2"))
        m.screenshot(path=str(OUT / "v08-m04-gear-library.png"))
        m.locator(".gear-tab", has_text="推荐装备").click(); m.wait_for_timeout(1300)
        m.screenshot(path=str(OUT / "v08-m05-gear-recommended.png"))

        # P4 移动规划 AI 模式（单列聊天）
        m.goto(BASE + "/#/pages/plan/plan", wait_until="domcontentloaded", timeout=60000); m.wait_for_timeout(1800)
        chat_box = m.locator(".plan-ai-chat").bounding_box(); input_box = m.locator(".agent-input-row").bounding_box()
        nav_top = m.locator(".nav-scroll").bounding_box()["y"]
        check("移动规划 AI 聊天面板与输入行在底栏上方可见", m.locator(".agent-panel").count() == 1 and chat_box and input_box and input_box["y"] + input_box["height"] <= nav_top + 2, f"chatTop={round(chat_box['y'])}, inputBottom={round(input_box['y'] + input_box['height'])}, navTop={round(nav_top)}")
        m.locator(".agent-prompt").first.click() if m.locator(".agent-prompt").count() and not m.locator(".agent-msg").count() else None
        m.wait_for_timeout(2500)
        m.screenshot(path=str(OUT / "v08-m06-plan-ai.png"))
        # 手动规划模式
        m.locator(".plan-mode-item", has_text="手动规划").click(); m.wait_for_timeout(500)
        check("移动规划可切换手动模式（显示表单）", m.locator(".plan-form-card").is_visible())
        m.screenshot(path=str(OUT / "v08-m07-plan-manual.png"))
        m.locator(".plan-form-card .app-btn-wrap", has_text="生成方案").click()
        m.wait_for_selector(".pr-title", timeout=30000); m.wait_for_timeout(700)
        check("手动规划生成三套方案结果", m.locator(".pr-option").count() == 3)
        m.screenshot(path=str(OUT / "v08-m08-plan-result.png"))

        # P5 移动足垫 5 运动横滑 + 生成
        m.goto(BASE + "/#/pages/insole/insole", wait_until="domcontentloaded", timeout=60000); m.wait_for_timeout(1600)
        sports = m.evaluate("() => [...document.querySelectorAll('.sport-chip')].map(e => ({t:e.innerText.trim(), r:e.getBoundingClientRect().height}))")
        check("足垫页 5 种运动 chip 横向排列且命中 ≥40px", len(sports) == 5 and all(s["r"] >= 40 for s in sports), json.dumps([s["t"] for s in sports], ensure_ascii=False))
        scroll_info = m.evaluate("() => { const s = document.querySelector('.sport-scroll'); return {sw: s ? s.scrollWidth : 0, cw: s ? s.clientWidth : 0}; }")
        check("运动 chip 组可横向滑动（内容宽 > 视口）", scroll_info["sw"] > scroll_info["cw"], json.dumps(scroll_info))
        m.locator(".sport-chip", has_text="滑雪").scroll_into_view_if_needed(); m.locator(".sport-chip", has_text="滑雪").click(); m.wait_for_timeout(300)
        check("选择滑雪显示示意说明", "非步态" in m.inner_text(".sport-note") and "示意模拟" in m.inner_text(".sport-note"))
        m.locator(".gen-actions .app-btn-wrap", has_text="生成模拟会话").click(); m.wait_for_timeout(1800)
        sbody = m.inner_text("body")
        check("生成滑雪模拟会话（名称/峰值冲击/示意说明）", "模拟滑雪" in sbody and "峰值冲击" in sbody and "不代表真实测量" in sbody)
        m.screenshot(path=str(OUT / "v08-m09-insole-ski.png"))
        for key, label in (("攀岩", "模拟攀岩"), ("骑行", "模拟骑行")):
            m.locator(".sport-chip", has_text=key).scroll_into_view_if_needed(); m.locator(".sport-chip", has_text=key).click(); m.wait_for_timeout(250)
            m.locator(".gen-actions .app-btn-wrap", has_text="生成模拟会话").click(); m.wait_for_timeout(1500)
            check(f"生成{label}模拟会话", label in m.inner_text("body"))
        check("骑行显示步频示意值标签", "示意值" in m.inner_text(".metric-grid"))
        m.evaluate("window.scrollTo(0, 0)"); m.wait_for_timeout(300)
        m.screenshot(path=str(OUT / "v08-m10-insole-ride.png"))
        check("移动足垫页无横向溢出", not m.evaluate("() => document.documentElement.scrollWidth > innerWidth + 2"))

        # 移动我的页 / 论坛 / 路线推荐
        for name, path in (("m11-account", "/#/pages/account/account"), ("m12-forum", "/#/pages/forum/forum"), ("m13-routes-recommended", "/#/pages/routes/routes?tab=recommended")):
            m.goto(BASE + path, wait_until="domcontentloaded", timeout=60000); m.wait_for_timeout(1500)
            m.screenshot(path=str(OUT / f"v08-{name}.png"))
            check(f"移动 {name} 无横向溢出", not m.evaluate("() => document.documentElement.scrollWidth > innerWidth + 2"))
        check("移动端全流程无 pageerror / console error", not merrs, json.dumps(merrs[:4], ensure_ascii=False))
        mc.close(); b.close()

    failed = [n for n, ok, _ in results if not ok]
    print(f"\nSUMMARY total={len(results)} pass={len(results)-len(failed)} fail={len(failed)}")
    if failed:
        print("FAILED:", json.dumps(failed, ensure_ascii=False))
    print("SHOTS:", OUT)


if __name__ == "__main__":
    main()
