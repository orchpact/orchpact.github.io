# 安装与首次交付

在本机把一份「直接写报告」的工作流改成「先列提纲，再写报告」。你会检查提纲怎样传到正文，试运行验证改动，再把自己验证过的画布发布给读者，完成一次修订和交付。这个练习使用报告助手的离线模型，无需模型账号或密钥。

## 准备环境

需要 Git、Python 3.11 或更高版本和 uv。画布依赖 PostgreSQL 保存运行和审核进度。初次体验可用 Docker 启动一次性数据库。有专用 PostgreSQL 时可直接连接。仓库已包含画布的浏览器资源。

```sh
git clone --branch main https://github.com/orchpact/orchpact.git
cd orchpact
uv sync --frozen
```

在仓库根目录执行这些命令。Git 取回源码，`uv sync --frozen` 按仓库锁定的版本安装 Python 依赖。命令成功后，在同一目录启动服务。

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

终端会打印作者地址「Orchpact canvas」和读者应用地址「Published applications」，默认分别使用 8765 和 8766。保持终端运行，在浏览器打开第一个地址；读者稍后从发布面板的链接进入。本机演练只监听回环。需要给同事提供登录入口时，使用共享宿主。 [团队部署、备份与恢复](/docs/operations/)

如果本机已在用这两个端口，或想保留旧草稿并从初始画布重新练习，可改用两个空闲端口，例如在启动命令上追加 `--port 8767 --app-port 8768`。画布草稿跟浏览器中的作者地址关联，新端口会打开独立的本机草稿。

## 看懂一份报告怎么流转

1. **找输入。** 在主画布 `report@3` 选中「撰写初稿」。它调用子流程 `write@2`，传入读者填写的 `topic`（主题）和 `material`（材料）。在检查器点「打开子流程」，可以看到实际写作的模型节点「撰写稿件」。
2. **找预览。** 回到 `report@3`，从「选择交付格式」沿纯文本分支到「预览文本」。这里将正文 `$draft.body` 放进候选并暂停，读者此时看到的是待审核稿件。
3. **找两条审核路径。** 「处理审核动作」收到修改意见时走「修订稿件」，新稿回到格式选择与预览。收到确认时走「确认定稿」再交付，使用刚刚预览的那一稿。

检查一个节点时，先看它的输入来自哪里，再看输出交给谁。接下来改变写作这段，保留格式选择和审核流程。

## 加入提纲并检查数据连接

1. 点「描述流程」，在「流程描述」输入「先列提纲，再按提纲写报告」，点「生成草稿」。检查结果是否显示「草稿已通过编译」。展开「查看完整工作流定义」，在 `workflows` 里确认 `write@2` 的入口变为 `outline`。
2. 点「载入画布」，打开 `write@2`。应能看到「列提纲」和「撰写稿件」。选中两者之间的连线，在检查器确认 `outline` 输入取 `$out.points`。这里的 `$out` 指上游「列提纲」的输出，`points` 是该输出里的提纲正文。选中「撰写稿件」，在「调用输入」确认 `outline` 取 `$outline`，即从连线传来的值。
3. 点「编译校验」。编译器检查连线上的值与接收端类型匹配。通过后，「运行工作流」可用。编译后又改过定义时，重新校验，确保接下来的试运行采用这份改动。

## 在作者画布验证改动

1. 点「运行工作流」，将「报告主题」填为「研发进展」，「参考材料」填为「已完成数据迁移，仍需回归测试」，「交付格式」选「纯文本」，点「开始运行」。预览正文应包含离线模型产生的提纲，例如「一、研发进展的进展」，随后是原材料。纯文本分支无需 Word 插件。
2. 点「关闭运行面板」，留在作者画布。在 `write@2` 选中「列提纲」，打开「试运行记录」里的「节点输出」，读取 `points`。再选中「撰写稿件」，展开「输入」，对照 `outline` 是否与刚才读取的 `points` 一致。
3. 如果正文缺少提纲，先看记录使用的快照，再检查 `outline` 连线。通过这两处检查，可区分「改动尚未用于这次运行」和「上游结果没传到写作节点」。

## 发布并确认第一份报告

