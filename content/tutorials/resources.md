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

### 核对模型实际收到了什么

1. 配好模型后，在报告助手编译并发起一次纯文本试运行。主题填「研发进展」，材料填「数据迁移已经完成」。这两项输入可以在调用记录中逐一找到。
2. 出稿后点「关闭运行面板」，打开撰写子流程 `write@2`，选中「撰写稿件」。在「试运行记录」展开「输入」，对照 `topic` 和 `material`。如有提纲步骤，还会收到上游传来的 `outline`。
3. 在同一区域展开「完整提示词」「模型原文」和「节点输出」。按具名字段核对入参、原始响应和校验后的结果。用本机离线模型时，可核对输入和输出；原始供应商响应属于配置了模型的调用记录。
4. 如果试运行没有进入预览，先读错误指向的工作流、节点和字段。例如写作需要标题和正文，模型只返回一个字段时，应在该节点调整提示词或模型配置，再以新的试运行验证。 [比较、发布与交换工作流](/docs/tutorials/releases/)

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

安装使宿主能发现实现，绑定固定工作空间下的发行包、版本、入口和内容指纹。若已加载的插件被升级，重启宿主后重新绑定。需要解除绑定时，用 `plugins unbind --workspace report-demo --as <别名>`。

## 实操：让 Word 标题取自读者输入

报告助手的模型会给稿件标题加上「初稿」或「修订」。假设交付文档要求标题始终等于读者填写的报告主题，而正文仍使用本轮稿件。完成 Word 插件安装和 `word` 绑定后，在作者画布修改与验证。

1. **查看原始来源。** 打开主流程 `report@3`，点「Word 渲染」。在检查器的「调用输入」找到 `title` 和 `body`。默认 `title` 取 `$draft.title`，`body` 取 `$draft.body`，两者都来自当前稿件。
2. **只改变标题。** 将 `title` 的来源选为 `$in.topic`，保留 `body` 的 `$draft.body`。这样主题直接来自表单输入，正文仍会随本轮修订更新。点「编译校验」，通过后可试运行。
3. **验证会怎样报错。** 点检查器的「连线」，选择「编辑连线 render.next → wait_word」。把「输入端口 file」临时改为 `$draft.body`，再点「编译校验」。预览 Word 需要 `Docx` 文件，正文是文本，所以诊断会指向 `file`。将它改回 `$out`（Word 渲染的文件输出）并重新编译，确认诊断消失。
4. **用两轮稿件验证接线。** 点「运行工作流」，主题填「阶段报告」，材料填「数据迁移已经完成」，格式选「Word 文档」，点「开始运行」。预览的标题应正好是「阶段报告」。在「修改意见」输入「补充回归范围」并提交，预览里仍应显示原主题，正文则出现本轮修改。用离线模型时可直接找到提交的意见。
5. **验证交付绑定。** 在修订后的预览点「下载 Word」并打开文件，核对标题和正文。回到同一个预览点「确认交付」，再次下载。两次文件内容应相同。要让读者使用这份改动，在作者端发布编译通过的画布，再从新版本读者链接试一次。 [发布与确认](/docs/getting-started/#发布并确认第一份报告)

可以把这种检查方式用于自己的插件。先列出接口的输入和输出类型，再逐项检查来源，最后用一组能体现差异的表单数据确认结果。

## 检查错误和费用状态

| 现象 | 可核对的位置 |
| --- | --- |
| 缺少插件绑定 | 在「工作空间插件」查看安装状态、工作空间别名和接口。选择纯文本时，报告助手的该分支只需要文本模型。 |
| 模型返回不符合契约 | 查看试运行节点诊断，核对模型响应的字段名、类型和结构。 |
| 模型响应结果未知 | 保留界面显示的调用编号，交给运维核对回执与额度。再次提交同一个请求应沿用原请求键。 |
| 余额或预算不足 | 核对工作空间额度和工作流的单次运行预算。 |

部署、对账和恢复步骤见[团队部署、备份与恢复](/docs/operations/)。
