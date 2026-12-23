# 山野智途 v0.5 融合开发提示词（地球即入口 + Agent 多模态 + 路线/装备/论坛 + 多主题）

> 用法：整段复制给开发会话。v0.5 = v0.4 融合提示词（山野汽水视觉 + 移动端信息架构重构 + 可缩放地球/2D 街道图/落地镜头 + 路线库合并行程 + 论坛 + 多主题 + Agent 联网装备推荐）＋ 2026-12-23 新增的 **Agent 多模态扩展（拍照识别装备入库 + 语音输入）**。详细字段与验收见 `requirements-v0.4.md` 与 `requirements-v0.5-agent-multimodal.md`（本提示词已自包含，可直接执行；若开发会话已按 v0.4 开工，只需追加执行 P5 并按 P6 补测）。

```text
【任务总览】
在「山野智途」现有 uni-app 多端前端（01-客户端多端/pc-web/）与 FastAPI 后端（03-业务服务集群/backend/）上完成一次融合升级，分 6 个阶段顺序执行、每阶段可独立验收：
P1 多主题底座 + 「我的/设置」页（主题选择器）；
P2 信息架构重构（5 个底栏：地球 / 规划 / 路线 / 装备 / 论坛；行程并入路线；原行程页改论坛；足垫保留）；
P3 地球页改造：上半可旋转 3D 地球（可连续放大过渡为 2D 街道平面，点锚点从高空俯冲到街道）+ 下半 Agent 对话（删除地球下方静态路线名文字）；
P4 后端与演示层扩展：用户路线库、推荐装备库 + Agent 联网搜索装备、论坛 API、Agent 对话历史与偏好、Agent 对话响应结构化推荐；
P5 Agent 多模态扩展：拍照识别装备入库（调用平台 DeepSeek 多模态模型 → 可编辑确认卡 → 写入装备台账）+ Agent 语音输入（录音 → 大模型转写 → 回填输入框）；
P6 全量自测（类型检查、pytest、H5/小程序构建、桌面/手机截图、地球交互与多模态流程自动化验证）并更新交接文档。
全程先改共享底座（令牌/主题/组件/路由/接口封装），再改页面；保持视觉为「山野汽水 Alpine Pop」（粗墨线 + 硬投影 + 大圆角 + 扁平插画），且所有视觉元素（含地球贴图、2D 地图、插画）必须跟随当前主题。

【工作区与必读（先读再动手）】
- 仓库根目录 /Volumes/共享工作区/山野智途（唯一仓库 hiking-earth/Satoshi-Yamano，唯一分支 main）。先读 AGENTS.md。
- 需求规格：00-产品与架构设计/docs/v0.4-restructure/requirements-v0.4.md（信息架构、页面规格、主题表、接口表、验收清单）。
- 多模态增补规格：00-产品与架构设计/docs/v0.4-restructure/requirements-v0.5-agent-multimodal.md（拍照识装备 JSON 字段、语音输入状态机、错误码、限流、隐私与验收）。
- 视觉基准：00-产品与架构设计/docs/ui-v5-preview/B-山野汽水-{desktop,mobile,tokens}.png 与 src/style-b.html（当前已落地的山野汽水令牌与组件）；多主题参考 src/style-{a,c,d,e,f,g}.html 的色板/圆角/阴影/字体（A 夜行荧光 dark、C 晨雾薄荷 light、D 酸感机能 light、E 落日山脊 dark、F 山野杂志 light、G 泡泡森林 light）。
- 交互/边界基线：00-产品与架构设计/PRD-v0.3.md、API-CONTRACTS-v0.3.md、docs/ui-v4/02-ux-spec.md、HANDOFF-v0.3.md。
- 现有实现：src/pages/{index,plan,routes,route,gear,insole,trips,account,not-found}、src/components/{globe/*,ui/*,AppNav.vue,AgentBox.vue,PageShell.vue...}、src/styles/index.css（--he-*/--ap-* 浅色令牌）、src/theme/wot-theme.ts、src/store/*、src/api/*、src/demo/*（DEV 拦截，VITE_DEMO=0 关闭）、src/types.ts、pages.json。
- 参考素材：地球缩放/落地镜头参考 用户提供的高德截图与视频（3D 地球 → 连续放大 → 卫星/街区 → 街道俯拍；2D 平面含路网、POI 标注、右侧缩放/图层按钮、比例尺）。旧版「徒步地球」交互可对照标签 archive/pre-rebuild-20261220。

【现状基线（不要重复造轮子）】
- 山野汽水主题已落地：--he-*/--ap-* 浅色令牌、硬投影、wot 浅色映射、AppNav 桌面顶栏 + 手机底部 5 项胶囊（探索/规划/装备/足垫/我的）。
- 3D 地球已改造：components/globe/ExploreGlobe.vue（扁平卡通贴图 alpine-globe-texture.ts、拖拽惯性、滚轮/双指缩放、锚点点击、键盘、空闲自转、reduced-motion 暂停、选中 1 秒脉冲）；earth-texture-renderer.ts 扁平采样；globe-projection.ts / globe-input.ts 投影与输入数学；路由 seed 坐标字段为 center（写 getRouteLatLon 适配数组/对象两种形态）。
- 现有 Agent：POST /api/agent/chat 返回 {reply, mode, model, trace, generatedAt, plan?}，规则工具 + DSH SDK / 自定义 OpenAI 摘要；AgentBox 仅在部分页面使用。
- 装备台账：POST /api/gear 字段 name/category/brand/size/purchaseDate/notes/purchasePrice/uses/distanceKm/washCount；类别固定 10 类 GEAR_CATEGORIES=[鞋靴,鞋垫,匹配袜,背负,服装,照明,导航,急救,露营,其他]；健康阈值不变。
- 模型配置现状：后端 config.py 已有 DEEPSEEK_API_KEY / DEEPSEEK_BASE_URL / DSH_* / DASHSCOPE_* / LLM_*；尚无视觉（VISION_*）与语音（ASR_*）配置及 /api/agent/gear-scan、/api/agent/transcribe、/api/gear/bulk 接口，也无前端录音/拍照组件。

【硬约束】
1. 不改已有接口的既有字段语义；新能力一律新增接口或可选字段，写接口用 PUT（兼容 PATCH）。后端保持 FastAPI + Pydantic v2 + SQLite，业务逻辑进 app/services/，路由进 app/routers/。
2. 不新建仓库、分支、tag、fork、第二份 clone；不改远端；不提交/推送，除非用户明确要求；不删除 0–12 层目录骨架；新文件按层归位。
3. 技术栈不变：uni-app 3 + Vue 3.4 + TS + Vite 5 + uni-ui / wot-design-uni；一套代码兼容 H5、微信小程序（AppID wx73248e013d48b534）、Tauri 桌面端；禁止依赖 DOM 专属 API 而不做条件编译；无外链字体/emoji 图标；界面图片与图标用内联 SVG/Canvas/主题化插画。
4. 版本号暂保持 v0.0.3；同步更新 00-产品与架构设计/HANDOFF-v0.3.md、API-CONTRACTS-v0.3.md、PRD-v0.3.md、12-运营与迭代闭环/CHANGELOG-v0.3.md。
5. 文案红线：足垫非医疗器械（禁止诊断/治疗/预防/保命）；平台不是导航/向导/救援机构；2D 地图与落点只作行前选线示意，界面常驻「非导航用途 · 数据 © OpenStreetMap contributors」或「示意地图」；推荐必须展示来源、更新时间/抓取时间、不确定项与适用边界；示例路线需向官方复核；AI 推荐不得编造价格/链接/开放状态；演示模式徽标与提示保留。
6. 可访问性：正文 ≥12px（标注 ≥11px），触控目标 ≥44px，橙色 3px focus-visible 焦点环，prefers-reduced-motion 下关闭自转/飞行改为 350ms 淡入；暗色主题下正文对比 ≥7:1、次要 ≥4.5:1。
7. 所有 .ts/.vue/.py/.css 开头保留中文职责注释；重要逻辑（缩放阈值、镜头参数、主题映射、推荐去重、权限校验）写中文注释说明为什么与边界。
8. 不用原生 alert/confirm；不引入需要密钥才能工作的硬依赖：联网搜索、地图瓦片、LLM 全部「可配置 + 失败降级」。
9. 多模态红线：图片与音频只在后端请求内存中处理，用后即删，不写 SQLite、不落盘、不写日志正文/不记录 base64、不对外公开；视觉/语音模型只由后端用官方 openai SDK 调用，密钥只放环境变量，前端永不持有；未配置、超时、限流或返回不可解析时必须明确报错并给手动填写/键盘输入降级，绝不编造识别结果或转写文本；识别结果必须经用户勾选确认才写入台账；模型名由环境变量配置（默认复用 DeepSeek 多模态配置），不得在代码里写死不可用的型号。

【P1 多主题底座 + 我的/设置页】
- 新建 src/theme/themes.ts 主题注册表：alpine-pop 山野汽水（light，ready，默认）、trail-neon 夜行荧光（dark，ready）、mist-mint 晨雾薄荷（light，ready）、sunset-ridge 落日山脊（dark，coming）、acid-cargo 酸感机能（light，coming）、editorial-zine 山野杂志（light，coming）、clay-pop 泡泡森林（light，coming）。每条含 id/name/enName/mode/status/description/swatch[5]/tokens（颜色、圆角、描边、硬投影、纹理、插画色）/globe（海洋渐变、陆地渐变、轮廓、航线、锚点）/map（background/water/park/roadMajor/roadMinor/roadCase/label/labelHalo/poi）/wot 映射。
- src/styles/themes.css（或并入 index.css）：:root,[data-theme="alpine-pop"]{现有 B 令牌}、[data-theme="trail-neon"]{深空 #040b08/面板 #112a1c/青柠 #c9ff4f/正文 #f2f8ed/橙 #ff8a4c/蓝 #5fd3ff/黄 #ffd45e，字体与硬投影按 style-a}、[data-theme="mist-mint"]{薄荷渐变底 #eaf8f0→#e3f2fa/玻璃白卡/墨绿 #0b231b/翡翠 #0e8a57/青柠 #b9f36b/天青 #7cc8f2/暖黄 #ffd76a，圆角 26 柔和投影按 style-c}。暗色主题必须覆盖页面底、卡片、输入框、弹窗、toast、底栏、地球舞台、地图与焦点环。
- src/store/theme.ts：currentThemeId、initTheme()（读 uni.getStorageSync('syzt_theme')，默认 alpine-pop；登录时尝试 GET /api/account/preferences 合并）、setTheme(id)（写缓存 + 若登录 PUT /api/account/preferences {theme}）。PageShell/App.vue 根节点绑定 :data-theme 与 :data-mode，并 uni.setNavigationBarColor 同步；切换 200ms 过渡，reduced-motion 无过渡。
- wot 主题：src/theme/wot-theme.ts 改为 buildWotTheme(theme) 并随当前主题传入 wd-config-provider。
- 主题化地球与地图：alpine-globe-texture.ts 改为接受 theme.globe 调色板并缓存各主题离屏贴图；地球舞台的天空/太阳/山丘/云朵颜色改用 CSS 变量或主题色；地图样式与 Canvas 示意地图由 theme.map 生成。
- 审计并清除页面/组件内硬编码颜色（index 页 SVG、各页样式块），全部走 --he-*/--ap-* 变量；用 grep 检查。
- 「我的/设置」页（pages/account/account，标题改「我的」）：登录/注册/重置（现有逻辑不动）→ 已登录资料卡 + 列表：外观主题（显示当前主题名 + 5 色缩略 → 打开主题选择 Sheet/子页：主题卡网格含色板、地球小圆、中英文名、明暗标签、当前使用徽标，点击即时切换并保存；coming 主题置灰标「敬请期待」；底部提示「主题同时作用于地球、地图与插画」）、足垫数据入口、AI 模型配置（保留现有）、账号与安全（改昵称/设备管理/退出/注销）、隐私与边界、关于 v0.0.3。

【P2 信息架构与页面重构】
- pages.json：新增 pages/forum/forum（navigationBarTitleText 论坛）、pages/forum/detail、pages/forum/compose、pages/trip/detail；pages/trips/trips 保留为重定向页（onLoad 立即 uni.redirectTo 到 /pages/routes/routes?tab=trips），或直接改为论坛并保留旧路径重定向；更新 globalStyle 背景为当前默认奶油色。
- AppNav 底栏 5 项：地球(pages/index/index)、规划(pages/plan/plan)、路线(pages/routes/routes)、装备(pages/gear/gear)、论坛(pages/forum/forum)；顶部右侧头像 → 我的；桌面顶栏同步为 地球/规划/路线/装备/论坛 + 右侧天气、我的；足垫不占底栏。
- 路线页 pages/routes/routes（核心合并）：页头「路线」+ 搜索框（路线名/地区/关键词，回车/输入 400ms 防抖，跨路线库与我的路线）+ 分段控件 [路线库 | 我的路线 | 行程]。
  · 路线库：筛选胶囊（运动类型/难度/时长/地区）+ 现有路线卡（封面/评分贴纸/来源/更新时间）+ 右上收藏按钮（→ 我的路线 source=favorite）；空态/错误/骨架。
  · 我的路线：来源胶囊 [全部|收藏|AI 推荐|手动规划]；卡片带来源标签、评分、时间；操作 查看详情 / 再次规划 / 在地球上查看（跳 index 带 ?focusRouteId=）/ 删除（二次确认）；空态引导去地球或规划。
  · 行程：原 trips 列表/新建/复盘逻辑抽为组件复用：行程卡（标题/路线/日期/状态/计划 vs 实际摘要）+ 新建行程 + 复盘详情（pages/trip/detail：实际里程/爬升/耗时/舒适度/问题、对比条、改进建议、11px 边界声明、编辑/删除）；支持 ?tab=trips 直达。
- 规划页 pages/plan/plan（精简手动规划）：页头「规划」+ 一行副标题；首屏一张表单卡：运动类型胶囊（7 类）、时长分段（半日 4h/1 日/2 日+）、日期、体能（新手/进阶/强）、同行（独自/朋友/亲子）、预算、风险偏好；折叠「更多选项」：已有装备多选、紧急联系人；主按钮「生成三套方案」。提交后同页切换结果：三套方案横卡（稳妥/挑战/保底：评分/里程/爬升/耗时/一句话理由）→ 选中展开五维评分条 + 理由 + 风险提示；折叠面板收纳 装备清单/检查单/应急卡/天气窗口/边界声明；操作「保存到我的路线」（POST /api/me/routes source=manual）与「查看路线详情」。去掉冗长营销文案。
- 装备页 pages/gear/gear：页头「装备」+ 分段 [我的装备 | 推荐装备库]。我的装备保留现有台账全部功能与阈值（鞋靴 450/650km、鞋垫 70/100 次、匹配袜 30/45 洗、其他 ≥200 次关注）；推荐装备库：搜索 + 类别 + 来源筛选（全部/AI 联网/论坛收录/内置），卡片含名称、类别、参考价区间、推荐理由、来源徽标与来源链接（外链 rel=noopener noreferrer 并提示离开本站）、抓取/收录时间、不确定提示、操作（加入我的台账 / 想买 / 忽略）；AI 卡标「AI 联网检索 · 请以商家页面为准」，论坛卡显示作者与帖子入口。
- 论坛 pages/forum/forum（替代原行程 Tab）：页头「论坛」+ 搜索 + 分类胶囊（全部/推荐装备/路线分享/经验问答）+ 排序（最新/热门）+ 信息流卡片（头像/昵称/时间/分类/标题/摘要/标签/关联路线或装备小卡/点赞/评论）+ 右下悬浮「发帖」贴纸按钮；详情页含正文、关联卡、点赞、评论列表与输入框、举报；发帖页含标题、分类、正文≥10 字、最多 5 标签、关联路线（可选）、关联装备名（可选）；游客只读，互动需登录（跳登录并回跳）；「推荐装备」帖详情有「收录到装备库」按钮（POST /api/gear/recommendations/from-post）；发帖/评论做基础敏感词与医疗宣称拦截。
- 足垫 pages/insole/insole：功能、图表、阈值、免责声明不动；仅确保从「我的」与首页快捷贴纸可达，并自动继承主题变量（替换硬编码色）。
- 桌面端同步适配：路线/装备/论坛使用更宽容器与多列网格；地球页左右分栏（左舞台 + 右 Agent 面板 420px）。

【P3 地球页：Agent 对话 + 3D→2D 街道图 + 落地镜头】
A. 页面结构（pages/index/index 重写为「地球 + 对话」）：
- 删除地球下方所有静态路线名胶囊/「嵩山三皇寨」等文字与旧示例/推荐路线卡。
- 移动端：顶部地球舞台约 48vh（含贴纸控件），下方 Agent 面板（顶部圆角 28、2px 墨线、上硬投影、纸白底）：标题行「山野搭子 · AI 路线助手」+ 模式胶囊（规则引擎/DSH/自定义模型）+ 新对话/历史按钮；消息区（空态 3 条通用引导：如「周末半天新手徒步，帮我挑条线」「去山里两天要带什么装备」「查一下这周末天气窗口」，不写具体路线名）；底部输入行（快捷加号、输入框 maxlength 500、橙色发送按钮，发送中禁用）。键盘弹起时面板自适应，舞台可压缩到 34vh。
- 桌面端：左 58% 舞台 + 右 420px Agent 卡片，同一套消息组件。
- 消息类型：text、route-card（路线名/评分/里程/爬升/耗时/推荐理由/来源与更新时间/按钮：查看详情、在地球上查看、收录到我的路线）、gear-card（名称/类别/参考价区间/理由/来源链接/抓取时间/AI 联网或内置库徽标/不确定提示/按钮：收录到装备库、想买）、plan-card（稳妥/挑战/保底 mini 对比 + 去规划）、follow-up chips；发送中显示三点打字气泡；失败显示重试。
- 会话：POST /api/agent/chat（沿用），加载历史 GET /api/agent/messages，新对话 DELETE /api/agent/messages；本地缓存最近 50 条；响应兼容旧字段。
- 地图联动：响应 recommendations.routes[] 中 inLibrary=true 且经纬度有效的路线 → 在地球/地图打点（贴纸标签：名称+评分），自动转动/缩放使全部点入视野，选中第一条；用户点 route-card「在地球上查看」或锚点 → 触发落地镜头（见 C）。不在库内路线不打点并在卡片标注「示例库暂无此路线」。gear[] 自动写入推荐装备库并可在卡片一键收录。
B. 3D 地球 ↔ 2D 街道图（新建 components/map/MapStage.vue 统一管理，ExploreGlobe 保留为其 3D 渲染层）：
- 单一虚拟缩放 z：3D 球体 z∈[1,5.2]；过渡 z∈[5.2,6.4] 交叉淡入淡出 350ms；2D 地图 z∈[6.4,18]；缩回 z≤6.0 切回 3D（回差防抖）。切换瞬间用当前中心经纬度与映射 mapZoom=2.2+(z-1)*1.55 初始化 2D 地图，保证视觉中心不跳。
- 3D 阶段沿用现有拖拽惯性、滚轮/双指缩放、键盘、自转、锚点命中与选中脉冲；把现有最大缩放扩展到 5.2 并在接近上限时显示放大镜提示/比例尺；缩放手势以手势中点为焦点。
- 2D 地图（H5/Tauri）：动态 import('maplibre-gl')（Vite 分包，不增首屏体积），样式由 theme.map 生成（自定义 style JSON：背景奶油、水系 #BFE9F7、公园 #C6F36B、主干道橙 #FF6B3A/柠檬黄 #FFD43B、支路纸白、描边墨绿 #14261C、标注 PingFang SC 墨绿带纸白 halo、POI 圆点；道路分级 zoom 规则）；瓦片源由 VITE_MAP_STYLE_URL/VITE_MAP_TILE_URL 配置（默认 OpenFreeMap 矢量瓦片，可换 OSM/Carto 栅格，保留署名）；加载失败/离线/演示模式自动降级到内置「主题化示意街道图」Canvas 渲染器（同一套 theme.map 色板：奶油底、绿色公园块、天空蓝水系、橙/黄主干道+白色支路+墨绿描边、路名标注、POI 圆点、街区纹理；按中心经纬度与 z 生成确定性的示意路网与少量真实感街名如「香山路 / 煤厂街 / 买卖街」，不伪造真实导航数据，左下角标注「示意地图 · 非导航用途」）。两者实现同一接口：setCenter/getCenter/setZoom/getZoom/flyTo/on('move')/destroy。
- 微信小程序：优先 uni <map>（markers/include-points）或直接使用同一 Canvas 示意街道图渲染器（条件编译），确保 build:mp-weixin 通过；2D 地图与 3D 球都能显示打点与落点卡。
- 2D 手势：单指平移、双指捏合以手势中点为焦点、双击放大、滚轮以指针为焦点缩放、桌面拖拽；右侧竖排贴纸控件（+ / − / 3D·2D 切换 / 复位定位），左下比例尺（5000/2000/1000/500/200/100/50 米随 z 切换）+ 指北针；右下角常驻地图署名。
- 动画与性能：2D 模式下暂停球体 rAF；MapLibre 单例复用；DPR≤2；reduced-motion 下切换仅淡入。
C. 落地镜头 flyTo（点击锚点 / 推荐卡「在地球上查看」/ 搜索结果）：
- 总时长 2.4s（reduced-motion 350ms 淡入）：0–12% 轻微后拉 z−0.15 并开始倾斜；12–82% 沿弧线加速俯冲到目标，z→16.2、pitch 0→52°、bearing 0→−12°，中心经纬度缓动收敛（从 3D 触发时先快速到切换点再进入 2D，全程连续不闪切）；82–100% 回弹（zoom 16.2−0.15→16.2，pitch 52°→45°）落定；缓动 easeInOutCubic。
- 落定后显示落点 Pin + 落点卡（移动端底部 Sheet / 桌面右下浮卡）：名称、所属路线/地点、里程、评分、来源与更新时间、不确定提示、按钮（查看路线详情 / 用这条路规划 / 收录到我的路线 / 返回地球）。点「3D·2D」或「返回地球」反向飞回 1.2s 并切回 3D，保持当前经纬度朝向。
- 任何飞行动画可被用户手势打断；打断后停在当前视角。
D. 无障碍：锚点可 Tab 聚焦 + Enter；+/- 缩放、方向键平移、0 复位、G 切换 3D/2D；焦点环橙色 3px。

【P4 后端 / Agent / 演示层】
- 数据表（app/services/store.py 或新模块，注意现有 SQLite 初始化迁移幂等）：user_routes、gear_recommendations、forum_posts、forum_comments、forum_likes、agent_messages、user_preferences。
- 新接口（均写进 API-CONTRACTS-v0.3.md 与 OpenAPI）：
  GET /api/routes?q=&activity=&difficulty=&duration=&region=（无参数保持旧行为）；GET/POST /api/me/routes、PUT/DELETE /api/me/routes/{id}（source: ai|manual|favorite，owner 按现有匿名 clientId/登录用户规则）；GET/POST /api/gear/recommendations、PUT /api/gear/recommendations/{id}（status: active|wishlist|ignored|owned）、POST /api/gear/recommendations/from-post；GET/POST /api/forum/posts、GET/PUT/DELETE /api/forum/posts/{id}、POST/DELETE /api/forum/posts/{id}/like、GET/POST /api/forum/posts/{id}/comments、DELETE /api/forum/comments/{id}、POST /api/forum/posts/{id}/report；GET/DELETE /api/agent/messages；GET/PUT /api/account/preferences {theme}；POST /api/agent/chat 响应新增可选 recommendations{routes[],gear[]}、mapFocus{lat,lon,zoom,routeId}。
- Agent 扩展（app/services/agent.py + 新 app/services/gear_search.py）：新增意图 recommend_gear / 强化 recommend_route；工具 web_search_gear 可插拔（环境变量 WEB_SEARCH_PROVIDER/WEB_SEARCH_API_KEY，httpx 调搜索 API，超时 6s，top5，取 title/url/snippet/site；未配置或失败回退内置装备知识库并标注「未联网 · 来自内置装备库」）；LLM 只做归纳排序摘要，禁止编造价格/链接；推荐结果去重写入 gear_recommendations(source_type=ai) 并在响应 gear 卡返回；trace 记录 web_search_gear 结果/失败原因；仍保留规则兜底、DSH 禁用工具、自定义模型优先等既有约定；安全阈值与文案红线不变。
- 权限与校验：论坛写操作/点赞/收录/偏好/我的路线需登录（沿用 JWT 中间件；匿名只读），标题 4–60 字、正文 10–5000 字、标签 ≤5、评论 1–500 字；基础敏感词与医疗宣称（治疗/治愈/根治/保命/预防疾病等）拦截返回 400；外链只允许 http/https；分页 page/pageSize 上限 50；错误统一 {error:{code,message}}。
- 演示层（src/demo/*）：demo-db 增加 seed：我的路线 3 条（1 收藏/1 AI/1 手动）、推荐装备 6 条（2 AI/2 论坛/2 内置）、论坛帖 8 条含评论点赞（含 3 条推荐装备帖）、Agent 对话 2 轮示例；demo-client 仿真全部新接口与失败注入；确保新页面在 DEV 演示模式完整可用（刷新重置），VITE_DEMO=0 走真实后端。
- 前后端测试：pytest 在原有 25 项基础上新增覆盖：用户路线 CRUD/权限、推荐装备去重与来源、论坛发帖/评论/点赞/举报/敏感词、偏好主题读写、Agent 装备推荐（mock 搜索成功 + 未配置回退）、旧接口兼容。

【P5 Agent 多模态扩展：拍照识别装备入库 + 语音输入】
A. 模型与配置约定（详见 requirements-v0.5-agent-multimodal.md）
- 平台默认多模态模型 = DeepSeek 多模态/视觉大模型，由后端环境变量配置、不写死型号：VISION_MODEL（必填才启用）、VISION_API_KEY（缺省回退 DEEPSEEK_API_KEY）、VISION_BASE_URL（缺省回退 DEEPSEEK_BASE_URL，再缺省 DeepSeek 官方 OpenAI 兼容地址）、VISION_TIMEOUT_SECONDS=30；ASR_MODEL（必填才启用）、ASR_API_KEY（回退 VISION_API_KEY → DEEPSEEK_API_KEY）、ASR_BASE_URL（同上回退）、ASR_TIMEOUT_SECONDS=30、ASR_MODE=transcriptions|chat_audio（默认 transcriptions）。同步写入 10-部署上架/.env.example（不含真实密钥）。
- 后端只用官方 openai SDK 调用（视觉走 /chat/completions 的 image_url data URL；语音走 /audio/transcriptions，或 ASR_MODE=chat_audio 时走 input_audio）；前端不持密钥。账号页自定义 OpenAI 兼容模型 v0.5 仍只做文本摘要，预留 supportsVision 字段，不得因自定义模型失败改用平台密钥。
- /api/meta 的 agent 下新增 multimodal:{vision:{enabled,available,model}, asr:{enabled,available,model}}（不含密钥）；前端按状态显示按钮可用性，未配置时点击给提示并引导手动填写/键盘输入。未配置/超时/限流/返回非 JSON 一律明确报错，绝不编造识别结果或转写文本。
B. 拍照识别装备 → 确认 → 入库
- 入口：① Agent 地球页输入行左侧「相机」按钮（移动端拍照/相册选择，桌面端文件选择）；② 装备页「我的装备」分段页头「拍照入库」贴纸按钮（同流程，完成后刷新台账与汇总条）；③ 识别结果以 gear-scan 卡片插入当前 Agent 对话流并写入 agent_messages.cards_json 持久化。
- 状态机 idle→picking→preview→uploading→result→saving→done/error：仅 1 张图，允许 jpg/png/webp/heic，前端压缩长边 ≤1600px、质量 0.8、≤2MB；预览页显示图片 +「图片仅用于识别装备，不会公开或用于其他用途」+ 重拍/开始识别/取消；识别中骨架 +「AI 正在识别装备…」+ 可取消，超时 30s 提示重试。
- 结果确认卡（可编辑）：每件装备含勾选框（高置信默认勾选）、名称、类别下拉（严格映射 10 类：鞋靴/鞋垫/匹配袜/背负/服装/照明/导航/急救/露营/其他，模型给的类别不合法→「其他」并写入 uncertain）、品牌/型号、成色（全新/良好/有磨损/不确定，仅展示不写台账）、预估参考价（标注「预估，请核对」→ 预填 purchasePrice，可清空）、备注；confidence<0.6 或 uncertain 中的条目橙色描边 +「请核对」标签且默认不勾选；items 为空显示「没认出户外装备，换个角度或光线重拍，或手动登记」；底部按钮「全部入库（N 件）」「重新拍照」「取消」。
- 入库：新增 POST /api/gear/bulk（body {items:[GearInput...]}，1–10 条，全部通过现有 sanitize_gear_input 校验后一次性写入，任一条非法整体 400 不部分写入；复用现有字段 name/category/brand/size/purchaseDate/notes/purchasePrice/uses/distanceKm/washCount，uses/distanceKm/washCount 默认 0）；也可循环 POST /api/gear；只写入用户勾选条目；成功 toast「已入库 N 件装备」+ 卡片变「已入库 N 件」+「查看我的装备」按钮。
- 识别接口 POST /api/agent/gear-scan（multipart image ≤8MB，服务端校验 MIME 魔数，可选 hint ≤100 字）→ {scanId, items[], sceneNote, uncertain[], model, provider, elapsedMs}。模型提示词要求只输出 JSON：{items:[{name(≤40字), category, brand, model, condition, confidence(0-1), estimatedPrice(数值|null), notes(≤200字)}], sceneNote, uncertain[]}，items≤10；不输出货币符号/购买链接/商家推荐/医疗或安全功效；优先 response_format，否则提取首个 JSON 块，两次解析失败按 VISION_UNREADABLE。错误码：400 INVALID_IMAGE、413 IMAGE_TOO_LARGE、429 RATE_LIMITED、503 VISION_UNAVAILABLE、502 VISION_FAILED、422 VISION_UNREADABLE。
- 失败出口：任何失败都提供「重试」与「手动登记」（跳装备页表单并预填已知字段）；限流同一 owner 10 次/分钟、100 次/日；并发信号量 2。隐私：图片只在请求内存处理、识别后立即释放，不写 SQLite/不落盘/不写日志正文/不返回 base64；日志只记 owner 哈希、字节数、耗时、模型、结果条数；可选表 gear_scan_logs（不含图片与识别文本）；前端展示必须转义，禁止 v-html。
- 演示层：demo-client 仿真 /api/agent/gear-scan（固定 2 件：徒步鞋 0.86 + 速干袜 0.54 低置信，便于演示核对流程）与 /api/gear/bulk，支持失败注入。
C. 语音输入（ASR）
- 入口与交互：Agent 输入行右侧麦克风圆形按钮（44px 命中，白底墨线硬投影，录音时变汽水橙轻脉冲，aria-label「语音输入」）；移动端按住说话、桌面端点击开始/点击停止；录音浮层含波形/音量条 + 计时 mm:ss + 「松开发送 · 上滑取消」（桌面「点击停止 · Esc 取消」）；最长 60s 自动停止，<0.6s 提示「说话时间太短」；上滑/Esc 取消丢弃音频不发请求；松手进入 transcribing「正在转写…」可取消；成功把文本清洗后填入输入框（已有文字追加末尾，总长 ≤500 字超出截断并提示），默认不自动发送，设置项「语音转写后自动发送」默认关（本地存储）；失败 toast 具体原因并保留输入框；权限被拒给开启指引且不影响文字输入；状态机 idle→requesting→recording→transcribing→filled/error/cancelled。
- 平台实现（条件编译）：H5 用 getUserMedia + MediaRecorder（优先 audio/webm;codecs=opus，Safari 用 audio/mp4），非安全上下文直接提示不支持并引导文字输入，切后台/来电自动停止并转写；Tauri macOS 在 src-tauri/Info.plist 增加 NSMicrophoneUsageDescription（中文用途说明），capabilities 保持最小权限；微信小程序用 uni.getRecorderManager（format mp3、sampleRate 16000、单声道、duration 60000）+ scope.record 授权（uni.authorize → 拒绝后 uni.openSetting 引导），切页自动停止取消；封装 components/agent/VoiceInput.vue。
- 转写接口 POST /api/agent/transcribe（multipart audio ≤5MB、≤60s、MIME 白名单 webm/mp4/m4a/mp3/wav/ogg/opus/aac，可选 durationMs/platform）→ {text, language:"zh", durationMs, model, provider, elapsedMs}；新建 app/services/speech.py 用 openai SDK audio.transcriptions.create(model=ASR_MODEL, file, language="zh")（base_url 可配；ASR_MODE=chat_audio 走 chat/completions input_audio）；超时 30s、并发信号量 2；文本去首尾空白/合并连续空白/过滤纯标点，空结果 422 ASR_NO_SPEECH「没听清，再说一次」，截断 500 字；音频不保存用后即删，日志只记字节数/时长/耗时/模型/成功与否；限流 10 次/分钟、200 次/日。错误码：400 INVALID_AUDIO、413 AUDIO_TOO_LARGE、400 AUDIO_TOO_SHORT、429 RATE_LIMITED、503 ASR_UNAVAILABLE、502 ASR_FAILED、422 ASR_NO_SPEECH。
- 演示层：/api/agent/transcribe 延迟 600ms 返回「周末想在北京周边徒步半天，新手，预算 500」（文本含「装备」等关键词可返回不同示例），支持失败注入。
D. 前端组件与视觉：新建 components/agent/AgentCamera.vue（相机按钮 + 预览/识别/确认卡，全屏 Sheet 或对话内卡片）、VoiceInput.vue、GearScanCard.vue（对话流识别卡：缩略图 64px 圆角、标题「识别到 N 件装备」、条目摘要、状态标签 已入库/待确认/失败、按钮）；输入行顺序 [相机] [输入框（占位：说点什么，或按住麦克风）] [麦克风] [发送]（窄屏可把麦克风与发送并为右侧组合按钮但两者都必须可达）；延续山野汽水纸白底/2px 墨线/硬投影/大圆角，全部走主题变量，暗色主题（夜行荧光）需检查对比度；图标沿用 2px 线性 SVG（camera/mic/stop/refresh/check），不用 emoji；新增文案简短中文。
E. 测试与文档：pytest 新增 gear-scan（mock 视觉模型：正常/非 JSON/超时/未配置 503）、bulk 校验与原子性、transcribe（mock：正常/空结果/超时/未配置/限流）、图片与音频大小与 MIME 校验、meta.multimodal 状态、限流；同步更新 API-CONTRACTS-v0.3.md、.env.example、HANDOFF-v0.3.md。

【P6 自测、截图与文档（必须逐项执行并给证据）】
1. npm run check（vue-tsc 0 错误 + pytest 全部通过，含新增用例）；npm run build:web 成功；npm run build:mp-weixin 成功且 project.config.json appid=wx73248e013d48b534；如改 Tauri 配置再跑 npm run build:desktop。
2. 用本地 headless Chromium（/Users/nanyu/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing，--headless=new --no-sandbox --disable-gpu --use-angle=swiftshader）对 1440×900 与 390×844 截：地球页（含 Agent 对话与打点）、放大后的 2D 街道图、落点卡、规划页、路线页三段、装备页两段、论坛列表/详情、我的-主题选择器、足垫页；人工检查无溢出/遮挡/暗色残留/控件缺失。
3. 写一个自动化脚本（可在 tests 或 scripts/ 下，用 Playwright/Chrome DevTools Protocol 或页面暴露的 window.__mapStage 调试句柄）验证并输出数值：拖拽前后地球经度变化；缩放到 z>6.4 后 2D 地图出现（canvas/容器可见且 z 值正确）；点击锚点后 2.4s 内 z 达到 16.2 且落点卡出现；缩回 z≤6.0 回到 3D；主题切换到 trail-neon/mist-mint 后 --he-color-background 与地球贴图/地图底色变化且刷新后保持；reduced-motion 下无自转与长动画。
4. 对比度抽查：三种 ready 主题下正文/次要文本/按钮文字/地图标注对背景对比度；焦点环可见。
4b. 多模态验收（按 requirements-v0.5-agent-multimodal.md §6 逐项）：演示模式或 mock provider 下走通 拍照→预览→识别→确认卡（含低置信「请核对」、取消勾选一项）→入库 N-1 件→台账新增且汇总刷新；语音按住录音（波形+计时）→上滑取消不发请求→松手转写→文本回填输入框且不自动发送→发送进入对话；失败分支（过大/格式错/超时/非 JSON/未配置 503/限流/权限拒绝）均有明确提示与降级出口；确认 data 目录与日志无图片/音频落盘、无 base64；截图含 Agent 输入行（相机+麦克风）、识别确认卡、入库成功卡片、录音浮层、转写回填；暗色主题下检查对比度。
5. 更新 00-产品与架构设计/HANDOFF-v0.3.md（完成项、文件清单、接口与数据表变更、验证证据与截图路径）、API-CONTRACTS-v0.3.md、PRD、CHANGELOG-v0.3.md；不改版本号。
6. 最终回复格式：① 完成概览 3–5 行；② 新增/改动文件清单（按端/模块）；③ 接口与数据表变更；④ 检查与验证证据（命令、通过数量、关键数值、截图路径）；⑤ 已知限制与未完成项。不要只口头说「已完成」。
```
