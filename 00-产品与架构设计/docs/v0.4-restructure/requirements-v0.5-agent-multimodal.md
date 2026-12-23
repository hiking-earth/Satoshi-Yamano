# 山野智途 v0.5 需求增补：Agent 多模态（拍照识别装备入库 + 语音输入）

> 文档版本：v0.5-draft（2026-12-23）｜软件版本：暂保持 `v0.0.3`
> 关系：本文件是 `requirements-v0.4.md` 的增量增补，不替代 v0.4；融合后的完整开发提示词见 `prompt-v0.5-merged.md`（= v0.4 融合提示词 + 本文件的 P5 阶段）。
> 现状基线：Agent 现有 `POST /api/agent/chat`（规则工具 + DSH SDK / 自定义 OpenAI 摘要）、装备台账 `POST /api/gear`（字段：name、category、brand、size、purchaseDate、notes、purchasePrice、uses、distanceKm、washCount；类别固定 10 类：鞋靴 / 鞋垫 / 匹配袜 / 背负 / 服装 / 照明 / 导航 / 急救 / 露营 / 其他）；尚无图片识别与语音输入能力。

---

## 1. 原始需求归纳

| # | 用户原话要点 | 归纳后的需求 |
| --- | --- | --- |
| M1 | Agent 里增加拍照功能，调用多模态大模型 | Agent 输入行新增「拍照/图片」入口；地球页 Agent 对话与装备页都可触发；图片经后端交给平台多模态大模型识别 |
| M2 | 现在软件的多模态大模型用 DeepSeek，调用 DeepSeek 大模型拍照识别用户现在的装备，方便记录入库 | 默认使用平台统一配置的 **DeepSeek 多模态大模型**（视觉理解）识别照片中的户外装备；返回结构化条目 → 前端可编辑确认卡 → 一键写入用户装备台账（`/api/gear`） |
| M3 | 再增加一个语音输入功能，也是大模型 | Agent 输入行新增麦克风按钮：按住/点击录音 → 上传后端 → 语音大模型转文字（ASR）→ 回填输入框可编辑后发送；与文字输入共用 `/api/agent/chat` |
| M4 | 出第五版提示词 | 产出 `prompt-v0.5-merged.md`：自包含、可整段复制，覆盖 v0.4 全部内容 + 本增补 |

---

## 2. 模型与配置约定

- 模型调用只在后端进行，前端永不持有密钥；统一走官方 `openai` SDK（OpenAI 兼容 `/chat/completions` 或 `/audio/transcriptions`），不手写协议。
- 环境变量（写入 `10-部署上架/.env.example`，真实值只放服务器 `.env`）：
  - 视觉：`VISION_MODEL`（必填才启用；填平台实际可用的 DeepSeek 多模态/视觉模型名，不写死型号）、`VISION_API_KEY`（缺省回退 `DEEPSEEK_API_KEY`）、`VISION_BASE_URL`（缺省回退 `DEEPSEEK_BASE_URL`，再缺省用 DeepSeek 官方 OpenAI 兼容地址）、`VISION_TIMEOUT_SECONDS=30`。
  - 语音：`ASR_MODEL`（必填才启用；平台实际可用的语音/多模态转写模型名）、`ASR_API_KEY`（缺省回退 `VISION_API_KEY` → `DEEPSEEK_API_KEY`）、`ASR_BASE_URL`（同上回退）、`ASR_TIMEOUT_SECONDS=30`。
  - 账号页「自定义 OpenAI 兼容模型」v0.5 默认只用于文本摘要；预留 `supportsVision` 字段，后续再扩展；不得因为自定义模型失败而改用平台密钥（沿用既有约定）。
- `/api/meta` 的 `agent` 下新增（不含任何密钥）：
  - `multimodal: { vision: { enabled, available, model }, asr: { enabled, available, model } }`；`available` 由配置与最近一次调用健康状态决定，默认按已配置即 true。
- 未配置 / 超时 / 限流 / 返回非 JSON：一律明确报错并给出降级路径（手动填写 / 键盘输入），**绝不编造识别结果或转写文本**。

---

## 3. 功能一：拍照识别装备 → 确认 → 入库

### 3.1 入口

1. Agent 地球页输入行左侧「相机」图标按钮（贴纸风格 44px 命中）：拍照 / 从相册选（移动端弹出选择，桌面端直接文件选择，可拖入）。
2. 装备页「我的装备」分段：页头右侧「拍照入库」贴纸按钮（同流程，确认后刷新台账与汇总条）。
3. 识别完成后，结果以 `gear-scan` 卡片插入当前 Agent 对话流（缩略图 + 识别摘要 + 入库状态），并写入 `agent_messages.cards_json` 持久化。

