# Orchpact 架构设计

**核对基线**　2026 年 12 月 5 日，Python 产品仓库 `orchpact` 的 `0.1.0.dev1` 本地工作树，含尚未提交的实现。这个版本号用于识别开发代码。下文的文件路径均相对于产品仓库。上一版设计稿以 `5a8b34c` 为观察点，曾把模型插件、跨文件工作流库和应用视图列为规划，本稿按最新实现重新核对。

## 1　Orchpact 的定位与交付物

Orchpact 是可自托管的可信 Agent 工作流系统。作者定义一次计算需要哪些输入、谁来处理、允许产生哪些影响，以及满足什么条件才可交付。使用者打开具体版本的应用，提交材料，在流程指定的位置补交、修改或确认。独立审核员从自己的待办处理被分配的候选。模型、规则和人工判断都可以参与同一流程。

“可信”可以逐项核对。某次运行用了哪版程序和资源？修改意见针对哪份稿件？用户拿到的 Word 与其确认的预览是否相同？服务重启后能否继续同一个等待？这些问题由程序摘要、绑定快照、候选、事件和命令回执回答。材料是否真实，报告是否满足客户要求，仍须由应用设计相应的检查和验收。

| 对象 | 产生与消费 | 身份或证据 |
| --- | --- | --- |
| 应用或库源文件 | 作者编写或用画布编辑，链接器和编译器读取 | 应用入口或库包版本、资源契约、流程与连线 |
| 编译程序 | 编译器产生，执行器读取 | `program_sha256`、指令表、每个输入分区的输出与影响 |
| 试运行 | 作者以一份输入启动，可预览、修改、对比 | 运行编号、当时的源定义、程序、绑定和模型调用记录 |
| 已发布应用 | 作者确认后生成，使用者按版本打开 | 工作空间、应用标识、版本、程序、资源绑定和视图 |
| 运行及交付 | 使用者或审核员按权限推进 | 不可变修订、当前候选、等待点、事件证据及最终返回值 |

## 2　声明式流程与组合优先

`.orchflow` 是声明式文件。作者写出“参考材料通过规则检查后交给撰写子流程，Word 分支需绑定模板，确认的文件才能返回”。每条边给出下一节点及各输入的来源。执行器决定如何保存调用帧、定位下一条指令、写入检查点和恢复运行。画布只是这份定义的一种编辑方式。

组合的单位是有输入、输出、影响声明的流程或能力。报告助手的 `write@2` 和 `revise@2` 都返回 `Ref<Draft>`，因此后续选择格式、准备预览和确认只需写一次。把这些子流程封入库时，调用方通过公开入口调用。没有继承父流程、覆盖节点或执行任意用户代码的语义。

组合后的保证分三层。编译器能验证端口、返回分支、可见的影响及声明的证据来源。运行时检查实际返回值、已授权的绑定、当前候选和身份。应用验收决定用户是否得到了业务上合格的结果，例如用客户认可的材料和模板核验报告中每项事实。

## 3　系统边界与依赖方向

| 层次 | 当前职责 | 边界 |
| --- | --- | --- |
| 文件、链接、编译 | 读取应用与库，解析入口和依赖，检查类型、影响及证据，生成指令表 | 离线工作，只需 Python 环境 |
| 执行与存储 | 调用和传参、分支、等待与恢复、验收及返回，固定程序与绑定，保存修订、检查点及回执 | PostgreSQL 提供持久状态；宿主负责认证、工作空间和资源授权 |
| 插件加载与绑定 | 发现受信任的 wheel，校验实现、接口及安装配置，按工作空间分配别名；注册并链接声明式工作流库 | 插件承担计算、模型接入、渠道接入、文件渲染及其他外部操作 |
| 作者与读者服务 | 草稿、画布数据、试运行历史、发布、读者提交、审核待办 | 服务端核对身份、版本、当前候选与权限 |
| 可选浏览器组件 | React 与 React Flow 编辑器；读者打开已发布版本，按声明渲染输入和动作 | 独立的 `orchpact-frontend` 发行包，CLI/API、编译与调度可独立工作 |
| 应用与本地夹具 | 规定报告字段、补件条件、负责审核的角色、模板和交付规则 | 宿主缺省从空应用清单启动；示例及其专用插件保存在 `tests/fixtures/` |

