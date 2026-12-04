# 安装与首次交付

在自己的电脑上启动 Orchpact，发布报告助手，再以读者身份生成、修改并确认一份报告。报告助手自带本地文本示例，完成本页无需注册模型账号或填写密钥。

## 准备环境

需要 Git、Python 3.11 或更高版本和 uv。画布运行需要 PostgreSQL。初次体验可以用 Docker 启动一次性数据库。有专用 PostgreSQL 的读者可以直接连接数据库。仓库已包含画布的浏览器资源。

```sh
git clone --branch main https://github.com/orchpact/orchpact.git
cd orchpact
uv sync --frozen
mkdir -p artifacts
uv run --frozen python -m orchpact compile examples/report-assistant/report-assistant.orchflow > artifacts/report.ir.json
```

成功时，`artifacts/report.ir.json` 是由编译器生成的指令表，含格式标识 `orchpact.ir.v1` 和程序摘要 `program_sha256`。编译只需要工作流文件和已安装的依赖，错误会写到标准错误。 [执行架构](/docs/architecture/)

## 启动画布和读者应用

**选项一：一次性数据库。** 启动 Docker，再在仓库根目录运行下方命令。拉取镜像需要网络，之后服务从本机镜像创建临时容器。停止示例服务时容器及其中的数据会被清理。

```sh
docker pull postgres:18-bookworm
uv run --frozen python examples/report-assistant/canvas.py --temporary-postgres postgres:18-bookworm
```

**选项二：持久数据库。** 在已运行的 PostgreSQL 中准备专用数据库。将连接串通过本机受控环境设置为 `ORCHPACT_DEMO_DATABASE_URL`，数据库角色需能初始化和读写此库中的应用表。在同一环境启动服务。日后复用原数据库、端口和浏览器即可继续稿件，使用了真实模型时还需保留同一密钥目录。

```sh
uv run --frozen python examples/report-assistant/canvas.py
```

终端会打印作者和读者两个地址，默认分别使用 8765 和 8766，均仅监听本机回环。打开作者地址。遇到端口冲突，可以在启动命令上追加 `--port 8767 --app-port 8768`。需要让同事登录时，请部署共享宿主。 [团队部署、备份与恢复](/docs/operations/)

## 发布并确认第一份报告

1. **校验。** 在「报告助手」画布点「编译校验」。可以选中撰写或修订节点，从检查器查看业务提示词和节点的具名输入。
2. **发布。** 打开「应用发布」，点「发布当前版本」。打开发布清单中的读者链接。链接中的 `/v/1` 是这个应用的首次发布编号。
3. **出稿。** 输入报告主题「研发进展」、参考材料「已完成数据迁移，仍需回归测试」，选择「纯文本」，点「生成初稿」。页面应显示预览。
4. **修订。** 填写「补充回归测试范围」，点「提交修改」，等下一稿出现。应用把本轮意见和当前预览的原稿一起交给修订节点。
5. **确认。** 核对显示的这一稿，点「确认交付」。页面会显示本次交付。稿件地址含 `run` 参数，可在同一浏览器中重新打开。开始另外一份报告时，从发布链接进入，或点「新建报告」。

默认的离线文本实现用于验证执行和交付过程。可进一步安装并绑定 Word 插件来预览和交付 DOCX，或配置工作空间文本模型以使用真实出稿服务。 [配置模型与插件](/docs/tutorials/resources/)

## 用命令行完成相同的纯文本流程

以下命令使用持久数据库选项和前面已编译的指令表。运行命令的终端需能读取 `ORCHPACT_DEMO_DATABASE_URL`。命令会在演示工作空间写入三次操作，每份新报告请选一组新请求键。本例的 JSON 写入本机 `artifacts/` 目录。

```sh
uv run --frozen python examples/report-assistant/run.py init
uv run --frozen python examples/report-assistant/run.py start artifacts/report.ir.json \
  --topic '研发进展' --material '数据迁移已完成，仍需回归测试。' \
  --format text --request-key first-report-start > artifacts/first.json
uv run --frozen python examples/report-assistant/run.py revise artifacts/first.json \
  --note '补充回归测试范围' --request-key first-report-revise > artifacts/revised.json
```

打开 `artifacts/revised.json`，检查其中当前候选的正文。确认命令使用此文件里的等待快照。

```sh
uv run --frozen python examples/report-assistant/run.py confirm artifacts/revised.json \
  --request-key first-report-confirm > artifacts/delivery.json
```

配置 Word 插件后，也可将启动参数换成 `--format docx`。用 `run.py show <运行编号> --output artifacts/preview.docx` 查看候选对应的文件。

## 常见安装问题

| 现象 | 如何处理 |
| --- | --- |
| 找不到 `uv` 或 Python | 检查终端的 `uv --version`、`python3 --version`，安装相关工具后重新打开终端。 |
| Docker 无法连接或提示镜像不存在 | 启动 Docker，检查 `docker info`，再执行镜像拉取命令。 |
| PostgreSQL 无法连接或初始化 | 用 `psql` 或数据库客户端验证连接串、专用数据库和数据库角色的权限。 |
| Word 格式缺少绑定 | 首次试用选择纯文本。需要 Word 时安装 wheel，并在本工作空间绑定别名 `word`。 |
| 旧稿件打开失败 | 核对数据库、发布应用的地址、运行链接和浏览器身份。一次性数据库在服务停止后会被清理。 |

从空白画布创建应用，可以继续做[会议行动项提取器](/docs/tutorials/first-workflow/)。已经有第一版应用时，可以[比较和发布试运行快照](/docs/tutorials/releases/)。
