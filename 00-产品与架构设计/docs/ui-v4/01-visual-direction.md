# 山野智途 v4 视觉方向规范 · 01-visual-direction

<!--
  概述（职责说明）：
  本文档是「山野智途」v4 前端视觉重构的唯一视觉规范来源，方向为「深空徒步 · 野外仪表盘」
  （Deep-Space Trailhead）。职责：把 v4 升级提示词第 3 节色板、3.1 美学 A01–A12、3.3 组件库
  L01–L10 与第 4 节反向 N01–N60 转译为工程师可直接复制落地的设计令牌、wot-design-uni 深色
  主题映射、首页 HUD 舞台几何、8 页逐页规格、组件状态矩阵与 ui/ 薄封装清单。
  适用：01-客户端多端/pc-web/（uni-app 3 + Vue 3.4 + TS + Vite 5，H5/桌面 Tauri/App/微信小程序）。
  本轮不接后端、用本地演示数据；软件版本保持 v0.0.3。本文档只定义视觉，不改任何代码文件；
  交互行为以 Phase 2 体验规范为准，两者冲突时以 v4 提示词原文裁决。
  依据核实：wot-design-uni 变量键名已对照官方仓库源码
  （components/common/abstracts/variable.scss、_function.scss、useConfigProvider.ts、
  wd-config-provider/wd-popup/wd-segmented/wd-button 的 index.scss）逐一确认，非凭空编写。
-->

> 版本：v4 视觉规范 1.0 ｜ 软件版本 `v0.0.3`（测试版）不变 ｜ 上游依据：`docs/前端界面升级提示词-v4.md`
> 下游消费：Phase 2 体验规范、Phase 3a–3d 前端实现、步骤 3.5 美学审计。

---

## 0. 设计原则（5 条，全站裁决依据）

1. **地球是唯一主角**：首页满幅深空舞台，地球居中发光，一切 HUD 靠边悬浮、不压球心；其余 7 页每屏只有 1 个视觉焦点 + 1 个强调绿实心主 CTA（A02/N40）。
2. **强调色是信号不是涂料**：`#b8f36b` 只出现在主操作、焦点环、选中态、关键数值与「稳妥/健康」语义；禁止铺大背景、禁止渐变文字（N01/N04/N40）。
3. **语义色全站唯一**：绿=稳妥/健康/平衡，黄=关注/路标，橙=挑战，红=危险/超阈值，蓝=信息/保底/右侧。任何状态必须「颜色+文字+图形」三重编码（A07/N45/N46）。
4. **数字用等宽、正文用令牌**：坐标/海拔/时间/版本/分数一律等宽数字栈 + `tabular-nums`；字号只允许 9 档阶梯，间距只允许 4px 基准刻度，圆角只允许 12/16/24（+999 胶囊、10 小控件），杜绝临时 hex 与魔法数字（A05/N42/N49）。
5. **装饰有预算、动效有上限**：每视口最多 1 大辉光（地球）+ 1 弱装饰层（等高线/星空），装饰 `pointer-events:none`；动效 150–250ms ease-out，入场阶梯 ≤400ms，`prefers-reduced-motion` 全关（A04/N07/N43）。

**避免什么（全局）**：默认蓝 `#4D80F0`、紫粉渐变、emoji 图标、外链图片/字体、直角裸卡、三层嵌套卡、霓虹外发光、扫描线压正文、<12px 正文、纯白大面积文字、无限自转/呼吸动画、页面级「加载中…」纯文字。

---

## 1. 设计令牌总表（可直接复制进 `src/styles/index.css`）

沿用现有 `--he-*` 命名。现有令牌全部保留语义，下表为 **v4 完整目标态**：`[沿用]` 值不变，`[改]` 需从旧值迁移，`[新增]` 为 v4 补齐。工程师把整块替换/合并进 `page, :root { … }`。

### 1.1 色板（9 核心色 + 语义角色 + 派生）

| 令牌 | 值 | 角色 | 对比度（对 `#050c12`，实测近似） |
| --- | --- | --- | --- |
| `--he-color-background` / `--he-bg` `[沿用]` | `#01030a` | 深空底 | — |
| `--he-color-panel` / `--he-panel` `[沿用]` | `#050c12` | 面板底 | — |
| `--he-color-surface` / `--he-surface` `[沿用]` | `#151f24` | 抬升面/输入底 | — |
| `--he-color-border` / `--he-border` `[沿用]` | `#29323a` | 描边 | — |
| `--he-color-text` / `--he-text` `[沿用]` | `#f4f8f2` | 正文（禁纯白 `#fff`） | ≈17.5:1 |
| `--he-color-muted` / `--he-muted` `[沿用]` | `#a7b5aa` | 次要/元信息 | ≈8.9:1 |
| `--he-color-accent` / `--he-accent` `[沿用]` | `#b8f36b` | 强调绿=主操作/稳妥/健康/平衡 | ≈15:1 |
| `--he-color-route-marker` `[沿用]` | `#f3c763` | 路标黄=中风险锚点/关注刻度 | ≈11:1 |
| `--he-color-warning` `[沿用]` | `#ffd166` | 警示黄=关注/阈值预警 | ≈12.8:1 |
| `--he-color-caution` `[沿用]` | `#ff9a62` | 注意橙=挑战方案 | ≈8.5:1 |
| `--he-color-danger` `[沿用]` | `#ff7b72` | 危险红=高风险/超阈值/错误 | ≈7.3:1 |
| `--he-color-info` `[沿用]` | `#65c7ff` | 信息蓝=保底/右侧/提示 | ≈10.3:1 |
| `--he-color-on-accent` `[沿用]` | `#061006` | 绿底深字 | 对绿 ≈15:1 |
| `--he-color-on-warning` `[新增]` | `#221500` | 黄底深字 | 对黄 ≈11:1 |
| `--he-color-on-danger` `[新增]` | `#2c0c00` | 红底深字 | 对红 ≈6.8:1 |
| `--he-color-on-info` `[新增]` | `#04121c` | 蓝底深字 | 对蓝 ≈9:1 |
| `--he-color-placeholder` `[新增]` | `#6f8075` | 占位符（对 `#01030a` ≈4.7:1） | — |
| `--he-color-body-soft` `[新增]` | `#d3e0d5` | 卡片内正文弱化（介于 text/muted） | ≈12:1 |

RGB 三元组（供 rgba 派生）`[沿用]`：`--he-color-accent-rgb: 184, 243, 107`；`--he-color-warning-rgb: 255, 209, 102`；`--he-color-danger-rgb: 255, 123, 114`；`--he-color-info-rgb: 101, 199, 255`。`[新增]` `--he-color-caution-rgb: 255, 154, 98`；`--he-color-marker-rgb: 243, 199, 99`。

### 1.2 完整 CSS 变量清单（变量名=值，复制即用）

