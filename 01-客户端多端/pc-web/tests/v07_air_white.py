#!/usr/bin/env python3
"""v0.7 留白 Air White（M1）主题端到端验证与对比截图。
运行：BASE_URL=http://localhost:5173 python tests/v07_air_white.py
覆盖：主题注册/切换/持久化/还原、地球贴图与 2D 地图调色板变化、布局几何一致性（vs 山野汽水）、对比度审计、截图。
"""
import json, os, hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE_URL", "http://localhost:5173").rstrip("/")
CHROME = os.environ.get("CHROME_EXE", r"C:/Program Files/Google/Chrome/Application/chrome.exe")
OUT = Path(os.environ.get("SHOT_DIR", r"C:/Users/lugua/AppData/Local/Temp/syz-v07-air")); OUT.mkdir(parents=True, exist_ok=True)
results = []

def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f" :: {detail}" if detail else ""))

PAGES = [
    ("index", "/#/pages/index/index"), ("plan", "/#/pages/plan/plan"), ("routes", "/#/pages/routes/routes"),
    ("gear", "/#/pages/gear/gear"), ("forum", "/#/pages/forum/forum"), ("account", "/#/pages/account/account"),
    ("insole", "/#/pages/insole/insole"), ("detail", "/#/pages/route/detail?id=songshan-sanhuangzhai"),
]
RECT_SELECTORS = [".app-nav", ".page-header", ".earth-stage", ".agent-panel", ".agent-input-row", ".rt-search", ".rt-tabs",
                  ".route-card", ".gear-tab", ".summary-bar", ".fm-search", ".fm-fab", ".mine-settings", ".auth-card",
                  ".insole-layout", ".sticky-cta", ".metric-grid", ".app-card", ".app-btn-wrap", ".wd-segmented", ".app-empty"]

GEOM_JS = """(sels) => { const out={}; for (const s of sels) { const e=document.querySelector(s); if(!e) continue; const r=e.getBoundingClientRect(); out[s]=[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]; } return out; }"""
CONTRAST_JS = r"""() => {
  function parse(c){const m=c.match(/rgba?\(([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s/]+([\d.]+))?\)/); if(!m) return null; return [+m[1],+m[2],+m[3],m[4]===undefined?1:+m[4]];}
  function lum(c){const f=x=>{x/=255; return x<=0.03928?x/12.92:Math.pow((x+0.055)/1.055,2.4)}; return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2]);}
  function blend(fg,bg){const a=fg[3]; return [fg[0]*a+bg[0]*(1-a),fg[1]*a+bg[1]*(1-a),fg[2]*a+bg[2]*(1-a),1];}
  function effBg(el){let layers=[]; let e=el; while(e){const cs=getComputedStyle(e); const c=parse(cs.backgroundColor); if(c && c[3]>0) layers.push(c); if(c && c[3]>=0.999) break; e=e.parentElement;} let bg=[245,245,247,1]; if(layers.length){ bg=layers[layers.length-1].slice(0,3).concat(1); for(let i=layers.length-2;i>=0;i--) bg=blend(layers[i],bg); } return bg;}
  const out=[]; const seen=new Set();
  document.querySelectorAll('body *').forEach(el=>{
    if(el.closest('canvas, svg, [aria-hidden="true"], [disabled], [class*=placeholder]')) return;
    const own=[...el.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent.trim()).join(' ').trim();
    if(!own || own.length<2) return;
    const cs=getComputedStyle(el); if(cs.visibility==='hidden'||cs.display==='none'||+cs.opacity<0.6) return;
    const r=el.getBoundingClientRect(); if(r.width<1||r.height<1) return;
    const fg=parse(cs.color); if(!fg) return;
    const bg=effBg(el); const fgb=fg[3]<1?blend(fg,bg):fg;
    const L1=lum(fgb), L2=lum(bg); const ratio=(Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05);
    const size=parseFloat(cs.fontSize)||14; const weight=parseInt(cs.fontWeight)||400;
    const large = size>=24 || (size>=18.66 && weight>=700); const need = large?3:4.5;
    if(ratio < need-0.05){ const key=(el.className||el.tagName)+'|'+own.slice(0,12); if(seen.has(key)) return; seen.add(key);
      out.push({t:own.slice(0,18), cls:(el.className||'').toString().slice(0,34), size:Math.round(size), ratio:+ratio.toFixed(2), need}); }
  });
  return out;
}"""
GLOBE_HASH_JS = """() => { const c=document.querySelector('.earth-photo canvas'); if(!c) return ''; try { const d=c.toDataURL('image/png'); let h=5381; for(let i=0;i<d.length;i+=7) h=((h*33)^d.charCodeAt(i))>>>0; return h.toString(16)+':'+d.length; } catch(e){ return 'err:'+e.message; } }"""

