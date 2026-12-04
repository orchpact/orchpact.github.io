# 开发与验收

产品代码、测试和可运行样例维护在 [orchpact/orchpact](https://github.com/orchpact/orchpact)。对用户和开发者的教程、接口参考与项目规划维护在 [orchpact/orchpact.github.io](https://github.com/orchpact/orchpact.github.io)。

## 找到对应实现

| 要修改的行为 | 源码和测试入口 |
| --- | --- |
| OrchFlow 语法、类型、编译诊断 | `flowfile_reader.py`、`flowfile_writer.py`、`schema.py`、`compiler.py`。从 `test_flowfile.py`、`test_compilation.py` 复核。 |
| 指令、等待、候选和重放 | `machine.py`、`executor.py`、`review.py`、`store.py`。从 `test_human_instruction.py` 和 `test_executor_postgres.py` 复核。 |
| 试运行、历史和固定发布 | `canvas.py`、`trial_sources.py`、`trial_traces.py`、`releases.py`。从 `test_trial_publish.py` 和 `test_release_store.py` 复核。 |
| 共享宿主、角色和模型 | `hosting.py`、`shared_http.py`、`app_http.py`、`workspace_models.py`、`model_calls.py`。从 `test_shared_host.py`、`test_model_receipts.py` 和 `test_recovery.py` 复核。 |
| 画布与读者页面 | 前端在 `frontend/src/`，生成文件在 `src/orchpact/static/canvas/`。浏览器脚本在 `frontend/test/`。 |

Python 模块均位于 `src/orchpact/`，Python 测试位于 `tests/`。业务规则放在对应的工作流定义里；例如报告助手的候选格式和修改路径由 `examples/report-assistant/workflow.json` 声明。

## 本地编译与完整测试

从产品仓库根目录运行。准备 Python 3.11 或更高版本、uv、Node.js 22 和 npm。PostgreSQL 测试会启动隔离集群。将 `initdb`、`pg_ctl`、`pg_dump`、`pg_restore` 所在目录加入 `PATH`，或用 `ORCHPACT_PG_BIN` 指定服务端工具目录。备份工具仍需在 `PATH` 中。

```sh
uv sync --frozen
uv run --frozen python -m orchpact compile examples/report-assistant/report-assistant.orchflow
uv build --offline --wheel
ORCHPACT_REQUIRE_POSTGRES=1 uv run --offline --frozen python -m unittest discover -s tests -p 'test_*.py'
```

使用本机已缓存的 Docker 镜像时，也可设置 `ORCHPACT_TEST_PG_IMAGE=postgres:18-bookworm`。数据库恢复仍由本地备份工具执行。保留 `ORCHPACT_REQUIRE_POSTGRES=1` 可在测试环境缺失时明确失败。

## 前端构建与浏览器验收

前端修改后重新构建并提交对应生成文件。安装 Chromium 后，可用两条独立的浏览器验收验证从空白画布搭建会议行动项，以及 DOC-08 的独立审核与 Word 导出。两条脚本自行启动隔离服务，使用本机模型替身及合成材料。

```sh
npm ci --prefix frontend
npm test --prefix frontend
npm run --prefix frontend build
npm run --prefix frontend check
(cd frontend && npx playwright install chromium)
ORCHPACT_REQUIRE_POSTGRES=1 uv run --offline --frozen python tests/meeting_browser.py
ORCHPACT_REQUIRE_POSTGRES=1 uv run --offline --frozen python tests/intervention_browser.py
```

针对报告助手其余路径，在单独的临时画布上执行下列命令。每组场景使用符合前置条件的独立数据库。

| npm 脚本 | 前置条件与预期结果 |
| --- | --- |
| `test:plugins` | `CANVAS_PLUGIN_MODE=unbound` 下验证文本可用、Word 被明确阻止。安装 wheel 并创建尚未绑定的演示空间后，以 `CANVAS_PLUGIN_MODE=bind` 验证发现、绑定和 Word 交付。 |
| `test:browser` | 已绑定报告助手的 `word`，验证画布接线、编译、修改与交付。 |
| `test:releases` | 用独立空间发布两份程序，检查旧链接、旧稿件与新版本。设置 `CANVAS_REQUIRE_WORD=1` 可要求 Word 路径。 |
| `test:parser` | 验证自然语言草稿、定位诊断以及显式发布。 |
| `test:model`、`test:history`、`test:trial-publish` | 每次使用空的演示空间和本机模型替身，验证配置、模型记录比较和发布所选快照。 |

例如验证试运行快照发布，先按 [安装与首次交付](/docs/getting-started/) 启动一套新的临时画布，在第二个终端启动模型替身，再在第三个终端执行脚本。

```sh
uv run --frozen python tests/workspace_model_fixture.py --port 8893
```

```sh
CANVAS_URL=http://127.0.0.1:8765 MODEL_FIXTURE_URL=http://127.0.0.1:8893/v1/chat/completions \
  npm run --prefix frontend test:trial-publish
```

持续集成执行 Python 套件、前端测试和资源检查，以及会议与 DOC-08 浏览器验收。 [持续集成定义](https://github.com/orchpact/orchpact/blob/main/.github/workflows/validation.yml)

## 提交文档与问题

接口或工作流行为变化时，在官网更新对应教程、技术参考与示例。涉及命令和错误契约时，核对实现、契约和测试，并用合成输入复跑相关步骤。纯网站修改按官网仓库的 README 本地构建及验收。

运行问题应附提交或版本、复现步骤、实际结果和预期结果。移除令牌、数据库连接串和用户内容。有安全影响的问题使用私下报告渠道。 [产品贡献说明](https://github.com/orchpact/orchpact/blob/main/CONTRIBUTING.md) · [文档贡献说明](https://github.com/orchpact/orchpact.github.io/blob/main/CONTRIBUTING.md) · [报告运行问题](https://github.com/orchpact/orchpact/issues) · [安全报告](https://github.com/orchpact/orchpact/blob/main/SECURITY.md)
