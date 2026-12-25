<!--
文件：visual-directions-multi-style.md
角色：视觉设计架构师（frontend-design-architect）
范围：山野智途 · 前端多风格界面视觉探索（Phase 1 视觉方向，仅方向与文生图 prompt，不涉及代码实现）
说明：本文档为「五方向 · 一页一风格」概念图生成规格。五个方向差异明显，但共享同一信息架构与组件语义；
      每节含设计令牌（HEX + CSS 变量）、字号与组件规范、可直接用于文生图的英文 prompt、以及实现落地备注。
      目标产图尺寸 1024×1536（竖屏 2:3）。画面内中文仅使用 2–8 字短标签，避免长段文字导致生图乱码。
红线：足垫指标不是医疗器械，界面禁止出现诊断/治疗/保命等医疗表述；推荐与指标须有「来源 + 更新时间 + 不确定项」。
-->

# 山野智途 · 多风格界面视觉方向（5 方向 × 5 页面）

> 文档版本：v0.1（2026-12-22）｜适用：Phase 1 概念图探索｜基准：v4「深空徒步 · 野外仪表盘」`--he-*` 令牌
> 目标产物：5 张 1024×1536 竖屏移动 App 界面概念图（每方向 1 张，对应 5 个核心页面）

---

## 0. 快速导航

| 编号 | 风格名（中 / 英） | 适配页面 | 一句话气质 | 主色关键词 |
| --- | --- | --- | --- | --- |
| A | 深空玻璃 · 基准深化款 / **Deep-Space Glass** | 首页 · 3D 地球 | 地球是唯一主角，界面是浮在轨道上的玻璃仪器 | 深空黑 `#01030a` · 荧光绿 `#b8f36b` · 冰蓝 `#65c7ff` |
| B | 等高线图谱 · 户外杂志 / **Contour Field Atlas** | 路线详情 | 一页路线档案，像国家地理的山地专题 | 纸本米 `#efe7d5` · 松针绿 `#1b5e43` · 陶土橙 `#a83e1b` |
| C | 硬核遥测 · 数据 HUD / **Telemetry HUD** | 足垫步态仪表盘 | 把步态数据当遥测读数，冷静、致密、可校验 | 墨黑 `#03080a` · 磷光青 `#57f2d0` · 信号琥珀 `#ffb454` |
| D | 晨曦日光 · 极简浅色 / **Alpine Dawn Daylight** | 行前计划 · 装备清单 | 出发前的清晨，干净、松弛、低压力 | 雾白 `#f6f9f2` · 松绿 `#12745a` · 朝霞橘 `#e8794a` |
| E | 琥珀夜行 · 头灯模式 / **Amber Night Trek** | 夜行模式（行程进行中） | 夜间只留暖琥珀，护夜视、可单手操作 | 炭褐 `#0e0a06` · 琥珀 `#ffb347` · 余烬红 `#ff5a4d` |

**生图统一参数**：尺寸 `1024×1536`（竖屏），一次出 2–3 张挑图；每张只画「一个完整屏幕」，屏幕内容满 bleed，不要手机边框、不要手、不要桌面场景。

---

## 1. 设计原则（五方向通用，先定原则再谈风格）

1. **同一骨架，五种皮肤（Skeleton-first, Skin-second）**
   路由、信息分区、组件语义（主操作 / 次操作 / 风险 / 数据出处）在五个方向中完全一致；风格只改变色彩、材质、圆角、字重、纹理与信息密度的视觉表达，不改变信息架构与交互路径。换肤 ≠ 换产品。
   *避免*：为每个方向另起一套导航与页面结构，导致后续无法控件级复用。

2. **文字永远赢过装饰（Legibility over texture）**
   正文与背景对比 ≥ 7:1，次级文本 ≥ 4.5:1，功能色文字 ≥ 4.5:1；禁止纯黑 `#000` 纯白 `#fff`。任何纹理（等高线、扫描线、噪点、光晕）压在文字下方时必须降透明或加遮罩，正文所在卡片的纹理不透明度 ≤ 6%。
   *避免*：把 HUD 网格、等高线直接铺在正文卡片下方；避免霓虹外发光影响中文笔画识别。

3. **数据必须体面：来源、时间、不确定项（Provenance always visible）**
   每条推荐、每个指标卡底部保留 `来源 · 更新时间` 小字（11px，muted），不确定项用「演示数据 / 待复核」小芯片；足垫相关一律标注「参考数据 · 非医疗」，不出现诊断、治疗、康复、保命、预测疾病等词。
   *避免*：把警示色当装饰、把模拟数据伪装成实时数据、把 AI 结论写成医疗建议。

4. **山野的克制，而非赛博的喧哗（Wild restraint, not cyber noise）**
   品牌气质 = 野外可靠性 × 轻科技感。每个方向只允许 1 个主强调色 + 1 个辅助强调色 + 1 个风险色出现高频；其余颜色降为 8%–14% 透明度的线、底、光。
   *避免*：紫蓝渐变「AI 味」、满屏霓虹描边、玻璃拟态叠玻璃拟态、游戏 HUD 式假刻度。

5. **拇指优先：主操作永远在底部 1/3（Thumb-zone first）**
   顶部只承担身份与环境信息（品牌 / 页面名 / 天气 / 设备 / 账号）；主 CTA 落在屏幕下沿 88–120px 区域内，单手可触达；迷你屏（小程序 / 小屏手机）优先保主视觉 + 主 CTA，次要信息折叠。
   *避免*：把搜索、筛选、CTA 全堆在顶部；避免底部导航 5 项以上堆叠。

---

## 2. 统一字号阶梯与语义令牌映射（落地基线）

### 2.1 字号阶梯（五方向共用步进，只许调字重 / 字体族 / 字距，不新造层级）

| Token | 尺寸 / 行高 | 用途 |
| --- | --- | --- |
| `--he-font-cap` | 11 / 16 | 数据来源、单位、角标 |
| `--he-font-xs` | 12 / 18 | 芯片、标签、tab |
| `--he-font-sm` | 13 / 20 | 辅助说明、列表副文本 |
| `--he-font-base` | 14 / 22 | 正文（移动端默认） |
| `--he-font-md` | 16 / 24 | 卡片标题、输入框文字 |
| `--he-font-lg` | 18 / 26 | 区块标题 |
| `--he-font-xl` | 22 / 30 | 页面标题 |
| `--he-font-2xl` | 28 / 34 | 关键数字（指标 / 距离） |
| `--he-font-3xl` | 32 / 38 | 页面主视觉数字（仅 1 处） |

### 2.2 语义令牌（保持 `--he-*` 命名，五方向只覆盖值）

```
背景 --he-color-background      面板 --he-color-panel       抬升面 --he-color-surface
边框 --he-color-border          正文 --he-color-text        次文本 --he-color-muted
主强调 --he-color-accent        主强调底字 --he-color-on-accent
警示 --he-color-warning         注意 --he-color-caution     危险 --he-color-danger
信息 --he-color-info            路线锚点 --he-color-route-marker
圆角 --he-radius-sm/md/lg/pill  字体 --he-font-display/body/mono
```

