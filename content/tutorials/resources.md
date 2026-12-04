# 配置模型与插件

工作流声明需要的资源接口，宿主为当前工作空间绑定具体实现。配置模型可以让流程描述、撰写和修订使用自己的服务。安装和绑定插件可以增加可接线的本地工具，例如 Word 导出或行动项负责人检查。

## 配置工作空间文本模型

1. 打开作者画布的「模型设置」。在普通工作空间应用中，工具栏按钮显示为「模型」。
2. 在「模型服务地址」填写完整 Chat Completions 请求地址，例如本机服务的 `http://127.0.0.1:8000/v1/chat/completions`。使用远程服务时，填写其 HTTPS 地址。服务需要接受 `messages` 请求，并按提示返回符合节点契约的内容。
3. 在「模型名称」填写该服务识别的名称。如果需要认证，在「API 密钥」输入对应密钥，然后点「保存配置」。同一端点的密钥可留空沿用。换端点时按新服务的要求重新填写。
4. 在画布编译并试运行一份不含敏感信息的材料。选中模型节点检查记录。单文本字段允许模型返回正文，也可以返回字段匹配的 JSON 对象。多字段或嵌套记录按声明的 JSON 结构校验。

执行时，模型收到当前节点的提示词、接入的参数和输出契约。通过「描述流程」生成报告助手草稿时，模型还会收到流程描述、现有定义、应用基线和可用插件契约。配置更新后，新运行使用新配置，已开始的运行继续使用启动时固定的实现版本。

密钥保存在宿主的私有目录中，路径由 `ORCHPACT_MODEL_SECRET_DIR` 指定。本机持久演示的默认目录为仓库下的 `runtime/model-secrets/`。使用共享宿主时，在仓库之外为服务配置专用目录。运行真正的远程模型前，核对工作空间累计额度、每次运行预算和供应商账户。 [团队部署、备份与恢复](/docs/operations/)

### 用本机模型替身完成练习

保持画布运行。另开一个终端，在 Orchpact 源码仓库启动仅监听回环的测试服务。

```sh
uv run --frozen python tests/workspace_model_fixture.py --port 8893
```

在试用工作空间的「模型设置」填写终端打印的地址，模型名称填 `loopback`，密钥留空。此服务针对报告助手和「会议行动项提取器」的验收输入返回可预测的样例结果。测试完成后可用 Ctrl+C 停止。已将模型绑定到测试地址的工作空间，继续使用前需再次运行替身或更新模型配置。初次尝试可用独立的一次性工作空间。

### 用自然语言准备报告草稿

在报告助手点击「描述流程」，输入「先列提纲，再按提纲写报告。」点「生成草稿」，查看生成定义、改动和编译诊断，再选「载入画布」。可在撰写子流程检查提纲节点与正文节点是否连接正确，必要时调整。确认后重新编译、试运行并显式发布。

本机报告助手提供演示用的离线流程解析。使用已配置模型时，模型返回的内容还需通过结构检查和编译器校验。已有读者链接继续指向各自的发布版本。 [比较、发布与交换工作流](/docs/tutorials/releases/)

## 安装插件

插件 wheel 在宿主的 Python 环境运行。选用来源可信的包，并使用启动服务的同一个项目环境。以下命令可从源码构建报告助手使用的 Word 插件和会议行动项使用的规则插件。

```sh
uv build --wheel plugins/word-export --out-dir artifacts/wheels
uv run --frozen python -m orchpact plugins install artifacts/wheels/orchpact_word_export-1.0.0-py3-none-any.whl
uv build --wheel plugins/action-owner-check --out-dir artifacts/wheels
uv run --frozen python -m orchpact plugins install artifacts/wheels/orchpact_action_owner_check-1.0.0-py3-none-any.whl
uv run --frozen python -m orchpact plugins list
```

安装包版本变化时，使用 `uv build` 打印的实际 wheel 文件名。后续同步核心依赖时可用 `uv sync --frozen --inexact` 保留独立安装的插件。

## 绑定到工作空间

打开「工作空间插件」并点击「刷新插件」。选择已安装的插件，填写工作流声明的别名，点「绑定到工作空间」。

| 插件标识 | 示例接口 | 别名 | 用途 |
| --- | --- | --- | --- |
| `word-export` | `document.word.render@1` | `word` | 将报告标题和正文渲染成 DOCX。 |
| `action-owner-check` | `meeting.owner.check@1` | `owners` | 检查行动清单的格式和署名。 |

使用持久数据库时，还可在受信终端通过 CLI 绑定或查看。共享宿主读取 `ORCHPACT_DATABASE_URL`，本机演示可用 `ORCHPACT_DEMO_DATABASE_URL`。如果两个变量均存在，CLI 优先读取 `ORCHPACT_DATABASE_URL`。下列命令针对本机示例的 `report-demo` 工作空间。

```sh
uv run --frozen python -m orchpact plugins bind word-export --workspace report-demo --as word
uv run --frozen python -m orchpact plugins bind action-owner-check --workspace report-demo --as owners
uv run --frozen python -m orchpact plugins list --workspace report-demo
```

安装使宿主能发现实现，绑定固定工作空间下的发行包、版本、入口和内容指纹。若已加载的插件被升级，重启宿主后重新绑定。需要解除绑定时，用 `plugins unbind --workspace report-demo --as <别名>`。试用报告助手的 Word 路径时，在发布版表单选择「Word 文档」，核对预览实际段落，也可下载文件检查版式。完成确认后，下载同一候选对应的交付文件。

## 检查错误和费用状态

| 现象 | 可核对的位置 |
| --- | --- |
| 缺少插件绑定 | 在「工作空间插件」查看安装状态、工作空间别名和接口。选择纯文本时，报告助手的该分支只需要文本模型。 |
| 模型返回不符合契约 | 查看试运行节点诊断，核对模型响应的字段名、类型和结构。 |
| 模型响应结果未知 | 保留界面显示的调用编号，交给运维核对回执与额度。再次提交同一个请求应沿用原请求键。 |
| 余额或预算不足 | 核对工作空间额度和工作流的单次运行预算。 |

部署、对账和恢复步骤见[团队部署、备份与恢复](/docs/operations/)。