### 3.2 交互流程（状态机）

`idle → picking（选择/拍照）→ preview（预览确认）→ uploading（上传+识别 loading，可取消）→ result（确认卡）→ saving（入库）→ done / error`

- 选择：仅 1 张；允许 jpg/png/webp/heic；前端压缩：长边 ≤1600px、质量 0.8、目标 ≤2MB；超出/格式不符即时提示。
- 预览：图片缩略 + 提示「图片仅用于识别装备，不会公开或用于其他用途」+ 按钮「重拍 / 从相册重选 / 开始识别 / 取消」。
- 识别中：卡片骨架 + 「AI 正在识别装备…」+ 取消按钮（中止请求）；超过 30s 自动超时提示重试。
- 结果确认卡（可编辑）：
  - 每件装备一行/一卡：勾选框（默认勾选高置信度项）、名称（可改）、类别下拉（10 类固定枚举，模型给的类别必须映射到枚举，无法判断→「其他」）、品牌/型号（可空）、成色（全新/良好/有磨损/不确定，仅展示不改台账字段）、预估参考价（仅作 `purchasePrice` 预填建议并标注「预估，请核对」）、备注；
  - `confidence < 0.6` 或 `uncertain` 中的条目：橙色描边 + 「请核对」标签，默认不勾选或需用户确认；
  - 未识别到装备（items 为空）：提示「没认出户外装备，换个角度或光线重拍，或手动登记」+「手动登记」按钮；
  - 底部按钮：「全部入库（N 件）」「重新拍照」「取消」；入库中按钮禁用 loading。
- 入库：逐条或批量调用装备接口（`POST /api/gear/bulk`，服务端复用现有 `sanitize_gear_input` 校验与默认值；若不做批量则循环 `POST /api/gear`）；只写入用户确认的条目；`uses/distanceKm/washCount` 默认 0；`purchaseDate` 可留空。
- 完成：确认卡变为「已入库 N 件」状态 + 按钮「查看我的装备」（跳装备页）；toast「已入库 N 件装备」；对话流保留该卡片。
- 失败分支：
  - 413 图片过大 → 前端先压缩后重试；400 格式不支持 → 重选；503 `VISION_UNAVAILABLE`（未配置/服务不可用）→「识别服务暂不可用，可手动登记」；422 `VISION_UNREADABLE`（模型无法解析）→「没看清，换个角度再拍一张」；429 频率限制 → 提示稍后再试；
  - 所有失败都提供「重试」与「手动登记」两个出口，手动登记跳装备页表单并预填已知字段。

### 3.3 识别结果 JSON（后端严格校验）

```json
{
  "items": [
    {
      "name": "防滑徒步鞋",
      "category": "鞋靴",
      "brand": "",
      "model": "",
      "condition": "good",
      "confidence": 0.86,
      "estimatedPrice": 500,
      "notes": "鞋底齿纹清晰，鞋面有轻微使用痕迹"
    }
  ],
  "sceneNote": "画面中有 1 双徒步鞋与 2 双袜子",
  "uncertain": ["品牌无法确认"]
}
```

- 约束：items ≤ 10；name ≤ 40 字；notes ≤ 200 字；category 必须命中 10 类枚举（否则映射「其他」并写入 uncertain）；confidence ∈ [0,1]；estimatedPrice 仅数值或 null（不输出货币符号/购买链接/商家推荐）；不输出医疗、健康功效或安全承诺。
- 提示词要求模型只输出 JSON（`response_format` 若 provider 支持则启用，否则从文本中提取首个 JSON 块并校验；两次解析失败按 `VISION_UNREADABLE` 处理）。

### 3.4 后端接口

| 方法 | 路径 | 请求 | 响应 |
| --- | --- | --- | --- |
| POST | `/api/agent/gear-scan` | `multipart/form-data`：`image`（≤8MB，服务端再校验 MIME 魔数；长边 >2048 拒绝或服务端压缩），可选 `hint`（用户补充说明 ≤100 字） | `{scanId, items[], sceneNote, uncertain[], model, provider:"deepseek-vision", elapsedMs}`；错误：`400 INVALID_IMAGE`、`413 IMAGE_TOO_LARGE`、`429 RATE_LIMITED`、`503 VISION_UNAVAILABLE`、`502 VISION_FAILED`、`422 VISION_UNREADABLE` |
| POST | `/api/gear/bulk` | `{items: [GearInput...]}`（1–10 条，全部通过现有 sanitize 校验后一次性写入） | `201 {items, count}`；任一条非法则整体 400，不部分写入 |
| GET | `/api/meta` | — | `agent.multimodal.vision` 状态扩展 |

