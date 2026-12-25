# v0.9 界面打磨验收记录（2026-12-24）

范围：按 `prompt-v0.9-polish(1).md`（P0–P4）与 `前端开发方案.md`（第八节 UI/UX 规范）对 v0.8 本地预览（`http://127.0.0.1:5173`，`VITE_DEMO=0` + 真实后端 `127.0.0.1:8000`）做界面打磨与缺陷修复。版本号保持 `v0.0.3`；未改后端接口/数据结构/路由与 Tab 数量。

验收脚本：`01-客户端多端/pc-web/tests/v09_polish.py`（Chromium headless CDP，移动 390×844 / 320×640 DPR2 触摸模拟，桌面 1440×900，抽查 1024×768 / 768×1024）。截图：`docs/v0.9-polish/renders/`。

## 一、问题编号 → 修复说明与文件

| 编号 | 修复 | 主要文件 |
| --- | --- | --- |
| P0-1 弹窗被底栏覆盖 | `wd-popup` 显式 `z-index=300`（遮罩 `wd-overlay` 299 > 底栏 80）；底部 sheet 正文/底部安全区由 popup `safe-area-inset-bottom` 统一让一次；头尾固定、正文独立滚动；保留 Esc/脏检查/焦点还原 | `components/ui/AppModal.vue`、`AppSheet.vue`、`styles/index.css` |
| P0-2 推荐装备过时空态 | 文案改为「去规划页用 AI 推荐查找装备，或从论坛的『推荐装备』帖中收录」；主 CTA「去 AI 规划」（`/pages/plan/plan?mode=ai`）+ 次操作「去装备库」；移除「刷新」主按钮 | `components/gear/GearRecommendPanel.vue` |
| P0-3 子页高亮误拦截导航 | `AppNav.go/goAccount` 改为按当前实际 hash 路径判重（忽略 query），高亮仍由 `props.active` 决定；路线详情点「路线」、行程页点「路线」均回到对应主页面 | `components/AppNav.vue` |
| P1-1 路线/装备顺序与页头 | 两页统一「PageHeader → 三段 Tab → 搜索 → 筛选/分类 → 统计 → 列表」；同规格 Tab（圆角 18、2px 墨线、3 等分）与搜索框（外 50 / 内 44）；移动端页头操作收进标题行右侧、说明整行在下方；移除路线页页头「行程与复盘」按钮 | `pages/routes/routes.vue`、`pages/gear/gear.vue`、`components/ui/PageHeader.vue`、`styles/index.css` |
| P1-2 行程入口/来源状态 | 行程页读取 `from=mine|routes`（缺失/非法回退 `routes`）：高亮「我的/路线」、返回文案「返回我的/返回路线」；从「我的路线」返回恢复 `?tab=mine`；兼容 SPA 同页 hash 变化 | `pages/trips/trips.vue`、`pages/account/account.vue`、`pages/routes/routes.vue` |
| P1-3 首页桌面 | 网格 `minmax(0,1fr) 440px`（≤1180 收 400）；右栏取消内部滚动；卡片头部改为「[#序号][标题 15.5/800][分数右对齐]」，元信息独占第二行（nowrap 片段 flex 换行）；标签 ≤3；操作 2 按钮 + 右侧「去规划 ›」文本链；桌面按视口给预览条数（900 高 2+2，≥1020 高 3+3，矮屏各 1；移动 3+3） | `pages/index/index.vue` |
| P1-4 首页移动 | 标签收敛为「当季 / 风险 / 难度」；「全部 ›」44×44；320 窄屏操作行收紧避免折行压底栏；`scroll-padding-bottom` + 底部 96px 留白 | `pages/index/index.vue`、`styles/index.css` |
| P1-5 规划桌面 | 统一 1080px 容器（页头/模式行/表单/AI 面板边缘对齐）；AI 两栏 300px + 1fr；聊天高度 `calc(100dvh - 356px)`，输入行首屏完整可见且整页不滚动 | `pages/plan/plan.vue` |
| P1-6 规划移动 AI | 保留紧凑页头（隐藏眉标、标题+单行省略说明）；欢迎空态垂直居中分布；输入行与面板底部让出底栏 12px 以上；320 宽相机/语音移到辅助行、输入框与发送同行 | `pages/plan/plan.vue`、`components/agent/AgentPanel.vue` |
| P1-7 规划 URL 同步 | `onLoad/onShow/hashchange` 读取 `mode/activity/routeName`，同参数不重放；手动切模式 `history.replaceState` 同步 `mode` 并保留其他参数；不覆盖用户草稿、不自动发送 | `pages/plan/plan.vue` |
| P1-8 装备库 | 列数：≤767 单列、768–1399 两列（1024–1399）/ 768–1023 两列、1400–1679 三列、≥1680 四列；卡片精简为名称+类别 / 适用运动 ≤2（+N）/ 参考价单行（`¥a–b · 品类参考价`）/ 理由 2 行截断 / 来源更新一行 / 2 按钮 + 去规划文本链；完整免责声明只在工具条统计行一次；分类 chips 保持 API 原始顺序与全部原始值（11 个，含饮水/消耗品，不合并） | `components/gear/GearLibraryPanel.vue` |
| P1-9 足垫多运动 | 5 种运动提升为全宽顶部条（桌面换行全显；移动横滑），下方参数 300–320px + 结果两栏；生成成功后移动端自动滚动到结果区；活动类型标签去掉括号指令文案 | `pages/insole/insole.vue` |
| P1-10 横滑渐隐 | 全局 `services/hscroll.ts`（H5）监听 `.chip-scroll/.sport-scroll`：仅对应方向还有内容时加 `hs-fade-left/right`（24px 渐隐），滑到末尾自动移除；滚动条隐藏 + `scroll-snap-type: x proximity` + 末尾 12px 内边距 | `services/hscroll.ts`、`App.vue`、`styles/index.css` |
| P1-11 我的页 | 设置卡/登录卡/已登录布局统一 960px；未登录也展示完整分组（外观主题 → 数据入口：我的路线/我的装备/行程与复盘/足垫数据 → AI 模型配置 → 账号与安全 → 隐私与边界 → 关于与版本）；需登录项标「登录后可修改」点击滚到登录区；主题色板 18px + 当前主题 2px 选中环；「更改 ›」等走链接色 | `pages/account/account.vue` |
| P1-12 论坛空态 | 区分筛选无匹配（清除筛选）/ 游客无帖（单一「登录后发帖」→ 我的 `?focus=auth` 自动滚到登录区，隐藏悬浮发帖）/ 已登录无帖（去发帖）；有帖才显示悬浮发帖；列表底部留白 + `fm-sort`/`fm-like` 44px | `pages/forum/forum.vue`、`pages/account/account.vue` |
| P1-13 数量文案/详情去重 | 手动页介绍与按钮改为「生成方案」；结果标题按实际数量（0 套「暂无可用方案，请调整条件」/1 套/≥2 套对比）；路线详情桌面保留页头唯一「带入规划」，移动端隐藏页头主按钮只保留吸底主操作 | `pages/plan/plan.vue`、`pages/route/detail.vue` |
| P2 字体排版 | 全站可见文字最小 11px（`brand-sub`/`version-pill`/`page-header-eyebrow` 等 9–10px 规则升 11px）；11.5px 元信息/说明统一 500–600 字重；数值+单位片段 nowrap；`text-wrap: pretty`；单位统一 `km/m/h`、区间 `–`、分隔 `·` | `styles/index.css`、各页面 scoped 样式 |
| P3 主题贴合 | 新增语义令牌 `--he-link / --he-color-soft-accent / --he-color-soft-warn / --he-color-on-caution`（4 主题分别定义）；改动文件除路线封面插画 SVG 与历史注释外无裸 HEX；文本链接统一 `--he-link`；分隔线统一实线发丝线；桌面装饰大圆 320px/上移到顶栏 120px 之外、opacity .55、颜色走变量；焦点环走 `--he-color-caution` | `styles/index.css`、`styles/themes.css`、`pages/*`、`components/*` |
| P4 输入框/触控 | 搜索框外 50 / 内 44 / 14px，清空按钮 ≥44；表单 `.he-input`/`.wd-input` 外 48 / 内 44 / 14px，标签 13px/700；AI 输入行 4 件套 48px（内 44）；移动端 AppChip/按钮/头像 ≥44；320 底栏 7 项 44px 等分无重叠；桌面 chips 36 / 按钮 40 | `styles/index.css`、各页面与 `AppNav/AgentPanel` |

## 二、实测数据（`tests/v09_polish.py` 73/73 PASS）

| 项目 | 实测（修复后） |
| --- | --- |
| 弹层层级与命中 | `.wd-popup` z-index `300`、`.wd-overlay` `299`、底栏 `80`；打开「登记我的路线」后 `elementFromPoint(195,800)` 命中弹窗内按钮（`inModal=true`）；滚到底提交按钮 bottom 826（视口 844）命中自身；Esc 关闭 |
| 字号 | 7 个移动页 + 桌面各页可见文字最小 `11px`（`minFs=11`）；最小文本为底栏「地球」；中文正文 13–15px，关键说明 11.5–12px |
| 触控 | 移动 7 页可点击控件（button/input/[role=button]/[role=tab]/chip/nav/tab）宽高均 ≥44：例外集合 `{}`；头像 `44×44`；320 底栏 7 项各 `44×50`、x 相邻不重叠（6..50..95..139..184..228..273），逐项点击均到对应栏目 |
| 输入框 | 路线/装备/论坛搜索外 `50`、内 input `44`、字号 `14px`；我的页 `.wd-input` 外 `48`、内 `44`；AI 输入内 `44`、字号 `14px`（390 宽 input 宽 124/桌面 546；320 宽 162、发送 48 同行、相机 48 在辅助行）；`field-label` 13px/700 |
| 顺序（DOM top） | 路线：页头 40 → Tab 207 → 搜索 273 → 筛选 335 → 统计 503 → 首卡 532；装备：页头 40 → Tab 207 → 搜索 273 → 分类 335 → 卡片 436 |
| 首页桌面 | 右栏宽 `440`；1440×900 首屏路线 2 张 + 装备 2 张（装备首卡 top 721）；卡片头部高 34、元信息第二行（metaTop 204 ≥ topBottom 198）、2 按钮 + 1 文本链；移动首卡操作行 bottom 688 < 底栏 top 777；320 操作行 bottom 542 < 底栏 top 566 |
| 首页元信息 | 每段 nowrap 单行高 17：`徒步登山 / 北京·海淀 / 8 km / 爬升 420 m / 3 h`；标签 3 个：`当季 | 风险 低 | 新手` |
| 规划桌面 | `.plan-wrap` 1080 宽 x=180；页头与侧栏 x=180；聊天 x=496..1260；页面 `scrollH=900 ≤ 900`；输入框 top 801 bottom 845（视口 900） |
| 规划移动 | 紧凑页头可见；面板 bottom 690、输入 bottom 650、底栏 top 770（间距 20）；页面 `scrollH=844=视口`；切手动后 URL `?mode=manual`；同页 hash 回 `?mode=ai` 生效；`?mode=manual` 深链直达；生成结果标题实测「为你匹配 3 套方案，可切换对比」 |
| 装备库 | 1440 列数 3；1024/768 列数 2；20 条 / 分类 chips 11 个（全部 + 10 原始分类）；免责声明顶部 1 处；卡片 2 按钮 + 1 文本链；横滑 `scrollWidth 659 > clientWidth 342`、`hs-fade-right` |
| 足垫 | 移动运动条 `sw 500 > cw 312`，带 `hs-fade-left/right`；桌面顶部条宽 1272，5 项全在条内（x 110..608）；移动生成「模拟滑雪 10 分钟」后 `scrollY=904` 自动滚到结果区 |
| 我的页 | 未登录分组 9 项全在；「登录后可修改」≥2；色板圆点 18×18、当前主题 outline 2px；桌面设置卡与登录卡同宽 `960`、x=240 对齐；点击 AI 模型配置滚到 `#sec-auth`（y=0 视口内） |
| 论坛 | 游客无帖：空态单一「登录后发帖」、`.fm-fab` 数量 0；点击跳 `/pages/account/account?focus=auth` 且 `scrollY>100`；无匹配关键词显示「没有匹配的帖子」+「清除筛选」，清除后输入框为空 |
| 横向溢出 | 390/320/768/1024/1440 全部审计页 `scrollWidth ≤ innerWidth`（首页 390 = 390，320 = 320） |
| 多主题 | air-white 生效，`--he-link #1F7A52`，`.mine-row-go` 实测 `rgb(31,122,82)`；trail-neon `#C9FF4F` / `rgb(201,255,79)`；mist-mint `#0E8A57` / `rgb(14,138,87)`；alpine-pop 恢复 `#1D7A45` / `rgb(29,122,69)` |
| 报错 | 移动 + 桌面全程 `pageerror` 0、`console error` 0 |

## 三、回归与构建

- `vue-tsc --noEmit`：0 错误；`node --test tests/regression.test.mjs`：4/4；后端 `pytest -q`：40 passed。
- `uni build`（H5）：DONE，入口 `dist/build/h5/assets/index--SN33PpX.js`（旧 `dist/build/h5` 已先移至 `%TEMP%/syz-dist-backup/h5-prev-v09`，因 SMB 盘 safe-delete 回收站不可用）。
- `uni build -p mp-weixin`：DONE，`dist/build/mp-weixin/project.config.json` appid=`wx73248e013d48b534`。
- `tests/v08_smoke.py`：63/63（同步 v0.9 新口径：首页桌面预览 2+2、装备库免责声明在 `.lib-count`、按钮文案「生成方案」）；`tests/v04_smoke.py` 34/34；`tests/v07_air_white.py` 28/28（留白链接色 #1F7A52、caution #9A5A18 后对比度 0 失败）；`tests/v09_polish.py` 73/73。

## 四、已知限制 / 说明

1. 自动化测量为 Chromium mobile 触摸仿真，不等同真机 iOS/Android 软键盘与安全区实测；未做真机登录态与系统字号放大。
2. 本地真实后端匿名 owner 无种子：论坛/推荐装备/足垫历史为空态；论坛游客空态已实测，登录后流程沿用 v0.8 pytest + 演示层测试。
3. 首页桌面预览条数按视口自适应（900 高 2+2；≥1020 高 3+3；矮屏各 1），组内「全部」与来源/不确定提示始终保留。
4. 装备库分类 chips 保持 API 原始顺序（全部/鞋靴/其他/背包/服装/照明/配件/饮水/安全/护具/消耗品），未按使用频率重排，避免与后端 `categories` 不一致。
5. 路线封面插画 SVG（alpine 山景）保留集中插画色板常量，属规则允许的插画例外；其余页面/组件颜色均走主题变量。
6. 本次未改 Tauri 配置，未执行 `build:desktop`；未改后端接口；线上服务器仍为 `8c4f6a8`，本地改动未提交/未推送。
