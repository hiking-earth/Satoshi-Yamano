# 山野智途 v0.7 换肤开发提示词 · 新增「留白 Air White」主题（M1）

> 用法：整段复制给开发会话。本任务只新增一个可切换主题（换肤不改布局、不改功能），默认主题仍是「山野汽水」。
> 视觉基准：`00-产品与架构设计/docs/ui-v7-minimal/renders/M1-留白-首页.png`（手机）、`M1-留白-首页-桌面.png`（桌面）、`00-极简三款-桌面总览.png`。
> 令牌规范：`00-产品与架构设计/docs/ui-v7-minimal/theme-M1-air-white-spec.md`；精确 CSS/SVG 见 `src/theme-m1-air.html` 与 `src/desk-m1-air.html`。

```text
【任务】
在「山野智途」现有前端（01-客户端多端/pc-web/）的多主题系统上，新增一个可切换主题「留白 Air White」（themeId = air-white，mode = light，status = ready）：Apple 式极简浅色风格——雾白底 + 纯白卡片 + 石墨黑文字 + 山野绿单点强调，发丝线描边、柔和多层投影、毛玻璃胶囊、低饱和扁平地球与 2D 街道图。只替换视觉皮肤（配色、字体气质、圆角、描边、投影、图标质感、地球贴图/舞台、2D 街道图样式、插画风格），不改任何页面布局、组件结构、交互逻辑、路由、接口与功能。默认主题保持「山野汽水 alpine-pop」，用户可在「我的 → 外观主题」随时切换，刷新/重进保持。

【必读（先读再动手）】
1. 仓库根目录 /Volumes/共享工作区/山野智途，先完整读 AGENTS.md（仓库/分支/目录/文案红线/交付检查全部适用）。
2. 视觉唯一基准（先看图再写）：
   · 00-产品与架构设计/docs/ui-v7-minimal/renders/M1-留白-首页.png（手机 390×844 首页）
   · 00-产品与架构设计/docs/ui-v7-minimal/renders/M1-留白-首页-桌面.png（桌面 1440×900 首页）
   · 00-产品与架构设计/docs/ui-v7-minimal/src/theme-m1-air.html、src/desk-m1-air.html（精确色值、发丝线、柔和投影、毛玻璃、SVG 地球/舞台/图标，可直接移植数值与写法）
   · 00-产品与架构设计/docs/ui-v7-minimal/theme-M1-air-white-spec.md（令牌与组件/地球/地图映射表）
3. 主题系统现状（v0.4/v0.5 已落地）：
   · src/theme/themes.ts：THEMES 注册表（alpine-pop 默认、trail-neon、mist-mint 三套 ready + 4 套 coming 占位）、DEFAULT_THEME_ID、getTheme；ThemeDefinition 含 tokens / globe / map。
   · src/styles/themes.css：按 data-theme 写变量块与组件覆盖（山野汽水令牌在 styles/index.css，themes.css 在其后加载）。
   · src/store/theme.ts：themeState、initTheme、setTheme、currentTheme、syncThemeFromServer；缓存键 syzt_theme，登录后同步 /api/account/preferences。
   · src/components/ui/PageShell.vue：根节点绑定 :data-theme / :data-mode；src/theme/wot-theme.ts：buildWotTheme(theme) 按主题生成 wot 变量。
   · src/pages/account/account.vue：主题选择器（swatch、中英文名、浅色/深色标签、当前使用、coming 置灰）——新主题登记后应自动出现。
   · src/components/map/MapStage.vue + street-canvas.ts：2D 示意街道图已从 currentTheme().map 取色并在主题切换时重绘。
   · src/components/globe/{ExploreGlobe.vue, alpine-globe-texture.ts, earth-texture-renderer.ts, globe-projection.ts, globe-input.ts}：目前贴图/舞台配色尚未接入主题调色板，本次需按第 5 节接入。
4. 页面现状：pages/{index,plan,routes,route,gear,insole,forum,trip,trips,account,not-found}；index = MapStage（3D 地球 ↔ 放大为 2D 街道图、点锚点落地镜头）+ AgentPanel（对话、相机拍照识别装备、语音输入、路线/装备/方案推荐卡）。布局以当前代码为准，本任务只做皮肤。
5. 注意：工作区可能有并行会话的未提交改动（如 AppNav.vue、pages.json、account.vue、tests 等）。动手前先 git status；只改本任务相关文件，先读后改，不覆盖/回退他人改动。

【硬约束（比 v0.5 更严）】
1. 不改布局与功能：不新增/删除页面与路由，不移动组件位置，不改文案、交互、表单字段、接口调用；DOM 结构与组件层级保持不变（主题只能通过 CSS 变量/主题类/主题调色板影响视觉；必要时加 data-theme，不得为换肤改页面模板结构）。
2. 不动默认主题：alpine-pop 的令牌、地球贴图、地图样式保持原样；新主题作为并列 ready 条目加入注册表，默认选中仍为 alpine-pop；trail-neon / mist-mint 的既有视觉不得回归；4 套 coming 占位保持不变。
3. 不新增依赖、不加载外链字体/图片；字体只用系统字体（-apple-system / SF Pro Display / PingFang SC / SF Mono / DIN Alternate）；图标沿用现有内联 SVG 线性图标（2px、圆头、currentColor），不用 emoji。
4. 版本号保持 v0.0.3；不新建分支/仓库/tag，不提交推送，除非用户明确要求；所有代码文件开头保留中文职责注释；重要逻辑（令牌映射、地球/地图调色板、主题切换）写中文注释说明为什么与边界。
5. 文案红线不变：足垫非医疗器械、平台非导航/救援、推荐展示来源/更新时间/不确定项、地图「示意地图 · 非导航用途」与署名；主题切换不得隐藏这些声明。
6. 可访问性：正文对背景 ≥7:1、次要小字 ≥4.5:1、按钮文字达标；触控目标 ≥44px；焦点环清晰可见；prefers-reduced-motion 下无过渡动画；主题切换 200ms 颜色过渡即可。
7. 严禁把「山野汽水」的粗墨线（#14261C 边框）、硬偏移投影、青柠大色块、奶油底 #F6F1E3、圆点纹理、贴纸旋转装饰带到 air-white 里。

【air-white 设计令牌（写入 src/styles/themes.css 的 [data-theme="air-white"] 变量块；themes.ts 条目用同一组值）】
· 颜色：
  - 页面底 #F5F5F7；卡片/面板 #FFFFFF；毛玻璃 rgba(255,255,255,0.78) + blur 20–24px saturate 180%
  - 正文 #1D1D1F；次要文本 #6E6E73（小字用，≥4.5:1）；三级/占位 #86868B（仅 ≥14px 或装饰）
  - 强调山野绿 #2E9E6B；深绿 #238A5C；淡绿底 #E9F2EE；选中柔环 rgba(46,158,107,0.35)
  - 信息蓝 #3B82C4 / 深 #2F6FA8 / 淡底 #EAF4FD；挑战橙 #C77B2E（大号数字）/ #B26A24（小字）/ 淡底 #FFF4E5；危险红 #FF3B30 / 淡底 #FDECEC
  - 控件填充 #F2F2F7（悬停 #E9E9EE）；发丝线 rgba(0,0,0,0.06)（强 rgba(0,0,0,0.10)）
  - 用户气泡 #E9F2EE；主按钮 #1D1D1F 底 #FFFFFF 字；次按钮白底 + 发丝线 + 石墨字；文本按钮 #238A5C
· 字体：
  - 标题正文 -apple-system,"SF Pro Display","PingFang SC","Hiragino Sans GB",sans-serif；数字 "SF Pro Display","DIN Alternate",sans-serif 700；等宽 "SF Mono",ui-monospace,Menlo,monospace 500
  - 标题 600 + 负字距 -0.02em；正文 400；字阶：Display 40/600（手机 30/600）→ H1 28/600 → Title 17–19/600 → Body 14/400 行高 1.65 → Caption 11/500 → Mono 10/500
· 圆角：面板 28–30；卡片 20–22；小控件 12–14；按钮/芯片/输入/tab 999；头像 50%
· 描边：统一 1px 发丝线；选中态用柔环或 1px 绿色描边，不加粗
· 投影（无 0 偏移硬边）：
  - sm 0 1px 3px rgba(0,0,0,.06), 0 4px 12px rgba(0,0,0,.05)
  - md 0 2px 6px rgba(0,0,0,.04), 0 10px 26px rgba(0,0,0,.06)
  - lg 0 2px 8px rgba(0,0,0,.03), 0 22px 50px rgba(0,0,0,.08)
  - hover translateY(-1px) 阴影加深；active scale(.985)
· 页面底：纯 #F5F5F7（可保留极淡顶部渐变）；隐藏原 body::after 装饰大圆，去掉点阵纹理与贴纸装饰
· 主题注册条目：{ id:'air-white', name:'留白', enName:'Air White', mode:'light', status:'ready', description:'雾白底、纯白卡片与山野绿单点强调，Apple 式极简浅色。', swatch:['#F5F5F7','#FFFFFF','#1D1D1F','#2E9E6B','#A9D6F5'] }
  tokens: { bg:'#F5F5F7', panel:'#FFFFFF', text:'#1D1D1F', muted:'#6E6E73', accent:'#2E9E6B', caution:'#B26A24', border:'rgba(0,0,0,0.06)', radius:'22px' }

【组件覆盖（先改变量与公共类，禁止页面级零散补丁）】
1. 变量块覆盖全部 --he-* / --ap-* / --pop-*：把粗墨线边框变量改为发丝线/透明、硬投影变量改为上述柔和投影、圆角按令牌、玻璃底改为白色毛玻璃、青柠强调改为山野绿；覆盖 body / uni-page-body / .app-page 背景（去掉径向圆点纹理）、.app-card / .summary-card / .filter-bar / .list-card / .auth-card / .session-row、按钮（.app-btn / .ap-login / 各类主按钮）、.app-chip / .filter-chip、输入框、分段控件、弹窗/Sheet（白底 28 圆角 + 大柔影 + 遮罩 rgba(0,0,0,.28) blur 6px）、toast、骨架、空态/错误态、进度条、评分（绿 DIN 数字 + 淡绿细环，不用贴纸圆）、.metric-tile（白卡 + 淡色图标块）、.nav-item / 底栏（悬浮白玻璃胶囊 + 发丝线 + sm 投影，选中 #2E9E6B）、桌面顶栏（白玻璃胶囊导航，选中白底 + sm 投影，头像白底发丝线，天气胶囊白玻璃）、.globe-zoom / .map-ctrl（白色玻璃圆形，发丝线，sm 投影）、.demo-panel / 演示徽标（淡黄/淡灰胶囊 + 发丝线）。
2. wot 组件：src/theme/wot-theme.ts 的 buildWotTheme(theme) 为 air-white 输出浅色映射（主色 #2E9E6B、危险 #FF3B30、警告 #FF9F0A、信息 #3B82C4、背景 #F5F5F7、卡片 #FFFFFF、文字 #1D1D1F、次要 #6E6E73、边框 rgba(0,0,0,.08)、圆角 22/999），随 wd-config-provider 生效。
3. 图标：沿用现有线性图标，颜色随 currentColor；不要改成 emoji 或加渐变圆底。
4. 插画/空态/错误：低饱和绿蓝橙淡色块 + 1px 细线 + 大量留白，无粗黑描边、无硬投影；不新增外链图片。

【地球、舞台与 2D 街道图（本次重点，必须换肤且不改交互）】
1. 主题调色板（写入 themes.ts 的 globe / map，供组件读取）：
   globe: { oceanLight:'#DFF2FF', oceanDeep:'#6BA9DD', landLight:'#C9EFC9', landDark:'#5FB987', landEdge:'#A8DFB4', graticule:'#FFFFFF', stageBg:'#EEF4FA', sun:'#FFF3C4', hill1:'#CFE6D6', hill2:'#B9D9C5', ink:'#1D1D1F', marker:'#2E9E6B', markerSelected:'#2E9E6B' }
   map: { background:'#F2F2F7', water:'#BFE0F7', park:'#D6EBD8', roadMajor:'#FFFFFF', roadMajorAlt:'#FFE3A8', roadMinor:'#FFFFFF', roadCase:'#D8D8DE', label:'#1D1D1F', labelHalo:'#FFFFFF', poi:'#2E9E6B', block:'#ECECF1' }
2. 地球贴图与渲染：
   · alpine-globe-texture.ts 接受主题 globe 调色板（缓存键含 themeId），按 oceanLight→oceanDeep 径向/纵向渐变 + landLight→landDark 柔和陆地 + graticule 极淡经纬线（约 35% 白，0.8px）生成；air-white 下 landEdge 仅做 0.8–1px 柔和过渡，不做粗墨线轮廓。
   · earth-texture-renderer.ts / ExploreGlobe.vue：球体外轮廓改为 1.5px rgba(255,255,255,.85) 高光描边 + 底部椭圆柔影 rgba(29,79,122,.10)；左上白色 22% 高光；去掉墨线圆环与硬边；航线白色虚线（dash 1 7，圆头），锚点绿 #2E9E6B + 白色 2px 描边，选中加 rgba(46,158,107,.35) 柔环（仅选中项，静止不无限呼吸）。
   · 现有主题 alpine-pop / trail-neon / mist-mint 的地球外观不得回归：接入调色板时用其注册表 globe 值并对照改造前截图核对；若某主题调色板字段不足以复现原视觉，保留其原有分支/常量。
   · 舞台：天空渐变 #F2F8FD→#E6F1FA→#EEF4F0、右上/左上柔光晕 #FFF3C4（无实心太阳）、白色云朵、低饱和圆润远山 #CFE6D6/#B9D9C5；舞台卡片圆角 30 + 发丝线 + lg 投影；缩放/图层/复位按钮 38–40px 白色玻璃圆形 + 发丝线 + sm 投影；锚点标签白玻璃胶囊 + 绿点；比例尺、提示条、当前选中胶囊白玻璃；去掉墨线粗边与贴纸。
3. 2D 街道图：MapStage 与 street-canvas 已用 currentTheme().map，确认切换到 air-white 后即时重绘为：雾白底、浅蓝水系、淡绿公园、白色主/次干道（主干道高亮 #FFE3A8）、#D8D8DE 描边、#1D1D1F 标注 + 白色 halo、绿色 POI、绿色路线与落点 Pin；地图控件白玻璃圆形；比例尺石墨；署名 #6E6E73 保留；不重建地图实例、不改 3D↔2D 阈值与落地镜头参数。
4. 切换联动：切换主题后地球贴图、舞台、锚点/航线、2D 地图、Agent 面板、底栏/顶栏、弹窗、toast 全部同步换肤；不出现「只换了一半」（例如按钮变了但地球/地图/弹窗仍是奶油底或墨绿粗边）。

【实现步骤】
1. types.ts：ThemeId 联合类型加入 'air-white'。
2. themes.ts：在 mist-mint 之后新增 air-white 条目（字段见上），status='ready'；DEFAULT_THEME_ID 保持 'alpine-pop'。
3. styles/themes.css：新增 `[data-theme="air-white"]` 变量块与必要组件覆盖（参照现有 trail-neon / mist-mint 块的组织方式；用 `.page-shell[data-theme="air-white"], html[data-theme="air-white"]` 选择器）。
4. wot-theme.ts：为 air-white 补映射。
5. 地球与舞台接入主题调色板（见上），确保现有三套 ready 主题不回归。
6. 2D 地图验证/补齐 air-white 调色板重绘与控件样式。
7. 设置页主题选择器：确认「我的 → 外观主题」出现「留白 Air White」卡片（5 色 swatch、浅色标签、点击即时切换并保存；刷新后保持；已登录 PUT /api/account/preferences）；4 套 coming 仍置灰。
8. 全站硬编码颜色审计：grep 十六进制/rgb 颜色（重点：index/AgentPanel/MapStage/ExploreGlobe/account/各页 style 块、SVG 插画、弹窗、toast），凡 air-white 下会漏出奶油底、墨绿粗边、青柠块、橙色硬投影的地方，改为变量或补充 air-white 作用域覆盖；不得改 alpine-pop 原有效果。
9. 自测与截图对比（必须执行并给证据）：
   a) npm run check（vue-tsc 0 错误 + pytest 全部通过）；npm run build:web 成功；npm run build:mp-weixin 成功且 project.config.json appid = wx73248e013d48b534；如改 Tauri 配置再跑 npm run build:desktop。
   b) 用本地 headless Chromium（/Users/nanyu/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing，--headless=new --no-sandbox --disable-gpu --use-angle=swiftshader）对同一页面、同一尺寸（390×844 与 1440×900）分别截「山野汽水」与「留白」：首页（地球 + Agent 面板，含推荐卡/装备卡/输入行）、放大后的 2D 街道图、落点卡、规划、路线三段、装备两段、论坛、我的-主题选择器、足垫；给出布局一致性证据（关键元素 getBoundingClientRect 切换前后坐标一致，仅样式变化）。
   c) 验证主题切换：data-theme=air-white、--he-color-background 等令牌变为 #F5F5F7、地球贴图/舞台/2D 地图颜色变化、刷新后保持、登录同步；切回 alpine-pop 完全恢复原样；reduced-motion 下无过渡动画。
   d) 对比度抽查：正文 #1D1D1F on #F5F5F7、次要 #6E6E73 on #FFFFFF、白字 on #1D1D1F、#238A5C on #E9F2EE、#B26A24 on #FFF4E5；焦点环可见；截图人工检查无溢出、无文字被背景吞掉、无旧主题配色残留、无粗墨线/硬投影残留。
10. 文档：更新 00-产品与架构设计/HANDOFF-v0.3.md（新增主题 id、改动文件清单、验证证据与截图路径）；不改版本号。

【验收标准】
- 切到「留白」后全站完整换肤，视觉与 renders/M1-留白-首页.png、M1-留白-首页-桌面.png 一致：雾白底、纯白卡、发丝线、柔和投影、毛玻璃胶囊、山野绿单点强调、低饱和地球与 Apple 式浅色街道图；切回「山野汽水」完全恢复原样。
- 页面结构、组件顺序、交互、路由、接口零变化；地球仍可拖拽旋转/缩放/3D→2D 切换/点锚点落地；Agent 相机、语音、推荐卡功能不变。
- 主题选择器可选「留白」并持久化/同步；构建与测试全部通过；无外链资源与新依赖；文案红线与地图署名完整保留。
- 最终回复：① 完成概览 3–5 行；② 改动/新增文件清单；③ air-white 的 themeId、令牌与地球/地图调色板摘要；④ 检查与截图对比证据（命令、结果、布局一致性数据、截图路径）；⑤ 已知限制。不要只口头说「已完成」。
```