```css
page,
:root {
  /* ===== 色板（沿用现有 --he-*，值不变） ===== */
  --he-color-background: #01030a;
  --he-color-panel: #050c12;
  --he-color-surface: #151f24;
  --he-color-text: #f4f8f2;
  --he-color-muted: #a7b5aa;
  --he-color-accent: #b8f36b;
  --he-color-border: #29323a;
  --he-color-on-accent: #061006;
  --he-color-warning: #ffd166;
  --he-color-caution: #ff9a62;
  --he-color-danger: #ff7b72;
  --he-color-info: #65c7ff;
  --he-color-route-marker: #f3c763;
  --he-color-accent-rgb: 184, 243, 107;
  --he-color-warning-rgb: 255, 209, 102;
  --he-color-danger-rgb: 255, 123, 114;
  --he-color-info-rgb: 101, 199, 255;
  --he-bg: #01030a;
  --he-panel: #050c12;
  --he-surface: #151f24;
  --he-accent: #b8f36b;
  --he-text: #f4f8f2;
  --he-muted: #a7b5aa;
  --he-border: #29323a;

  /* ===== v4 新增语义色 ===== */
  --he-color-on-warning: #221500;
  --he-color-on-danger: #2c0c00;
  --he-color-on-info: #04121c;
  --he-color-placeholder: #6f8075;
  --he-color-body-soft: #d3e0d5;
  --he-color-caution-rgb: 255, 154, 98;
  --he-color-marker-rgb: 243, 199, 99;

  /* ===== 字号阶梯（只允许这 9 档） ===== */
  --he-fs-11: 11px;   /* eyebrow/元信息/来源行/芯片/表头/单位 */
  --he-fs-12: 12px;   /* 次要说明/错误文案/notice/小按钮 */
  --he-fs-13: 13px;   /* 正文/卡片摘要/输入/导航项 */
  --he-fs-14: 14px;   /* 强调正文/中按钮/表格正文 */
  --he-fs-16: 16px;   /* 卡片标题/弹窗标题/空态标题 */
  --he-fs-18: 18px;   /* SectionTitle/品牌名 */
  --he-fs-22: 22px;   /* 移动页面标题/紧凑指标值/移动路线名 */
  --he-fs-28: 28px;   /* 桌面页面标题/指标值/HUD 路线名 */
  --he-fs-32: 32px;   /* ≥1440 HUD 路线名/大号 score */

  /* ===== 字体栈 ===== */
  --he-font-sans: -apple-system, BlinkMacSystemFont, "PingFang SC", "HarmonyOS Sans SC", "Microsoft YaHei", sans-serif;
  --he-font-mono: ui-monospace, SFMono-Regular, Menlo, Consolas, "PingFang SC", monospace;
  --he-leading-zh: 1.6;        /* 中文正文 1.55–1.65 */
  --he-leading-title: 1.3;     /* 标题 1.25–1.35 */
  --he-leading-num: 1.15;      /* 大数字 1.1–1.3 */
  --he-tracking-eyebrow: 1.6px;
  --he-tracking-zh-title: 0.02em;  /* 中文标题字距 ≤0.05em */

  /* ===== 间距（4px 基准） ===== */
  --he-space-1: 4px;
  --he-space-2: 8px;
  --he-space-3: 12px;
  --he-space-4: 16px;
  --he-space-6: 24px;
  --he-space-8: 32px;
  --he-space-12: 48px;

  /* ===== 圆角（12/16/24 三级 + 胶囊 + 小控件） ===== */
  --he-control-radius: 12px;      /* [沿用] 按钮/输入/通知 */
  --he-control-radius-sm: 10px;   /* [沿用] 小按钮/小芯片 */
  --he-card-radius: 16px;         /* [沿用] 卡片 */
  --he-home-panel-radius: 24px;   /* [沿用] HUD/模态/sheet */
  --he-radius-pill: 999px;        /* [新增] 胶囊/条形轨道 */

  /* ===== 三级阴影（光源左上 45°） ===== */
  --he-shadow-sm: 0 2px 8px rgba(0, 0, 0, 0.25);
  --he-shadow-md: 0 12px 28px rgba(0, 0, 0, 0.32);
  --he-shadow-lg: 0 24px 56px rgba(0, 0, 0, 0.45);
  --he-card-highlight: inset 0 1px 0 rgba(255, 255, 255, 0.08);  /* 顶部 1px 高光 */
  --he-card-bottom-edge: inset 0 -1px 0 rgba(0, 0, 0, 0.35);     /* 底部 1px 暗边 */

  /* ===== 玻璃与蒙层 ===== */
  --he-glass-filter: blur(16px) saturate(120%);
  --he-glass-bg: rgba(5, 12, 18, 0.86);          /* 普通页面玻璃 ≥0.72 */
  --he-glass-bg-stage: rgba(5, 12, 18, 0.92);    /* 舞台内压地球 HUD ≥0.82，取 0.92 保证 11px 次要字 ≥4.5:1 */
  --he-glass-border: rgba(255, 255, 255, 0.12);
  --he-overlay: rgba(5, 12, 18, 0.84);           /* [沿用] */
  --he-overlay-border: rgba(255, 255, 255, 0.12);/* [沿用] */
  --he-scrim-modal: rgba(1, 3, 10, 0.72);        /* 模态/sheet 遮罩 */
  --he-scrim-modal-filter: blur(6px);
  --he-scrim-hud-local: rgba(1, 3, 10, 0.35);    /* HUD 局部附加 scrim（叠在玻璃下） */

  /* ===== 数据可视化 ===== */
  --he-track: rgba(255, 255, 255, 0.08);         /* 条形轨道 */
  --he-threshold-line: rgba(255, 255, 255, 0.3); /* 阈值 1px 竖线 */
  --he-bar-height: 6px;                          /* 6–8px */
  --he-grad-green: linear-gradient(90deg, #7fd13f, #b8f36b);
  --he-grad-blue: linear-gradient(90deg, #3b8fd4, #65c7ff);
  --he-grad-yellow: linear-gradient(90deg, #f3c763, #ffd166);
  --he-grad-red: linear-gradient(90deg, #ff7b72, #ff9a62);
  --he-grad-card: linear-gradient(160deg, rgba(21, 31, 36, 0.92), rgba(5, 12, 18, 0.94));

  /* ===== 动效 ===== */
  --he-duration-fast: 150ms;
  --he-duration-base: 200ms;
  --he-duration-slow: 250ms;
  --he-duration-enter: 260ms;      /* 地球入场 */
  --he-duration-panel: 180ms;      /* 首页面板交叉淡入 */
  --he-ease-out: cubic-bezier(0, 0, 0.2, 1);
  --he-skeleton-shimmer: 1.2s;

  /* ===== 焦点与触控 ===== */
  --he-focus-ring: 0 0 0 2px rgba(184, 243, 107, 0.55);
  --he-focus-ring-input: 0 0 0 2px rgba(184, 243, 107, 0.35);
  --he-touch-min: 44px;            /* 主按钮/关闭/锚点命中 */
  --he-touch-chip: 40px;           /* 390 宽下芯片命中 */

  /* ===== 布局 ===== */
  --he-content-max: 1280px;        /* ≥1440 内容宽 */
  --he-content-mid: 1200px;        /* 1200–1439 */
  --he-nav-max: 1200px;
  --he-hud-width: 380px;           /* ≥1200 */
  --he-hud-width-compact: 360px;   /* 960–1199 */
  --he-page-gutter: 16px;          /* 桌面 */
  --he-page-gutter-mobile: 12px;
  --he-card-padding: 20px;         /* 桌面 18–20 */
  --he-card-padding-mobile: 14px;
  --he-card-gap: 12px;
  --he-section-gap: 24px;          /* 区块 24–28 */
}

/* reduced-motion：全站动画总闸（新增，放 index.css 末尾） */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

### 1.3 旧样式迁移对照（N42 一致性，工程师必改）

| 现状（index.css / 页面内联） | 旧值 | v4 目标 | 说明 |
| --- | --- | --- | --- |
| `.he-card` 圆角 | 18px | `var(--he-card-radius)` 16px | 圆角只允许 12/16/24 |
| `.he-card` 背景 | 180deg 渐变 | `var(--he-grad-card)` 160deg | A04 卡片 160° |
| `.he-card` 阴影 | 单层 0 18px 40px | `var(--he-shadow-sm), var(--he-card-highlight), var(--he-card-bottom-edge)` | 两层阴影+高光 |
| `.glass-panel` backdrop | blur(14px) | `var(--he-glass-filter)` blur(16px) saturate(120%) | A04 |
| `.section-title` 字号 | 15px | `var(--he-fs-18)`（移动 16） | A01 17–19；15 属零散字号 |
| `.metric .value` | 19px | `var(--he-fs-28)`（紧凑 22） | A05 指标 26–32；19 属零散 |
| `.brand-name` | 19px | `var(--he-fs-18)` | 阶梯归一 |
| `.option-name` / 内联 15px | 15px | `var(--he-fs-16)` | 消灭 15/17/19.5 |
| `.hero-title` | 22px | PageHeader 标题 `var(--he-fs-28)`（移动 22） | A01 |
| `.globe-credit` | 10px | `var(--he-fs-11)` | N05 最小 11px |
| `.elev-axis` | 10px | `var(--he-fs-11)` | 同上 |
| `.app-page` 背景 | 3 个 radial 辉光 | 非首页：1 弱辉光 `rgba(184,243,107,.08)` + 等高线 ≤0.06；首页：辉光只留给地球 | A04/N43 装饰预算 |
| `.he-btn` min-height | 40px | 44/36/32 三档 | A06 |
| 内联 `style="font-size:15px"` 等 | 散落 | 全部换令牌 class | N42 |

---

## 2. wot-design-uni 深色主题映射（L03/L04，键名已对照官方源码核实）

### 2.1 机制（源码确认，不要猜）

- `<wd-config-provider theme="dark" :theme-vars="wotThemeVars">` 会给包裹 view 加类 `wot-theme-dark`；组件内部凡有 `.wot-theme-dark { … }` 分支的，改用 `--wot-dark-background*` / `--wot-dark-color*` 族变量。
- `themeVars` 的键是 **camelCase**，运行时经 `mapThemeVarsToCSSVars` 转成 `--wot-` + kebab-case 内联样式（例：`colorTheme → --wot-color-theme`，`darkBackground2 → --wot-dark-background2`）。**值必须是字符串**。
- 默认主题色 `$default-theme: #4d80f0`（官方 `_function.scss` 第 5 行）。不覆盖 `colorTheme` 必出默认蓝 → N01 红线。
- **没有暗黑分支的组件**（实测源码：`wd-notice-bar` 无 `.wot-theme-dark` 段；`wd-picker` 的 `--wot-picker-mask` 默认白色渐变；`wd-table` 默认白底）必须显式覆盖浅色侧变量，否则深色下出现白块。
- 官方拼写陷阱：分段器选中背景变量是 `--wot-segmented-item-acitve-bg`（**acitve**，官方 typo），themeVars 键写 `segmentedItemAcitveBg`。
- 暗黑分段器选中文字色取 `--wot-dark-color`（我们映射为近白）压在绿底上对比度不足 → 必须 `:deep` 补丁（见 2.4）。
- `wd-toast` / `wd-message-box` / `wd-notify` 必须挂在 `wd-config-provider` **子树内**才继承 CSS 变量；每页 PageShell 内各挂一个实例。
- `wd-password-input` 是 6 位格子样式（适合验证码），**API Key / 长密码用 `wd-input` + `show-password`**，不要用 password-input。
- 不用 `wd-calendar` / `wd-col-picker` / `wd-slider`：其 `--wot-calendar-range-color`、`--wot-col-picker-line-color`、`--wot-slider-line-color` 内置硬编码蓝渐变，映射成本高且本轮无需求；日期用 `wd-datetime-picker`。

### 2.2 themeVars 完整映射（TS，放 `src/theme/wot-theme.ts`，Phase 3a 直接复制）