> 兼容策略见 §8：**语义层不动，只做值映射**；新增的材质变量统一用 `--he-skin-*` 前缀，避免污染 v4 令牌。

---

## 3. 方向 A · 深空玻璃 · 基准深化款（Deep-Space Glass）

### 3.1 概念与适配

- **一句话概念**：把 3D 地球当作唯一主角，界面是浮在近地轨道上的半透明玻璃仪表，信息贴边、中心留空。
- **适配页面**：**首页 · 3D 地球**（`pages/index`，`ExploreGlobe.vue`）。
- **理由**：3D 地球是产品第一记忆点与核心入口，深色宇宙底能让 Blue Marble 纹理与绿色路线标记获得最大对比；玻璃层叠在球体边缘，既不遮挡球体，也能承载搜索、推荐与底部导航。也是与现有 v4 令牌 100% 对齐的基准款，作为其余四款的「兼容锚点」。

### 3.2 设计令牌（保留 v4，增量在玻璃 / 轨道光）

| 角色 | HEX / 值 | 说明 | 对比度（对 `#01030a`） |
| --- | --- | --- | --- |
| 背景 | `#01030a` | 深空底，禁用纯黑 | — |
| 面板 | `#050c12` / `rgba(5,12,18,.84)` | 玻璃面板底 | — |
| 抬升面 | `#151f24` | 输入底 / 次级卡片 | — |
| 玻璃描边 | `rgba(255,255,255,.12)` + 顶部 1px 高光 `rgba(255,255,255,.08)` | 玻璃卡边缘 | — |
| 主强调 | `#b8f36b` | 主操作 / 安全 / 平衡 / 路线选中 | 15.8:1 |
| 主强调底字 | `#061006` | 绿底深字 | 14.8:1 |
| 次强调（冰蓝） | `#65c7ff` | 信息 / 定位 / 右侧数据 | 11.0:1 |
| 警示 | `#ffd166` | 阈值提醒 | 14.3:1 |
| 注意 | `#ff9a62` | 挑战方案 | ≈8.5:1 |
| 危险 | `#ff7b72` | 高风险 / 错误 | 8.2:1 |
| 路标锚点 | `#f3c763` | 路线关键点 | ≈11:1 |
| 正文 | `#f4f8f2` | 禁用纯白 | 19.2:1 |
| 次文本 | `#a7b5aa` | 元信息 | 9.7:1 |
| 边框 | `#29323a` | 分割线 | 装饰性 |
| 圆角 | 12 / 16 / 24 / 999 | 卡片 24、面板 16、输入 12、胶囊 999 | — |
| 字体 | 显示与正文 PingFang SC / HarmonyOS Sans SC；数字 DIN Alternate / SF Mono | 标题 600–700，数字等宽 | — |
| 纹理 | 极淡经纬网 + 2 条轨道弧光 + 4% 星点噪点 + 玻璃顶边高光 | 只在空白处出现，不压正文 | — |

```css
/* Direction A · Deep-Space Glass（默认皮肤，即 v4 基线） */
:root {
  --he-color-background: #01030a;
  --he-color-panel: #050c12;
  --he-color-surface: #151f24;
  --he-color-border: #29323a;
  --he-color-text: #f4f8f2;
  --he-color-muted: #a7b5aa;
  --he-color-accent: #b8f36b;
  --he-color-on-accent: #061006;
  --he-color-info: #65c7ff;
  --he-color-warning: #ffd166;
  --he-color-caution: #ff9a62;
  --he-color-danger: #ff7b72;
  --he-color-route-marker: #f3c763;
  /* skin 增量 */
  --he-skin-glass: rgba(5, 12, 18, .84);
  --he-skin-glass-stroke: rgba(255, 255, 255, .12);
  --he-skin-glass-blur: 22px;
  --he-skin-orbit: rgba(184, 243, 107, .22);
  --he-skin-grid: rgba(184, 243, 107, .045);
  --he-radius-md: 16px; --he-radius-lg: 24px; --he-radius-pill: 999px;
}
```

### 3.3 关键布局与组件（真实模块）

- **顶部栏（56px）**：左「山野智途」字标 + 小字 `SATOSHI-YAMANO`；右天气胶囊「12° 多云」（11–12px，绿点状态）+ 头像 36px。透明无分割线，压在地球上方渐变遮罩上。
- **3D 地球主视觉区（约占屏高 56%）**：居中 3D 地球（NASA Blue Marble 纹理、轻微大气光晕），球面 3 个绿色路线标记 + 1 条细弧线；右上竖排 3 个玻璃圆形控件（定位 / 图层 / 全屏），直径 36px；左上悬浮搜索胶囊「搜索路线」宽 200px、高 40px，玻璃底。
- **底部玻璃抽屉（圆角 24，上边缘 -20px 叠在球上）**：标题「推荐路线」+ 右侧「全部」；2 条路线行（缩略圆点 + 路线名 + 距离 / 爬升 + 难度芯片），行高 64px；底部 11px muted「数据来源 · 更新 08:00」；主按钮「查看路线」（绿底深字，高 48，圆角 14）。
- **底部导航（68px + 安全区）**：地球（选中，绿）/ 路线 / 行前 / 足垫 / 我的，图标 20px + 11px 标签；选中态为绿色图标 + 8% 绿底胶囊。
- **状态**：按钮默认绿底深字；按下 0.94 缩放 + 绿降 8% 亮度；禁用 `#2a3329` 底 + `#7d8a80` 字（对比 ≥ 3:1 仅用于禁用态）。

### 3.4 文生图 Prompt（A · 1024×1536）

```text
Full-bleed single mobile app UI screen mockup, flat front-facing, no phone frame, no hands, no watermark, high fidelity UI rendering, clear hierarchy, realistic typography, vertical 1024x1536, dark deep-space theme. Background near-black #01030a with a very subtle starfield noise and faint latitude-longitude grid. Top bar: small brand wordmark "山野智途" in off-white #f4f8f2 with a tiny letter-spaced subtitle "SATOSHI-YAMANO", on the right a translucent glass weather pill showing "12° 多云" with a small lime dot, and a 36px round avatar. Center hero: a large glowing 3D Earth globe with realistic NASA Blue Marble texture, thin atmospheric rim light, three glowing lime-green route markers #b8f36b and one thin arc route line connecting two markers; globe sits slightly above center, partially overlapped by a floating glass search pill "搜索路线" at its upper left and three small circular glass icon buttons stacked vertically at its right edge. Bottom: a translucent dark glass bottom sheet with 24px rounded top corners and a fine 1px rgba(255,255,255,0.12) stroke, blurred glass look; sheet title "推荐路线" with a small "全部" link; two compact route rows, each with a green dot, route name "香山" and "麦理浩径" in white, small metrics "12.4 km" and "13.5 km" in monospace, a tiny difficulty chip "中等"; a tiny muted line "数据来源 · 更新 08:00" at 11px; a full-width lime-green #b8f36b primary button with dark text "查看路线". Bottom tab bar with 5 minimal line icons, the first tab highlighted in lime green, labels "地球 路线 行前 足垫 我的" at 11px. Accent colors: lime green #b8f36b, ice blue #65c7ff, route marker amber #f3c763; secondary text #a7b5aa. Typography: clean Chinese sans-serif PingFang SC style, semi-bold headings, monospace numerals, generous spacing, rounded 16-24px cards, subtle inner top highlight on glass. Modern premium outdoor-tech product, restrained, not cyberpunk, no purple gradients, no loud neon glow, all Chinese text crisp and short, no paragraphs of text, no gibberish characters.
```