`presentation` 是可选的版本化视图声明。当前支持 `default` / `contrast` 主题、`stack` / `columns` 布局、文本字段 `line` / `multiline`。发布时单独保存；读者取该版本的视图。新增企业主题、桌面文件关联、定制表单组件需要对应的前端实现。

核心保留通用的可靠性语义。商业定价、费用归集和客户账单由需要它们的插件或集成承担。新应用可省略 `budget`。已有部署的旧付款与限额状态经可选 `compat/legacy-metering` 处理，已有远程调用恢复时仍要沿用原付款来源及回执。报告业务、企业十二文档规则、OA 人员目录和 Agent 框架均属核心以外的能力。

## 4　OrchFlow 定义与五条指令

文件始于 `orchflow 1`。应用以 `app` 声明入口，库以 `plugin` 声明包和公开子流程。文件可以声明 `flow`、端口类型、资源接口、提示词、审核表单和验收策略。流程声明 `inputs`、`output`、`effects`、`entry` 和节点。每个节点执行一条指令。

| 指令 | 数据来源和结果 | 报告助手中的例子 |
| --- | --- | --- |
| `CALL` | 按命名端口把数据交给子流程或已绑定资源，结果通过 `$out` 连线；按声明可存为修订 | `CALL write@2(material = $material, topic = $in.topic)` |
| `MATCH` | 按已声明的值或事件动作选边，分支携带类型和分区约束 | `MATCH $in.format` 决定生成 Word 或直接预览正文 |
| `AWAIT` | 用来源修订和负载建立候选，登记等待及允许的参与者、渠道、动作；恢复时产生 `$event` | Word 分支以 `Ref<Draft>` 为来源、DOCX 文件为负载 |
| `ACCEPT` | 以事件作为证据，按策略将精确绑定的候选提升为 `Accepted<T>` | `ACCEPT $event.subject evidence $event policy owner_confirmed` |
| `RETURN` | 结束当前流程，把声明类型的结果交回调用方或作为应用输出 | 撰写返回稿件修订；主流程按输入格式返回已确认的候选 |

报告助手入口声明 `format` 枚举为 `text` 和 `docx`，后者 `requires = { docx = word }`。返回契约以 `by_input = format` 分别要求 `Accepted<TextCandidate>` 和 `Accepted<WordCandidate>`。Word 分区附加允许 `plugin.word`、`artifact.create`，子流程声明其使用的 `plugin.model`。令 Word 分支错误地返回文本、擦除父流程对模型影响的许可，均应在编译阶段发现。把需要修订原稿的节点连到另一份稿件，也会破坏 `requires_event` 对参数来源的约束。

链接结束后，编译器分配程序地址，将节点和连线编为 `instructions`，保留流程、输入分区摘要、资源、业务提示词和审核策略。程序使用规范化 JSON 计算摘要。运行请求持有该程序，画布布局和读者主题无需参与解释执行。

本次实际离线编译 `report@3` 得到 18 条指令，程序摘要为 `37050f5b5c078c6a6797b1614e53b9a50dcbca9eb084236ff9c6309124111709`。其中五条与 Word 交付直接相关。地址按编译器分配，节点顺序由连线决定。

| 地址 | 原节点 | 操作 | 编译器保留的影响或调用关系 |
| --- | --- | --- | --- |
| 6 | `draft` | `CALL` | 调用地址 16 的撰写子流程，计入 `plugin.model`、`read.args` |
| 8 | `render` | `CALL` | Word 插件，`artifact.create`、`plugin.word` |
| 13 | `wait_word` | `AWAIT` | 站内渠道与用户等待，`plugin.inbox`、`wait.owner` |
| 1 | `accept` | `ACCEPT` | `accept.owner`、`read.review_subject` |
| 5 | `done` | `RETURN` | 无新增影响；Word 分区返回 `Accepted<WordCandidate>` |

## 5　发布、调度与可靠恢复