- 限流：同一 owner 每分钟最多 10 次识别、单日 100 次；单次请求独立超时 30s；并发信号量 2（避免打满模型配额）。
- 隐私与清理：图片只存在于请求内存，识别结束立即释放，不写入 SQLite、不落盘、不写日志正文、不返回 base64；`scanId` 仅用于本次确认卡追踪，不存图；服务端日志只记录 `owner 哈希、字节数、耗时、模型、结果条数`。
- 识别审计（可选表 `gear_scan_logs`）：id、owner、item_count、model、elapsed_ms、success、error_code、created_at（不含图片与识别文本）。
- 演示层（`src/demo/*`）：`/api/agent/gear-scan` 返回固定示例（2 件：徒步鞋 0.86 置信 + 速干袜 0.54 低置信，便于演示核对流程），`/api/gear/bulk` 写入内存台账并刷新汇总；失败注入可模拟 `VISION_FAILED`。

---

## 4. 功能二：Agent 语音输入（ASR）

### 4.1 入口与交互

- 位置：Agent 输入行右侧（发送按钮旁）麦克风圆形按钮，贴纸风格（白底墨线 + 硬投影；录音时变汽水橙 + 轻脉冲）；命中 ≥44px；`aria-label="语音输入"`。
- 交互（移动端「按住说话」+ 桌面端「点击开始/点击停止」，两处统一由 `components/agent/VoiceInput.vue` 封装）：
  - 按下（或点击）：请求麦克风权限 → 开始录音；按钮区变为录音浮层：波形/音量条 + 计时 `00:12` + 提示「松开发送 · 上滑取消」（桌面端显示「点击停止 · Esc 取消」）。
  - 最长 60 秒自动停止；最短 <0.6 秒视为误触，提示「说话时间太短」。
  - 松手/停止：若上滑取消或 Esc → 丢弃音频；否则进入 `transcribing` 态（「正在转写…」+ 按钮旋转/波形），可取消。
  - 成功：转写文本清洗后填入输入框（保留已有文字则追加在末尾；总长 ≤500 字，超出截断并提示），**默认不自动发送**，用户可编辑后点发送；设置中提供「语音转写后自动发送」开关（默认关，存本地）。
  - 失败：toast 具体原因（无权限/网络/服务不可用/未识别到语音）+ 保留输入框；不写入对话。
  - 权限被拒：提示如何在浏览器/系统/小程序设置中开启；不影响文字输入与拍照。
- 状态机：`idle → requesting(权限) → recording → transcribing → filled / error / cancelled`。

### 4.2 平台实现

| 端 | 录音方案 | 权限/注意 |
| --- | --- | --- |
| H5（https/localhost） | `navigator.mediaDevices.getUserMedia({audio:true})` + `MediaRecorder`（优先 `audio/webm;codecs=opus`，Safari 用 `audio/mp4`） | 非安全上下文（http 非 localhost）直接提示不支持并引导文字输入；`visibilitychange`/来电/切后台自动停止并转写 |
| Tauri 桌面端（macOS） | 同 H5（WKWebView 支持时）；否则提示使用系统听写/文字输入 | `src-tauri/Info.plist` 增加 `NSMicrophoneUsageDescription`（中文用途说明）；capabilities 保持最小权限，如需 Tauri 媒体权限仅加必要项并说明 |
| 微信小程序 | `uni.getRecorderManager()`：`format:'mp3'`、`sampleRate:16000`、`numberOfChannels:1`、`duration:60000`；`onStart/onStop/onError` | `scope.record` 授权：`uni.authorize` → 拒绝后 `uni.openSetting` 引导；录音中禁止页面滚动/切页自动停止并取消 |

- 音频上传前不压缩（已是 16k 单声道/短语音）；H5 录音 ≤60s、≤5MB；上传 `uni.uploadFile` / `fetch` FormData；H5 本地调试可走同源 `/api` 代理。

### 4.3 后端接口

| 方法 | 路径 | 请求 | 响应 |
| --- | --- | --- | --- |
| POST | `/api/agent/transcribe` | `multipart/form-data`：`audio`（≤5MB，≤60s，MIME 白名单 webm/mp4/m4a/mp3/wav/ogg/opus/aac），`durationMs?`、`platform?` | `{text, language:"zh", durationMs, model, provider, elapsedMs}`；错误：`400 INVALID_AUDIO`、`413 AUDIO_TOO_LARGE`、`400 AUDIO_TOO_SHORT`、`429 RATE_LIMITED`、`503 ASR_UNAVAILABLE`、`502 ASR_FAILED`、`422 ASR_NO_SPEECH` |
| GET | `/api/meta` | — | `agent.multimodal.asr` 状态扩展 |

