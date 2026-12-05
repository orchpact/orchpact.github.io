# 开发与验收

本页以 2026-12-05 核对的产品工作树为准，`pyproject.toml` 中的版本为 `0.1.0.dev1`。这轮重构基于提交 `5a8b34c`，实现还在该提交之后的本地修改中。下文的路径均相对包含这些修改的产品源码根目录。拿到一份源码后，可以先核对版本和四插件报告助手的路径。[产品仓库](https://github.com/orchpact/orchpact)

```sh
python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])'
ls tests/fixtures/report-assistant/report-assistant.orchflow
```

## 源码和回归入口

| 要核对的行为 | 产品源码路径 | 代表性测试 |
| --- | --- | --- |
| 解析 `.orchflow`，检查端口、影响、分支与候选，生成指令表 | `src/orchpact/flowfile_reader.py`、`schema.py`、`compiler.py` | `tests/test_flowfile.py`、`test_compilation.py`、`test_canvas_diagnostics.py` |
| 安装工作流库、选公开入口、展开依赖、导出子流程 | `src/orchpact/workflow_libraries.py`、`workflow_export.py` | `tests/test_workflow_libraries.py` |
| 发现 wheel、校验安装配置、在工作空间授权与撤权 | `src/orchpact/plugins.py`、`workspace_plugins.py`；发行包在 `plugins/` | `tests/test_plugin_configuration.py`、`test_workspace_plugins.py` |
| 执行指令、等待、校验候选和持久化回执 | `src/orchpact/machine.py`、`executor.py`、`review.py`、`store.py` | `tests/test_four_plugin_report.py`、`test_human_participation.py`、`test_executor_postgres.py` |
| 模型绑定、外部调用与结果未知时的对账 | `plugins/text-model/`、`src/orchpact/workspace_models.py`、`model_calls.py` | `tests/test_text_model_plugin.py`、`test_model_receipts.py` |
| 根据选中试运行发布，固定配置和页面呈现 | `src/orchpact/trial_sources.py`、`trial_traces.py`、`releases.py` | `tests/test_trial_publish.py`、`test_release_store.py`、`test_presentation.py` |
| 作者画布、用户页面、共享宿主与工作空间隔离 | 浏览器源码在 `frontend/src/`，可选发行包的静态资源在 `frontend/src/orchpact_frontend/assets/`；宿主见 `src/orchpact/canvas.py`、`app_http.py`、`shared_http.py` | `tests/report_plugin_browser.py`、`test_application_http.py`、`test_shared_host.py`、`test_recovery.py` |

表内省略目录的相邻文件位于同一目录。主报告助手的补件条件、业务提示词、修订路径和格式分区可直接在 `tests/fixtures/report-assistant/report-assistant.orchflow` 中对照。原报告流程、会议行动项、DOC-08 和绘本用例位于 `tests/fixtures/workflows/`。部分历史用例通过专用测试宿主复现旧契约；新应用的模型资源声明使用 `model.text.generate@1`。

## 编译和运行报告验收

准备 Python 3.11 或更高版本和 uv。编译只读本地源码；运行验收还需一次性 PostgreSQL。把 `initdb`、`pg_ctl` 加入 `PATH` 或通过 `ORCHPACT_PG_BIN` 指定目录。已有本地 Docker 镜像时也可设置 `ORCHPACT_TEST_PG_IMAGE=postgres:18-bookworm`。完整恢复演练使用 `pg_dump`、`pg_restore`，这两项工具需在 `PATH` 中。

```sh
uv sync --frozen
uv run --frozen python -m orchpact compile tests/fixtures/report-assistant/report-assistant.orchflow
ORCHPACT_REQUIRE_POSTGRES=1 uv run --offline --frozen python -m unittest discover -s tests -p test_four_plugin_report.py -v
```

这组测试构建并加载真实插件 wheel，使用回环模型服务和合成材料。用例验证空材料补件时模型调用为零，补件后模型收到新材料，修订收到原稿与意见，确认及重试交付预览时保存的字节。选择 Word 且绑定缺失时应在首次模型调用前报错。独立审核用例验证发起人不能自审，撤销渠道授权会阻止待办推进。[完整参考流程的操作步骤](/docs/getting-started/)

## 完整离线回归

单独安装核心即可运行普通 Python 用例。要纳入绘本视频路径，先在测试环境准备 FFmpeg、ffprobe 和普通话语音（macOS 的 `say` 或 Linux 的 `espeak-ng`），并为 PDF 用例准备 Poppler。以下命令按产品 CI 顺序安装测试用 Pillow，再直接使用这个解释器：

```sh
uv pip install --python .venv/bin/python 'Pillow>=10.3,<14'
ORCHPACT_REQUIRE_POSTGRES=1 .venv/bin/python -m unittest discover -s tests -p 'test_*.py'
PYTHONPATH=tests/fixtures/plugins/picturebook-media/src .venv/bin/python -m unittest discover -s tests/fixtures/plugins/picturebook-media/tests
```

画布与用户端有独立的 JavaScript 入口。准备 Node.js 22、npm 和 Chromium。修改浏览器源码后运行 `npm run --prefix frontend build` 生成资源，再按下列步骤校验。三个浏览器脚本各自启动一次性数据库、本机服务和独立会话：

```sh
npm ci --prefix frontend
npm test --prefix frontend
npm run --prefix frontend check
(cd frontend && npx playwright install chromium)
ORCHPACT_REQUIRE_POSTGRES=1 .venv/bin/python tests/report_plugin_browser.py
ORCHPACT_REQUIRE_POSTGRES=1 .venv/bin/python tests/meeting_browser.py
ORCHPACT_REQUIRE_POSTGRES=1 .venv/bin/python tests/intervention_browser.py
```

产品 CI 还分别构建核心、前端、四个插件以及历史计量兼容包的 wheel，并检查核心包的内容。恢复历史上已启用额度限制的部署时才涉及 `compat/legacy-metering/`。参见产品工作树中的 `.github/workflows/validation.yml`。

## 如何解读结果

2026-12-05 的开发工作树验收记录为 **238 项 Python 回归、34 项前端单元测试和 8 项媒体插件测试通过**。报告助手、会议行动项和 DOC-08 的 Chromium 场景通过。报告助手连续运行三批，与一次性 PostgreSQL、离线模型和合成数据配合，验证了流程、权限和恢复行为。真实模型的内容质量、供应商联调和客户部署应记录为独立验收结果。[项目规划与交付范围](/docs/roadmap/)

提交问题时附源码版本、工作流入口、复现步骤和预期结果。分享日志前移除凭据、数据库连接串和用户内容。产品缺陷可通过 [产品问题跟踪](https://github.com/orchpact/orchpact/issues) 提交，敏感问题使用[安全报告渠道](https://github.com/orchpact/orchpact/blob/main/SECURITY.md)。