### 3.5 落地备注

- **实现难度**：★☆☆☆☆（沿用 v4 令牌与组件，只补玻璃 / 轨道装饰层）。
- **`--he-*` 兼容度**：约 **100%**（值基本不变，新增 `--he-skin-*` 4 个材质变量）。
- **适用端**：H5 / Tauri 桌面最佳（支持 `backdrop-filter`）；微信小程序降级为 `rgba(5,12,18,.92)` 实底 + 1px 描边；3D 地球在小程序用静态贴图兜底。
- **风险**：玻璃模糊在低端机耗电，建议 `backdrop-filter` 只用于底部抽屉与搜索胶囊，且提供 `prefers-reduced-transparency` 降级。

---

## 4. 方向 B · 等高线图谱 · 户外杂志（Contour Field Atlas）

### 4.1 概念与适配

- **一句话概念**：把路线详情页做成一页可收藏的山地专题档案——纸本底、等高线、粗体数字、陶土色路标，像印刷品而非 App。
- **适配页面**：**路线详情**（`pages/route-detail`）——也可扩展到路线列表 / 路线档案库。
- **理由**：路线详情信息密度高、偏阅读与决策（距离 / 爬升 / 用时 / 风险 / 退出点），浅色纸本最利于长文与图表阅读； Editorial 版式能把「可靠性、来源、风险」讲得更有分量，与深空首页形成「翻页进入档案」的叙事节奏，且与竞品常见深色地图风明显区隔。

### 4.2 设计令牌

| 角色 | HEX | 说明 | 对比度 |
| --- | --- | --- | --- |
| 背景（纸本） | `#efe7d5` | 暖纸底，带 3% 纸纹 | — |
| 面板（卡片） | `#fbf8ee` | 档案页 / 卡片 | — |
| 抬升面 | `#e7ddc6` | 图表底 / 输入底 | — |
| 主强调（松针绿） | `#1b5e43` | 主操作 / 选中 / 安全 | 6.3:1（对纸底） |
| 主强调底字 | `#fbf8ee` | 绿底白字 | 7.2:1 |
| 次强调（陶土橙） | `#a83e1b` | 路标锚点 / 路线高亮 / 关键刻度 | 5.1:1 |
| 危险 | `#a83226` | 高风险段 / 错误 | 5.4:1 |
| 警示 | `#8a5a0f` | 关注 / 阈值 | 4.8:1 |
| 信息 | `#1d6a8a` | 补给 / 水源 / 提示 | 4.9:1 |
| 正文（墨） | `#14201a` | 墨绿黑，禁纯黑 | 13.6:1 |
| 次文本 | `#5a6a5c` | 说明 / 元信息 | 4.7:1 |
| 边框（细线） | `#c8bda4` | 1px 细线；重点区块可用 `#14201a` 1.5px 粗线 | 装饰 |
| 圆角 | 4 / 8 / 12 / 999（少用） | 硬朗、印刷感；卡片 8px，图片 4px | — |
| 字体 | 标题 Noto Serif SC / Songti SC（600）；正文 PingFang SC；数字 DIN Condensed | 标题衬线 + 正文无衬线 + 压缩数字 | — |
| 纹理 | 等高线（8% 墨绿）、四角坐标刻度、细双线分隔、矩形印章、纸纹噪点 3% | 仅作背景与页眉装饰 | — |

```css
/* Direction B · Contour Field Atlas */
:root {
  --he-color-background: #efe7d5;
  --he-color-panel: #fbf8ee;
  --he-color-surface: #e7ddc6;
  --he-color-border: #c8bda4;
  --he-color-text: #14201a;
  --he-color-muted: #5a6a5c;
  --he-color-accent: #1b5e43;
  --he-color-on-accent: #fbf8ee;
  --he-color-route-marker: #a83e1b;
  --he-color-warning: #8a5a0f;
  --he-color-caution: #a8551f;
  --he-color-danger: #a83226;
  --he-color-info: #1d6a8a;
  /* skin 增量 */
  --he-skin-rule-strong: #14201a;
  --he-skin-contour: rgba(20, 32, 26, .08);
  --he-skin-grain: rgba(20, 32, 26, .035);
  --he-font-display: "Noto Serif SC", "Songti SC", serif;
  --he-font-num: "DIN Condensed", "DIN Alternate", sans-serif;
  --he-radius-sm: 4px; --he-radius-md: 8px; --he-radius-lg: 12px;
}
```

### 4.3 关键布局与组件（真实模块）

- **顶部栏（52px，纸本底、底部 1px 墨线）**：左返回箭头 +「路线档案」小标（11px 字距 0.16em）；右「分享」线框图标；无玻璃、无阴影。
- **标题区**：kicker「河南 · 中风险」陶土橙 11px；主标题「嵩山三皇寨—少林寺穿越」宋体 28px 两行内；副信息「11 条示例档案之一 · 来源见页脚」。
- **数据条（4 列栅格，等分，列间 1px 细线）**：`12.4 km` 距离 / `980 m` 爬升 / `6.5 h` 预计 / `中等` 难度；数字 DIN Condensed 28px，标签 11px。
- **海拔剖面图（高 132px，卡片 8px 圆角、`#fbf8ee` 底）**：折线 + 等高填充（松绿 12%），2 个锚点圆点（陶土橙），横轴起终点小字；右上角「海拔剖面」小标。
- **分段 Tab（下划线式，非胶囊）**：概览 / 地形 / 风险 / 补给；选中项墨色文字 + 2px 墨线。
- **「风险与退出点」卡片**：2 条列表（`陡坡段 · 注意` 用警示色芯片；`3 号退出点 · 1.8 km` 信息色），每行左侧 3px 色条。
- **数据来源行（11px muted）**：`数据来源 · 路线档案库` / `更新时间 2026-12-20`。
- **底部吸底操作条**：左侧次按钮「收藏」描边墨线；右侧主按钮「加入行程」松绿底、纸白字、高 48、圆角 8（不圆润）；底安全区。
- **「避免」**：不要圆润大阴影卡片、不要渐变、不要玻璃；不要手绘插画抢戏；数字不要用衬线。

### 4.4 文生图 Prompt（B · 1024×1536）