1. 作者保存草稿，编译并启动一次试运行。运行时按实际输入分区预检资源。文本报告需要规则、模型和渠道；Word 分区还需要 Word 绑定。缺少必需资源时，在出稿之前给出错误。
2. 作者对比同一材料的两次试运行，可查看各自的模型请求、输入和响应，选中已经等待预览或已完成的那一次发布。发布接口校验工作空间、作者、应用、状态和预期程序摘要，从选中记录取程序、绑定及当时的视图。之后对草稿的修改对选中的运行没有影响。
3. 发布快照摘要由程序摘要、绑定集合和视图计算。同一程序配不同模板修订或主题，可以得到不同发布。通过试运行发布时，只固定当次输入分区所需的绑定。只试过文本所发布的版本缺少 Word 绑定；同时需要两种格式时应选已成功预览的 Word 试运行，且文本分区所需资源都在其绑定内。
4. 读者启动固定版本，执行器从程序入口推进 `CALL` 和分支。遇到 `AWAIT` 后写入候选、等待及运行状态。服务重启后可重新读取等待，不需重新出稿。用户确认 Word 时，返回被确认候选已经保存的文件。
5. 服务端以请求键识别重复操作，并在事务内检查当前候选、授权与事件。相同请求的响应丢失后可以重取回执，同键不同请求会冲突。先消费等待的合法操作决定后续状态，另一条针对旧候选的动作无法更改新稿。
6. 本地可重放插件允许在事务回滚后再执行。持久模型回执使用稳定调用标识和原资源身份。结果未知时停止自动重发，须核对供应商结果或经授权确认失败后再处理。恢复演练需要同时保留数据库和配对的文件目录，确保原连接材料仍可用。

快照固定业务执行依据；管理员仍可撤销资源授权。旧配置可用于恢复的前提包括同一工作空间仍授权该别名和相同 wheel。执行器不会把未授权或缺失的旧实现静默替换成“最新版本”。

## 6　首版插件与报告助手的真实接线

主仓维护四类可分别构建和安装的 Python 能力包。安装到宿主后，管理员还需要在工作空间绑定入口。“内置插件库”表示由本仓维护这些实现；新工作空间只获得经管理员绑定的能力。下表对照 `tests/fixtures/report-assistant/report-assistant.orchflow` 的 `report@3`。

| 工作空间别名／实现入口 | 管理员绑定时提交 | 单次运行接收 | 单次运行返回 |
| --- | --- | --- | --- |
| `writer` / `text-model`，接口 `model.text.generate@1` | `connection` 指向本工作空间已配置的模型连接修订 | 写稿传主题、材料和 `prompt write`；修订传原稿标题、正文、意见和 `prompt edit`。节点声明预期结果类型 | `Draft { title: NonemptyText, body: NonemptyText }`；执行器按节点声明保存为 `Ref<Draft>` |
| `check` / `nonempty-text`，接口 `fields.rule.check@1` | 可填 `field` 用于问题定位，默认 `value`，报告可填 `material` | `value: Text`，首次取参考材料，补件后取新提交内容 | `FieldCheck` 含 `verdict, field, reason, issues`；裁决为 `pass` 或 `needs_input` |
| `inbox` / `local-inbox`，接口 `human.task.open@1` | 无配置字段，仍须绑定渠道 | 等待建立后传 `binding, label, recipient, actions`，含候选绑定和允许动作 | 站内待办入口字符串；回执由核心核对身份、授权、绑定和当前等待 |
| `word` / `word-template`，接口 `document.word.template@1` | `template` 为含 `{{title}}`、`{{body}}` 的 DOCX，绑定时校验槽位 | 非空 `title`、`body`，来自同一个稿件修订 | DOCX 文件值，固定 MIME 和 base64 编码内容，成为 Word 候选负载 |

模板能力与同包的 `word-export`（`document.word.render@1`）契约不同。报告的固定模板分支要求前者。规则包还提供 `enum-text` 入口，接收待检查的值和逐行列出允许值的字符串。两类规则都能返回精确字段及原因。

```mermaid
flowchart TD
    material[主题和参考材料] --> check[规则检查材料]
    check -->|needs_input| collect[等待使用者补交]
    collect -->|新材料| check
    check -->|pass| write[调用撰写子流程]
    write --> format{输入格式}
    format -->|text| review[审阅当前候选]
    format -->|docx| word[按工作空间模板渲染]
    word --> review
    review -->|revise| edit[调用修订子流程]
    edit --> format
    review -->|confirm| accept[验证候选与确认事件]
    accept --> delivery[返回已确认候选]
```

