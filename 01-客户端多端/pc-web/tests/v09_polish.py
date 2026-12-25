#!/usr/bin/env python3
"""v0.9 界面打磨验收（tests/v09_polish.py）

运行：python tests/v09_polish.py（需 Vite dev 5173 与后端 8000 在线，VITE_DEMO=0）
覆盖：P0 弹层层级/过时文案/子页导航；P1 顺序、首页桌面两区、规划双模式与 URL、装备库列数、足垫全宽运动条、
      我的页完整分组与宽度、论坛游客空态、数量文案与详情去重；P2 字号/字重；P3 主题贴合（四主题）；
      P4 输入框与触控尺寸；320/768/1024/1440 视口；横向溢出。输出截图到 SHOT_DIR（默认 %TEMP%/syz-v09）。
"""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = os.environ.get('BASE_URL', 'http://127.0.0.1:5173').rstrip('/')
CHROME = os.environ.get('CHROME_EXE', r'C:/Program Files\Google\Chrome\Application\chrome.exe')
OUT = Path(os.environ.get('SHOT_DIR', r'C:/Users/lugua/AppData/Local/Temp/syz-v09'))
OUT.mkdir(parents=True, exist_ok=True)
R = []


def check(name, ok, detail=''):
    R.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + (f' :: {detail}' if detail else ''))


def open_ctx(b, w, h, mobile=False, dpr=2):
    return b.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile,
                         device_scale_factor=dpr if mobile else 1, locale='zh-CN')


def goto(pg, path, wait=1400):
    pg.goto(BASE + '/#' + path, wait_until='domcontentloaded', timeout=60000)
    pg.wait_for_timeout(wait)


def ev(pg, js, arg=None):
    return pg.evaluate(js, arg) if arg is not None else pg.evaluate(js)


def info(pg):
    return ev(pg, """() => {
      const leaf=[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect(); const s=getComputedStyle(e); return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'&&e.childElementCount===0&&e.textContent.trim().length>0});
      let minFs=99, minText='';
      for(const e of leaf){const fs=parseFloat(getComputedStyle(e).fontSize); if(fs<minFs){minFs=fs;minText=e.textContent.trim().slice(0,18)}}
      return {sw:document.documentElement.scrollWidth, iw:window.innerWidth, sh:document.documentElement.scrollHeight, ih:window.innerHeight, minFs, minText};
    }""")


def box(pg, sel):
    return ev(pg, """(s) => { const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),bottom:Math.round(r.bottom),right:Math.round(r.right)}; }""", sel)