```text
Full-bleed single mobile app UI screen mockup, flat front-facing, no phone frame, no hands, no watermark, high fidelity UI rendering, clear hierarchy, realistic typography, vertical 1024x1536, editorial outdoor magazine travel-guide style. Warm paper background #efe7d5 with very subtle paper grain and faint topographic contour lines at 8% opacity; cards in off-white #fbf8ee with hairline #c8bda4 1px borders, small 8px corner radius, almost no shadow, crisp printed look. Top bar: small back arrow, centered small label "路线档案" in letterspaced 11px dark ink, share icon on the right, thin 1px ink divider under the bar. Title block: tiny terracotta kicker "河南 · 中风险" in #a83e1b, large two-line serif Chinese headline "嵩山三皇寨" and "少林寺穿越" in dark ink #14201a, a short line of small muted text below. A four-column stat strip separated by thin vertical hairlines: big condensed numbers "12.4 km", "980 m", "6.5 h", "中等", each with a tiny 11px label, numbers in dark ink. Below: an off-white elevation profile card with a deep pine green #1b5e43 line chart, soft green area fill, two terracotta #a83e1b marker dots, tiny axis labels. Segmented underline tabs "概览 地形 风险 补给" with the first underlined in ink. A risk card titled "风险与退出点" with two list rows, each row has a 3px colored left bar, small chips in ochre #8a5a0f and blue #1d6a8a, short Chinese labels "陡坡段" and "退出点". A tiny muted footnote "数据来源 · 路线档案库" and "更新 2026-12-20". Bottom sticky action bar: outlined secondary button "收藏" on the left, solid pine green #1b5e43 primary button with paper-white text "加入行程" on the right, height 48px, 8px radius. Typography: elegant Chinese serif headings, clean sans-serif body, condensed numerals; warm, literary, National Geographic field-journal feel, strong grid, restrained colors, no glassmorphism, no gradients, no neon, no rounded blobs, all Chinese text crisp and short, no long paragraphs, no gibberish characters.
```

### 4.5 落地备注

- **实现难度**：★★☆☆☆（布局常规，难点在宋体加载与等高线 SVG/背景）。
- **`--he-*` 兼容度**：约 **65%**（语义层可映射；需重算浅底对比度、`on-accent` 反相、圆角与阴影令牌全面替换；`--he-color-*` 值全换）。
- **适用端**：H5 / Tauri 桌面（阅读型版式最佳）；微信小程序需内嵌楷/宋字体或降级为系统 serif（成本 +1）；长列表虚拟滚动与图表在小程序可控。
- **风险**：宋体在小屏长文需 ≥ 18px 才清晰；小字号元信息一律无衬线。等高线纹理以 SVG DataURI 实现，避免大图。

---

## 5. 方向 C · 硬核遥测 · 数据 HUD（Telemetry HUD）

### 5.1 概念与适配

- **一句话概念**：把足垫数据当航天遥测来读——黑底、磷光青、等宽数字、刻度尺与括号角标，每个读数都有量程与采样状态。
- **适配页面**：**足垫步态数据仪表盘**（`pages/insole`）——仅用于数据模块，不做全站主题。
- **理由**：步态指标（左右平衡、步频、触地时间、冲击、疲劳趋势）是典型「高频、多列、要横向对比」的遥测型数据，HUD 语法（等宽、刻度、分栏、状态灯）能天然组织这些数值；深色低亮底降低户外强光外的夜间眩光，也与首页深空形成「同一宇宙、更硬核的仪表层」的产品叙事。注意：必须加「参考数据 · 非医疗」芯片，避免医疗监测仪既视感。

### 5.2 设计令牌

| 角色 | HEX | 说明 | 对比度 |
| --- | --- | --- | --- |
| 背景 | `#03080a` | 墨黑带青，禁纯黑 | — |
| 面板 | `#071215` | 仪表盘面板 | — |
| 抬升面 | `#0c1c20` | 数值格 / 波形底 | — |
| 主强调（磷光青） | `#57f2d0` | 当前读数 / 选中 / 主操作 | 14.4:1 |
| 主强调底字 | `#03110e` | 青底深字 | 13.8:1 |
| 次强调（信号琥珀） | `#ffb454` | 左右对比 / 次读数 / 阈值线 | 11.4:1 |
| 警示 | `#ffd24a` | 关注区间 | 14.0:1 |
| 危险 | `#ff6a5e` | 超阈值 / 错误 | 7.2:1 |
| 信息 | `#58b6ff` | 设备 / 提示 | 9.2:1 |
| 正文 | `#e6fbf5` | 冷白 | 18.7:1 |
| 次文本 | `#7e9c97` | 单位 / 标签 / 来源 | 6.8:1 |
| 边框 | `#1b3236` | 1px 细线；强线 `rgba(87,242,208,.28)` | 装饰 |
| 网格 | `rgba(87,242,208,.10)` | 24px 小格 + 96px 大格 | 装饰 |
| 圆角 | 4 / 6 / 8 / 999（仅状态胶囊） | 近乎直角，硬朗仪表 | — |
| 字体 | 标签与数字 SF Mono / JetBrains Mono + DIN；中文 PingFang SC 500 | 标签全大写 / 字距 0.12em | — |
| 纹理 | 扫描线（3%）、角括号、刻度尺、十字准星、分段条形表、微弱径向暗角 | 提供「读数量程感」 | — |

```css
/* Direction C · Telemetry HUD */
:root {
  --he-color-background: #03080a;
  --he-color-panel: #071215;
  --he-color-surface: #0c1c20;
  --he-color-border: #1b3236;
  --he-color-text: #e6fbf5;
  --he-color-muted: #7e9c97;
  --he-color-accent: #57f2d0;
  --he-color-on-accent: #03110e;
  --he-color-route-marker: #ffb454;
  --he-color-warning: #ffd24a;
  --he-color-caution: #ff9457;
  --he-color-danger: #ff6a5e;
  --he-color-info: #58b6ff;
  /* skin 增量 */
  --he-skin-grid: rgba(87, 242, 208, .10);
  --he-skin-grid-line: rgba(87, 242, 208, .28);
  --he-skin-scanline: rgba(255, 255, 255, .03);
  --he-font-label: "SF Mono", "JetBrains Mono", ui-monospace, monospace;
  --he-radius-sm: 4px; --he-radius-md: 6px; --he-radius-lg: 8px;
}
```

### 5.3 关键布局与组件（真实模块）

- **状态条（44px，等宽 11px）**：左绿点 +「足垫已连接」+ `50 Hz`；右 `电量 78%` + 时间；底 1px 细线。
- **页面标题行**：左「今日步态」22px；右胶囊「演示数据」11px（muted 底、细描边，不抢戏）。
- **主读数卡（左右平衡）**：一条 180° 弧形量表，左半琥珀 / 右半磷光青，中心大字 `52 / 48`（等宽 32px）+ 下方 `左右平衡`；量表外圈刻度 12 段；右上角「对称 94%」小读数；卡片四角 6px 括号角标。
- **波形面板（高 96px）**：步态周期波形（青线 1.5px、8% 青色填充），底部 x 轴时间刻度 `0s / 1s / 2s`；右上小标 `步态周期`；波形下方一行「步频 112 spm · 触地 248 ms」。
- **四宫格指标（2×2，等宽数字 22px）**：`冲击 1.8 g` / `步频 112` / `触地 248 ms` / `对称 94%`；每格：11px 英文/中文标签在上、数字在下、右上角小状态点（青 / 琥珀 / 红）；格间 1px 细线，无圆角无阴影。
- **疲劳趋势条**：一行小标题「疲劳趋势」+ 迷你折线（右端 `+18%` 琥珀）+ 三段分段条（低 / 中 / 高）。
- **脚注行（11px muted）**：`演示数据 · 更新 08:12` + 芯片「参考数据 · 非医疗」（青 8% 底 + 青 30% 描边）；不出现诊断 / 治疗字样。
- **底部操作条**：主按钮「开始记录」（磷光青底深字，高 48，圆角 6）+ 次按钮「导出」（描边）；左侧 3 个图标：设备 / 校准 / 历史。
- **「避免」**：圆角大卡片、玻璃模糊、霓虹外发光、游戏化进度条、医疗波形（ECG）暗示；不画体温 / 血氧 / 心率类红蓝医疗仪表盘。

