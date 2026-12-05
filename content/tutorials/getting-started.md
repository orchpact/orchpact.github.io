# 安装与首次交付

这次从空工作空间导入报告助手，先运行纯文本分支，再装好模板、预览一份 Word、提出修订并确认交付。命令从 Orchpact 产品源码根目录执行。本教程对应 `pyproject.toml` 标注的 `0.1.0.dev1` 和同一份源码里的 `tests/fixtures/report-assistant/report-assistant.orchflow`。

## 准备环境

先准备 Python 3.11 或更高版本与 uv。只看工作流结构可以直接运行下面两条命令。

```sh
uv sync --frozen
uv run --frozen python -m orchpact compile tests/fixtures/report-assistant/report-assistant.orchflow
```

在输出中找到 `program_sha256`、`instructions` 和 `partitions`。`report@3` 的两个入口分区分别对应 `format=text` 和 `format=docx`。编译只读工作流文件，这一步可以在没有数据库、插件和浏览器的机器上完成。

## 启动画布和读者应用

1. 准备专用 PostgreSQL 数据库，将能建表的连接串放入服务环境的 `ORCHPACT_DATABASE_URL`。作者与读者使用两个不同的 HTTPS 主机名，反向代理分别转发到 `127.0.0.1:8765`、`127.0.0.1:8766`。下例的域名请替换成代理已配置、浏览器信任的地址。代理和密钥目录的配置见[部署指南](/docs/operations/)。
2. 安装可选浏览器组件和这次练习需要的插件包。前端包附带构建好的静态资源。安装后用 `--no-sync` 执行命令，保留这些独立安装的包。

```sh
uv pip install ./frontend ./plugins/text-model ./plugins/field-rules ./plugins/local-inbox ./plugins/word-export
uv run --no-sync python -m orchpact host init
uv run --no-sync python -m orchpact host members grant --workspace report-demo --principal builder --role admin
uv run --no-sync python -m orchpact host members grant --workspace report-demo --principal reader01 --role reader
uv run --no-sync python -m orchpact serve --workspace report-demo --author-origin https://author.example.test --app-origin https://apps.example.test
```

3. 保持服务运行。另开终端，使用同一数据库环境签发作者登录码，在作者域名的登录页兑换。登录码按身份与入口签发，有效期内使用一次。

```sh
uv run --no-sync python -m orchpact host sessions issue --workspace report-demo --principal builder --surface author
```

4. 空工作空间首先显示「工作空间应用」。选「从文件导入」，上传 `tests/fixtures/report-assistant/report-assistant.orchflow`，填未占用的新应用标识（下文使用 `report-assistant`），点「导入为新应用」。这份参考流程随源码供本地练习，启动共享宿主时需要显式导入。
5. 按[配置模型与插件](/docs/tutorials/resources/)启动回环模型、保存工作空间连接，先绑定 `writer`、`check` 和 `inbox`。若要试验缺少 Word 的情况，暂留 `word` 未绑定。

## 看懂一份报告怎么流转

| 在画布上找什么 | 数据如何流动 |
| --- | --- |
| `report@3/start → checked` | 非空规则检查参考材料。缺失时 `collect` 打开补件任务，`supplied → recheck` 取本次提交的材料重新检查。材料合格后才开始出稿。 |
| `draft → write@2/compose` | 撰写节点将主题、材料和业务提示词发给 `writer`，校验 `title`、`body` 后保存稿件修订。 |
| `choose → wait_text` 或 `choose → render → wait_word` | 纯文本预览正文。Word 分支将同稿标题和正文送入已绑定模板，预览候选包含生成的 DOCX。 |
| `route → rewrite` 或 `accept → done` | 要求修改时用所见候选的来源修订和本轮意见调用 `revise@2/edit`，再按原格式预览。确认时验收本轮候选并返回。 |

这份定义的输入只有主题、材料、交付格式。要核对某节点收到什么，先区分入口字段、传入子流程的端口、模型返回的稿件引用，以及读者最终确认的文件。

## 在作者画布验证改动

1. 点「编译校验」「试运行」，输入任意主题和材料。选择 `docx`，观察未绑定 `word` 时的缺项提示和禁用的「开始运行」。改选 `text` 后启动，核对正文预览。
2. 关闭面板，在 Word 新建一份 DOCX，正文第一段写 `交付报告 {{title}}`，第二段写 `{{body}}`，保存。在插件面板选 `word-template`，别名填 `word`，上传这份模板并绑定。再次试运行，交付格式选 `docx`，参考材料留空，开始后应先看到「补交参考材料」。填写「本批里程碑完成。」并点「补交材料」。
3. 预览候选，在「要求修改」中填写「补充下一步安排。」并提交。系统保留原稿，产生新的等待点和候选。确认满意后点「确认定稿」，下载 Word，检查模板标题与修订后的正文。

## 发布并确认第一份报告

1. 在画布的「试运行记录」选择上一步的 Word 试运行，点「发布试运行快照」。核对运行编号和编译摘要，点「确认发布此快照」。这个版本固定所选试运行的程序、该输入分区的资源绑定及展示声明。要交付可运行的 Word 分支，请选择实际试过 Word 的快照。
2. 为读者签发登录码。读者在独立浏览器打开刚发布的固定版本链接，在读者域名登录。输入相同主题、材料与格式，按预览结果修订或确认。试运行与这次使用分别有自己的运行编号。

```sh
uv run --no-sync python -m orchpact host sessions issue --workspace report-demo --principal reader01 --surface app
```

保留读者的运行链接，可回到原等待点。旧候选链接只提示打开当前运行。读者确认 Word 时交付的是所确认候选的文件字节。发布后的草稿修改和模板更新可在下次试运行验证。 [比较、发布与交换工作流](/docs/tutorials/releases/)

## 在隔离环境复验

源码中的 `tests/test_four_plugin_report.py` 用回环模型、插件包和一次性 PostgreSQL 做三批验证，并覆盖缺少 Word、独立审核、模板快照。机器上要能找到 `initdb`、`pg_ctl`，也可将 `ORCHPACT_PG_BIN` 指向包含它们的目录。要用离线容器，可将 `ORCHPACT_TEST_PG_IMAGE` 设为本机已有的 PostgreSQL 镜像。该测试自行建库，使用合成材料。

```sh
ORCHPACT_REQUIRE_POSTGRES=1 uv run --no-sync python -m unittest discover -s tests -p test_four_plugin_report.py -v
```