1. **发布已校验的画布。** 点「应用发布」，确认面板里的编译状态显示「编译通过」，点「发布当前版本」。在「已发布版本」中点新条目的「打开应用」。发布保存完整程序，链接末尾的 `/v/1` 表示首次应用发布，已有版本时编号会继续递增。
2. **从读者链接启动。** 刚才的试运行是作者验收记录。在新打开的读者页重新填写主题「研发进展」和材料「已完成数据迁移，仍需回归测试」，选「纯文本」并点「生成初稿」。预览应出现你加入的提纲，证明读者拿到了这份发布程序。
3. **针对当前稿件提出修改。** 在「修改意见」填「补充回归测试范围」，点「提交修改」。等待修订稿出现。离线模型会将意见附在正文末尾，便于核对新稿采用了哪条意见；真实模型可按意见改写。
4. **确认刚刚阅读的稿件。** 核对新稿后点「确认交付」，页面应显示「交付已验收」。复制含 `run` 参数的地址，在同一浏览器重新打开，应看到已经确认的那一稿。要开一份新报告，回到不带 `run` 参数的发布链接。

下一次可把主题和材料换成自己的合成输入。检查提纲中是否带有新主题，修改意见是否进入新的候选。需要增加文件交付时，可以练习把 Word 标题接到读者的输入。 [配置模型与插件](/docs/tutorials/resources/)

## 对照练习：从命令行观察候选绑定

本节可选，用仓库中的初始定义观察浏览器背后保存的数据。需要持久数据库选项，以及同一终端中的 `ORCHPACT_DEMO_DATABASE_URL`。在仓库根目录编译源文件，把指令表保存为 JSON。再初始化数据库中的应用表。

```sh
mkdir -p artifacts
uv run --frozen python -m orchpact compile examples/report-assistant/report-assistant.orchflow > artifacts/report.ir.json
uv run --frozen python examples/report-assistant/run.py init
```

在指令表中可找到格式标识 `orchpact.ir.v1` 和 `program_sha256`。用这个程序启动报告，把出稿返回的等待快照保存下来。每份新报告使用一组新的请求键。

```sh
uv run --frozen python examples/report-assistant/run.py start artifacts/report.ir.json \
  --topic '研发进展' --material '数据迁移已完成，仍需回归测试。' \
  --format text --request-key first-report-start > artifacts/first.json
```

打开 `first.json`。应看到 `status` 为 `waiting`，`candidate.payload` 是原稿，`binding` 指明本次等待、候选与载荷摘要。用这份预览提交修改。

```sh
uv run --frozen python examples/report-assistant/run.py revise artifacts/first.json \
  --note '补充回归测试范围' --request-key first-report-revise > artifacts/revised.json
```

对照两个 JSON，修订后 `run_id` 保持不变，`binding.candidate_id` 改为新稿的编号。检查 `revised.json` 的正文，再用它确认交付。

```sh
uv run --frozen python examples/report-assistant/run.py confirm artifacts/revised.json \
  --request-key first-report-confirm > artifacts/delivery.json
```

检查 `delivery.json` 的 `status` 为 `completed`，候选编号和载荷摘要与 `revised.json` 相同。若请求中断，可用原快照、原操作和原请求键重发，取回同一命令的响应。 [候选与请求重放](/docs/api/#候选和请求重放)

## 常见安装问题

| 现象 | 如何处理 |
| --- | --- |
| 找不到 `uv` 或 Python | 检查终端的 `uv --version`、`python3 --version`，安装相关工具后重新打开终端。 |
| Docker 无法连接或提示镜像不存在 | 启动 Docker，检查 `docker info`，再执行镜像拉取命令。 |
| PostgreSQL 无法连接或初始化 | 用 `psql` 或数据库客户端验证连接串、专用数据库和数据库角色的权限。 |
| Word 格式缺少绑定 | 首次试用选择纯文本。需要 Word 时安装 wheel，并在本工作空间绑定别名 `word`。 |
| 旧稿件打开失败 | 核对数据库、发布应用的地址、运行链接和浏览器身份。一次性数据库在服务停止后会被清理。 |

从空白画布创建应用，可以继续做[会议行动项提取器](/docs/tutorials/first-workflow/)。已经有第一版应用时，可以[比较和发布试运行快照](/docs/tutorials/releases/)。