| 画布连线 | 精确传递的值 | 为什么需要这条线 |
| --- | --- | --- |
| `start → checked → collect` | 规则结果以修订存储，`$check` 是来源，`$check.reason` 为补件候选负载 | 使用者能看到本次检查指出的问题 |
| `supplied → recheck → checked → draft` | 取 `$event.fields.material` 重新检查，再传通过检查的同一份材料 | 修改过的材料不能沿用旧结果 |
| `draft → choose → render → wait_word` | `Ref<Draft>` 供渲染读取标题与正文；稿件引用和生成文件一起进入等待 | 预览能同时固定来源修订和交付字节 |
| `route → rewrite → choose` | `$event.subject.source` 和 `$event.fields.note` 传入 `revise@2`，新修订声明 `derived_from` 原稿 | 修订意见不能误用在另一稿上 |
| `route → accept → done` | 仅 `review.confirm` 分支把事件及其主体交给验收策略 | 已确认候选的类型与起始交付格式一致 |

## 7　插件如何加载，配置如何进入运行

### 受信任的 Python wheel

1. 插件作者以 `orchpact.plugins` entry point 暴露工厂。工厂返回 `Plugin`，声明接口与版本、端口、数据类型、影响、用量单位、安装字段和恢复方式。当前通过宿主进程执行可信 Python 代码，wheel 指纹用于识别实现；引入不受信任的代码需要额外隔离。
2. 运维安装 wheel，宿主发现入口并核验已安装内容。管理员为工作空间选择入口和别名，按 `install_inputs` 提交配置。文件字段按 MIME 和内容结构检查，`configure(config)` 可进一步验证模板槽位或连接身份。同一入口可绑定不同别名和配置。
3. 工作流只声明资源接口、端口和影响。工作空间保存 wheel 身份及规范化配置修订；实际执行固定相应身份，恢复时继续核对授权。可移植的流程文件保留契约，另外工作空间需提供自己的实现、模板和密钥。
4. 普通调用接收当次连线提供的业务值。默认 `replay_safe` 表示插件作者承诺事务回滚后可重放；带持久供应商回执的 `provider_receipt` 当前限定于文本模型接口。随意发信、支付或触发远程任务的插件须先设计其恢复协议。

```sh
# 在产品仓库，构建并安装规则包后为 team 工作空间建立绑定
uv build --wheel plugins/field-rules --out-dir artifacts/wheels
# 在已初始化的工作空间中绑定；需设置 ORCHPACT_DATABASE_URL
uv run --no-sync python -m orchpact plugins install artifacts/wheels/orchpact_field_rules-1.0.0-py3-none-any.whl
uv run --no-sync python -m orchpact plugins bind nonempty-text --workspace team --as check
```

### 声明式工作流库

已有子流程可以封装为同后缀的 `plugin` 包。公开入口、包版本及可选内容摘要构成引用契约。例如，作者可把报告的撰写子流程导出为包 `report-writing@1`，公开入口为 `draft`。

```sh
python -m orchpact export-plugin report.orchflow --workflow write@2 --package report-writing@1 --entry draft -o writing.orchflow
python -m orchpact plugins install-flow writing.orchflow --workspace team
python -m orchpact plugins list-flows --workspace team
```

调用方以 `use writer@1 { package = report-writing@1 export = draft }` 声明入口，再用普通 `CALL writer@1(...)` 调用。离线编译可通过 `--library` 提供所依赖的文件，工作空间注册表按包版本保留不可覆盖的内容。库导出会带上入口用到的私有子流程和声明。链接时为流程、提示词、策略定名；同名端口类型与资源契约必须相同，跨文件审核声明必须一致。编译器继续校验所有调用边及其传递影响。