def new_ctx(browser, theme, vw=1440, vh=900, dsf=1, reduced=False):
    ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf, reduced_motion="reduce" if reduced else "no-preference")
    if theme:
        ctx.add_init_script(f"try{{localStorage.setItem('syzt_theme','{theme}')}}catch(e){{}}")
    return ctx

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-gpu"])
        # A) 交互切换：山野汽水 → 留白 → 刷新保持 → 切回山野汽水
        ctx = new_ctx(b, None); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("console", lambda m: errs.append("console:" + m.text[:150]) if m.type == "error" else None)
        pg.goto(BASE + "/#/pages/account/account", wait_until="domcontentloaded", timeout=90000); pg.wait_for_timeout(1800)
        pg.locator(".mine-row", has_text="外观主题").click(); pg.wait_for_timeout(700)
        sheet = pg.inner_text(".theme-sheet")
        check("主题面板含 8 套卡片并展示留白 Air White", pg.locator(".theme-card").count() == 8 and "留白" in sheet and "Air White" in sheet and "敬请期待" in sheet)
        state0 = pg.evaluate("() => ({t:document.documentElement.getAttribute('data-theme'), bg:getComputedStyle(document.documentElement).getPropertyValue('--he-color-background').trim()})")
        check("默认主题仍为山野汽水（--he-color-background=#f6f1e3）", state0["t"] == "alpine-pop" and state0["bg"].lower() == "#f6f1e3", json.dumps(state0))
        pg.locator(".theme-card", has_text="留白").click(); pg.wait_for_timeout(700)
        air = pg.evaluate("""() => ({t:document.documentElement.getAttribute('data-theme'), mode:document.documentElement.getAttribute('data-mode'),
          bg:getComputedStyle(document.documentElement).getPropertyValue('--he-color-background').trim(),
          panel:getComputedStyle(document.documentElement).getPropertyValue('--he-color-panel').trim(), ls:localStorage.getItem('syzt_theme')})""")
        check("点击留白后 data-theme=air-white 且令牌切换", air["t"] == "air-white" and air["bg"].lower() == "#f5f5f7" and air["panel"].lower() == "#ffffff" and air["ls"] == "air-white", json.dumps(air))
        check("留白为浅色模式（color-scheme light）", pg.evaluate("() => getComputedStyle(document.documentElement).colorScheme") == "light")
        pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(1700)
        check("刷新后主题保持为留白", pg.evaluate("() => document.documentElement.getAttribute('data-theme')") == "air-white")
        pg.locator(".mine-row", has_text="外观主题").click(); pg.wait_for_timeout(600)
        pg.locator(".theme-card", has_text="山野汽水").click(); pg.wait_for_timeout(700)
        back = pg.evaluate("() => ({t:document.documentElement.getAttribute('data-theme'), bg:getComputedStyle(document.documentElement).getPropertyValue('--he-color-background').trim()})")
        check("切回山野汽水完全恢复令牌", back["t"] == "alpine-pop" and back["bg"].lower() == "#f6f1e3", json.dumps(back))
        check("切换过程无 pageerror/console error", not errs, json.dumps(errs[:4], ensure_ascii=False))
        ctx.close()

        # B) 双主题对比：几何一致性 + 截图 + 地球/地图换色 + 对比度
        geo = {}; hashes = {}; maps = {}
        errs_all = []
        for theme in ("alpine-pop", "air-white"):
            c = new_ctx(b, theme); page = c.new_page()
            page.on("pageerror", lambda e: errs_all.append(theme + ":" + str(e)[:160])); page.on("console", lambda m: errs_all.append(theme + ":c:" + m.text[:120]) if m.type == "error" else None)
            geo[theme] = {}
            for name, path in PAGES:
                page.goto(BASE + path, wait_until="domcontentloaded", timeout=90000); page.wait_for_timeout(1900)
                if name == "index":
                    page.wait_for_function("() => !!window.__mapStage", timeout=60000); page.wait_for_timeout(900)
                page.screenshot(path=str(OUT / f"{'alpine' if theme == 'alpine-pop' else 'air'}-d-{name}.png"), full_page=(name != "account"))
                page.evaluate("() => window.scrollTo(0, 0)"); page.wait_for_timeout(120)
                geo[theme][name] = page.evaluate(GEOM_JS, RECT_SELECTORS)
                if theme == "air-white":
                    fails = page.evaluate(CONTRAST_JS)
                    check(f"留白对比度达标：{name} 页无低对比文本", not fails, json.dumps(fails[:4], ensure_ascii=False))
                if name == "account":
                    page.locator(".mine-row", has_text="外观主题").click(); page.wait_for_timeout(600)
                    page.screenshot(path=str(OUT / f"{'alpine' if theme == 'alpine-pop' else 'air'}-d-theme-sheet.png"))
                    page.locator(".theme-close").click(); page.wait_for_timeout(300)
            # 地球贴图指纹
            page.goto(BASE + "/#/pages/index/index", wait_until="domcontentloaded", timeout=90000)
            page.wait_for_function("() => !!window.__mapStage", timeout=60000); page.wait_for_timeout(1900)
            hashes[theme] = page.evaluate(GLOBE_HASH_JS)
            page.screenshot(path=str(OUT / f"{'alpine' if theme == 'alpine-pop' else 'air'}-d-index3d.png"))
            # 2D 街道图：主题底色 + 像素抽样
            page.evaluate("() => window.__mapStage.setZoom(8)"); page.wait_for_timeout(900)
            maps[theme] = page.evaluate("""() => { const cv=document.querySelector('.street-host canvas')||document.querySelector('canvas.street-canvas')||document.querySelector('.street-canvas canvas'); let px=null; if(cv && cv.getContext){ const ctx=cv.getContext('2d'); const x=Math.floor(cv.width/2), y=Math.floor(cv.height/2); px=[...ctx.getImageData(x,y,1,1).data].join(','); }
                return {z: window.__mapStage.getState().z, px, bg:getComputedStyle(document.querySelector('.map-stage')).backgroundImage.slice(0,60)}; }""")
            page.screenshot(path=str(OUT / f"{'alpine' if theme == 'alpine-pop' else 'air'}-d-map2d.png"))
            c.close()
        check("切换主题后地球贴图内容变化（canvas 指纹不同）", bool(hashes.get("air-white")) and hashes["air-white"] != hashes["alpine-pop"], json.dumps(hashes))
        check("留白 2D 地图像素/底色随调色板变化", maps["air-white"]["px"] != maps["alpine-pop"]["px"], json.dumps(maps))
        check("3D→2D 缩放参数未改变（z=8 时两者一致）", maps["air-white"]["z"] == maps["alpine-pop"]["z"] and maps["air-white"]["z"] > 6.4, json.dumps(maps))
        # 几何一致性
        mism = []
        for name, _ in PAGES:
            a = geo["alpine-pop"].get(name, {}); w = geo["air-white"].get(name, {})
            for sel, rect in a.items():
                if sel not in w: continue
                if any(abs(x - y) > 1 for x, y in zip(rect, w[sel])):
                    mism.append({"page": name, "sel": sel, "alpine": rect, "air": w[sel]})
        check("布局几何一致（关键元素 rect 差 ≤1px）".replace("note：", ""), not mism, json.dumps(mism[:6], ensure_ascii=False))

        # C) 移动端 390×844 双主题截图（留白 + 山野汽水基准）
        for theme in ("alpine-pop", "air-white"):
            mc = new_ctx(b, theme, 390, 844, 2); mp = mc.new_page()
            for name, path in [("index", "/#/pages/index/index"), ("plan", "/#/pages/plan/plan"), ("routes", "/#/pages/routes/routes"), ("gear", "/#/pages/gear/gear"), ("forum", "/#/pages/forum/forum"), ("account", "/#/pages/account/account"), ("insole", "/#/pages/insole/insole")]:
                mp.goto(BASE + path, wait_until="domcontentloaded", timeout=90000); mp.wait_for_timeout(1700)
                if name == "index": mp.wait_for_function("() => !!window.__mapStage", timeout=60000); mp.wait_for_timeout(600)
                mp.screenshot(path=str(OUT / f"{'alpine' if theme == 'alpine-pop' else 'air'}-m-{name}.png"))
                if theme == "air-white":
                    ov = mp.evaluate("() => document.documentElement.scrollWidth > innerWidth + 2")
                    check(f"留白移动端 {name} 无横向溢出", not ov)
            mc.close()
        # D) prefers-reduced-motion：主题切换过渡被压制
        rc = new_ctx(b, "alpine-pop", 1440, 900, 1, reduced=True); rp = rc.new_page()
        rp.goto(BASE + "/#/pages/account/account", wait_until="domcontentloaded", timeout=90000); rp.wait_for_timeout(1500)
        dur = rp.evaluate("() => getComputedStyle(document.querySelector('.mine-settings')).transitionDuration")
        def _sec(x):
            x = x.strip()
            return float(x[:-2]) / 1000 if x.endswith('ms') else float(x[:-1])
        check("reduced-motion 下无长过渡", all(_sec(v) <= 0.01 for v in dur.split(",")), dur)
        rc.close()
        check("全程无 pageerror/console error", not errs_all, json.dumps(errs_all[:6], ensure_ascii=False))
        b.close()
    failed = [n for n, ok, _ in results if not ok]
    print(f"\nSUMMARY total={len(results)} pass={len(results)-len(failed)} fail={len(failed)}")
    if failed: print("FAILED:", failed)
    print("SHOTS:", OUT)

if __name__ == "__main__":
    main()
