# 风格 B「山野汽水 Alpine Pop」前端重构实现记录（2026-12-22）

- 依据：`docs/ui-v5-preview/prompt-B-山野汽水-开发提示词.md`、`B-山野汽水-{desktop,mobile,tokens}.png`、`src/style-b.html`。
- 令牌：`01-客户端多端/pc-web/src/styles/index.css` 中 `--he-*` 已整体替换为 B 浅色值（奶油 #F6F1E3 / 纸白 #FFFDF7 / 墨绿 #14261C / 森林绿 #1D7A45 / 叶绿 #3FBF63 / 青柠 #C6F36B / 汽水橙 #FF6B3A / 柠檬黄 #FFD43B / 苏打蓝 #8AD6F0），并新增 `--ap-*` 令牌、圆点底纹、右上柠檬黄大圆、橙色 3px focus ring、无模糊硬投影（2/4/6px）。
- wot 主题：`src/theme/wot-theme.ts` 改为浅色映射（主按钮橙 #FF6B3A + 墨字，危险 #E5484D，信息 #2F9FD6/#8AD6F0），并集中覆盖 `wd-segmented` / `wd-notice-bar` / `wd-input` / `wd-popup` 等。
- 地球：新增 `components/globe/alpine-globe-texture.ts`（程序化 1024×512 等距圆柱扁平贴图：海洋渐变 + 简化大陆 + 3px 墨绿轮廓 + 淡经纬网；768×384 移动采样，离屏缓存）；重写 `earth-texture-renderer.ts` 为扁平采样 + 左上白色高光 + 1px 抗锯齿，去掉星空/大气蓝光/压暗；重写 `ExploreGlobe.vue`：天空舞台透明叠加、4px 墨线 CSS 外轮廓、Canvas2D 圆形锚点 + 选中脉动光环（仅 1 秒，静止不呼吸）+ 大圆白虚线、拖拽惯性、滚轮/双指缩放、点击锚点（44px 最近命中）、键盘方向键与 +/-/0、空闲 4 秒后 2.86°/s 自转（reduced-motion 与不可见时暂停）、DPR=2 等效 640/384 纹理与 192/144 预览；小程序分支保留 uni-canvas 基础锚点绘制。
- 页面：`pages/index/index.vue` 桌面两栏 hero（大标题/输入条/示例胶囊/四功能块/信任行 + 706×508 天空舞台与贴纸/三方案卡/当前路线条），手机首页（问候+天空舞台+推荐路线卡+天气卡）；`AppNav.vue` 桌面单行顶栏（品牌/导航/版本与演示胶囊/天气/登录/头像）与手机底部悬浮胶囊 nav；其余页面通过全局覆盖层 + 组件封装切到浅色 B 风格（按钮/卡片/芯片/输入/弹窗/分段/提示/指标/表格/空态/骨架），路线库新增 16:9 SVG 山景封面。
- 约束：未改接口契约/后端/版本号；未新建分支或提交推送；demo 标识保留；文案红线保留；`pages/ui-v5-preview/src/style-b.html` 未修改（直接移植其令牌与写法）。