### 5.4 文生图 Prompt（C · 1024×1536）

```text
Full-bleed single mobile app UI screen mockup, flat front-facing, no phone frame, no hands, no watermark, high fidelity UI rendering, clear hierarchy, realistic typography, vertical 1024x1536, hardcore telemetry HUD dashboard style for a hiking insole data screen. Near-black teal background #03080a with a faint 24px grid at rgba(87,242,208,0.10), subtle scanlines, thin 1px hairlines #1b3236, sharp 6px corner radius panels #071215 with bracket corner marks, no shadows, no glass, no gradients. Top status strip in 11px monospace: a small mint dot with "足垫已连接", "50 Hz", and on the right "电量 78%" and "08:12". Page title row: "今日步态" in light mint #e6fbf5, with a small outlined chip "演示数据". Hero panel: a 180-degree segmented arc gauge, left half amber #ffb454, right half phosphor mint #57f2d0, with large monospace digits "52 / 48" in the center and a small label "左右平衡" below, a tiny readout "对称 94%" at the corner. Below: a waveform panel with a thin mint line on dark surface #0c1c20, subtle mint area fill, tiny time ticks "0s 1s 2s", label "步态周期". Then a 2x2 grid of metric cells separated by hairline dividers, each with an 11px uppercase label and a large monospace number: "冲击 1.8 g", "步频 112", "触地 248 ms", "对称 94%", small status dots in mint, amber and red. A small sparkline row labeled "疲劳趋势" with "+18%" in amber. Tiny muted footnote "演示数据 · 更新 08:12" and a small chip "参考数据 · 非医疗". Bottom bar: a full-width solid phosphor mint #57f2d0 primary button with dark text "开始记录", an outlined secondary button "导出", plus three small line icons. Typography: monospace numerals and labels, clean Chinese sans-serif for names, technical, dense, precise, restrained; no medical device look, no heart-rate or ECG imagery, no neon bloom, all Chinese text crisp and short, no paragraphs, no gibberish characters.
```

### 5.5 落地备注

- **实现难度**：★★★☆☆（弧形量表 / 波形需 Canvas 或 SVG；分段刻度需自绘；但无复杂动效）。
- **`--he-*` 兼容度**：约 **55%–60%**（语义令牌名可复用，值全部替换；圆角、阴影、字体令牌需新增 mono/label 变量；卡片组件几乎要单独一套 `data-*` 皮肤）。
- **适用端**：H5 / Tauri 桌面最佳；小程序 SVG 弧形与波形可用 Canvas 2D 实现，性能可控；需避免 `filter: blur`。
- **风险**：信息密度高，小屏需折叠为「1 主读数 + 2×2 指标 + 波形」；必须做「非医疗」合规文案；勿使用红色心电波形。

---

## 6. 方向 D · 晨曦日光 · 极简浅色（Alpine Dawn Daylight）

### 6.1 概念与适配

- **一句话概念**：出发前的清晨——雾白底、松绿主色、一点朝霞橘，信息少而准，像一份让人安心的出行便签。
- **适配页面**：**行前计划 + 装备清单**（`pages/gear` / `pages/plan`）。
- **理由**：行前准备是低唤醒、清单式的任务流，需要轻松、清晰、低认知负荷的界面；浅色白卡 + 大留白 + 单一主色能显著降低「装备焦虑」。与 B 的纸本杂志感区隔：D 是冷调雾白、无衬线、柔和圆角与柔光阴影，属于「日常工具」而非「阅读档案」，更适合作为日间默认浅色皮肤候选。

### 6.2 设计令牌

| 角色 | HEX | 说明 | 对比度 |
| --- | --- | --- | --- |
| 背景（雾白） | `#f6f9f2` | 顶部叠晨曦渐变 `#fff2e2 → transparent`（仅页眉 220px） | — |
| 面板（卡片） | `#ffffff` | 白卡 + 柔光阴影 | — |
| 抬升面 | `#ecf3ea` | 输入底 / 分组底 | — |
| 主强调（松绿） | `#12745a` | 主操作 / 选中 / 完成 | 5.7:1（对白） |
| 主强调底字 | `#ffffff` | 绿底白字 | 5.7:1 |
| 主强调浅底 | `#d6efe3` | 选中行 / 进度底 | — |
| 次强调（朝霞橘） | `#e8794a`（装饰）/ `#b5522a`（可读文字） | 日出 / 强调标签 | 2.9（仅装饰）/ 5.0:1 |
| 警示 | `#a06a0c` | 关注 / 缺失提醒 | 4.6:1 |
| 危险 | `#c0392b` | 错误 / 移除 | 5.4:1 |
| 信息 | `#1d6c99` | 天气 / 数据来源 | 5.7:1 |
| 正文 | `#14231d` | 深墨绿 | 15.3:1 |
| 次文本 | `#5f7268` | 说明 | 4.8:1 |
| 边框 | `#dbe6da` | 1px 细线；选中 1.5px 松绿 | 装饰 |
| 圆角 | 14 / 20 / 28 / 999 | 卡片 20、大面板 28、芯片 999 | — |
| 阴影 | `0 12px 30px rgba(18,70,50,.08)` / 小 `0 4px 12px rgba(18,70,50,.06)` | 柔光弥散，无硬边 | — |
| 字体 | PingFang SC，正文 400/500，标题 600；数字 Avenir Next / DIN | 轻量字重、大行高 1.6 | — |
| 纹理 | 顶部晨曦渐变、极淡 2% 点阵、单条极细等高线页眉装饰、无玻璃 | 大面积留白为主 | — |

```css
/* Direction D · Alpine Dawn Daylight */
:root {
  --he-color-background: #f6f9f2;
  --he-color-panel: #ffffff;
  --he-color-surface: #ecf3ea;
  --he-color-border: #dbe6da;
  --he-color-text: #14231d;
  --he-color-muted: #5f7268;
  --he-color-accent: #12745a;
  --he-color-on-accent: #ffffff;
  --he-color-accent-soft: #d6efe3;
  --he-color-route-marker: #e8794a;
  --he-color-warning: #a06a0c;
  --he-color-caution: #b5522a;
  --he-color-danger: #c0392b;
  --he-color-info: #1d6c99;
  /* skin 增量 */
  --he-skin-dawn: linear-gradient(180deg, #fff2e2 0%, rgba(246, 249, 242, 0) 100%);
  --he-skin-shadow: 0 12px 30px rgba(18, 70, 50, .08);
  --he-skin-shadow-sm: 0 4px 12px rgba(18, 70, 50, .06);
  --he-skin-dots: radial-gradient(rgba(18, 70, 50, .05) 1px, transparent 1px) 0 0 / 22px 22px;
  --he-font-display: "PingFang SC", "HarmonyOS Sans SC", sans-serif;
  --he-radius-md: 20px; --he-radius-lg: 28px; --he-radius-pill: 999px;
}
```