画布可从空白应用选择库的公开入口，核对摘要后将所需定义并入可编辑草稿，再连接端口。导出**所选试运行**会取得那次实际运行的完整应用源；可在另一工作空间导入并使用当地绑定。未来可用适配插件包装 CrewAI、Tools、MCP 或 Skills；当前内置库只提供有实现和测试的入口，未提供这些通用加载器或第三方 Agent 框架依赖。

## 8　模型什么时候调用

| 动作 | 实际行为 |
| --- | --- |
| 作者主动用自然语言生成草稿 | 作者服务向配置的工作空间文本模型提供上下文，解析生成的定义，用现有编译器诊断后交给作者修改与确认 |
| 离线解析、链接、编译、编辑画布连线 | 执行确定性的文件和类型检查，可无模型运行 |
| 执行到模型资源的 `CALL` | 结合该节点业务提示词、结果契约与实际输入构造请求；文本模型插件通过配置的 Chat Completions 接口调用模型，返回后校验结果类型 |
| 阅读试运行记录、比对、导出或发布选中记录 | 读取原快照及记录；不会为重建显示结果再次调用模型 |
| 使用者要求修订 | 当事件合法且路径到达 `revise@2`，使用当前稿件和指定意见产生下一次模型调用 |
| 使用者明确确认 | 报告助手走 `ACCEPT → RETURN`，交付精确的预览；其他应用是否继续调用能力由其后续节点决定 |

模型供应商端点、连接和密钥属于环境配置；业务提示词和预期类型属于流程；候选和调用回执属于一次具体运行。代码中仍有宿主共享的连接、请求构造、供应商回执及对账模块。旧 `core.text` 定义保留为历史记录恢复和回归夹具，新应用和新试运行走模型插件接口。

## 9　多模态与其他模型能力

声明式接口可以表达文件、文件列表和记录。当前文件值由 `media_type` 和 base64 `data` 组成。文本模型插件支持将声明的 JPEG/PNG 输入连同文本交给接受图片的兼容端点，维持图片次序，并检查结构化文本结果。模型是否理解图片取决于所绑定的供应商和模型。

绘本视频本地测试把页面提取、带图片的分镜生成、规则检查、人工修改与本地媒体渲染串联，最后由测试插件生成 MP4。这覆盖图片输入和媒体文件传递。独立的视频生成、图片生成、语音模型插件，以及供应商异步任务的恢复，需要分别实现并验收。引入新的模型形式时，应用声明媒体类型、数量、返回结构、影响及可恢复边界。

## 10　验收如何组合

程序规则、Agent 和人都可以提供判断。规则或模型可返回带类型的裁决，经 `MATCH` 进入继续、补件、退回等路径。独立审核可通过 `AWAIT` 选择工作空间角色、等待回执，再以 `ACCEPT` 按策略提升候选。当前 `ACCEPT` 的实现验证绑定到当前候选的明确确认事件。要让外部签章、自动化裁决直接产生同等验收凭据，需要定义可信签发、主体、身份和验证协议。

| 想避免的错误 | 哪一层发现 | 可观察的验收结果 |
| --- | --- | --- |
| 子流程偷偷使用超出调用方允许范围的能力 | 编译器，检查可达调用及分区的传递影响 | 编译失败，诊断指向涉及的流程或连线 |
| 用户选 Word，Word 分支却返回已确认文本 | 编译器检查分区返回类型；运行时预检真实绑定并校验返回文件值 | 错误连线不能编译；正确连线但缺 Word 绑定时，出稿前失败 |
| 用户重新提交旧候选，或申请人尝试独立审核自己的材料 | 运行时在服务端核验当前等待、参与者和五项绑定 | 旧动作、越权或自审被拒，同一合法请求重试可读取原回执 |
| 结构完整但使用了错误客户名称、材料或模板内容 | 应用测试使用已知材料、模板及人工评审 | 能以候选的确切修订和文件为依据退回，直到业务标准满足 |

五项绑定为 `instance_id`、`wait_id`、`candidate_id`、`source_revision`、`payload_sha256`。渠道插件负责把参与者引到合适的待办，可见性和决定权仍由服务端检查。报告夹具默认由作者设定“使用者确认自己的稿件”。独立审核由另一份角色策略或流程变体显式启用，不能从“显示确认按钮”推出其有审批权限。

## 11　本地测试场景：DOC-08 从项目名到 Word

