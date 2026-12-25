# 山野智途 v0.6 提示词：接入第二可切换主题（只换皮肤，不改布局与功能）

> 用法：从 5 套候选（T1 午夜极光 / T2 纸墨山水 / T3 像素远行 / T4 蓝图测绘 / T5 果冻千禧）中选定一套后，把下面提示词里的 `【本次实现主题】` 一行改成对应主题，整段复制给开发会话。
> 配套规范：`00-产品与架构设计/docs/ui-v6-themes/theme-proposals-round2.md`（五套完整令牌与地图/地球调色板）；风格稿：`docs/ui-v6-themes/renders/T*-首页.png` 与 `src/theme-*.html`；总览：`docs/ui-v6-themes/00-五款新主题首页总览.png`。

```text
【任务】
在「山野智途」现有前端（01-客户端多端/pc-web/）的主题系统上，新增一个可切换的「第二主题」：只替换视觉皮肤（配色、字体、圆角、描边、投影、图标质感、地球贴图、2D 街道图样式、插画风格），不改任何页面布局、组件结构、交互逻辑、路由、接口与功能。默认主题仍是「山野汽水 alpine-pop」，用户可在「我的/设置 → 外观主题」里随时切换新旧主题，切换后刷新/重进保持。

【本次实现主题】
（三选一改成实际选定项，其余保持原样）
- 候选 T1：午夜极光 Aurora Glass ｜ themeId = aurora-glass ｜ mode = dark
- 候选 T2：纸墨山水 Ink & Pine      ｜ themeId = ink-pine     ｜ mode = light
- 候选 T3：像素远行 Pixel Trail     ｜ themeId = pixel-trail  ｜ mode = dark
- 候选 T4：蓝图测绘 Trail Blueprint ｜ themeId = trail-blueprint ｜ mode = dark
- 候选 T5：果冻千禧 Jelly Y2K       ｜ themeId = jelly-y2k    ｜ mode = light
→ 本次选定：T_ ______（themeId = ______，mode = ______）

【必读（先读再动手）】
1. 仓库根目录 /Volumes/共享工作区/山野智途，先读 AGENTS.md（仓库/分支/目录/文案红线/交付检查等硬约束全部适用）。
2. 主题规范：00-产品与架构设计/docs/ui-v6-themes/theme-proposals-round2.md —— 找到你选定主题对应小节，按里面的配色 HEX、字体、圆角/描边/投影、地球调色板、2D 地图调色板、组件规则实现，不要自行改色。
3. 视觉基准（唯一）：00-产品与架构设计/docs/ui-v6-themes/renders/ 下对应首页图（T1-午夜极光-首页.png / T2-纸墨山水-首页.png / T3-像素远行-首页.png / T4-蓝图测绘-首页.png / T5-果冻千禧-首页.png）与可复现 HTML 00-产品与架构设计/docs/ui-v6-themes/src/theme-*.html（含精确色值、SVG 地球/舞台/图标写法，可直接移植）。
4. 主题系统与页面现状：00-产品与架构设计/docs/v0.4-restructure/prompt-v0.5-merged.md 的 P1（多主题底座：src/theme/themes.ts、src/store/theme.ts、src/styles/themes.css、buildWotTheme、data-theme 绑定）、requirements-v0.4.md、requirements-v0.5-agent-multimodal.md，以及当前 src/styles/index.css、src/theme/wot-theme.ts、src/components/globe/*（alpine-globe-texture.ts / ExploreGlobe.vue）、src/components/map/*（若 v0.5 已落地 MapStage 与 Canvas 示意街道图）、src/pages/*。
5. 布局基准：所有页面布局以当前代码（或 v0.5 融合提示词落地后的「地球 + Agent 对话」新布局）为准。本任务只做皮肤，不重新排版。

【硬约束（比 v0.5 更严）】
1. 不改布局与功能：不新增/删除页面与路由，不移动组件位置，不改文案、交互、表单字段、接口调用；DOM 结构与组件层级保持不变（主题只能通过 CSS 变量/主题类/主题调色板影响视觉；必要时给根节点加 data-theme，不得为了换肤改页面模板结构）。
2. 不动默认主题：alpine-pop 山野汽水 的令牌、地球贴图、地图样式保持原样；新主题作为并列条目加入注册表，status='ready'，默认选中仍为 alpine-pop。
3. 不新增依赖、不加载外部字体/图片；字体使用系统字体（PingFang SC、Songti SC、Arial Rounded MT Bold、SF Mono/Menlo、DIN Alternate/Avenir Next），图标继续用内联 SVG（沿用现有线性图标，按主题调整描边粗细/端点/颜色即可，不换成 emoji）。
4. 版本号保持 v0.0.3；不新建分支/仓库/tag，不提交推送，除非用户明确要求；所有代码文件开头保留中文职责注释。
5. 文案红线不变：足垫非医疗器械、平台非导航/救援、推荐展示来源/更新时间/不确定项、地图「非导航用途 · 示意/署名」；主题切换不得隐藏这些声明。
6. 可访问性：暗色主题（T1/T3/T4）正文对背景 ≥7:1、次要文本 ≥4.5:1、按钮文字对比达标；浅色主题（T2/T5）同样校验；触控目标 ≥44px；焦点环清晰可见（按主题给高对比色，如 T1 极光绿、T2 墨色、T3 青柠、T4 橙、T5 墨紫 3px）；prefers-reduced-motion 下无过渡动画；主题切换 200ms 颜色过渡即可，不做花哨动画。
7. 若 v0.5 的 P1 主题系统尚未落地：先按 v0.5 P1 的最小范围补齐（themes.ts 注册表、themes.css 变量块、store/theme.ts 读写缓存 + 登录后同步 /api/account/preferences、PageShell 根节点 data-theme、buildWotTheme），再接入本主题；不要顺手改 P2–P5 的布局与功能。

【实现步骤】
1. 注册主题：src/theme/themes.ts 新增条目 { id: '<themeId>', name, enName, mode, status:'ready', description, swatch[5], tokens, globe, map, wot }（tokens 用规范文档里的 HEX；globe 海洋/陆地/轮廓/航线/锚点色；map 的 background/water/park/roadMajor/roadMinor/roadCase/label/labelHalo/poi；wot 映射）。
2. 变量块：src/styles/themes.css 新增 [data-theme="<themeId>"] { ... }，完整覆盖 --he-* 与 --ap-* 颜色/背景/文字/边框/圆角/描边/投影/纹理/插画色令牌；检查暗色主题下所有页面底色、卡片、输入框、弹窗、Sheet、toast、骨架、空态、错误态、底栏、顶栏都被覆盖（禁止页面级零散补丁）。
3. wot 组件：src/theme/wot-theme.ts 的 buildWotTheme(theme) 按主题 mode 输出浅色或暗色映射（主按钮、危险、信息、输入框、弹窗、分段控件等），随 wd-config-provider 生效。
4. 地球与舞台：alpine-globe-texture.ts 接受 theme.globe 调色板并缓存各主题贴图（按选定主题的海洋/陆地/轮廓/航线/锚点配色重建；T3 像素主题可保留像素化大陆边缘，T4 可保留经纬网格与线框感，但必须复用现有投影/输入/缩放/落点逻辑，不改变地球交互与 3D→2D 切换阈值）；地球舞台背景（天空/太阳/山丘/云朵/极光/网格等）按主题 CSS 变量或主题插画替换；3D 与 2D 地图的控件、比例尺、提示条、锚点标签同步换肤。
5. 2D 街道图：MapLibre 样式与 Canvas 示意街道图都从 theme.map 生成（背景/水系/公园/主干道/支路/描边/标注/halo/POI 用规范里的地图调色板）；切换主题立即重绘/更新样式，不重建地图实例。
6. 设置页主题选择器：确认「我的/设置 → 外观主题」里出现新主题卡片（色板缩略 + 地球小圆 + 中英文名 + 明暗标签），点击即时切换并保存（本地缓存 syzt_theme；已登录同步 PUT /api/account/preferences），刷新后保持；其他未实现主题仍显示「敬请期待」。
7. 全站硬编码颜色审计：grep 十六进制/rgb 颜色，凡页面与组件里写死的颜色改为变量或主题色（SVG 插画、地球舞台、地图控件、图标颜色重点查）；确保切换主题时没有「只换了一半」的区域（例如按钮变了但地球/地图/弹窗没变）。
8. 自测与对比截图：
   a) npm run check（vue-tsc 0 错 + pytest 全部通过）；npm run build:web；npm run build:mp-weixin（appid wx73248e013d48b534）；如改 Tauri 配置再跑 npm run build:desktop。
   b) 用本地 headless Chromium（/Users/nanyu/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing，--headless=new --no-sandbox --disable-gpu --use-angle=swiftshader）对同一页面、同一尺寸（390×844 与 1440×900）、同一滚动位置分别截「山野汽水」与「新主题」：地球首页（含 Agent 对话）、2D 街道图、落点卡、规划、路线、装备、论坛、我的-主题选择器、足垫；并给出布局一致性证据（如页面关键元素 getBoundingClientRect 在切换主题前后坐标一致，仅样式属性变化；或截图叠加对比说明几何未变）。
   c) 验证主题切换：点击新主题后 data-theme 变化、--he-color-background 等令牌变化、地球贴图与 2D 地图底色变化、刷新后保持、登出/登录后同步正常；reduced-motion 下无长过渡。
   d) 对比度抽查：正文/次要文本/按钮文字/地图标注/输入框占位符在选定主题下达标；焦点环可见；截图人工检查无溢出、无文字被背景吞掉、无残留的旧主题配色（如奶油底或墨绿描边漏网）。
9. 文档：更新 00-产品与架构设计/HANDOFF-v0.3.md（新增主题 id、文件清单、验证证据与截图路径）；如修改了主题规范同步记录；不改版本号。

【验收标准】
- 切到新主题后，所有页面完整换肤且风格与 `renders/T*-首页.png` 一致（色板、字体气质、圆角/描边/投影、地球与舞台插画、控件与气泡、底栏）；切回「山野汽水」完全恢复原样。
- 页面结构、组件顺序、交互、路由、接口零变化；主题选择器可选新主题并持久化；地球仍可拖拽旋转/缩放/3D→2D 切换/点击落点，功能与动画参数不变。
- 构建与测试全部通过；无外链资源与新依赖；文案红线与地图署名完整保留。
- 最终回复：① 完成概览 3–5 行；② 改动/新增文件清单；③ 新主题 themeId、令牌与地图/地球调色板摘要；④ 检查与截图对比证据（布局一致性数据 + 截图路径）；⑤ 已知限制。不要只口头说「已完成」。
```