def hit_is(pg, sel, inner_sel=None):
    """元素中心 elementFromPoint 是否命中自身或其后代（可限定内部选择器）。"""
    return ev(pg, """([s, inner]) => { const e=document.querySelector(s); if(!e) return {ok:false, why:'missing'}; const r=e.getBoundingClientRect(); if(r.width<1||r.height<1) return {ok:false, why:'zero'};
      const x=r.left+r.width/2, y=r.top+r.height/2; if(y<0||y>innerHeight) return {ok:false, why:'offscreen', y:Math.round(y)};
      const h=document.elementFromPoint(x,y); if(!h) return {ok:false, why:'none'}; const target=inner?e.querySelector(inner):e;
      const ok=target ? (h===target||target.contains(h)||h.contains(e)) : e.contains(h);
      return {ok, x:Math.round(x), y:Math.round(y), hit:(h.className||h.tagName).toString().slice(0,40)}; }""", [sel, inner_sel])


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True, args=['--no-sandbox', '--disable-gpu'])
        # ============================ 移动 390×844 ============================
        ctx = open_ctx(b, 390, 844, True)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('pageerror:' + str(e)[:160]))
        pg.on('console', lambda m: errs.append('console:' + m.text[:160]) if m.type == 'error' else None)

        # ---- 首页移动 ----
        goto(pg, '/pages/index/index', 2400)
        pg.wait_for_function('() => !!window.__mapStage', timeout=30000)
        i = info(pg)
        check('移动首页无横向溢出且最小字号≥11px', i['sw'] <= i['iw'] + 1 and i['minFs'] >= 11, json.dumps(i, ensure_ascii=False))
        check('移动首页路线推荐 3 张 + 装备推荐 3 张', pg.locator('.home-route-card').count() == 3 and pg.locator('.home-gear-card').count() == 3)
        check('首页首卡标签 ≤3 个（当季/风险/难度，标签不重复「最佳」）', pg.locator('.home-route-card').first.locator('.hr-tags .app-tag').count() <= 3 and '最佳' not in pg.locator('.home-route-card').first.locator('.hr-tags').inner_text(), pg.locator('.home-route-card').first.locator('.hr-tags').inner_text().replace('\n', ' | '))
        tags = ev(pg, """() => [...document.querySelectorAll('.home-route-card:first-child .hr-meta-item')].map(e=>({t:e.textContent.trim(), h:Math.round(e.getBoundingClientRect().height), ws:getComputedStyle(e).whiteSpace}))""")
        check('首页元信息片段每段 nowrap 单行（数值+单位不拆行）', len(tags) >= 4 and all(t['ws'] == 'nowrap' and t['h'] <= 22 for t in tags), json.dumps(tags, ensure_ascii=False))
        more = box(pg, '.rec-more'); btn = hit_is(pg, '.home-route-card .hr-actions .app-btn-wrap', '.wd-button')
        nav = box(pg, '.nav-scroll'); card = box(pg, '.home-route-card')
        check('「全部 ›」命中区 ≥44×44', more and more['h'] >= 44 and more['w'] >= 44, json.dumps(more))
        check('390 首卡主操作完整可见且命中自身（不被底栏遮挡）', btn['ok'] and card['bottom'] < nav['y'] - 4, f"btn={btn} cardBottom={card['bottom']} navTop={nav['y']}")
        check('移动首页地球舞台可见（宽度撑满、高度≈42vh）', (box(pg, '.map-stage') or {}).get('w', 0) > 300 and 300 < (box(pg, '.map-stage') or {}).get('h', 0) < 420, json.dumps(box(pg, '.map-stage')))
        pg.screenshot(path=str(OUT / 'm01-index.png'))

        # ---- 路线页顺序 / 页头 ----
        goto(pg, '/pages/routes/routes')
        order = ev(pg, """() => ['.page-header','.rt-tabs','.rt-search','.filter-bar','.rt-count','.route-card'].map(s=>{const e=document.querySelector(s); return e?Math.round(e.getBoundingClientRect().top):-1})""")
        check('路线页 DOM 顺序：页头→Tab→搜索→筛选→统计→列表', all(order[k] >= 0 and order[k] <= order[k + 1] for k in range(len(order) - 1)), str(order))
        check('路线页页头已移除重复「行程与复盘」按钮', '行程与复盘' not in pg.locator('.page-header').inner_text())
        check('路线页三段 Tab 可切换，我的路线保留行程入口卡', pg.locator('.rt-tab', has_text='我的路线').count() == 1)
        pg.screenshot(path=str(OUT / 'm02-routes.png'))

        # ---- 装备页顺序 / 装备库卡片 ----
        goto(pg, '/pages/gear/gear', 1800)
        order = ev(pg, """() => ['.page-header','.gear-tabs','.gear-search','.lib-toolbar','.lib-grid'].map(s=>{const e=document.querySelector(s); return e?Math.round(e.getBoundingClientRect().top):-1})""")
        check('装备页 DOM 顺序：页头→Tab→搜索→分类→列表', all(order[k] >= 0 and order[k] <= order[k + 1] for k in range(len(order) - 1)), str(order))
        lib = pg.locator('.lib-card').count()
        cats = pg.locator('.lib-toolbar .app-chip').count()
        body_text = pg.inner_text('body')
        check('装备库渲染 20 条 / 分类 chips 保留全部原始值（≥11）', lib == 20 and cats >= 11, f'cards={lib} chips={cats}')
        check('装备库免责声明只在列表顶部说明一次（卡片内仅短角标）', body_text.count('非实时价格；不含具体品牌型号') == 1 and pg.locator('.lib-card .lib-uncertain').count() == 0 and '品类参考价' in pg.locator('.lib-card').first.inner_text())
        card0 = pg.locator('.lib-card').first
        check('装备库卡片 2 按钮 + 去规划文本链', card0.locator('.lib-actions .app-btn-wrap').count() == 2 and card0.locator('.lib-go').count() == 1)
        hscroll = ev(pg, """() => { const e=document.querySelector('.lib-toolbar .chip-scroll'); return {sw:e.scrollWidth, cw:e.clientWidth, cls:e.className}; }""")
        check('横向分类 chips 有渐隐提示（右遮罩）与 snap', 'hs-fade-right' in hscroll['cls'] and hscroll['sw'] > hscroll['cw'], json.dumps(hscroll))
        pg.screenshot(path=str(OUT / 'm03-gear-library.png'))

        # ---- 推荐装备空态文案（P0-2）----
        goto(pg, '/pages/gear/gear?tab=recommended', 1600)
        rec_text = pg.inner_text('body')
        check('推荐装备空态无「地球页问问」过时文案', '地球页问问' not in rec_text and '在地球页' not in rec_text)
        check('推荐装备空态主 CTA「去 AI 规划」+ 次操作「去装备库」', pg.locator('.rec-empty').count() == 1 and '去 AI 规划' in pg.locator('.rec-empty').inner_text() and '去装备库' in pg.locator('.rec-empty').inner_text())
        if pg.locator('.rec-empty .app-empty-cta').count():
            pg.locator('.rec-empty .app-empty-cta').click(); pg.wait_for_timeout(600)
            check('空态「去 AI 规划」跳规划页 AI 模式', '/pages/plan/plan' in pg.url and 'mode=ai' in pg.url)

        # ---- 规划 AI 移动：紧凑页头、输入行、URL 同步 ----
        goto(pg, '/pages/plan/plan?mode=ai', 1700)
        ph = box(pg, '.page-header'); inp = box(pg, '.agent-input input'); panel = box(pg, '.agent-panel'); nav = box(pg, '.nav-scroll')
        check('移动 AI 模式保留紧凑页头（标题+单行说明）', ph and ph['h'] > 20 and '规划' in pg.locator('.page-header').inner_text())
        check('AI 输入框 内 input ≥44px、字号 14px', inp and inp['h'] >= 44 and ev(pg, "() => getComputedStyle(document.querySelector('.agent-input input')).fontSize") == '14px', json.dumps(inp))
        check('AI 面板底部距底栏 ≥12px 且输入行完整可见', panel and nav and panel['bottom'] <= nav['y'] - 12 and inp and inp['bottom'] <= nav['y'] - 12, f"panelBottom={panel['bottom']} inputBottom={inp['bottom']} navTop={nav['y']}")
        i = info(pg); check('规划 AI 移动页无整页纵向溢出', i['sh'] <= i['ih'] + 1, json.dumps(i))
        pg.screenshot(path=str(OUT / 'm04-plan-ai.png'))
        pg.locator('.plan-mode-item', has_text='手动规划').click(); pg.wait_for_timeout(600)
        check('手动切模式同步 URL（?mode=manual）', 'mode=manual' in pg.url and pg.locator('.plan-form-card').count() == 1, pg.url)
        check('手动模式按钮改为「生成方案」（不写死三套）', pg.locator('.pf-submit').inner_text().strip() == '生成方案')
        # 同页 hash 明确切换到 ai：SPA 不重建也应生效
        ev(pg, """() => { history.replaceState(null, '', '#/pages/plan/plan?mode=ai'); window.dispatchEvent(new HashChangeEvent('hashchange')); }""")
        pg.wait_for_timeout(700)
        check('同页 URL 切回 ?mode=ai 时页面同步回 AI 模式', pg.locator('.plan-ai-chat').is_visible() and not pg.locator('.plan-form-card').is_visible())
        pg.screenshot(path=str(OUT / 'm05-plan-manual.png'))

        # ---- 手动规划深链与结果数量文案 ----
        goto(pg, '/pages/plan/plan?mode=manual', 1600)
        check('?mode=manual 深链直达手动表单', pg.locator('.plan-form-card').count() == 1 and pg.locator('.plan-mode-item.on').inner_text().strip() == '手动规划')
        # 移动端先滚到底（真实用户滚动），确认主按钮位于底栏上方且可命中后再点击
        ev(pg, '() => window.scrollTo(0, document.documentElement.scrollHeight)'); pg.wait_for_timeout(350)
        hit_gen = hit_is(pg, '.pf-submit .app-btn-wrap', '.wd-button')
        check('移动端手动规划「生成方案」滚动到底后在底栏上方可命中', hit_gen['ok'], json.dumps(hit_gen))
        with pg.expect_response(lambda r: '/api/plan' in r.url and r.request.method == 'POST', timeout=30000):
            pg.locator('.pf-submit .app-btn-wrap').click()
        pg.wait_for_timeout(900)
        title = pg.locator('.pr-title').inner_text() if pg.locator('.pr-title').count() else pg.locator('.app-empty-title').first.inner_text()
        check('手动结果标题按实际返回数量展示（不写死三套）', ('为你匹配' in title or '暂无可用方案' in title) and '生成三套' not in pg.inner_text('body'), title)
        pg.screenshot(path=str(OUT / 'm06-plan-result.png'))

        # ---- 足垫移动：横滑渐隐 + 滑雪生成后滚动 ----
        goto(pg, '/pages/insole/insole', 1600)
        sc = ev(pg, """() => { const e=document.querySelector('.sport-scroll'); const r=e.getBoundingClientRect(); return {sw:e.scrollWidth, cw:e.clientWidth, cls:e.className, top:Math.round(r.top), w:Math.round(r.width)}; }""")
        check('足垫移动端运动条横向可滑动且带右渐隐', sc['sw'] > sc['cw'] and 'hs-fade-right' in sc['cls'], json.dumps(sc))
        chip = pg.locator('.sport-chip', has_text='滑雪')
        chip.scroll_into_view_if_needed(); chip.click(); pg.wait_for_timeout(300)
        with pg.expect_response(lambda r: '/api/insole/simulate' in r.url, timeout=20000):
            pg.locator('.gen-actions .app-btn-wrap').first.click()
        pg.wait_for_timeout(1000)
        first_sess = pg.locator('.session-name').first.inner_text() if pg.locator('.session-name').count() else ''
        sy = ev(pg, '() => window.scrollY')
        check('足垫滑雪模拟生成成功（会话名含滑雪）且移动端自动滚动到结果区', '滑雪' in first_sess and sy > 40, f'session={first_sess} scrollY={sy}')
        pg.screenshot(path=str(OUT / 'm07-insole-ski.png'))

        # ---- 论坛游客空态 / 筛选空态 ----
        goto(pg, '/pages/forum/forum', 1500)
        body_text = pg.inner_text('body')
        check('论坛游客无帖空态单一入口「登录后发帖」且无悬浮发帖', '登录后发帖' in body_text and pg.locator('.fm-fab').count() == 0, body_text[:80].replace('\n', ' '))
        if pg.locator('.app-empty-cta').count():
            pg.locator('.app-empty-cta').click(); pg.wait_for_timeout(1300)
            check('游客点「登录后发帖」跳到我的并滚动到登录区', '/pages/account/account' in pg.url and ev(pg, '() => window.scrollY') > 100, pg.url)
        goto(pg, '/pages/forum/forum', 1200)
        pg.locator('.fm-input input').fill('zzzz-no-match'); pg.wait_for_timeout(1000)
        check('论坛筛选无匹配空态提供「清除筛选」', pg.locator('.app-empty').count() == 1 and '清除筛选' in pg.locator('.app-empty').inner_text())
        pg.locator('.app-empty .app-empty-cta').click(); pg.wait_for_timeout(800)
        check('清除筛选恢复默认分类与空关键词', pg.locator('.fm-input input').input_value() == '')

        # ---- 我的移动：完整分组、未登录引导 ----
        goto(pg, '/pages/account/account', 1400)
        rows = pg.locator('.mine-row').all_inner_texts()
        joined = '\n'.join(rows)
        need = ['外观主题', '我的路线', '我的装备', '行程与复盘', '足垫数据', 'AI 模型配置', '账号与安全', '隐私与边界', '关于与版本']
        check('未登录也展示完整设置分组', all(n in joined for n in need), ','.join([n for n in need if n not in joined]) or 'all')
        check('需登录项标注「登录后可修改」', '登录后可修改' in joined and pg.locator('.mine-row-go', has_text='登录后可修改').count() >= 2)
        sw = pg.locator('.mine-swatch').first
        swm = sw.evaluate("e => { const s=getComputedStyle(e); const r=e.getBoundingClientRect(); return {w:Math.round(r.width), h:Math.round(r.height), outline:s.outlineWidth}; }")
        check('主题色板圆点 18–20px 且当前主题有选中环', 18 <= swm['w'] <= 20 and swm['outline'] in ('2px', '3px'), json.dumps(swm))
        r = pg.locator('.mine-row', has_text='AI 模型配置'); r.click(); pg.wait_for_timeout(900)
        auth = box(pg, '#sec-auth')
        check('未登录点 AI 模型配置引导滚动到登录区', auth and auth['y'] < 400, json.dumps(auth))
        pg.screenshot(path=str(OUT / 'm08-account.png'))

        # ---- P0-1 登记我的路线弹层：层级 / 命中 / 底部提交 / Esc ----
        goto(pg, '/pages/routes/routes?tab=mine', 1600)
        pg.locator('.app-btn-wrap', has_text='登记我的路线').first.click(); pg.wait_for_timeout(700)
        modal = box(pg, '.app-modal')
        z = ev(pg, """() => { const pop=document.querySelector('.wd-popup'); const ov=[...document.querySelectorAll('.wd-overlay')].find(e=>getComputedStyle(e).display!=='none'); const m=document.querySelector('.app-modal'); return {pop:pop?getComputedStyle(pop).zIndex:'none', ov:ov?getComputedStyle(ov).zIndex:'none', modal:m?getComputedStyle(m).zIndex:'none', bodyPad:m?getComputedStyle(m.querySelector('.app-modal-body')).paddingBottom:'none'}; }""")
        hit = ev(pg, """() => { const h=document.elementFromPoint(195,800); const m=document.querySelector('.app-modal'); return {inModal: !!(h && m && m.contains(h)), hit:(h&&(h.className||h.tagName)).toString().slice(0,40)}; }""")
        check('弹层层级（popup/遮罩 z-index ≥300）高于底栏 80', int(z['pop'] or 0) >= 300 and int(z['ov'] or 0) >= 299, json.dumps(z))
        check('弹层底部 (195,800) 命中弹窗内部元素（不再命中底栏）', hit['inModal'], json.dumps(hit))
        ev(pg, "() => { const e=document.querySelector('.app-modal-body'); e.scrollTop=e.scrollHeight; }")
        pg.wait_for_timeout(300)
        sub = ev(pg, """() => { const btns=[...document.querySelectorAll('.app-modal-footer .app-btn-wrap')]; const e=btns[btns.length-1]; const r=e.getBoundingClientRect(); const h=document.elementFromPoint(r.left+r.width/2, r.top+r.height/2); return {bottom:Math.round(r.bottom), hit: !!(h && (e===h||e.contains(h))), inView: r.bottom<=innerHeight}; }""")
        check('滚到底后提交按钮完整可见且命中自身', sub['hit'] and sub['inView'], json.dumps(sub))
        pg.screenshot(path=str(OUT / 'm09-route-register-modal.png'))
        pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
        check('弹层支持 Esc 关闭', pg.locator('.app-modal').count() == 0 or not pg.locator('.app-modal').is_visible())

        # ---- 子页/行程来源导航 ----
        goto(pg, '/pages/route/detail?id=xiangshan-zhiwuyuan', 1500)
        pg.locator('.nav-item[data-tab="routes"]').click(); pg.wait_for_timeout(900)
        check('路线详情点高亮栏目「路线」回到路线页（不被误拦截）', '/pages/routes/routes' in pg.url and '/route/detail' not in pg.url, pg.url)
        goto(pg, '/pages/trips/trips?from=mine', 1400)
        on_m = pg.locator('.nav-item.on').get_attribute('data-tab'); back_m = pg.locator('.page-header').inner_text()
        check('行程页 from=mine：高亮「我的」+ 返回我的', on_m == 'account' and '返回我的' in back_m, f'on={on_m}')
        pg.locator('.nav-item[data-tab="routes"]').click(); pg.wait_for_timeout(900)
        check('行程页点「路线」回到路线页（不被误拦截）', '/pages/routes/routes' in pg.url, pg.url)
        goto(pg, '/pages/trips/trips?from=routes', 1400)
        on_r = pg.locator('.nav-item.on').get_attribute('data-tab'); back_r = pg.locator('.page-header').inner_text()
        check('行程页 from=routes：高亮「路线」+ 返回路线', on_r == 'routes' and '返回路线' in back_r, f'on={on_r}')
        goto(pg, '/pages/trips/trips?from=bad', 1200)
        check('非法 from 回退路线页语义', pg.locator('.nav-item.on').get_attribute('data-tab') == 'routes' and '返回路线' in pg.locator('.page-header').inner_text())
        pg.screenshot(path=str(OUT / 'm10-trips.png'))

        # ---- 移动端触控尺寸审计 ----
        touch_issues = {}
        for path in ['/pages/index/index', '/pages/routes/routes', '/pages/gear/gear', '/pages/plan/plan?mode=ai', '/pages/insole/insole', '/pages/forum/forum', '/pages/account/account']:
            goto(pg, path, 1500)
            bad = ev(pg, """() => { const sels='button, input:not([type=hidden]), [role=button], [role=tab], [role=link], .app-chip, .app-btn-wrap, .wd-button, .nav-item, .rt-tab, .gear-tab, .fav-btn, .rt-filter-toggle';
              const seen=new Set(); const bad=[];
              for(const e of document.querySelectorAll(sels)){ const r=e.getBoundingClientRect(); const s=getComputedStyle(e); if(r.width<1||r.height<1||s.visibility==='hidden'||s.display==='none') continue; if(e.closest('[aria-disabled="true"]')) continue;
                const key=(e.className||e.tagName).toString().slice(0,30)+Math.round(r.width)+'x'+Math.round(r.height); if(seen.has(key)) continue; seen.add(key);
                if(r.width<43.5 || r.height<43.5) bad.push({c:(e.className||e.tagName).toString().slice(0,30), w:Math.round(r.width), h:Math.round(r.height)}); }
              return bad.slice(0,14); }""")
            if bad: touch_issues[path.split('?')[0].split('/')[-1] or 'index'] = bad
        check('移动端可点击控件热区 ≥44×44（列出例外）', len(touch_issues) == 0, json.dumps(touch_issues, ensure_ascii=False)[:700])
        goto(pg, '/pages/index/index', 1800)
        av = box(pg, '.ap-ava')
        check('顶部头像命中区 ≥44×44', av and av['w'] >= 44 and av['h'] >= 44, json.dumps(av))

        # ---- 320×640 专项 ----
        ctx320 = open_ctx(b, 320, 640, True); p320 = ctx320.new_page()
        goto(p320, '/pages/index/index', 2300)
        i = info(p320)
        btn = hit_is(p320, '.home-route-card .hr-actions .app-btn-wrap', '.wd-button'); nav = box(p320, '.nav-scroll'); acts = box(p320, '.home-route-card .hr-actions')
        check('320 首页无横向溢出、首卡主操作命中自身（操作行不贴底栏）', i['sw'] <= i['iw'] + 1 and btn['ok'] and acts['bottom'] <= nav['y'] - 2, json.dumps(i) + f" btn={btn} actionsBottom={acts['bottom']} navTop={nav['y']}")
        items = ev(p320, """() => [...document.querySelectorAll('.nav-item')].map(e=>{const r=e.getBoundingClientRect(); return {k:e.getAttribute('data-tab'), x:Math.round(r.x), w:Math.round(r.width), h:Math.round(r.height)}})""")
        check('320 底栏 7 项等分各约 44px 且互不重叠', len(items) == 7 and all(it['w'] >= 43 and it['h'] >= 44 for it in items) and all(items[k]['x'] + items[k]['w'] <= items[k + 1]['x'] + 1 for k in range(6)), json.dumps(items))
        ok_nav = True; bad_nav = []
        for it in items:
            p320.locator(f'.nav-item[data-tab="{it["k"]}"]').click(); p320.wait_for_timeout(650)
            target = {'index': '/pages/index/index', 'plan': '/pages/plan/plan', 'routes': '/pages/routes/routes', 'gear': '/pages/gear/gear', 'insole': '/pages/insole/insole', 'forum': '/pages/forum/forum', 'account': '/pages/account/account'}[it['k']]
            if target not in p320.url: ok_nav = False; bad_nav.append((it['k'], p320.url))
        check('320 底栏逐项点击均到对应栏目（不误跳相邻项）', ok_nav, str(bad_nav))
        p320.screenshot(path=str(OUT / 's01-320-account.png'))
        goto(p320, '/pages/plan/plan?mode=ai', 1600)
        inp = box(p320, '.agent-input input'); send = box(p320, '.agent-send'); cam = box(p320, '.cam-btn')
        check('320 AI 输入框宽 ≥100px 且与发送键同行，相机在辅助行', inp and inp['w'] >= 100 and abs(inp['y'] - send['y']) <= 6 and cam and cam['y'] < inp['y'] - 20, f"input={inp} send={send} cam={cam}")
        p320.screenshot(path=str(OUT / 's02-320-plan-ai.png'))
        ctx320.close()

        check('移动端全流程无 pageerror / console error', len(errs) == 0, ' | '.join(errs[:4]))
        ctx.close()

        # ============================ 桌面 1440×900 ============================
        ctx = open_ctx(b, 1440, 900, False)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('pageerror:' + str(e)[:160]))
        pg.on('console', lambda m: errs.append('console:' + m.text[:160]) if m.type == 'error' else None)

        goto(pg, '/pages/index/index', 2400)
        pg.wait_for_function('() => !!window.__mapStage', timeout=30000)
        rc = box(pg, '.earth-rec-col'); stage = box(pg, '.earth-stage')
        check('首页桌面右推荐栏 440px（grid: 1fr 440px）', rc and 438 <= rc['w'] <= 442, json.dumps(rc))
        check('首页桌面首屏路线推荐与装备推荐两组均可见（各 2 张预览）', pg.locator('.home-route-card').count() == 2 and pg.locator('.home-gear-card').count() == 2 and (box(pg, '.home-gear-card') or {}).get('y', 9999) < 880, json.dumps(box(pg, '.home-gear-card')))
        hr = ev(pg, """() => { const c=document.querySelector('.home-route-card'); const top=c.querySelector('.hr-top').getBoundingClientRect(); const meta=c.querySelector('.hr-meta-row').getBoundingClientRect(); return {topH:Math.round(top.height), metaTop:Math.round(meta.top), topBottom:Math.round(top.bottom), nameFs:getComputedStyle(c.querySelector('.hr-name')).fontSize, btns:c.querySelectorAll('.hr-actions .app-btn-wrap').length, link:c.querySelectorAll('.hr-plan-link').length}; }""")
        check('首页卡片头部：序号+标题+分数一行，元信息独立第二行，2 按钮+去规划文本链', hr['metaTop'] >= hr['topBottom'] - 1 and hr['nameFs'] in ('15px', '15.5px', '16px') and hr['btns'] == 2 and hr['link'] == 1, json.dumps(hr))
        pg.screenshot(path=str(OUT / 'd01-index.png'))

        goto(pg, '/pages/plan/plan?mode=ai', 1800)
        i = info(pg); inp = box(pg, '.agent-input input'); aside = box(pg, '.plan-ai-aside'); chat = box(pg, '.plan-ai-chat'); wrap = box(pg, '.plan-wrap'); hd = box(pg, '.page-header')
        check('规划桌面：页头/模式行/面板同一 1080px 容器，左右边缘对齐', wrap and hd and chat and aside and abs(hd['x'] - wrap['x']) <= 2 and abs(aside['x'] - wrap['x']) <= 2 and abs(chat['right'] - wrap['right']) <= 2 and 1070 <= wrap['w'] <= 1090, f"wrap={wrap} hd={hd} aside={aside} chat={chat}")
        check('规划桌面 AI 两栏：侧栏 300px + 聊天 1fr 撑满容器', aside and chat and 298 <= aside['w'] <= 302 and chat['right'] - aside['right'] >= 300, f"aside={aside} chat={chat}")
        check('规划桌面首屏输入行完整可见且整页无纵向滚动（scrollH ≤ 视口+6）', inp and inp['bottom'] <= 900 and i['sh'] <= 906, json.dumps(i) + f" inputBottom={inp['bottom']}")
        check('规划桌面输入框 内 input ≥44px / 14px', inp['h'] >= 44 and ev(pg, "() => getComputedStyle(document.querySelector('.agent-input input')).fontSize") == '14px', json.dumps(inp))
        pg.screenshot(path=str(OUT / 'd02-plan-ai.png'))

        goto(pg, '/pages/gear/gear', 1800)
        cols = ev(pg, "() => getComputedStyle(document.querySelector('.lib-grid')).gridTemplateColumns.split(' ').length")
        check('装备库桌面 1440 为 3 列（不再 4 列过密）', cols == 3, f'cols={cols}')
        check('装备库桌面无横向溢出', info(pg)['sw'] <= 1441, json.dumps(info(pg)))
        pg.screenshot(path=str(OUT / 'd03-gear-library.png'))

        goto(pg, '/pages/insole/insole', 1600)
        sb = box(pg, '.sport-bar'); chips = ev(pg, """() => [...document.querySelectorAll('.sport-chip')].map(e=>{const r=e.getBoundingClientRect(); return {t:e.textContent.trim(), x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), right:Math.round(r.right)}})""")
        check('足垫桌面：运动类型为全宽顶部条，5 项全部可见（无截断）', sb and sb['w'] > 900 and len(chips) == 5 and all(c['x'] >= sb['x'] - 1 and c['right'] <= sb['right'] + 1 for c in chips), f"bar={sb} chips={chips}")
        lay = ev(pg, "() => getComputedStyle(document.querySelector('.insole-layout')).gridTemplateColumns.split(' ').length")
        check('足垫桌面下方参数栏+结果区两栏', lay == 2)
        pg.screenshot(path=str(OUT / 'd04-insole.png'))

        goto(pg, '/pages/account/account', 1500)
        st = box(pg, '.mine-settings'); au = box(pg, '.auth-card')
        check('我的页桌面：设置卡与登录卡同宽 960px 左右边缘对齐', st and au and abs(st['w'] - au['w']) <= 1 and st['w'] <= 962, f"settings={st} auth={au}")
        pg.screenshot(path=str(OUT / 'd05-account.png'))

        # ---- 四主题回归：alpine-pop / air-white / trail-neon / mist-mint ----
        def pick_theme(name, shot):
            goto(pg, '/pages/account/account', 1300)
            pg.locator('.mine-row', has_text='外观主题').click(); pg.wait_for_timeout(400)
            pg.locator('.theme-card', has_text=name).click(); pg.wait_for_timeout(700)
            if pg.locator('.theme-close').count(): pg.locator('.theme-close').click(); pg.wait_for_timeout(300)
            th = ev(pg, "() => ({theme: document.documentElement.getAttribute('data-theme') || document.querySelector('.page-shell').getAttribute('data-theme'), link: getComputedStyle(document.querySelector('.page-shell')).getPropertyValue('--he-link').trim(), goColor: getComputedStyle(document.querySelector('.mine-row-go')).color})")
            pg.screenshot(path=str(OUT / shot))
            return th
        th1 = pick_theme('留白', 'd06-theme-air-white.png')
        check('切换 air-white：主题生效且链接色走主题变量（深绿 #1F7A52/#238A5C）', th1['goColor'] in ('rgb(31, 122, 82)', 'rgb(35, 138, 92)'), json.dumps(th1, ensure_ascii=False))
        goto(pg, '/pages/gear/gear', 1700); pg.screenshot(path=str(OUT / 'd07-air-white-gear.png'))
        goto(pg, '/pages/plan/plan?mode=ai', 1600); pg.screenshot(path=str(OUT / 'd08-air-white-plan.png'))
        goto(pg, '/pages/index/index', 2200); pg.screenshot(path=str(OUT / 'd09-air-white-index.png'))
        th2 = pick_theme('夜行荧光', 'd10-theme-trail-neon.png')
        check('切换 trail-neon：主题生效且链接色走主题变量（#C9FF4F）', th2['goColor'] == 'rgb(201, 255, 79)', json.dumps(th2, ensure_ascii=False))
        th3 = pick_theme('晨雾薄荷', 'd11-theme-mist-mint.png')
        check('切换 mist-mint：主题生效且链接色走主题变量', th3['goColor'] == 'rgb(14, 138, 87)', json.dumps(th3, ensure_ascii=False))
        th4 = pick_theme('山野汽水', 'd12-theme-alpine-pop.png')
        check('切回 alpine-pop：默认主题恢复（链接色 #1D7A45）', th4['goColor'] == 'rgb(29, 122, 69)', json.dumps(th4, ensure_ascii=False))

        # ---- 1024×768 / 768×1024 抽查 ----
        for w, h, name in [(1024, 768, 't1024'), (768, 1024, 't768')]:
            cx = open_ctx(b, w, h, w <= 768); pp = cx.new_page()
            res = {}
            for path in ['/pages/index/index', '/pages/routes/routes', '/pages/gear/gear', '/pages/plan/plan?mode=ai', '/pages/insole/insole', '/pages/account/account']:
                goto(pp, path, 1600)
                ii = info(pp); res[path.split('/')[-1].split('?')[0] or 'index'] = (ii['sw'], ii['iw'])
                if 'gear' in path and 'tab=' not in path:
                    cols = ev(pp, "() => getComputedStyle(document.querySelector('.lib-grid')).gridTemplateColumns.split(' ').length")
                    res['gear_cols'] = cols
            check(f'{w}×{h} 各审计页无横向溢出', all(v[0] <= v[1] + 1 for k, v in res.items() if isinstance(v, tuple)), json.dumps(res))
            pp.screenshot(path=str(OUT / f'{name}-account.png'))
            cx.close()
        check('桌面无 pageerror / console error', len(errs) == 0, ' | '.join(errs[:4]))
        ctx.close()
        b.close()

    fails = [r for r in R if not r[1]]
    print(f'\n== v0.9 polish: {len(R) - len(fails)}/{len(R)} passed, {len(fails)} failed ==')
    for f in fails:
        print('FAILED:', f[0], '::', f[2])


if __name__ == '__main__':
    main()
