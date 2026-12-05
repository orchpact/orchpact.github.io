# 比较、发布与交换工作流

先让报告正文以「证据摘要」开头，用同一份材料比较改动前后的两次试运行。接着将已验证的那次运行发布给读者。最后，把你亲手搭建的会议行动项工作流导出，再从下载的文件创建一个独立应用。

## 准备本机练习环境

从[安装与首次交付](/docs/getting-started/)的空白宿主导入 `tests/fixtures/report-assistant/report-assistant.orchflow`，在作者域名打开报告助手。在独立练习工作空间保存[回环文本模型](/docs/tutorials/resources/)，绑定 `writer`、`check` 和 `inbox`。以下以导入时使用的应用标识 `report-assistant` 为例。作者读取试运行历史要使用当时试运行的身份。

## 修改一句提示词并比较两次运行

1. 在画布的工作流选择器切换到 `write@2`，选中 `compose`，复制当前「业务提示词」以便恢复。编译后点「试运行」。主题填「回访问卷」，参考材料填「收到 17 份问卷，其中 5 份提到检索速度。」，交付格式选 `text`。点「开始运行」，看到候选后关闭面板，记下试运行 A。
2. 在同一节点的业务提示词后追加 `将正文首行写成「证据摘要」。`，重新编译。用相同的主题、材料和格式再试一次，记为 B。回环替身会在 B 的正文首行加上「证据摘要」。换用真实模型时，以实际记录评估输出。
3. 通用应用画布左侧「试运行记录」可按运行编号逐次打开。要逐项比较完整的发送与返回，在**已登录的作者域名**打开以下只读路径。第一行列出两次运行的完整编号。将第二、三行中的占位符各自换成 A、B 的 `run_id`，分别开在两个标签页。

```text
/api/applications/report-assistant/trials
/api/applications/report-assistant/trials/<run_id>/inputs
/api/applications/report-assistant/runs/<run_id>/trace/write%402/compose
```

| 对照的字段 | 核验方法 |
| --- | --- |
| `inputs` 和调用的 `calls[].inputs` | 前者是试运行表单值；后者是撰写节点实际收到的主题和材料。两次在各自层级应一致。 |
| `calls[].prompt`、`calls[].messages` | 核对发给模型的完整系统提示词和消息。B 应包含追加的要求，也保留输出契约。 |
| `calls[].raw_response`、`calls[].output` | 先看模型原文，再看通过类型校验的 `body`。确认 B 首行是「证据摘要」。 |
| `sequence` 和节点位置 | 有多次调用时按调用次序配对。修订节点在 `revise@2/edit`；同一运行未发生修订时没有对应调用。 |

也可从 `/api/applications/report-assistant/trials/<run_id>/nodes` 核对快照中的模型调用节点。读取历史和切换预览只读取记录。若要核对，在读记录和发布前后访问回环替身的 `http://127.0.0.1:8893/test/call-count`，计数应相同。 [作者 API](/docs/api/)

## 还原画布后发布 B 的快照

1. 把 `compose` 的业务提示词恢复成 A 的版本，保存并编译。即使当前草稿已改变，左侧仍可选择 B。点「发布试运行快照」，核对 B 的运行编号、`program_sha256`，再点「确认发布此快照」。
2. 读者打开固定版本地址 `/apps/report-assistant/v/<版本>`，在读者域名登录。填入 A、B 用过的同一主题、材料与文本格式并点「开始运行」。正文首行应为「证据摘要」。对照读者端 `GET /api/apps/report-assistant/v/<版本>` 的 `program_sha256` 与 B。
3. 版本还固定所选试运行的**资源绑定和展示声明**。相同指令摘要可以对应不同模板或外观；发布去重需同时匹配这些快照。在这份报告中，文本试运行仅固定 `writer`、`check`、`inbox`。即使日后在工作空间绑定了 `word`，该文本快照也不会增加 Word 能力。要验证 Word 交付，绑定模板、以 `docx` 试跑，再确认发布该次快照。Word 试运行包含前三项与 `word`。已有固定版本仍受资源撤权约束。 [执行架构](/docs/architecture/)

## 导出自己搭建的会议工作流

先完成从空白画布搭建会议行动项应用的练习，保留 `extract`、`check`、`result` 和 `revision` 四个节点。在同一个练习工作空间继续，保持模型替身运行，并确认已绑定负责人检查插件 `owners`。 [从空白画布创建工作流](/docs/tutorials/first-workflow/)