### 6.3 关键布局与组件（真实模块）

- **顶部栏（64px，透明叠在晨曦渐变上）**：左两行——「行前计划」22px + 「12月22日 · 周一」12px muted；右头像 36px。
- **行程摘要卡（白卡 20px 圆角，内边距 16）**：左「嵩山 · 三皇寨」16px + 副行「周六 06:30 出发 · 3 人」13px；右侧环形进度 `78%`（松绿环 + 中心数字），下方小字「准备度」。
- **天气 / 环境条（浅底 `#ecf3ea`，高 44，圆角 14）**：`12° 多云` + `风力 3 级` + 右侧小字 `Open-Meteo · 08:00`。
- **装备清单区**：标题「装备清单」18px + 右侧「+ 添加」文字按钮；分段 Tab「必需 8 / 建议 5」（胶囊式浅底，选中白卡）；列表项：左侧 22px 圆角复选框（未选 1.5px 灰描边 / 已选松绿底白勾），中间「登山杖」14px + 副文「路线建议 · 2 支」11px，右侧「必备」小芯片；已完成项文字置灰 + 删除线（仅 1 项做示例）。
- **提示卡（朝霞浅底 `#fff3e8`，左 3px 橘条）**：`清单基于路线与天气生成，可调整` 12px；底部 11px `数据来源 · 路线档案库 + 天气`。
- **底部 CTA**：「出发前确认」松绿底白字，高 48、圆角 14；上方一行 11px muted「已准备 5 / 8 项」。
- **「避免」**：深色玻璃、重描边、霓虹强调、过多颜色芯片；避免让白卡与白底贴死（必须靠阴影 + 浅描边区分）；不要用高饱和绿大面积铺色。

### 6.4 文生图 Prompt（D · 1024×1536）

```text
Full-bleed single mobile app UI screen mockup, flat front-facing, no phone frame, no hands, no watermark, high fidelity UI rendering, clear hierarchy, realistic typography, vertical 1024x1536, clean airy daylight minimalist style for a hiking pre-trip planning screen. Soft mist-white background #f6f9f2 with a gentle dawn peach gradient at the very top and a barely visible 2% dot grid; white cards #ffffff with 20px rounded corners, hairline #dbe6da borders and soft diffuse shadows. Top bar: title "行前计划" in deep ink-green #14231d with a small muted date "12月22日 · 周一", round avatar on the right. A white trip summary card: text "嵩山 · 三皇寨" and small line "周六 06:30 出发 · 3 人", on the right a circular progress ring in pine green #12745a showing "78%" with label "准备度". Below a pale green strip #ecf3ea with weather "12° 多云", "风力 3 级" and small muted source "Open-Meteo · 08:00". Section header "装备清单" with a small green text button "+ 添加"; pill segmented tabs "必需 8" and "建议 5". A checklist of five rows on white cards: rounded checkbox squares (one checked with pine green #12745a fill and white check, others thin outline), labels "登山杖", "头灯", "2L 水", "冲锋衣", "急救包", each with a tiny 11px secondary note and a small mint chip "必备". One soft peach tip strip with a 3px orange #e8794a left bar and small text "清单基于路线与天气生成，可调整"; tiny muted footnote "数据来源 · 路线档案库 + 天气". Bottom: small line "已准备 5 / 8 项" above a full-width pine green primary button with white text "出发前确认", 48px height, 14px radius. Typography: clean Chinese sans-serif PingFang SC, medium weights, generous line-height, subtle letter-spacing; colors limited to white, mist green, pine green, one peach accent; calm, trustworthy, low-pressure; no dark glass, no neon, no heavy outlines, no clutter, all Chinese text crisp and short, no paragraphs, no gibberish characters.
```

### 6.5 落地备注

- **实现难度**：★★☆☆☆（标准浅色卡片体系 + 进度环；无特殊材质）。
- **`--he-*` 兼容度**：约 **70%**（同名覆盖，需反相 `on-accent`、阴影/圆角/浅底令牌；深色 token 如 `--he-color-info` 值需换成深色可读值；玻璃变量降级为无）。
- **适用端**：三端通吃（H5 / 小程序 / 桌面），无 `backdrop-filter`、无重滤镜，性能最佳。
- **风险**：浅色下 4.5:1 对比需逐项复核（尤其橘色仅作装饰，不用于正文）；户外强光可读性好，但夜间略亮，可与 E 组成「日 / 夜」双模式。

---

## 7. 方向 E · 琥珀夜行 · 头灯模式（Amber Night Trek）

### 7.1 概念与适配

- **一句话概念**：夜里只剩暖琥珀——炭褐底、单一琥珀主色、无蓝光、大按钮，像一盏头灯照亮的那一小圈。
- **适配页面**：**夜行模式（行程进行中）**（`pages/trips` 夜间态 / 独立 night 模式）——自有发挥项。
- **理由**：夜间徒步是户外场景刚需：要护夜视、要低眩光、要戴手套也能点中、要一眼看到「下一个路标 / 剩余距离 / 退出点 / 报平安」。全屏去蓝、单色暖琥珀是功能性的视觉选择（不是滤镜），与 A 深空绿、C 磷光青在色相与使用场景上都明显区隔；同时把「安全动作（报平安 / 分享位置）」做成最大视觉权重，强化产品可信赖感。

### 7.2 设计令牌

| 角色 | HEX | 说明 | 对比度 |
| --- | --- | --- | --- |
| 背景（炭褐） | `#0e0a06` | 暖黑，带径向暖暗角，禁纯黑 | — |
| 面板 | `#17110a` | 夜行卡 / 底部面板 | — |
| 抬升面 | `#221810` | 按钮底 / 输入底 | — |
| 主强调（琥珀） | `#ffb347` | 主操作 / 当前路标 / 选中 | 11.1:1 |
| 主强调底字 | `#1a1005` | 琥珀底深字 | 10.5:1 |
| 次强调（余烬橙） | `#ff7a33` | 次级强调 / 光晕 | 装饰（≤14% 透明） |
| 警示 | `#ffd27a` | 提醒 / 低电量 | ≈12:1 |
| 危险 | `#ff5a4d` | SOS / 危险段 | 6.4:1 |
| 信息（暖沙） | `#d9a86c` | 离线 / 设备状态 | ≈8.5:1 |
| 正文 | `#f7ead6` | 暖白 | 16.6:1 |
| 次文本 | `#b39c80` | 说明 / 来源 | 7.5:1 |
| 边框 | `#3a2c1c` | 1px 细线；强线 `rgba(255,179,71,.24)` | 装饰 |
| 光晕 | `radial-gradient(60% 40% at 50% 12%, rgba(255,179,71,.16), transparent 70%)` | 头灯 / 暖光效 | — |
| 圆角 | 14 / 18 / 28 / 999 | 大圆角 + 大触控目标（≥ 48px） | — |
| 字体 | PingFang SC 500/600；数字 DIN Alternate / monospace；字号整体 +2px（正文 16） | 低光更易读 | — |
| 纹理 | 暖暗角、4% 颗粒、极淡等高线、头灯同心光晕（≤8%）、无冷色 | 无蓝色像素 | — |