```ts
/**
 * wot-design-uni 深色主题映射（theme/wot-theme.ts）
 * 职责：把 wot 默认蓝 #4D80F0 体系强制映射到山野智途 v4 色板；
 * 键名为 camelCase，运行时转 --wot-* CSS 变量（官方 useConfigProvider 机制）。
 * 主色/成功=#b8f36b 警告=#ffd166 危险=#ff7b72 信息=#65c7ff。
 */
export const wotThemeVars: Record<string, string> = {
  /* —— 主题与功能色（N01：禁默认蓝） —— */
  colorTheme: '#b8f36b',
  colorSuccess: '#b8f36b',
  colorWarning: '#ffd166',
  colorDanger: '#ff7b72',
  colorInfo: '#65c7ff',

  /* —— 浅色侧文字/边框（部分组件暗黑分支仍引用） —— */
  colorTitle: '#f4f8f2',
  colorContent: '#f4f8f2',
  colorSecondary: '#a7b5aa',
  colorAid: '#a7b5aa',
  colorTip: '#6f8075',
  colorBorder: '#29323a',
  colorBorderLight: 'rgba(255, 255, 255, 0.08)',
  colorBg: '#151f24',
  colorIcon: '#a7b5aa',
  colorIconActive: '#f4f8f2',
  colorIconDisabled: '#6f8075',

  /* —— 暗黑底/字/边框（wd-popup 等弹层底 = darkBackground2） —— */
  darkBackground: '#050c12',
  darkBackground2: '#0b141b',
  darkBackground3: '#01030a',
  darkBackground4: '#29323a',
  darkBackground5: '#3a464f',
  darkBackground6: 'rgba(255, 123, 114, 0.12)',
  darkBackground7: '#6f8075',
  darkColor: '#f4f8f2',
  darkColor3: 'rgba(244, 248, 242, 0.8)',
  darkColorGray: '#a7b5aa',
  darkBorderColor: '#29323a',

  /* —— 字号（官方 fs-aid 默认 10px 触 N05 红线，抬到 11） —— */
  fsBig: '22px',
  fsImportant: '22px',
  fsTitle: '16px',
  fsContent: '14px',
  fsSecondary: '12px',
  fsAid: '11px',
  sizeSidePadding: '16px',

  /* —— 按钮：44/36/32 高，12/10/10 圆角，禁用 .45 —— */
  buttonPrimaryBgColor: '#b8f36b',
  buttonPrimaryColor: '#061006',
  buttonSuccessBgColor: '#b8f36b',
  buttonSuccessColor: '#061006',
  buttonWarningBgColor: '#ffd166',
  buttonWarningColor: '#221500',
  buttonErrorBgColor: '#ff7b72',
  buttonErrorColor: '#2c0c00',
  buttonInfoBgColor: '#151f24',
  buttonInfoColor: '#f4f8f2',
  buttonInfoPlainBorderColor: '#29323a',
  buttonInfoPlainNormalColor: '#f4f8f2',
  buttonNormalColor: '#f4f8f2',
  buttonNormalDisabledColor: '#6f8075',
  buttonPlainBgColor: 'rgba(255, 255, 255, 0.04)',
  buttonDisabledOpacity: '0.45',
  buttonLargeHeight: '44px',
  buttonLargeRadius: '12px',
  buttonLargeFs: '14px',
  buttonLargePadding: '0 24px',
  buttonMediumHeight: '36px',
  buttonMediumRadius: '10px',
  buttonMediumFs: '13px',
  buttonSmallHeight: '32px',
  buttonSmallRadius: '10px',
  buttonSmallFs: '12px',

  /* —— 输入/文本域（两套模式都映射：无 label 边框式 + cell 式） —— */
  inputBg: 'rgba(1, 3, 10, 0.72)',
  inputCellBg: 'rgba(1, 3, 10, 0.72)',
  inputColor: '#f4f8f2',
  inputPlaceholderColor: '#6f8075',
  inputBorderColor: '#29323a',
  inputCellBorderColor: 'rgba(255, 255, 255, 0.08)',
  inputNotEmptyBorderColor: '#3a464f',
  inputErrorColor: '#ff7b72',
  inputDisabledColor: '#6f8075',
  inputIconColor: '#a7b5aa',
  inputClearColor: '#a7b5aa',
  inputCountColor: '#6f8075',
  inputCountCurrentColor: '#a7b5aa',
  inputFs: '13px',
  textareaBg: 'rgba(1, 3, 10, 0.72)',
  textareaColor: '#f4f8f2',
  textareaBorderColor: '#29323a',
  textareaNotEmptyBorderColor: '#3a464f',
  textareaCountColor: '#6f8075',
  textareaCountCurrentColor: '#a7b5aa',
  textareaIconColor: '#a7b5aa',
  textareaClearColor: '#a7b5aa',
  textareaFs: '13px',

  /* —— cell / 表单错误 —— */
  cellTitleColor: '#f4f8f2',
  cellLabelColor: '#a7b5aa',
  cellValueColor: '#f4f8f2',
  cellArrowColor: '#6f8075',
  cellTapBg: 'rgba(255, 255, 255, 0.06)',
  cellGroupTitleColor: '#f4f8f2',
  cellGroupValueColor: '#a7b5aa',
  cellRequiredColor: '#ff7b72',
  formItemErrorMessageColor: '#ff7b72',
  formItemErrorMessageFontSize: '12px',

  /* —— 弹层：遮罩 .72 + 深底 + 24/16 圆角 —— */
  overlayBg: 'rgba(1, 3, 10, 0.72)',
  overlayBgDark: 'rgba(1, 3, 10, 0.78)',
  popupCloseColor: '#a7b5aa',
  popupCloseSize: '24px',
  messageBoxBg: '#0b141b',
  messageBoxTitleColor: '#f4f8f2',
  messageBoxContentColor: '#a7b5aa',
  messageBoxRadius: '16px',
  messageBoxWidth: '320px',
  actionSheetBg: '#0b141b',
  actionSheetColor: '#f4f8f2',
  actionSheetRadius: '24px',
  actionSheetCancelBg: '#151f24',
  actionSheetCancelColor: '#f4f8f2',
  actionSheetSubnameColor: '#a7b5aa',
  actionSheetCloseColor: '#a7b5aa',
  actionSheetActiveColor: 'rgba(255, 255, 255, 0.06)',
  pickerBg: '#0b141b',
  pickerColumnColor: '#f4f8f2',
  pickerToolbarTitleColor: '#f4f8f2',
  pickerToolbarFinishColor: '#b8f36b',
  pickerToolbarCancelColor: '#a7b5aa',
  pickerColumnSelectBg: 'rgba(255, 255, 255, 0.06)',
  /* 官方默认白色渐变蒙层，深色必须覆盖 */
  pickerMask: 'linear-gradient(180deg, rgba(11, 20, 27, 0.9), rgba(11, 20, 27, 0.25)) linear-gradient(0deg, rgba(11, 20, 27, 0.9), rgba(11, 20, 27, 0.25))',
  pickerLoadingBg: 'rgba(11, 20, 27, 0.8)',

  /* —— 反馈：toast/notify/notice-bar（notice-bar 无暗黑分支，必须覆盖浅底） —— */
  toastBg: 'rgba(21, 31, 36, 0.95)',
  toastColor: '#f4f8f2',
  toastRadius: '12px',
  toastFs: '13px',
  notifyTextColor: '#061006',
  notifyPrimaryBackground: '#b8f36b',
  notifySuccessBackground: '#b8f36b',
  notifyWarningBackground: '#ffd166',
  notifyDangerBackground: '#ff7b72',
  noticeBarWarningBg: 'rgba(255, 209, 102, 0.08)',
  noticeBarInfoBg: 'rgba(101, 199, 255, 0.08)',
  noticeBarDangerBg: 'rgba(255, 123, 114, 0.08)',
  noticeBarWarningColor: '#ffd166',
  noticeBarInfoColor: '#65c7ff',
  noticeBarDangerColor: '#ff7b72',
  noticeBarBorderRadius: '12px',
  noticeBarFs: '12px',
  noticeBarLineHeight: '18px',

  /* —— 标签（round 胶囊走主题色，文字用深色底字保证对比） —— */
  tagPrimaryBg: '#b8f36b',
  tagPrimaryColor: '#061006',
  tagSuccessBg: '#b8f36b',
  tagSuccessColor: '#061006',
  tagWarningBg: '#ffd166',
  tagWarningColor: '#221500',
  tagDangerBg: '#ff7b72',
  tagDangerColor: '#2c0c00',
  tagInfoBg: '#65c7ff',
  tagInfoColor: '#04121c',
  tagRoundColor: '#a7b5aa',
  tagRoundBorderColor: '#29323a',
  tagRoundRadius: '999px',
  tagFs: '11px',
  tagSmallFs: '11px',

  /* —— 导航/分段/标签页 —— */
  tabsNavBg: 'transparent',
  tabsNavColor: '#a7b5aa',
  tabsNavActiveColor: '#b8f36b',
  tabsNavLineBgColor: '#b8f36b',
  tabsNavHeight: '44px',
  tabsNavFs: '13px',
  tabsNavLineWidth: '24px',
  tabsNavLineHeight: '3px',
  tabsNavDisabledColor: '#6f8075',
  segmentedItemBgColor: 'rgba(1, 3, 10, 0.6)',
  segmentedItemColor: '#a7b5aa',
  segmentedItemAcitveBg: '#b8f36b', /* 官方拼写 acitve，勿"纠正" */
  segmentedItemDisabledColor: '#6f8075',
  segmentedPadding: '4px',

  /* —— 选择控件 —— */
  checkboxBg: 'transparent',
  checkboxBorderColor: '#3a464f',
  checkboxCheckedColor: '#b8f36b',
  checkboxCheckColor: '#061006',
  checkboxLabelColor: '#f4f8f2',
  checkboxSquareRadius: '6px',
  checkboxSize: '18px',
  checkboxLabelFs: '13px',
  radioBg: 'transparent',
  radioCheckedColor: '#b8f36b',
  radioLabelColor: '#f4f8f2',
  radioDotBorderColor: '#3a464f',
  radioLabelFs: '13px',
  switchActiveColor: '#b8f36b',
  switchInactiveColor: '#29323a',
  switchBorderColor: '#3a464f',

  /* —— 进度/骨架/loading/环 —— */
  progressBg: 'rgba(255, 255, 255, 0.08)',
  progressColor: '#b8f36b',
  progressHeight: '6px',
  progressLabelColor: '#a7b5aa',
  progressLabelFs: '12px',
  progressSuccessColor: '#b8f36b',
  progressWarningColor: '#ffd166',
  progressDangerColor: '#ff7b72',
  skeletonBackgroundColor: 'rgba(255, 255, 255, 0.04)',
  skeletonAnimationGradient: 'rgba(255, 255, 255, 0.08)',
  skeletonAnimationFlashed: 'rgba(255, 255, 255, 0.08)',
  skeletonBorderRadiusText: '6px',
  skeletonBorderRadiusRect: '10px',
  loadingSize: '20px',
  loadingDuration: '1.2s',
  circleTextColor: '#f4f8f2',

  /* —— 折叠/倒计时/表格/空态/其它 —— */
  collapseTitleColor: '#f4f8f2',
  collapseBodyColor: '#a7b5aa',
  collapseArrowColor: '#6f8075',
  collapseMoreColor: '#b8f36b',
  collapseTitleFs: '14px',
  collapseBodyFs: '13px',
  countDownTextColor: '#f4f8f2',
  countDownFontSize: '13px',
  tableBg: 'transparent',
  tableColor: '#f4f8f2',
  tableStripeBg: 'rgba(255, 255, 255, 0.03)',
  tableBorderColor: 'rgba(255, 255, 255, 0.08)',
  tableFontSize: '13px',
  statustipColor: '#a7b5aa',
  statustipFs: '13px',
  stepsFinishedColor: '#b8f36b',
  stepsInactiveColor: '#6f8075',
  stepsLineColor: 'rgba(255, 255, 255, 0.12)',
  stepsErrorColor: '#ff7b72',
  dividerColor: '#a7b5aa',
  dividerLineColor: 'rgba(255, 255, 255, 0.08)',
  searchInputBg: 'rgba(1, 3, 10, 0.72)',
  searchInputColor: '#f4f8f2',
  searchPlaceholderColor: '#6f8075',
  searchLightBg: 'rgba(1, 3, 10, 0.72)',
  searchIconColor: '#a7b5aa',
  backtopBg: '#151f24',
  gridItemBg: 'transparent',
  gridItemHoverBgDark: 'rgba(255, 255, 255, 0.06)',
  loadmoreColor: '#a7b5aa',
  loadmoreErrorColor: '#b8f36b',
};
```