`tests/fixtures/workflows/doc08-review/doc08-review.orchflow` 保存了企业交付的一个历史回归流程。模型生成补件说明，使用者提交恢复演练材料，具有 `recovery_reviewer` 角色的独立审核员可退回或通过。退回原因回到使用者的下一次等待；新材料进入新的审核候选。只有 `Accepted<Material>` 能进入交付节点。

```text
node generate(approved = Accepted<Material>) {
  CALL recovery_word(project = $in.project, material = $approved.candidate.payload)
    -> deliver(file = $out)
}
```

这个例子实际验证的是“使用哪一次批准的材料生成 DOC-08”。其 `core.text` 和旧预算语法由历史测试执行入口覆盖。验证新插件架构的独立审核应使用 `tests/test_four_plugin_report.py` 中的已发布应用与独立审核员测试，其中工作空间的 `local-inbox` 渠道还可被管理员撤权。

十二份企业交付文档构成一个独立应用的业务目标。批次要锁定项目材料和各自模板，单篇能在 Word 修改后交回并重新确认，最终包可核对十二份文件及其摘要。当前四插件报告的“三批”覆盖一份报告每批的修订、恢复、预览及交付；DOC-08 覆盖一篇材料审批。整套十二文档的稳定性、可修改性、打包与客户验收需由该应用提供独立的端到端证据。

## 12　实现位置与验收线索

| 核对目标 | 产品仓库中的实现与测试 |
| --- | --- |
| 文件解析、跨文件链接与确定性编译 | `src/orchpact/flowfile_reader.py`、`flowfile_writer.py`、`workflow_libraries.py`、`compiler.py`；`tests/test_workflow_libraries.py`、`test_compiler.py` |
| 工作空间安装配置、接口绑定、模型回执 | `plugins/`、`src/orchpact/plugins.py`、`workspace_plugins.py`、`model_calls.py`；`tests/test_plugin_configuration.py`、`test_text_model_plugin.py`、`test_model_receipts.py` |
| 调度与恢复，候选授权及命令去重 | `src/orchpact/machine.py`、`executor.py`、`store.py`、`review.py`；`tests/test_executor_postgres.py`、`test_recovery.py`、`test_four_plugin_report.py` |
| 草稿、模型记录、发布、读者视图 | `src/orchpact/canvas.py`、`trial_traces.py`、`releases.py`、`web_assets.py`、`frontend/`；`tests/test_trial_publish.py`、`test_presentation.py` |
| 应用层专项验证 | 四插件报告 `tests/fixtures/report-assistant/`，历史 DOC-08 `tests/test_doc08_intervention.py`，绘本媒体 `tests/test_picturebook_video.py` |

离线复核可以从产品根目录运行 `uv sync --frozen`，然后运行 `uv run --frozen python -m orchpact compile tests/fixtures/report-assistant/report-assistant.orchflow` 检查指令表与输入分区。事务、等待竞争、授权、幂等和重启必须用隔离 PostgreSQL 验证；模型测试使用离线响应。确认候选文件相同，还应比较预览和最终返回的文件字节或摘要。开发机上跑过的夹具与特定客户环境上线验收各有自己的证据。

## 附录　如何从一条连线查到交付依据

从 Word 候选向前追：`done` 返回的 `Accepted<WordCandidate>` 来自策略验收；提交的 `review.confirm` 指向当次等待；等待中保存的负载是 `render` 的 DOCX；`render` 的标题与正文来自同一 `Ref<Draft>`；若经过修订，该稿的 `derived_from` 指向收到修改意见的原稿。结合发布记录中的程序、Word 配置修订与运行回执，可回答“谁确认了哪份 Word、依据哪版稿、用的哪个模板”。报告内容是否准确，可在这条证据链上交给相应的程序、Agent 或人工检查。

安装、资源绑定、审核和试运行的命令及操作步骤见官网使用文档。[首次交付](https://orchpact.github.io/docs/getting-started/) · [资源与插件](https://orchpact.github.io/docs/tutorials/resources/) · [试运行与发布](https://orchpact.github.io/docs/tutorials/releases/) · [审核](https://orchpact.github.io/docs/tutorials/review/)