- 实现：`app/services/speech.py`；使用 `openai` SDK 的 `audio.transcriptions.create(model=settings.asr_model, file=..., language="zh")`（base_url 可配；若所选多模态模型仅支持 chat input_audio，则提供 `ASR_MODE=transcriptions|chat_audio` 适配分支，默认 `transcriptions`）；超时 30s、并发信号量 2。
- 文本后处理：去首尾空白、合并连续空白、过滤纯标点；空结果 → `422 ASR_NO_SPEECH`（「没听清，再说一次」）；长度截断 500 字；不保存音频文件，用后即删，日志只记字节数/时长/耗时/模型/成功与否。
- 限流：同一 owner 每分钟 10 次、单日 200 次。
- 演示层：`/api/agent/transcribe` 延迟 600ms 返回固定文本「周末想在北京周边徒步半天，新手，预算 500」（可按上传文件名/时长返回不同示例，如包含「装备」则返回「去山里两天需要带什么装备」）；可注入失败分支。

---

## 5. 前端组件与视觉（延续山野汽水，全部走主题变量）

- `components/agent/AgentCamera.vue`：相机按钮 + 预览/识别/确认卡（全屏 Sheet 或对话内卡片；纸白底、2px 墨线、5px 硬投影、大圆角；主按钮汽水橙、次按钮纸白墨线；低置信度橙描边标签「请核对」）。
- `components/agent/VoiceInput.vue`：麦克风按钮 + 录音浮层（波形条用 CSS/SVG 动画，reduced-motion 时静态条 + 计时文字；录音中按钮橙色；转写中三点 loading）。
- `components/agent/GearScanCard.vue`：对话流中的识别结果卡（缩略图 64px 圆角、标题「识别到 N 件装备」、条目摘要、状态标签 已入库/待确认/失败、按钮）。
- Agent 输入行顺序：`[相机] [输入框（占位：说点什么，或按住麦克风）] [麦克风] [发送]`；桌面端同样布局；空间不足时麦克风与发送合并为右侧组合按钮，但两者都必须可达。
- 图标沿用现有线性 SVG 风格（2px 描边圆头）：camera / mic / stop / refresh / check；不用 emoji。
- 所有新增文案保持中文、简短；识别结果与转写文本需转义展示，禁止 v-html 注入。

---

## 6. 验收清单增补（v0.5）

1. `/api/meta` 含 `agent.multimodal.vision/asr` 状态；未配置时按钮可见但点击提示不可用并给出手动/键盘替代。
2. 拍照识别（演示模式 + mock provider 单测）：选图 → 预览 → 识别 → 确认卡（含低置信度「请核对」）→ 取消勾选一项 → 入库 N-1 件 → 装备台账新增且汇总刷新；对话流出现 gear-scan 卡片；原图未落盘、日志无 base64。
3. 失败分支：过大/格式错/超时/模型返回非 JSON/未配置 503 均给出明确提示与重试、手动登记出口；限流生效。
4. 语音输入：按住录音显示波形与计时，上滑取消不产生请求；松手转写文本回填输入框且不自动发送；超 60s 自动停止；<0.6s 提示太短；权限拒绝提示开启方式；小程序 `scope.record` 流程通过编译检查；H5 非安全上下文提示不支持。
5. 转写文本与输入框 500 字限制一致；空转写提示「没听清」；失败不污染对话。
6. 单测：pytest 新增 gear-scan（mock 视觉模型正常/非 JSON/超时/未配置）、bulk 入库校验与原子性、transcribe（mock 正常/空/超时/未配置/限流）、meta 状态、图片/音频大小与 MIME 校验；全部通过。
7. 截图：390×844 与 1440×900 下 Agent 输入行（相机+麦克风）、识别确认卡、入库成功卡片、录音浮层、转写后输入框；暗色主题（夜行荧光）下检查对比度。

---

## 7. 假设（不阻塞开发，默认执行）

1. 「DeepSeek 多模态大模型」按平台统一配置处理：模型名/地址/密钥由后端环境变量给出（默认复用 `DEEPSEEK_*`），不写死具体型号；具体部署时由所有者填入可用的 DeepSeek 多模态模型名。
2. 识别结果不自动入库：先出可编辑确认卡，用户确认后才写入台账（低置信度项默认不勾选）。
3. 语音转写默认只回填输入框、不自动发送；自动发送为可选设置默认关闭。
4. 图片与音频不长期保存（请求内存处理、用后即删）；如需识别历史缩略图后续单独评估存储与清理策略。
5. 账号自定义 OpenAI 兼容模型暂不强制支持视觉/语音；v0.5 走平台默认多模态配置，预留扩展字段。