### 2.3 接入方式（L03 精确照做）

1. `npm i wot-design-uni@1.14.0`（只改 package.json / lock）。
2. `pages.json` 的 `easycom.custom` 合并两条（整个文件只能有一个 `easycom` 字段）：
   ```json
   { "easycom": { "autoscan": true, "custom": {
     "^uni-(.*)": "@dcloudio/uni-ui/lib/uni-$1/uni-$1.vue",
     "^wd-(.*)": "wot-design-uni/components/wd-$1/wd-$1.vue"
   } } }
   ```
3. `sass` 锁 `1.77.8`（≤1.78.0）。不装任何构建插件。
4. 每页根节点用 `PageShell`（内部 `<wd-config-provider theme="dark" :theme-vars="wotThemeVars">`），`wd-toast`/`wd-message-box`/`wd-notify` 挂在 PageShell 内。

### 2.4 集中 `:deep` 补丁（全部放 index.css 一处，禁止页面各写覆盖 —— L05）

```css
/* 1) 暗黑分段器选中文字：官方取 darkColor(近白)压绿底，对比不足，强制深字 */
.wot-theme-dark .wd-segmented__item.is-active { color: #061006; font-weight: 700; }
/* 2) 分段器圆角对齐令牌（官方默认 4px） */
.wd-segmented { border-radius: 12px; }
.wd-segmented__item { border-radius: 10px; }
/* 3) wd-tag round 芯片底色透明化（默认灰底），走描边风格 */
.wd-tag.is-round.is-plain { background: rgba(255, 255, 255, 0.03); }
/* 4) 弹层遮罩加模糊（官方 overlay 无 blur） */
.wd-overlay { backdrop-filter: blur(6px); }
/* 5) 按钮按压反馈（官方只有 opacity 过渡） */
.wd-button:active { transform: translateY(1px); }
/* 6) 焦点环（H5） */
.wd-button:focus-visible, .wd-input__inner:focus-visible { outline: none; box-shadow: var(--he-focus-ring); }
/* 7) 输入 focus 绿描边+外环 */
.wd-input.is-focus { border-color: #b8f36b; box-shadow: var(--he-focus-ring-input); }
/* 8) 骨架形状同构圆角 */
.wd-skeleton__rect { border-radius: 10px; }
```

> 注：`:deep()` 仅在 scoped 样式需要；index.css 为全局样式可直接写类名。小程序端 `backdrop-filter` 不支持时自动降级为纯半透明底（蒙层值已 ≥0.72，对比仍达标），不报错。

### 2.5 逐类核对清单（深色下不得出现默认蓝/白块）

