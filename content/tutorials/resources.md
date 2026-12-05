# 配置模型与插件

在共享宿主中，先由运维把受信插件装到 Python 环境，再由工作空间管理员把某个实现和配置授予资源别名。报告助手的工作流只引用 `writer`、`check`、`inbox`、`word`。最后一个别名仅在 Word 输入分区需要。

## 安装插件

在产品源码根目录执行。下面按源码安装四个独立发行包，可与[首次交付教程](/docs/getting-started/)中的安装步骤任选一种。

```sh
uv sync --frozen
uv pip install ./frontend ./plugins/text-model ./plugins/field-rules ./plugins/local-inbox ./plugins/word-export
uv run --no-sync python -m orchpact plugins list
```

交付 wheel 时可以分别构建，再把 wheel 路径交给安装命令。例如单独更新 Word 插件：

```sh
uv build --wheel plugins/word-export --out-dir artifacts/wheels
uv run --no-sync python -m orchpact plugins install artifacts/wheels/orchpact_word_export-1.1.0-py3-none-any.whl
```

插件由 Python 入口点 `orchpact.plugins` 发现。一个发行包可以提供多个实现。`word-export` 包同时提供普通 Word 渲染和模板渲染，报告助手声明的接口匹配后者；字段规则包也有非空与枚举两种实现。核对版本可看各包 `pyproject.toml` 和插件目录。 [插件开发与安装](/docs/plugins/)

## 配置工作空间文本模型

1. 用管理员身份打开一个应用的作者画布，进入「工作空间模型设置」。填完整的聊天补全请求地址和模型名称。使用 API 密钥的宿主还需预先设置专用绝对路径 `ORCHPACT_MODEL_SECRET_DIR`。密钥保存在该目录，工作空间连接保存引用。 [部署、备份与恢复](/docs/operations/)
2. 保存连接，打开「工作空间插件」。找到 `model.text.generate@1`，在配置中选择刚保存的连接修订，资源别名填 `writer`，点「绑定到工作空间」。连接修订标识形如 `workspace-model:<uuid>`，必须属于本工作空间。
3. 要换模型时，先保存新连接修订，再将该修订绑定到需要更换的别名，重新试运行。已保存的稿件和调用记录保留原版本的证据。

### 用本机模型替身完成练习

另开终端，从产品源码根目录启动回环服务，并保持此终端运行。

```sh
uv run --no-sync python tests/workspace_model_fixture.py --port 8893
```

模型服务地址填 `http://127.0.0.1:8893/v1/chat/completions`，模型名称填 `loopback`，密钥留空。该测试服务使用合成答复，能处理教程约定的报告和会议输入。宿主与替身须能在同一网络命名空间使用此回环地址。真实供应商的输出应单独验收。

## 绑定到工作空间

安装后，在同一画布打开「工作空间插件」，刷新目录。按接口选择对应实现、填写别名和配置，再点「绑定到工作空间」。配置是此次绑定的输入；一轮运行的业务数据由上游节点传入。

| 发行包、实现、接口 | 绑定时填什么 | 运行时进入什么，返回什么 |
| --- | --- | --- |
| `text-model` 1.0.0，`text-model`，`model.text.generate@1` | `writer`，选择已保存连接修订 | `compose` 提供提示词、`topic`、`material` 及期望结果契约；`edit` 提供标题、正文与意见。返回符合 `Draft` 的标题和正文。 |
| `field-rules` 1.0.0，`nonempty-text`，`fields.rule.check@1` | `check`，「问题字段名称」填 `material` | 输入 `value`，返回 `verdict`、`field`、`reason`、`issues`。报告助手据 `pass` 或 `needs_input` 分支。 |
| `local-inbox` 1.0.0，`local-inbox`，`human.task.open@1` | `inbox`，无需其他配置 | 等待点传入候选绑定、任务名称、接收方和允许的动作，插件提供本地任务引用。候选是否仍有效、提交者能否操作由宿主核验。 |
| `word-export` 1.1.0，`word-template`，`document.word.template@1` | `word`，上传包含 `{{title}}` 和 `{{body}}` 的有效 DOCX 模板 | 每次渲染接收 `title`、`body`，返回 DOCX 文件。模板在绑定时上传，可用同一模板产生多篇报告。 |

自己做练习模板时，在 Word 新建 DOCX，在正文分别写「交付报告 {{title}}」和「{{body}}」，保存后上传。使用文本占位符，保留 `{{ }}` 双花括号。只具备 `document.word.render@1` 接口的 `word-export` 实现无法满足这个模板契约。

使用 CLI 时让运维终端的 `ORCHPACT_DATABASE_URL` 与当前宿主一致。下面将非空插件的问题字段设为 `material`，再查看本工作空间已安装和绑定的实现。

```sh
mkdir -p artifacts
echo '{"field":"material"}' > artifacts/report-check.json
uv run --no-sync python -m orchpact plugins bind nonempty-text --workspace report-demo --as check --config artifacts/report-check.json
uv run --no-sync python -m orchpact plugins list --workspace report-demo
```

## 核对运行和配置

- 先绑定前三项，参考材料留空、选文本。应先进入补件，提交材料后才出稿。改选 Word 时，若 `word` 缺失，表单会在开始前说明原因。
- 绑定模板，选 Word 试跑，预览候选再确认。将模板标题换成另一句并重新绑定，新试运行使用新模板。从原 Word 试运行发布后，应仍能在该版本看到原模板。撤销授权、包缺失或环境中的实现指纹不符时，可操作性仍需运行时核验。
- 要检查模型真的收到了什么，读所选试运行的作者端 trace，对照 `prompt`、`inputs`、`messages`、`raw_response` 与 `output`。普通读者只能操作自己获准访问的运行。 [比较、发布与交换工作流](/docs/tutorials/releases/)
- 新应用使用插件式模型，启动和绑定流程无需设置核心额度。若模型调用的外部结果未知，应让运维按记录核对再恢复。工作空间连接、密钥和运行材料均不随工作流导出。 [运维指南](/docs/operations/)