1. 在「工作空间应用」打开你搭建的会议应用。选中 `extract`，在「业务提示词」末尾加上「核对行动项原文中的指派措辞。」。点「编译校验」和「试运行」，填入「周禾整理回访记录，林青发送行动清单。」后点「开始运行」。核对结果有两个明确署名的行动项。关闭面板，在「试运行记录」中记下该条「已完成」记录的编号前八位。
2. 回到 `extract`，把刚加的句子改成「按行动项优先级排序。」，点「保存草稿」。这次改动先不执行。通过「选择试运行」选回刚才的编号。需要时点击「查看所选试运行」，确认其结果后关闭试运行面板。
3. 点「导出所选试运行」。用文本编辑器打开下载的 `.orchflow`。核对文件头为 `orchflow 1`，`extract` 引用的提示词保留「核对行动项原文中的指派措辞。」，并核对几个节点间的具名连线。文件内容来自已选的试运行，当前草稿中的新句不会出现在该文件。
4. 在文件中搜索本次输入的整句会议原文。练习中它只填在试运行表单，因此不随工作流导出。模型地址、密钥、候选和执行回执也由工作空间管理。准备分享时，检查作者写入标题、提示词与契约的字面内容。 [OrchFlow 文件规范](/docs/orchflow/)

## 导入为新应用并验证修订分支

1. 打开「工作空间应用」，点「从文件导入」。将上一步下载的文件填入「工作流文件」，把「新应用标识」填为 `meeting-actions-copy`，「新应用名称（可选）」填「会议行动项 · 导入练习」。如果标识已使用，换一个新标识。点「导入为新应用」。
2. 在新画布确认应用名称和标识。点击 `extract` 和 `revision`，分别检查「业务提示词」和「修订提示词」。`extract` 应保留已导出试运行的那句话。在「已连接」中核对 `check.missing → revision.source` 和 `revision.items → check.items`。此时新应用的「试运行记录」为空。
3. 点「编译校验」「试运行」，这次把「会议原文」填为「周禾整理回访记录，发送行动清单的负责人会上没定。」。点「开始运行」，确认第二项显示「负责人：待定」并等待修订。在「提交修订」的文本框填「发送行动清单的负责人为林青。」，再点「提交修订」。替身会补上林青，规则复查通过后显示结果。用另一工作空间测试时，先绑定那里的模型插件 `writer` 与负责人规则 `owners`。 [配置模型与插件](/docs/tutorials/resources/)
4. 关闭试运行面板，在新应用的「选择试运行」选中已完成的记录。点「发布试运行快照」，核对编号后点「确认发布此快照」。打开读者链接，核对路径包含 `/apps/meeting-actions-copy/v/`，并用一条会议材料验证。原应用仍保留自己的草稿、历史和读者地址。

## 在命令行验证下载的文件

从产品仓库执行。将下载的文件复制为 `artifacts/meeting-selected.orchflow`，也可以在命令中替换成文件的实际路径。输出文件须使用尚未被占用的路径。下面先编译你的导出文件，再转成 JSON 并转回 OrchFlow。

```sh
mkdir -p artifacts
uv run --no-sync python -m orchpact compile artifacts/meeting-selected.orchflow
uv run --no-sync python -m orchpact import artifacts/meeting-selected.orchflow -o artifacts/meeting-selected.json
uv run --no-sync python -m orchpact export artifacts/meeting-selected.json -o artifacts/meeting-roundtrip.orchflow
uv run --no-sync python -m orchpact compile artifacts/meeting-roundtrip.orchflow
```

对照两次编译输出的 `program_sha256`，确认转换保持了原程序。命令行校验只解析和编译工作流。真正开始运行时，宿主才按所选输入检查对应的资源绑定。


## 只交换一个可组合的子流程

如果对方应用只要撰写能力，可将上面选中的**报告**试运行导出，从中提取 `write@2` 作为库的公开入口。将报告文件另存为 `artifacts/report-selected.orchflow` 后执行，输出路径应尚未被占用。

```sh
uv run --no-sync python -m orchpact export-plugin artifacts/report-selected.orchflow --workflow write@2 --package report-writing@1 --entry draft -o artifacts/report-writing.orchflow
uv run --no-sync python -m orchpact plugins install-flow artifacts/report-writing.orchflow --workspace report-demo
uv run --no-sync python -m orchpact plugins list-flows --workspace report-demo
```

库以 `plugin report-writing@1` 声明公开入口 `draft`。作者在「工作流库」选择已安装的具体版本与入口，将该流程加入草稿，连上 `topic` 和 `material` 并检查返回类型。只有能满足该子流程类型及资源契约的调用方才能编译运行。库的源码和依赖按摘要固定；目标工作空间仍须绑定它需要的文本模型。 [插件开发与安装](/docs/plugins/)