| 组件 | 核对点 | 兜底变量 |
| --- | --- | --- |
| wd-button primary | 绿底深字 `#061006` | buttonPrimaryBgColor/Color |
| wd-button plain/info | 深底浅字，非白底 | buttonPlainBgColor / buttonInfoBgColor |
| wd-input / wd-textarea | 深底 `rgba(1,3,10,.72)`、占位 `#6f8075` | inputBg / inputCellBg / textareaBg |
| wd-popup（模态/sheet） | 底 `#0b141b`（=darkBackground2） | darkBackground2 |
| wd-message-box | 深底浅字、16 圆角 | messageBoxBg/TitleColor/ContentColor |
| wd-action-sheet | 深底、24 顶圆角 | actionSheetBg/Radius |
| wd-picker / wd-datetime-picker | 深底 + **蒙层渐变改深色** | pickerBg / pickerMask |
| wd-notice-bar | 三色浅底改 8% 透明深底 | noticeBar*Bg（无暗黑分支，必覆盖） |
| wd-toast | 深底浅字 12 圆角 | toastBg/Color/Radius |
| wd-notify | 语义底 + 深字 | notify*Background / notifyTextColor |
| wd-tag | 语义底深字 / round 描边 | tag*Bg/*Color |
| wd-tabs | 透明底、绿下划线 | tabsNavBg/LineBgColor |
| wd-segmented | 绿选中 + **深字补丁** | segmentedItemAcitveBg + 2.4-1 |
| wd-checkbox/radio | 绿选中、深描边 | checkboxCheckedColor 等 |
| wd-progress | 轨道 .08、高 6px | progressBg/Height |
| wd-skeleton | 底 .04、高光 .08 | skeletonBackgroundColor 等 |
| wd-table | 透明底、浅字、分隔 .08 | tableBg/Color/BorderColor |
| wd-collapse | 浅字深底 | collapseTitleColor/BodyColor |
| wd-count-down | 浅字（默认深灰会看不见） | countDownTextColor |
| wd-status-tip | 次要色文字（默认黑 45%） | statustipColor |
| wd-circle | 中心文字浅色 | circleTextColor |

---

## 3. 首页 HUD 舞台几何规格（最高优先级）

### 3.1 舞台与层级（z-index 总表）

桌面 ≥960px：首屏满幅 `100vh`（`min-height: 680px`；横屏高 <560px 时取消 min-height，允许纵向滚动）。舞台 `position: relative; overflow: hidden;`，地球水平居中、垂直 48–52%。

| 层 | 内容 | z-index |  pointer-events |
| --- | --- | --- | --- |
| 0 | 星空 `.star-layer`（沿用，opacity ≤0.5）+ 等高线装饰（≤0.06） | 0 | none |
| 1 | 大气辉光 `.globe-glow`（径向渐变，画布下） | 1 | none |
| 1–2 | ExploreGlobe 内部：earth-photo z1 / globe-canvas z2（组件自带，不改） | 1–2 | 画布可交互 |
| 3 | 轨道刻度弧 `.orbit-arc`（1px 虚线椭圆，静止） | 3 | none |
| 4 | 操作提示胶囊 `.globe-tag`（11px） | 4 | none |
| 10 | AppNav 玻璃胶囊 / 左 HUD / 右上缩放 / 右下快捷 / 底部 Dock / NASA 署名 | 10 | auto |
| 20 | 移动 sheet（页内流式，负 margin 上覆） | 20 | auto |
| ≥999 | wd-popup / wd-toast / wd-message-box（库默认，不与页面层冲突） | 999+ | auto |

**装饰预算**：首页唯一大辉光 = 地球辉光；星空 + 等高线合计为 1 弱装饰层（等高线 opacity ≤0.06，噪点 ≤0.04，全部 `pointer-events:none`）。非首页不得再出现大辉光（N43）。

**768–959px 平板过渡态**：单列。舞台高 `62vh`，地球直径 `min(52vh, 420px)`、球心 50%/50%；HUD 改为舞台下方流式面板（max-width 720 居中、圆角 24、玻璃 0.86），AppNav 吸顶。缩放控件移到舞台右上角，快捷入口与 Dock 并入下方面板。`resize()` 已按此断点取 `windowHeight*0.62`（见 3.4）。

### 3.2 桌面 ≥960px 几何

**地球直径与球心（核心公式）**

- 目标直径 `D = min(58vh, 560px, 2 × (cx − HUD右缘 − 12px))`，其中 `cx` = 球心 x。
- ≥1200px：`cx = 50vw`，HUD 宽 380、left 24 → HUD 右缘 404。例 1440×900：`D = min(522, 560, 2×(720−404−12)=608) = 522px`，球心 (720, 450) = 50%/50% ✓。
- 960–1199px：`cx = 55vw`（仍在审计 ±5% 内），HUD 宽 360、left 16 → 右缘 376，直径上限取 `min(46vh, 400px)`。例 1024×768：`D = min(353, 400, 2×(563−376−12)=350) = 350px`，球心 (563, 384)，HUD 右缘 376 < 地球左缘 388 ✓ 不压球。
- 球心 y 恒 = `50%` 舞台高（48–52% 区间中值）。
- **不变式**：HUD 右缘 ≤ 地球左缘 − 12px；选中锚点永远转向球心（沿用 `watch(selectedId)`），故 HUD 永不压选中锚点（N11）。

**各元素定位**

| 元素 | 定位 | 尺寸/样式 |
| --- | --- | --- |
| AppNav 玻璃胶囊 | absolute top 16px，水平居中 | max-width 1200、圆角 20、`--he-glass-bg-stage` + blur16 saturate120、1px 高光描边、shadow-md；保留版本胶囊 `v0.0.3 · TEST`（等宽 11px） |
| 左侧 HUD | absolute left 24（compact 16），top 50% translateY(-50%) | 宽 380/360，max-height `calc(100vh − 200px)` 内滚，圆角 24，玻璃 **0.92** + 局部 scrim（见 3.5），shadow-lg |
| 右上缩放控件 | absolute right 24，top 96px（导航下） | 竖排 3 键（放大/缩小/复位）各 44×44、圆角 12、玻璃 0.92、间距 8；放大/缩小走 `requestGlobeZoom(1.08 / 0.92)`，**复位走 `requestGlobeZoom(0)`**（与 ux I04 约定一致，见 3.4 复位信号扩展），不改投影/交互算法 |
| 右下快捷入口 | absolute right 24，bottom 96px（Dock 上方） | 2 列 × 3 行，每项 148×44、圆角 12、玻璃 0.92、图标 16 + 12px 文字；6 入口齐全（N16） |
| 底部路线 Dock | absolute bottom 20px，水平居中 | 横向 scroll-view 胶囊条，max-width `min(720px, 62vw)`，高 48、圆角 999、玻璃 0.92；胶囊高 36、12px 字，选中绿底深字加粗；选中项 `scroll-into-view` 仅横向（I04） |
| NASA 署名 | 舞台左下角 left 24、bottom 20 | 11px `--he-muted`（组件 `.globe-credit` 10px→11px），文案保留「NASA Earth Observatory Blue Marble（2004年6月历史合成，非实时）」 |
| 操作提示胶囊 | 导航下 12px 居中 | 11px、玻璃 0.92、圆角 999 |

**HUD 内部结构（自上而下，字号全走令牌）**

1. eyebrow「当前路线 / TRAILHEAD」：11px、字距 1.6px、大写、`--he-muted`
2. 路线名：28px/800（≥1440 用 32px）、行高 1.3、字距 0.02em
3. 芯片行：类型(绿)/地区(灰)/风险(低绿中黄高红)/难度(蓝)，≤4 个，11px，高 24（命中区外扩至 40）
4. 摘要：13px `--he-color-body-soft`，≤3 行，`max-width: 36em`
5. 2×2 指标：里程 km / 累计爬升 m / 预计耗时 h / 最佳季节；标签 11px 在上、值 22px/800 等宽在下、单位 11px 次要色；格内边距 10、圆角 12、底 `rgba(255,255,255,.025)`
6. 来源行：11px `--he-muted`「数据来源：xxx · 核验 xxx · 更新 xxx · 置信度 xxx」**不可省**（N20）
7. 主按钮「用此路线生成方案」44px 绿实心（唯一主 CTA）+ 次按钮「查看路线详情」36px 幽灵，间距 8
8. 边界声明：`wd-collapse` 折叠，标题 12px，展开正文 12px，默认收起但**入口显著**（N21）

### 3.3 移动 <768px 几何

- 舞台高 `48vh`（46–50 区间），`min-height: 320px`；地球直径 `min(46vw, 240px)`，球心 x=50%、y=舞台高 50%（≈24vh）。例 390×844：D=179px，球心 (195, 202)。
- 主面板 = **底部 sheet**：页内流式容器，`margin-top: −48px` 上覆地球下沿 48px（40–56 区间；≤ 直径 1/3，N12），顶部圆角 24 + 抓手（36×4、圆角 999、`rgba(255,255,255,.2)`、居中、距顶 8px），玻璃 0.92，内边距 14，底部留 `env(safe-area-inset-bottom)`。
- sheet 内部顺序（严格）：路线胶囊横滚 → 芯片行 → 路线名 22px/800 → 摘要 13px ≤3 行 → 2×2 指标（值 22px 等宽）→ 按钮行（主 44 全宽 + 次 36）→ 来源行 11px → 快捷入口 3 列 × 2 行（每项高 44）→ 边界声明 notice 12px。
- 地球保持可交互：sheet 只遮下沿 48px，锚点命中区 ≥44px 不受影响；导航 compact 高 58、圆角 17（沿用 palette homeMobileTopbar*）。
- 360×800 复核：D=165.6，球心 (180, 192)，sheet 顶 = 地球底(274.8) − 48 = 226.8，遮罩占比 48/165.6=29% < 33% ✓。

### 3.4 ExploreGlobe 舞台适配（只改展示层，不改投影/交互算法）

**现状公式（已读源码）**：`resize()` 桌面高度 = `windowHeight − 162`；`draw()` 中 `cx = width/2`，`cy = width<600 ? h*.60 : h/2+12`，`r = min(width*.43, h*(width<600 ? .32 : .39)) * zoom`。直接包裹会导致 1024×768 下球心落到 60%（超 48–52% 审计带）且直径不可控。

**方案 A（零脚本改动，仅包裹）**：外层 `.globe-stage` 宽 `min(67.4vh, 651px)`、`margin: 69px auto 0`。数学上桌面分支可得 D=min(58vh,560)、球心 50%。**缺陷**：画布宽 <600px（即 vh<890）时组件切入移动分支（cy=60%），1024×768 审计必失败。仅适合 ≥1440×900 演示，不推荐。

**方案 B（推荐：1 个可选 prop + 3 处展示层常量，投影/交互 .ts 一律不动）**

1. 新增可选 prop：`maxDiameter?: number`（px，默认 560；页面按 3.2/3.3 公式传入）。
2. `resize()` 高度改按舞台断点（展示层尺寸，非投影）：
   ```ts
   const w = uni.getWindowInfo();
   height.value = w.windowWidth >= 960 ? w.windowHeight
     : w.windowWidth >= 768 ? Math.round(w.windowHeight * 0.62)
     : Math.max(320, Math.round(w.windowHeight * 0.48));
   ```
3. `draw()` 球心垂直居中：`cy = h * 0.5`（替换 `width<600 ? h*.60 : h/2+12`）。
4. `draw()` 半径加直径上限与移动系数：
   ```ts
   const r = Math.min(
     width * (width < 600 ? 0.23 : 0.43),
     h * (width < 600 ? 0.40 : 0.29),
     width < 600 ? 120 : 280,
     (props.maxDiameter ?? 560) / 2
   ) * zoom;
   ```
   验证：1440×900 → min(619, 261, 280, 280)=261 → D=522=58vh ✓；1024×768（maxDiameter=350）→ 175 → D=350 ✓；390×844 → min(89.7, 162, 120, 120)=89.7 → D=179=46vw ✓。
5. **复位信号扩展（与 ux I04 约定一致，展示层）**：现有 `globe-control.ts` 的 `requestGlobeZoom(factor)` 只做乘法缩放，无法复位。约定 `requestGlobeZoom(0)` = 复位——在 ExploreGlobe.vue 的 `watch(globeZoomSignal)` 回调里加一个分支：`factor === 0` 时调用**组件已有的 `reset()`**（lon=105, lat=28, zoom=1），否则维持原 `zoomBy(factor)`。这是在展示层消费侧加分支、复用现有 reset，**不改 `globe-control.ts` 与四个投影/交互 .ts**，N28 合规。`globe-control.ts` 本身不动（factor=0 经现有 signal 通道传入即可）。

**严禁改动**：`renderEarth / projectGlobe / rotateGlobe / prioritizeSelectedGlobeRoute / globePoint / globeTouchDistance / hitGlobePin` 调用、`nextTick` 延迟绘制、H5 原生 Canvas2D 锚点、`previewResolution` 交互低清、小程序 256 降采样、zoom 0.8–3 夹取、滚轮 0.92/1.08、`watch(selectedId)` 转向、`renderNotice` 与重试（N28）。`globeZoomSignal` 的**乘法缩放消费逻辑保持不变**，仅允许上述第 5 条的 `factor===0 → reset()` 展示层分支扩展。

**展示层增强（包裹层做，不改组件逻辑）**：
- `.globe-glow`：画布下径向渐变 `radial-gradient(circle, rgba(101,199,255,.16), rgba(184,243,107,.08) 45%, transparent 70%)`，尺寸 = D×1.5，居中。
- `.orbit-arc`：1px 虚线椭圆（`border: 1px dashed rgba(255,255,255,.14); border-radius: 50%; transform: rotate(-18deg) scaleY(.42)`），尺寸 D×1.28，静止不旋转。
- 入场：包裹层一次性 `260ms ease-out` `opacity 0→1 + scale(.96→1)`，完成后静止（A10/N49）；`reduced-motion` 直达。
- 选中锚点脉冲环 + 外发光沿用组件绘制，命中区 ≥44px（`hitGlobePin` 现有容差不足时在**展示层**加大锚点绘制半径，不改拾取算法则需保证容差 ≥22px，现状已满足则不动）。

### 3.5 HUD 对比度方案（≥4.5:1 硬指标）

- 舞台内所有悬浮玻璃统一 `--he-glass-bg-stage: rgba(5,12,18,0.92)`（>0.82 要求）+ `blur(16px) saturate(120%)` + 1px `rgba(255,255,255,.12)` 描边 + 顶部高光。
- HUD 底部再叠局部 scrim：HUD 外扩 8px 的 `rgba(1,3,10,.35)` 底层（`--he-scrim-hud-local`），等效蒙层 ≥0.95。
- 验算（最亮冰面 `#c8d9dd` L≈0.68 衬底）：0.92 玻璃 + 0.35 scrim 等效后 bg L≈0.03 → 正文 `#f4f8f2` ≈12:1、次要 `#a7b5aa` ≈6.3:1、11px 来源行 ≥4.5 ✓。普通页面玻璃 0.86 即可（无亮地球衬底）。
- 工程师须在步骤 3.5 用 Playwright 对 HUD 压地球区域逐块抽测（N44），不达标就提高蒙层到 0.95，不得降字号/换浅色字。

---

## 4. 8 页逐页视觉规格

> 通用：除首页外 7 页共用 `PageShell → AppNav → PageHeader → 内容区块`。PageHeader = eyebrow 11px 大写短词字距 1.6px → 标题 28px/800（移动 22）→ 说明 13px `--he-muted` `max-width:36em` → 右侧最多 1 主 + 1 次按钮。SectionTitle = 4px 强调绿竖条（高 16、圆角 3）+ 18px/700 标题（移动 16）。桌面内容 max 1280 居中（≥1600 不拉满），1200–1439 用 1200，<960 单列，<768 移动规格，移动边距 12。卡片内边距桌面 20/移动 14，同排卡距 12，区块距 24。语义色：绿=稳妥/健康、黄=关注、橙=挑战、红=危险、蓝=信息/保底。

### 4.1 index 首页
见第 3 节（最高优先级）。不用 PageHeader，用悬浮 HUD。焦点=地球；主 CTA=HUD「用此路线生成方案」。骨架期间地球照常渲染、HUD 显示同构骨架（I04）。

### 4.2 plan 规划
- **桌面 ≥960**：两栏。左栏 380px 吸顶（`position: sticky; top: 88px`）= 需求卡 + Agent 卡；右栏 = 结果区（summary + 三方案卡 + 详情标签）。栏距 24。**移动**：单列堆叠 + 底部吸底操作条（「生成方案」主 + 「保存行程」次，高 56 + safe-area）。
- **需求卡**：SectionTitle「第一步 · 问清楚这次出行」；textarea 示例占位（min-height 88、13px）；快捷条件芯片组（活动/时长/体能/同行/风险/预算，选中绿底深字 + ✓，移动命中 ≥40）；「展开更多」`wd-collapse`（日期/已有装备/紧急联系人）。`hints` = 已识别蓝芯片；`followUps` = 「补一句」描边芯片（点击追加输入）。
- **结果区头**：summary 标题 18 + AI 模式徽标（规则引擎=灰芯片 / DSH·deepseek-flash=绿 / 我的模型·model=蓝 / 通义千问 / OpenAI 兼容）+ `preliminary` 黄 notice。改条件后顶部黄提示条「条件已修改，重新生成以更新方案」，旧结果标「基于旧条件」灰芯片。
- **三方案卡**：桌面 3 列等高网格（`align-items: stretch`，底部动作 `margin-top:auto`）；移动横向吸附 scroll-snap。角色色：稳妥=绿 `#b8f36b`、挑战=橙 `#ff9a62`、保底=蓝 `#65c7ff`。选中卡 = 角色色 2px 顶边 + 内高光 + 描边亮。卡内：角色徽标（色底深字）+ 大号 score 32px 等宽/800（角色色）+「匹配分/100」11px → 路线名 16/700 → 三指标芯片（km/m/h 等宽）→ 五维分项条（体能25/时间25/季节15/风险20/补给15）：条高 6、轨道 .08、填充 90° 角色渐变、右侧「得分/满分」11px 等宽右对齐 → 理由 2 条 + 风险 1 条（黄）+ 不确定项（黄）→ 来源行 11px。分项条入场一次 300ms。
- **详情标签**（`wd-tabs`，绿下划线 24×3）：装备清单（必备黄/建议蓝/可选灰分组，已有绿✓标记，缺口按 priority 黄芯片，预算区间等宽，`canRent` 蓝芯片/`alt` 12px）；检查单（10 项 `wd-checkbox` 绿选中 + 进度 n/10 用 `wd-circle` 小环或绿芯片 + 重置幽灵小按钮）；应急卡（**黄描边** `rgba(255,209,102,.4)` + 160° 黄 8% 渐变底、键值行 12px、复制按钮幽灵小 + toast）；天气（7 天条行高 ≥44、目标日绿描边高亮、`available:false` 黄 notice 显示 reason + 「以官方为准」，不编造）。
- **Agent 卡**：气泡（用户=蓝 7% 底/蓝描边，Agent=绿 5% 底/绿描边，圆角 12、13px）+ 模式徽标 + `wd-collapse` 折叠 trace 时间线（11px 等宽工具名）+ 「应用该方案」次按钮（需确认）。输入 1–500 字计数 11px。
- **边界声明**：页底 notice 12px 显著保留。移动端吸底「保存行程」「复制应急卡」。

### 4.3 routes 路线库
- PageHeader「路线库 / TRAIL LIBRARY」+ 说明（示例档案声明）+ 右侧无主按钮（焦点=卡片网格）。
- 筛选芯片条（类型/地区/风险/难度）：`wd-sticky` 吸顶，选中绿底深字 ✓，可横滚；纯客户端过滤。
- 卡片网格：桌面 3 列（≥1200）/2 列（960–1199），移动 1 列；等高、卡距 12。卡内：类型绿芯片 + 地区灰 + 风险（低绿/中黄/高红）+ 难度蓝（≤4，超出 +n）→ 名称 16/700 → 三指标（里程/爬升/耗时，等宽 13）→ 摘要 13px ≤2 行 → 来源 + 更新时间 11px `--he-muted`。整卡可点（hover 上浮 2px + 描边亮，`@media(hover:hover)`）。
- 骨架 = 同构卡片骨架（芯片条 + 标题条 + 3 指标块）；空态 = 等高线插画 + 「该筛选暂无路线」+ 「清除筛选」主按钮；错误 = notice + 重试。

### 4.4 route/detail 路线详情
- PageHeader：芯片行（类型/地区/风险）→ 名称 28/800 → 摘要 13。右侧主按钮「用此路线生成规划」。
- 4 指标格（里程/爬升/耗时/风险·难度）：MetricTile 值 28 等宽 + 单位 11；第二行补充（负重/信号/季节/置信度）用 16px。
- **海拔剖面**：跨端 CSS 柱状（沿用 `.elev-bars`，柱渐变绿、圆角 4/2、轨道底 160° 绿 6%）；加刻度（左轴 min/max 海拔 11px 等宽、底轴 0→总里程 11px）+ 最高点标记（顶部黄点 + 海拔值 11px）。H5 可选 Canvas 渐变面积但**必须降级**到 CSS 柱（小程序/App 用 CSS）。标题 + 数值 + 单位 + 解释「示意剖面，非实测」齐全（A07）。
- 亮点/风险点/补给/撤离线/信号与许可/最近救援：风险点黄 notice；其余键值行（键 74px 11px 次要、值 13px）；救援电话等宽。
- **来源卡**（蓝 notice 底）：来源/核验/更新/置信度/不确定项**全部可读正文不折叠**（N20），11–13px。
- 吸底 CTA（`wd-sticky`）：主「用此路线生成规划」44 + 次「返回路线库」；404/缺参 = 空态「路线不存在或已下线」+ 返回按钮（N60）。

### 4.5 gear 装备账本
- PageHeader「装备账本 / GEAR LEDGER」+ 右侧主按钮「登记装备」（打开模态/sheet）。
- 顶部汇总条：3 MetricTile（件数 / 累计投入 ¥ 等宽 / 需关注）；需关注 >0 时值用 `--he-warning` + 小三角，=0 用绿（N46 徽标与数据一致）。
- 分类芯片 + 需关注置顶（黄/红顶边卡）。
- 装备卡（桌面 2–3 列网格等高，移动 1 列）：名称 16/700 + 品牌/尺码 11px + 类别芯片 + 健康徽标（健康绿/关注黄/建议更换红，**带文字**）→ **健康进度条**：条高 8、轨道 .08、填充按健康度绿/黄/红 90° 渐变，**更换阈值刻度** = 1px `rgba(255,255,255,.3)` 竖线（鞋靴 650km、鞋垫 100 次、匹配袜 45 洗、其他 200 次）+ 关注阈值次刻度（450/70/30）；条下 11px 等宽「当前/阈值」→ `costPerUse`/`costPerKm` 等宽 13（¥）→ 健康说明 13px → 编辑(幽灵小)/删除(危险小，二次确认)。
- 新增/编辑：桌面 `wd-popup` 居中模态（宽 480、圆角 24、深底）、移动底部 sheet（顶圆角 24 + 抓手）；字段按 `GearRecord`，`name` 必填红 *，金额 ¥ 前缀，数值非负内联错误 12px 红。

### 4.6 insole 足垫数据
- **顶部声明条**（黄 notice，显著、12px、不可折叠隐藏）：「演示特征帧 · 非医疗器械 · 不用于诊断治疗」，文案取 `meta.insoleDisclaimer`（N21/N23）。
- 模拟卡：walk/run `wd-segmented`（绿选中 + 深字补丁）+ 时长档位 300/600/900/1800 秒芯片 + seed 输入（等宽）+ 「换种子」幽灵小 + 「生成」主按钮（单飞 loading 锁宽）。
- 历史会话列表：行高 ≥44，选中绿描边，日期等宽 11px。
- 详情：4 MetricTile（步数 / 平均步频 步/分 / 平均触地 ms / 峰值冲击 g，值 28 等宽）；超标值（`peakImpactG≥5.5`、`cadenceChangePct≤−5`、`|BI|≥0.1`）用 `--he-danger` + 小三角 ▲（颜色+文字+图形）。
- **BI 平衡条**：左绿右蓝（`--he-grad-green` / `--he-grad-blue`），高 14、圆角 999；左右数值 11px 等宽（左绿右蓝）+ 状态文字「平衡/偏左/偏右」；**±0.1 阈值标记** = 两条 1px 白 .3 竖线 + 11px「±0.1」刻度；解释行「BI=(L−R)/(L+R)，仅呈现趋势，不作诊断」11px。
- **四区压力**：左右两列条形，顺序固定 [足跟, 足弓, 前掌, 趾区]；条高 8、左绿右蓝、kPa 数值 11px 等右对齐；每区标题 12px。
- 后半程步频变化：迷你条形/折线（CSS 或 TrendChart）+ 数值徽标（≤−5% 红/黄警示 + 文字）；−5% 参考线 1px 白 .3。
- 三档预警条目：绿/黄/红 notice，各带文字说明；底部 disclaimer 11px 保留。

### 4.7 trips 行程与复盘
- PageHeader「行程与复盘 / TRIP REVIEW」+ 右侧主按钮「去规划新行程」。
- 行程卡（桌面 2 列等高，移动 1 列）：标题 16/700 + 路线 13 + 日期等宽 11 + 角色徽标（稳妥绿/挑战橙/保底蓝）+ 状态芯片（计划中黄/已完成绿）。展开/收起按 id 保留。
- **计划 vs 实际对比表**：轻量语义表格（或 `wd-table` 映射后），行高 ≥44、表头 11–12px、数字右对齐等宽；列 = 指标/计划/实际/差值；差值 +/− 用语义色（**不照搬股票红绿**：优于计划=绿、低于计划=黄、显著偏差=橙，配文字「超出/不足」）；窄屏卡片化（每指标一行键值）。
- 报告结论与建议：蓝 notice 底，结论 13px + 建议绿字 13px + boundary 11px。
- 补充/编辑实际数据：模态/sheet，数值非负校验；删除二次确认；空态 = 等高线插画 + 「还没有行程」+ 主按钮「去规划新行程」。

### 4.8 account 账号与多端
- **未登录**：居中玻璃卡（桌面左右分栏：左品牌说明 + 右表单，宽 ≤720；移动单列），圆角 24、玻璃 0.86。标签 登录/注册/重置密码（`wd-tabs` 或分段，绿选中）；邮箱输入、验证码 + 60s 倒计时（`wd-count-down` 浅色字，按钮文案「重新获取 (42s)」等宽数字）、密码 ≥8 位 `wd-input show-password` 显隐切换、注册昵称。`devMode=true` 才显示演示提示条（黄 notice，devCode 等宽加粗 + 「填入」链接），生产不显示。429 按 retryAfter 倒计时禁用。
- **已登录**：
  - 资料卡（昵称编辑 + 退出幽灵小）。
  - 我的设备：行高 ≥44，平台芯片 + `current` 绿徽标「当前设备」+ UA 摘要 11px + 时间等宽 + 下线幽灵小（当前设备禁用并说明「本机」）。
  - 多端功能矩阵：4 端卡（h5/desktop/app/mp-weixin），当前端绿描边高亮 + 「当前端」芯片，功能芯片 ≤4 超出 +n。
  - **AI 模型配置卡**（玻璃卡 + 蓝顶边）：来源徽标（默认=灰/我的模型=蓝）；baseUrl/model 输入、API Key `wd-input show-password`（**绝不显示明文**，占位「已配置：sk-…末4，留空则不修改」）；保存(主小)/测试连接(幽灵小，loading→成功含延迟 ms 等宽或失败 message 红)/恢复默认(幽灵小，二次确认)；成功只显示掩码 `sk-…末4` 等宽。
  - 危险区（`wd-collapse` 折叠，红描边）：注销需密码 + 二次确认 + 数据清理说明 12px。
- 401 TOKEN_INVALID 全局清 token 提示一次（`wd-notify` danger），不静默显示旧数据。

---

## 5. 组件状态矩阵（A06，全参数）

### 5.1 按钮 AppButton（三档：lg 44 / md 36 / sm 32；圆角 12/10/10）

| 状态 | 视觉参数 |
| --- | --- |
| default | primary：绿底 `#b8f36b` 深字 `#061006` 700；ghost：底 `rgba(255,255,255,.04)` 字 `#f4f8f2` 描边 `#29323a` 500；danger：底 `rgba(255,123,114,.12)` 字 `#ff7b72` 描边 `rgba(255,123,114,.36)` |
| hover（仅 `@media(hover:hover)`） | 亮度 +4%（`filter: brightness(1.04)`），ghost 描边亮 `#3a464f`；过渡 150ms ease-out |
| active | 下压 1px（`translateY(1px)`），100ms 内可见反馈 |
| focus-visible | 2px 外环 `rgba(184,243,107,.55)`（`--he-focus-ring`），offset 2 |
| disabled | opacity .45 **且阻断点击**（disabled 属性 + 事件守卫），cursor not-allowed |
| loading | **宽度锁定**（渲染前测宽或固定 min-width）+ 小旋转 `wd-loading` 16px + 文案「生成中…」，单飞 |

### 5.2 输入 AppInput / wd-input

| 状态 | 视觉参数 |
| --- | --- |
| default | 底 `rgba(1,3,10,.72)`、描边 `#29323a`、圆角 12、字 13 `#f4f8f2`、高 44（移动）/42（桌面）、内边距 10/12 |
| hover | 描边 `#3a464f` |
| focus | 绿描边 `#b8f36b` + 2px 外环 `rgba(184,243,107,.35)` |
| error | 红描边 `#ff7b72` + 下方 12px 红错误文案（字段下内联，不用 toast） |
| disabled | 字 `#6f8075`、底 `rgba(255,255,255,.02)`、阻断 |
| placeholder | `#6f8075`（对底 ≈4.7:1） |

### 5.3 芯片 AppChip / FilterChip
- 视觉高 24（信息芯片）/32（可选芯片），移动命中区 ≥40×40（透明外扩或 min-height 40）。
- default：描边 `#29323a` 底 `rgba(255,255,255,.03)` 字 `#a7b5aa` 11–12px。
- **选中必须带 ✓ 或加粗**：绿底 `#b8f36b` 深字 `#061006` 700 + ✓（N46）。
- 语义芯片：绿/黄/橙/红/蓝 = 8% 透明底 + 36% 描边 + 本色字，**均带文字**。
- hover（hover:hover）描边亮；active 下压 1px；disabled .45 阻断。

### 5.4 卡片 AppCard
- default：圆角 16、`--he-grad-card` 160°、描边 `#29323a`、`--he-shadow-sm` + 顶部高光 + 底部暗边；内边距 20/14。
- hover（hover:hover）：上浮 2px + 描边亮 `#3a464f` + shadow-md，150ms。
- selected：角色色 2px 顶边 + 内高光 `inset 0 1px 0 rgba(角色色,.25)` + 描边角色色 40%。
- pressed：下压 1px。
- 纪律：同排等高（grid stretch）、底部动作 `margin-top:auto` 对齐（误差 ≤2px）、摘要 ≤2–3 行、每卡芯片 ≤4 超出 +n、标签在上数值在下（A08/N41）。最多两层嵌套（N03）。

### 5.5 模态 AppModal / sheet AppSheet
- 遮罩 `rgba(1,3,10,.72)` + `blur(6px)`；入场 180ms 上滑/淡入 + `scale(.98→1)` ease-out。
- 模态：居中、宽 ≤480、圆角 24、深底 `#0b141b`、shadow-lg；关闭按钮 ≥44×44。
- sheet：底部、顶圆角 24 + 抓手 36×4、`padding-bottom: env(safe-area-inset-bottom)`。
- 焦点：打开移入首字段 + Tab 锁定（H5）、背景滚动锁定、关闭还原焦点到触发按钮；脏检查「放弃修改？」（I11/N58）。
- **模态↔sheet 选型断点 = 768px**（与 3.3 移动断点一致，ux 约定）：≥768 用居中模态、<768 用底部 sheet（gear/trips 表单等）。断点变化时**已打开的弹层不强制关闭**，仅新打开的弹层按当前断点选型；两者共用同一深底/圆角/焦点管理令牌，切换无视觉跳变。

### 5.6 骨架 AppSkeleton
- 底色 `rgba(255,255,255,.04)` + 120° 高光 `rgba(255,255,255,.08)`，1.2s ease-in-out 柔光；**形状同构**（卡片骨架=芯片条+标题条+指标块）；延迟 120ms 出现避免闪烁；禁页面级「加载中…」纯文字（A09/N48）。

### 5.7 空态 AppEmpty / 错误态 AppError
- 空态 = 48–64px 等高线插画（1.5px 线宽、绿/灰双色）+ 15–16px 标题 + 12px 说明 + 1 主按钮。
- 错误 = 图标（`wd-icon` warn）+ 16px 标题 + 13px 中文 `message` + 重试幽灵按钮；不暴露英文堆栈/错误码。
- 空/错/载三者**共用同一版式位置**，切换不跳动（A09）。

**等高线插画 CSS 实现（跨端，纯 CSS，不加载图片）**：3 层嵌套 view 模拟等高线，`border: 1.5px solid`、不规则 border-radius、绿灰双色、`pointer-events:none`：
```css
.contour-art { position: relative; width: 56px; height: 56px; }
.contour-art view { position: absolute; border: 1.5px solid; border-radius: 58% 42% 55% 45% / 48% 55% 45% 52%; }
.contour-art .c1 { inset: 0;    border-color: rgba(167,181,170,.45); }
.contour-art .c2 { inset: 9px;  border-color: rgba(184,243,107,.55); border-radius: 52% 48% 60% 40% / 55% 45% 58% 42%; }
.contour-art .c3 { inset: 19px; border-color: rgba(167,181,170,.4);  border-radius: 45% 55% 48% 52% / 42% 58% 45% 55%; }
```
H5 可换内联 SVG（3 条 `<path>` 闭合波浪线，`stroke-width:1.5`、`stroke-linecap:round`、绿 `#b8f36b` .55 / 灰 `#a7b5aa` .4）；小程序/App 用上面纯 CSS 版（条件编译）。同一图形语言用于页头角标、分隔、轨道弧（A10）。

### 5.8 表格 / 数据条 / 滚动条
- 表格：行高 ≥44、表头 11–12px `--he-muted`、数字右对齐等宽、窄屏卡片化（N47）。
- 数据条：高 6–8、圆角 999、轨道 `rgba(255,255,255,.08)`、填充 90° 语义渐变、阈值 1px `rgba(255,255,255,.3)` 竖线；每图齐备「标题+数值+单位+阈值/对照+一句解释」（A07/N45）。
- H5 滚动条：宽 6px、thumb `rgba(255,255,255,.16)` → hover `.28`、轨道透明。

---

## 6. ui/ 薄封装清单（L05，业务页只用这些）

> 原则：交互控件/反馈一律包 `wd-*`（不重复造轮子）；品牌级视觉（地球/HUD/玻璃舞台/等高线/数据条阈值刻度）自建。主题与 `:deep` 覆盖集中在 index.css 一处。同角色按钮全站只留一套（旧 `he-btn` 最终走 AppButton，不得两种风格混用）。

| 组件 | 内部实现 | props 草案 |
| --- | --- | --- |
| `PageShell` | `wd-config-provider theme=dark :theme-vars` + star-layer + 内容 max 宽 + safe-area + 挂 wd-toast/message-box/notify | `active`（导航高亮）, `version`, `maxWidth?` |
| `PageHeader` | 自建（eyebrow/标题/说明/动作槽） | `eyebrow`, `title`, `desc?`, 槽 `actions`（≤1 主+1 次） |
| `SectionTitle` | 自建（4px 绿竖条 + 18px） | `title`, `size?`(md/lg) |
| `AppButton` | `wd-button`（primary/ghost/danger/text 映射）+ loading 锁宽 + 单飞守卫 | `variant`(primary/ghost/danger/text), `size`(lg/md/sm), `loading`, `disabled`, `block?`, `icon?` |
| `AppCard` | 自建渐变玻璃卡（L06 品牌级） | `selected?`, `role?`(steady/challenge/bailout), `hoverable?`, `padding?` |
| `AppTag` | `wd-tag`（round/plain，语义色走主题变量） | `tone`(accent/warn/caution/danger/info/neutral), `plain?`, `size?` |
| `AppChip` / `FilterChip` | 自建可选芯片（选中 ✓+加粗）或 `wd-tag` 可点态 | `selected`, `label`, `tone?`, `disabled?`, emits `change` |
| `AppNotice` | `wd-notice-bar`（wrap，三色深底映射） | `tone`(info/warn/danger/ok), `text`, `closable?` |
| `AppSheet` | `wd-popup position=bottom` + 抓手 + safe-area + 焦点管理 | `modelValue`, `title?`, `height?`, emits `close` |
| `AppModal` | `wd-popup position=center`（表单）/ `wd-message-box`（确认） | `modelValue`, `title`, `width?`, `confirmText?`, `cancelText?`, `danger?` |
| `AppSkeleton` | `wd-skeleton`（主题化、同构） | `rows?`, `variant`(card/list/detail/metric) |
| `AppEmpty` | 等高线插画 + 标题/说明/CTA（基于 `wd-status-tip` 或自建） | `title`, `desc?`, `ctaText?`, emits `cta` |
| `AppError` | 图标+标题+message+重试 | `message`, `retryText?`, emits `retry` |
| `MetricTile` | 自建（标签在上/等宽值在下/单位） | `label`, `value`, `unit?`, `tone?`, `size?`(md/lg), `alert?` |
| `ProgressBar` | 自建 CSS 渐变条 + 阈值刻度（L06 品牌级，wd-progress 无法做阈值刻度）；简单进度可用 `wd-progress` | `value`, `max`, `tone`, `thresholds?`(数组), `height?`(6/8), `label?` |
| `ScoreRing` | `wd-circle`（五维分/检查单进度环） | `value`, `max`, `size?`, `tone?` |
| `BalanceBar` | 自建 BI 左绿右蓝 + ±0.1 阈值（L06） | `left`, `right`, `threshold?`(0.1) |
| `DataTable` | 轻量语义表格（或 `wd-table` 映射），行高 ≥44/数字右对齐 | `columns`, `rows`, `align?`, `compact?` |
| `TrendChart` | 可选 `@qiun/ucharts` 封装（仅海拔/步频折线确需时）；超 2MB 或异常降级 CSS/Canvas | `points`, `type`(line/area), `height?` |
| `VersionPill` | 自建等宽小胶囊 `v0.0.3 · TEST` | `version`, `stage?` |
| `KeyValueRow` | 自建键值行（键 74px 次要/值正文） | `label`, `value`, `mono?` |

---

## 7. 装饰预算与品牌记忆点（A04/A10）

| 装饰 | 实现 | 透明度/尺寸上限 |
| --- | --- | --- |
| 星空 | 纯 CSS radial-gradient 多点（沿用 `.star-layer`，不加载图片） | opacity ≤0.5，点 1–1.5px，`pointer-events:none` |
| 等高线 | 纯 CSS 嵌套不规则 border-radius 环 / 内联 SVG 波浪线 | opacity ≤0.06（N43 红线 0.12），线宽 1–1.5px 圆头 |
| 经纬网格 | CSS repeating-linear-gradient | ≤0.05，`pointer-events:none` |
| 噪点 | CSS 细密 radial 点阵 | ≤0.04 |
| 地球大气辉光 | 径向渐变（蓝 .16 → 绿 .08 → 透明） | 每视口唯一大辉光，D×1.5 |
| 轨道刻度弧 | 1px 虚线椭圆 rotate(-18deg) scaleY(.42) | `rgba(255,255,255,.14)`，D×1.28，静止 |
| 地球入场 | 包裹层一次性 260ms `opacity 0→1 + scale(.96→1)` ease-out | 完成后静止，无自转/呼吸（N49） |
| 版本胶囊 | 等宽 11px、padding 3/8、圆角 999、绿 8% 底 + 32% 描边、字距 .02em | 文案 `v0.0.3 · TEST`（等宽，N49） |
| 品牌图标 | 沿用 AppNav 现有 `uni-icons map` 品牌方块，不重画 logo | 42px（移动 36） |
| 图形语言 | 等高线/经纬刻度/坐标十字/罗盘刻度/海拔标尺，1–1.5px 圆头线 | 用于页头角标、空态、分隔、轨道弧 |

微文案克制给行动，不堆感叹号；光源左上 45°；卡片顶部 1px 高光 `rgba(255,255,255,.08)` + 底部 1px 暗边。

---

## 8. 反模式自查清单（工程师落地逐条核对，N01–N16 / N40–N50）

**视觉（N01–N09）**
- [ ] N01 全站无默认蓝 `#4D80F0` / 紫粉渐变；只用第 1 节色板；wot 主题变量已强制映射（2.2）。
- [ ] N02 无 emoji 图标、无外链 CDN/图片/字体；仅 uni-icons / wd-icon / 内联 CSS/SVG。
- [ ] N03 无直角裸卡/纯色平涂卡；圆角 12/16/24；渐变+描边+两层阴影；嵌套 ≤2 层。
- [ ] N04 无大面积渐变文字/霓虹外发光/扫描线压正文；强调色小面积；装饰低对比且 `pointer-events:none`。
- [ ] N05 正文 ≥13px、最小字号 ≥11px；正文对比 ≥4.5:1；无大面积纯白 `#fff`。
- [ ] N06 每屏 ≤1 主 CTA（首页 HUD 1 个绿实心）；次级用幽灵/危险，不全做绿实心。
- [ ] N07 动效 150–250ms ease-out、入场 ≤400ms；无无限循环（锚点脉冲除外且 reduced-motion 关闭）。
- [ ] N08 地球保留 NASA Blue Marble 纹理，不更换/拉伸/低清化。
- [ ] N09 移动端无复杂动画/无 DOM 动画库；条件编译 + 轻量 CSS 过渡。

**布局（N10–N16）**
- [ ] N10 地球满幅舞台居中，非塞回卡片/缩成装饰。
- [ ] N11 桌面 HUD 不压球心/选中锚点（HUD 右缘 ≤ 地球左缘 −12px，3.2 公式）。
- [ ] N12 移动 sheet 遮地球 ≤1/3（48px / 直径），锚点可点。
- [ ] N13 任何断点无横向滚动条/溢出（`box-sizing`、`min-width:0`、`min()` 宽）。
- [ ] N14 无写死像素宽导致 360px 溢出；不用 `100vw` 引滚动条；断点 960/768/560。
- [ ] N15 刘海/Home 指示条留白 `env(safe-area-inset-*)`。
- [ ] N16 导航拓扑不变、8 页可达、首页默认入口、高亮正确。

**美学（N40–N50）**
- [ ] N40 每屏 1 焦点 + 1 绿实心主按钮；强调色不铺大背景。
- [ ] N41 同排卡等高（差 ≤1px）、底部按钮对齐（误差 ≤2px）、摘要 2–3 行。
- [ ] N42 同角色组件跨页规格一致；无临时 hex/魔法数字/零散字号（15/17/19.5）；字号 9 档。
- [ ] N43 等高线 ≤0.06（红线 0.12）、噪点 ≤0.04、每视口 1 主辉光 + 1 弱装饰、装饰不拦截点击。
- [ ] N44 玻璃压亮地球蒙层 ≥0.82（取 0.92 + 局部 scrim），逐块对比 ≥4.5:1。
- [ ] N45 图表五件套（标题/数值/单位/阈值/解释）齐全；语义色全站唯一。
- [ ] N46 状态颜色+文字+图形三重编码；徽标与数据一致（0 关注不标红）。
- [ ] N47 表格行高 ≥44、数字右对齐、表头 11–12、窄屏卡片化。
- [ ] N48 空态有插画+标题+说明+CTA；错误中文 message+重试（无英文堆栈）；加载同构骨架 1.2s 柔光（无纯文字/高频闪）。
- [ ] N49 地球 260ms 入场后静止（无硬闪/自转/呼吸）；版本等宽；正文 `max-width:36em`；中文标题字距 ≤0.05em。
- [ ] N50 hover 包 `@media(hover:hover)`；按压 1px 反馈；disabled 阻断；loading 锁宽；`:focus-visible` 2px 环。

---

## 9. 工程师落地坑位速查（务必先读）

1. **wot 键名是 camelCase**，运行时转 `--wot-` kebab；值必须字符串。分段器选中背景官方拼写 `segmentedItemAcitveBg`（acitve），勿改。
2. **notice-bar / picker-mask / table 无暗黑分支**，必须显式覆盖浅底/白渐变（2.2 已给），否则深色下白块。
3. **暗黑分段器选中文字**官方取 `darkColor`（近白）压绿底 → 必须 2.4-1 的 `:deep` 深字补丁。
4. **wd-toast/message-box/notify 必须在 config-provider 子树内**（每页 PageShell 挂一份）才继承主题变量。
5. **API Key 用 `wd-input show-password`**，不要用 `wd-password-input`（那是 6 位验证码格子）；全程只显示掩码 `sk-…末4`，不入日志（N25/N60）。
6. **不用 wd-calendar/col-picker/slider**（内置硬编码蓝渐变）；日期用 wd-datetime-picker。
7. **ExploreGlobe 用方案 B**（1 个 maxDiameter prop + resize 高度 + cy + r 三处展示层常量 + 复位信号分支），四个投影/交互 .ts 与 nextTick/降采样/锚点逻辑一律不动（N28）。方案 A 在 1024×768 会因 width<600 分支球心落到 60% 而审计失败。**复位 = `requestGlobeZoom(0)`**：watch 回调加 `factor===0 → 现有 reset()` 分支，`globe-control.ts` 不动（ux I04 约定，见 3.4-5）。
8. **HUD 蒙层取 0.92 + 局部 scrim**（不是 0.82 下限），否则 11px 次要字压亮冰面达不到 4.5:1（N44）。
9. **旧零散字号必改**：section-title 15→18、metric 19→28/22、brand-name 19→18、option-name 15→16、globe-credit/elev-axis 10→11（N42/N05）。
10. **he-card 圆角 18→16、背景 180°→160°、单层阴影→两层+高光**；glass blur 14→16 saturate120%。
11. **非首页 app-page 三辉光改单弱辉光**（A04/N43）；首页辉光只留给地球。
12. **easycom 单字段合并两条规则**；sass 锁 1.77.8；不装构建插件；改完触发页面重编译。
13. **小程序 backdrop-filter 不支持**自动降级纯半透明（蒙层值已达标），不报错；H5 专属代码包 `#ifdef H5`（N32）。
14. **数据条阈值刻度/BI 条/等高线插画自建**（L06 品牌级），wd-progress 做不了阈值竖线；简单进度才用 wd-progress/wd-circle。
15. **对比度/字号/触控/令牌一致性**最终由步骤 3.5 Playwright 实测裁决，本文档给的是目标值，落地后必须复测（N35/N38）。
16. **模态↔sheet 断点 768px**（gear/trips 表单）：≥768 模态、<768 sheet；断点变化不强制关闭已打开弹层，仅新打开按当前断点选型（ux 约定，见 5.5）。

---

*本规范为 v4 视觉唯一来源；与体验规范（Phase 2）冲突时以 v4 提示词原文裁决。所有数值均为可直接落地的目标态，工程师复制第 1.2 节 CSS 与第 2.2 节 themeVars 即可起步。*