```css
/* Direction E · Amber Night Trek */
:root {
  --he-color-background: #0e0a06;
  --he-color-panel: #17110a;
  --he-color-surface: #221810;
  --he-color-border: #3a2c1c;
  --he-color-text: #f7ead6;
  --he-color-muted: #b39c80;
  --he-color-accent: #ffb347;
  --he-color-on-accent: #1a1005;
  --he-color-route-marker: #ffb347;
  --he-color-warning: #ffd27a;
  --he-color-caution: #ff7a33;
  --he-color-danger: #ff5a4d;
  --he-color-info: #d9a86c;
  /* skin 增量 */
  --he-skin-lamp: radial-gradient(60% 40% at 50% 12%, rgba(255, 179, 71, .16), transparent 70%);
  --he-skin-grain: rgba(255, 179, 71, .035);
  --he-skin-contour: rgba(255, 179, 71, .07);
  --he-font-body: 16px;
  --he-radius-md: 18px; --he-radius-lg: 28px; --he-radius-pill: 999px;
}
```

### 7.3 关键布局与组件（真实模块）

- **顶部栏（56px）**：左月牙图标 +「夜行模式」；右侧时间 `21:40` + 电量胶囊 `80%`（暖沙文字 + 琥珀小电池）；无其他入口。
- **主状态区（高约 240px，叠在暖光晕上）**：小标「下一个路标 · 3 号」11px 暖沙；主数字 `1.2 km` 44px 琥珀等宽；副行 `预计 24 分 · 海拔 1120 m`；下方一条 6 个刻度点的路线进度线，当前点琥珀实心 + 外圈光晕，剩余点为描边圆点。
- **方位条（高 56px，卡片 18px 圆角）**：横向刻度尺（每 15° 一短刻度）+ 中央琥珀指针 + 读数 `方位 312°`；右侧小标「离线地图已缓存」。
- **双列信息卡（2 列，各 18px 圆角）**：`退出点 1.8 km`（暖沙）/ `海拔 1120 m`（琥珀）；每格上标签 11px、下数字 22px。
- **提醒卡（琥珀 8% 底 + 24% 描边）**：`结伴同行` + `头灯电量 80%` 两行，左侧 3px 琥珀条。
- **底部操作区（拇指区）**：主按钮「报平安」琥珀底深字、高 56、圆角 999（全宽）；下方并排两个次按钮「分享位置」（描边）与「SOS」（危险红描边 + 红字，仅描边不填色，防误触需长按）；最底一行 11px muted「离线可用 · 定位 08:12」。
- **状态**：按下整体降亮 10% 且不缩放（防误触）；危险按钮长按 1.2s 才激活（文案「长按 SOS」11px）。
- **「避免」**：任何蓝色 / 青色 / 白色高亮；大面积纯红；过多卡片；小触控目标；冷色渐变；不要做成「手电筒 App」。

### 7.4 文生图 Prompt（E · 1024×1536）

```text
Full-bleed single mobile app UI screen mockup, flat front-facing, no phone frame, no hands, no watermark, high fidelity UI rendering, clear hierarchy, realistic typography, vertical 1024x1536, warm amber night-mode theme for a night hiking in-progress screen. Warm charcoal-brown background #0e0a06 with a soft radial amber lamp glow near the top, subtle film grain and extremely faint warm contour lines, no blue or cyan anywhere. Top bar: small crescent moon icon with "夜行模式" in warm off-white #f7ead6, on the right the time "21:40" and a small battery pill "80%" in sand #d9a86c. Main status block: small label "下一个路标 · 3 号", huge amber monospace number "1.2 km" in #ffb347, subline "预计 24 分 · 海拔 1120 m", below it a horizontal route progress line with six dots, the current dot filled amber with a faint halo, remaining dots outlined. Below: a rounded 18px card with a horizontal compass tick strip, center amber pointer, readout "方位 312°" and small muted text "离线地图已缓存". Two side-by-side rounded info cards: "退出点 1.8 km" and "海拔 1120 m" with 11px labels and 22px numbers. A subtle amber-tinted reminder card with a 3px amber left bar and two short lines "结伴同行" and "头灯电量 80%". Bottom thumb zone: a full-width pill primary button in amber #ffb347 with dark text "报平安" at 56px height; below it two side-by-side secondary buttons, an outlined "分享位置" and a red-outlined "长按 SOS" in danger red #ff5a4d; a tiny muted footnote "离线可用 · 定位 08:12". Typography: clean Chinese sans-serif, bold numbers in monospace, larger comfortable sizes, big touch targets, 18-28px rounded panels, warm and calm; monochrome amber palette only, no green, no cyan, no neon, no medical look, all Chinese text crisp and short, no paragraphs, no gibberish characters.
```

### 7.5 落地备注

- **实现难度**：★★☆☆☆（实底 + 渐变光晕，无模糊；主状态与刻度条为纯 CSS/SVG）。
- **`--he-*` 兼容度**：约 **65%**（语义同名覆盖；需把强调色整体暖化、禁用 info 蓝、字号 +2、圆角与触控尺寸放大；`--he-color-danger` 保留但降低使用面积）。
- **适用端**：三端均可（无 blur、无重滤镜）；小程序可复用；桌面端可作行程页夜间主题。
- **风险**：全暖色下「危险红 vs 琥珀」色盲辨识弱，SOS 需靠形状 + 长按 + 文案三重编码；暖暗角在 OLED 屏对比更佳，LCD 需提高文字亮度 5%。

---

## 8. 横向对比 · 选型与令牌兼容策略

### 8.1 对比表

| 维度 | A 深空玻璃 | B 等高线图谱 | C 遥测 HUD | D 晨曦日光 | E 琥珀夜行 |
| --- | --- | --- | --- | --- | --- |
| 明暗 | 深色 | 浅色（暖纸） | 深色 | 浅色（冷雾） | 深色（暖黑） |
| 主色 | 荧光绿 `#b8f36b` | 松针绿 `#1b5e43` | 磷光青 `#57f2d0` | 松绿 `#12745a` | 琥珀 `#ffb347` |
| 字体气质 | 无衬线 + 等宽数字 | 宋体标题 + 压缩数字 | 全等宽 + 大写标签 | 无衬线轻量 | 无衬线加粗 + 等宽 |
| 圆角 | 16–24 | 4–12 | 4–8 | 20–28 | 18–28 |
| 材质 | 玻璃模糊 + 轨道光 | 纸纹 + 等高线 | 网格 + 扫描线 | 柔光阴影 + 晨雾 | 暖暗角 + 光晕 |
| 信息密度 | 低（视觉为主） | 中（阅读为主） | 高（数据为主） | 低-中（清单为主） | 低（安全为主） |
| 实现难度 | ★☆☆☆☆ | ★★☆☆☆ | ★★★☆☆ | ★★☆☆☆ | ★★☆☆☆ |
| `--he-*` 兼容 | 100% | ~65% | ~55–60% | ~70% | ~65% |
| 适合端 | H5 / 桌面（小程序降级） | H5 / 桌面（小程序需字体兜底） | H5 / 桌面（小程序 Canvas） | 三端 | 三端 |
| 使用范围 | 首页 / 全站基准 | 路线详情 / 档案库 | 仅足垫数据模块 | 日间模式 / 行前 / 装备 | 夜行模式 / 行程夜间 |

