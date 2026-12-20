# DeepSeek Harness Python SDK 适配副本说明

- 上游仓库：<https://github.com/deepseek-ai/deepseek-harness>
- 上游目录：`python/sdk`（包名 `deepseek-harness-sdk`，模块 `deepseek_harness`）
- 固定提交：`9e7a0955611d0ce6ad198b8b750cbb90ee1d120b`
- 许可证：MIT（见仓库根 LICENSE；上游 pyproject `license = "MIT"`）
- 复制文件：`__init__.py`、`api.py`、`client.py`、`errors.py`、`models.py`（未复制依赖运行时 wheel 的 `office.py`）
- 本地适配：`client.py` 的 `start()` 只向 `dsh` 子进程传递最小安全环境变量（PATH/HOME/代理/TMPDIR 等），
  再合并调用方显式传入的 `DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`、`DSH_HOME`，避免暴露后端 SMTP、JWT 等密钥。
- 运行时：`dsh` CLI 来自 npm 包 `@deepseek-ai/dsh`（固定在 `dsh-package.json`），由 `services/dsh_runtime.py`
  通过 `--profile sdk-minimal` 与禁用工具补丁启动，作为山野智途 Agent 的摘要与解释层。