### 8.2 不是「五选一」，而是「一主三用一特」

- **主皮肤**：A（深空玻璃）= 品牌基准，首页与全局默认；不换壳，只做 v4 深化（增加轨道光、玻璃抽屉）。
- **模块级皮肤**：B 只用于「路线详情 / 路线档案库」，C 只用于「足垫数据模块」，E 只用于「夜行模式 / 行程夜间态」；D 作为「日间模式」候选，可覆盖首页外的行前、装备、账号等浅色页面。
- **落地优先级**：A（已有基础）→ D（浅色刚需、三端稳）→ E（安全场景、差异点强）→ B（品牌质感）→ C（模块专用，工作量大）。
- **禁止**：不要把 5 种风格做成全局可切换主题，用户会失去空间记忆；只允许「功能场景绑定 + 日夜模式」。

### 8.3 令牌兼容策略（不破坏 v4）

1. **语义名不改**：`--he-color-background/panel/surface/border/text/muted/accent/on-accent/warning/caution/danger/info/route-marker` 全部保留，方向 B–E 只覆盖值。
2. **新增皮肤层用 `--he-skin-*`**：`--he-skin-glass`、`--he-skin-grid`、`--he-skin-contour`、`--he-skin-shadow`、`--he-skin-lamp` 等，避免与核心令牌混淆。
3. **派生变量同步**：每个方向必须提供 `--he-color-accent-rgb` 等 RGB 三元组，供 8%–14% 透明底/描边使用；`on-accent` 按主色亮度重新计算并复核 ≥ 4.5:1。
4. **组件不写死颜色**：按钮 / 卡片 / 芯片 / Tab 只引用语义令牌；圆角引用 `--he-radius-*`；字体引用 `--he-font-display/body/mono`，确保同一组件可被 5 个皮肤驱动。
5. **降级规则**：无 `backdrop-filter` 环境（小程序、低端机）将所有玻璃面板替换为 `rgba(panel, .92)` 实底 + 1px 描边；无自定义字体环境（小程序）用系统字体并补偿字距。

---

## 9. 文生图操作与验收

### 9.1 生成建议

- **尺寸**：1024×1536（2:3 竖屏）。若模型只支持固定比例，选最接近的竖屏档，不要 16:9。
- **出图数量**：每方向 2–3 张，重点看三件事：①中文短标签是否可读无乱码；②主视觉（地球 / 图表 / 量表）是否合理；③层级是否一眼看懂。
- **负面提示词（通用，可附在每段 prompt 后）**：
  `no hands, no fingers, no phone frame, no device bezel, no watermark, no logo watermark, no photorealistic room background, no lorem ipsum, no long paragraphs, no garbled Chinese characters, no extra screens, no sticky notes, no purple-blue AI gradient, no medical ECG or diagnosis text`
- **迭代手法**：先删多余文字而非改颜色；若模型把中文画乱，减少标签数量、增大字号描述（如 `large 22px label`）；若地球画崩，改为 `a glowing sphere with realistic Earth Blue Marble texture, simplified continents`。

### 9.2 概念图验收清单（5 条硬标准）

1. 画面是**单屏满 bleed**，无手机外壳、无手、无水印、无多屏拼贴。
2. 中文标签 ≤ 8 字、字形正确可读；无长段落、无乱码。
3. 主色 / 次色 / 风险色不超过 3 个高频色；正文对比高，层级明确（主视觉 > 主数据 > 次信息）。
4. 能看到**产品真实模块**：地球与路线标记 / 路线数据与风险 / 步态指标与「非医疗」/**装备清单与来源** / 夜行路标与报平安。
5. 不出现医疗诊断词、不出现伪造实时数据感（保留「演示数据 / 来源 / 更新时间」小字可见或可推断位置）。

### 9.3 文件与产物约定

- 本文档：`00-产品与架构设计/docs/ui-concepts/visual-directions-multi-style.md`
- 建议产物命名（放 `ui-concepts/renders/`）：
  `A-深空玻璃-首页地球-1024x1536.png`、`B-等高线图谱-路线详情-1024x1536.png`、`C-硬核遥测-步态仪表盘-1024x1536.png`、`D-晨曦日光-行前清单-1024x1536.png`、`E-琥珀夜行-夜行模式-1024x1536.png`

---

## 10. 与体验 / 前端对齐的接口约定

- **给体验（UX）**：五个方向的页面骨架与信息优先级一致；若后续定稿某一个方向，只需产出该方向的「组件状态规范（默认 / 悬停 / 按下 / 禁用 / 错误）」，其余四方向保留为模块皮肤；所有数据卡必须预留「来源行」与「不确定芯片」两个槽位。
- **给前端**：实现顺序建议 `tokens → 主题作用域 class/data-skin → 组件`；所有颜色经 CSS 变量，不在组件内写 hex；新增皮肤作用于 `[data-skin="atlas|hud|dawn|night"]`，默认无属性即 A。首次落地只需做 A + D 两套即可覆盖 90% 页面，B / C / E 按模块渐进接入。
- **红线校验点**：足垫页文案白名单（步态 / 左右平衡 / 步频 / 触地 / 冲击 / 疲劳趋势 / 参考数据 · 非医疗），黑名单（诊断 / 治疗 / 康复 / 保命 / 疾病预测 / 医疗级）；所有推荐卡展示来源与更新时间。

---

*文档结束 · 五方向均为概念探索，最终以团队选型与用户确认为准。*

---

## 11. 概念图生成结果（2026-12-22）

5 张图已用文生图生成并逐张目检（1024×1536，PNG，位于 `renders/`）；总览页见 `gallery.html`。

| 方向 | 最终文件 | 目检结论 |
|---|---|---|
| A 深空玻璃 | `renders/A-深空玻璃-首页地球.png` | 地球主视觉 / 玻璃 Sheet / 底栏 5 项完整可读 |
| B 等高线档案 | `renders/B-等高线档案-路线详情.png` | 乱码已修复；数据条、海拔剖面、风险退出点文案全部正确 |
| C 硬核遥测 | `renders/C-硬核遥测-足垫步态.png` | 一次通过；含「基准非医疗」小字，文字全对 |
| D 晨曦日光 | `renders/D-晨曦日光-行前计划装备.png` | 一次通过；准备度环、天气来源、装备清单文案全对 |
| E 琥珀夜行 | `renders/E-琥珀夜行-夜行模式.png` | 第 3 版通过；海拔卡已修正为「1120 m」 |

- 未采用草稿（首次 A / B、E 的 v1/v2）移至 `renders/_drafts/` 备查。
- 生图经验：中文短标签（2–6 字）需在 prompt 中逐项给出并声明「每个标签只出现一次」；单位类内容（如海拔 m 与 km）要在 prompt 中显式强调不可替换；底栏右下角需在 prompt 中预留空白以避免水印遮挡文字。
