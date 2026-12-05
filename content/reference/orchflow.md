# OrchFlow 1 文件规范

**OrchFlow 1 是声明式工作流语言。** 一个文件可以声明带入口的应用（`app`），也可以声明导出具名子流程的库（`plugin`）。工作流通过端口、调用和连线组合。链接器展开库依赖，编译器检查整图，执行器消费固定的指令表。

## 用一个最小文件说明语法

下面是一个完整应用。读者看到「输入文字」文本框，运行后收到原文。这个流程的资源需求为空。

```text
orchflow 1

app echo {
  title = "原文返回"
  entry = main@1
  input_labels = { text = "输入文字" }
}

presentation { version = 1 theme = default layout = stack fields = { text = multiline } }

flow main@1 {
  inputs = { text = NonemptyText }
  output = NonemptyText
  effects = { allow = [read.args] }
  entry = finish

  node finish {
    RETURN $in.text
  }
}
```

## 文件标识与边界

| 项目 | 约定 |
| --- | --- |
| 扩展名与版本 | `.orchflow`，首两个有效词为 `orchflow 1`。编码为 UTF-8，无 BOM。未知版本报错。 |
| 语言和程序身份 | 文件头的 `1` 是语法版本。形如 `main@1` 的名字固定子流程版本，插件接口名固定契约版本。工作空间另行分配应用发布版本。 |
| 文件内容 | 应用入口或库的公开入口、子流程、外部库引用、类型、提示词、具名连线、资源、影响、审阅和验收策略。应用可附版本化呈现声明。 |
| 核心执行身份 | 使用同一版本编译器生成的 `program_sha256`。注释和格式变化不改变这个摘要。已编译程序中保留的提示词、契约等也参与摘要。摘要用于比对内容，发布者身份需要另行认证。 |
| 本地数据 | 模型地址和密钥、插件实现和实际绑定、人员授权、运行记录、候选稿、提交过的事件和文件交付物均由本地实例管理。提示词、标题等作者写入定义的字面文本会随文件分享。 |
| 画布 | 节点名、分支、端口和传值属于文件。第一版重新打开时按图布局，坐标、缩放、折叠状态属于编辑器偏好。 |
| 资源上限 | 单文件最多 2 MiB，嵌套数据容器最多 64 层。打开外来文件的 App 应在可取消且有资源限额的工作任务中验证。 |
| 编译上限 | 汇总最多 512 个节点，各流程节点数乘枚举分区数的总和最多 20,000。入口记录最多嵌套 64 层，展开后的入口字段和记录容器总数最多 20,000。命令行、画布和导入使用同一编译器上限。 |

## 声明与词法

顶层容许前向引用。在 `app` 和 `plugin` 中择一声明，流程用带版本的名称标识。`type`、`resource`、`prompt` 和 `flow` 分别在自己的名字空间中唯一。未声明的类型、资源或提示词集合对应空映射。`review`、`policies` 各可出现一次。源对象键序和注释不属于往返契约，数组顺序、可选字段以及字符串内容属于往返契约。

| 声明 | 映射到现有源定义 |
| --- | --- |
| `app 名称 { ... }` | 名称给出 `application.id`，块中给出 `entry` 和可选的 `title`、`input_labels`。 |
| `plugin 名称@版本 { exports = { 入口名 = 流程@版本 } }` | 可复用库的公开入口，库内部可以组合私有流程。 |
| `use 别名@版本 { package = 库@版本 export = 入口名 }` | 将库的公开入口引入当前文件。可选 `digest` 用于核对库内容。 |
| `presentation { version = 1 ... }` | 应用页支持主题 `default/contrast`、布局 `stack/columns`，入口文本字段可选择 `line/multiline`。呈现声明随试运行和发布保存。 |
| `budget { ... }` | 历史计量定义的可选字段。新应用可以直接省略。 |
| `type 名称 { ... }` | 记录 `record`、枚举 `enum`、列表 `list`、单文件 `file_media`、多文件 `files_media` 或带 `tag/source/payload` 的候选。列表至多 128 项，元素为文本或所有字段均为文本的扁平记录。文件限制见[输入值与文件](/docs/api/#输入值与文件)。 |
| `resource 别名 { ... }` | 新应用以 `kind = plugin` 配合版本化 `interface` 声明所需能力。一般接口列出输入、输出、影响和使用单位。模型接口 `model.text.generate@1` 在每个调用点声明业务参数、提示词和结果类型。运行时从工作空间绑定解析别名。 |
| `prompt 名称 = 字符串` | 节点引用的业务提示词，逐字符保留。 |
| `review { ... }` 和 `policies { ... }` | 允许的角色、候选类型、绑定字段、操作、证据和验收策略。 |
| `flow 名称@版本 { ... }` | 输入、输出、允许的影响、入口节点、可选事件前置条件和流程内的所有节点。应用入口和 `CALL` 目标都以名字解析。 |

使用 `#` 到行尾的注释。数据映射写为 `{ 键 = 值 }`，列表写为 `[值, 值]`，具名参数写为 `(名 = 值)`。项之间可用空白或逗号。符号名区分大小写。裸词以英文字母、下划线或 `$` 起始，后续可含字母、数字、下划线、点、`$`、`@`、尖括号和连字符。`->` 是独立的连线符号。数据值允许十进制整数与布尔值 `true`、`false`。要表达同名的字符串、带空格的联合类型或条件键 `"format=docx"`，使用双引号。

双引号字符串遵循 JSON 转义。也可用三个双引号包围多行原文，首个连续的三个双引号结束文本，期间的缩进、换行、反斜杠和 `#` 都是内容。需要在文本中包含结束标记时使用 JSON 转义形式。提示词没有变量插值，节点的实际输入由 `CALL` 参数显式提供。

```text
prompt revise = """逐项核对会议原文和本次补充。
保留已确认的负责人，仍缺失的写“待定”。"""
```

下面给出供其他解析器使用的声明文法。大括号出现在引号内时是文件标点，在引号外表示重复；方括号表示可选。词法分析按最长匹配，跳过字符串之外的空格、制表符、换行与注释。一个容器内的最后一项也可带逗号。

```ebnf
document    = "orchflow" "1" { declaration } EOF
declaration = ("app" | "plugin" | "use") name object
            | ("budget" | "review" | "policies" | "presentation") object
            | ("resource" | "type") name object | "prompt" name "=" string
            | "flow" name "{" { (flow_field | node) [","] } "}"
flow_field  = ("entry" | "inputs" | "output" | "effects" | "requires_event") "=" value
node        = "node" name [arguments] "{" instruction "}"
instruction = "CALL" name arguments ["prompt" name] ["result" object] edge
            | "MATCH" name "{" { name edge [","] } "}"
            | "AWAIT" name object ["channel" name] ["interaction" object] edge
            | "ACCEPT" name "evidence" name "policy" name edge | "RETURN" name
edge        = "->" name arguments
arguments   = "(" { name "=" value [","] } ")"
object      = "{" { name "=" value [","] } "}"
value       = object | "[" { value [","] } "]" | string | integer | boolean | bare_word
name        = bare_word | json_string
string      = json_string | triple_quoted_string
```

## 节点、连线与五条指令

以下是节点体的语法。尖括号里的中文是占位符，方括号表示可选片段。`(...)` 是具名参数，即使为空也写 `()`。节点本身可写 `node 名称 { ... }` 或 `node 名称(端口 = 类型, ...) { ... }`。

```text
CALL <目标>(<实参>) [prompt <名称>] [result { <结果契约> }] -> <后继>(<传值>)
MATCH <引用> { <分支> -> <后继>(<传值>) ... }
AWAIT <表单> { type = <候选类型> source = <来源引用> payload = <预览引用> } [channel <渠道别名>] [interaction { <处理人和动作> }] -> <后继>(<传值>)
ACCEPT <候选引用> evidence <事件引用> policy <策略> -> <后继>(<传值>)
RETURN <引用>
```

- **CALL** 调用能力别名、本文件的子流程或通过 `use` 引入的库入口。模型调用引用业务提示词，并用 `result { type = T store = revision }` 保存类型化稿件。修订用 `derived_from` 关联上一稿。成功值在续接边上称为 `$out`。
- **MATCH** 根据枚举或事件等类型化判别值分支。每条边独立给后继节点的端口赋值。编译器核对分支覆盖和端口类型。
- **AWAIT** 保存带来源的候选和等待点。可以通过 `channel inbox` 让 `human.task.open@1` 渠道生成待办引用。经运行时认证、绑定到本次等待的用户动作生成 `$event`。
- **ACCEPT** 依据指定策略验证事件与当前候选，得到 `$accepted`。报告助手的「确认定稿」使用显式确认、稿件版本、内容摘要和当前等待点共同校验。
- **RETURN** 将值交给调用方。在应用入口返回时交付给用户。上面的原文返回应用直接交付入口文本。

数据来自应用输入（如 `$in.material`）、当前节点端口及其字段，或本条指令在续接边产生的值。下面摘自报告助手。字段检查以本次材料为输入，将 `FieldCheck` 存为修订；后继的 `check` 端口接收 `Ref<FieldCheck>`，可以据 `$check.verdict` 选择出稿或补件。

```text
node start {
  CALL check(value = $in.material) result { type = FieldCheck store = revision }
    -> checked(material = $in.material, check = $out)
}
```

主流程调用 `write@2(material = $material, topic = $in.topic)`。子流程仅接收声明的输入并返回声明的类型。主流程的 `effects.allow` 约束所有可达调用，`effects.when` 可按输入缩小授权。例如报告助手只在 `format=docx` 允许渲染 Word；对应输出类型为 `Accepted<WordCandidate>`。子流程的 `requires_event` 可约束修订所依据的事件。

### 人为介入与独立审核

同一应用可以在不同节点等待不同的人。例如发起人补齐材料后，流程将新材料保存为稿件，再交给有权审核的同事。这两个节点可以使用同一表单声明中的不同动作。

```text
node collect(draft = Ref<Draft>) {
  AWAIT review { type = TextCandidate source = $draft payload = $draft.body }
    interaction { actor = owner label = "补交材料" actions = [submit] }
    -> route_submission(event = $event)
}
node inspect(draft = Ref<Draft>) {
  AWAIT review { type = TextCandidate source = $draft payload = $draft.body }
    interaction { actor = reviewer role = operations label = "审核材料" actions = [approve, send_back] }
    -> route_review(event = $event)
}
```

| 声明 | 契约 |
| --- | --- |
| `actor = owner` | 只允许实例发起人处理，无需角色字段。流程须声明 `wait.owner`。 |
| `actor = reviewer` | 必须填写工作空间角色 `role`，使用字母或下划线起始的静态标识符。服务器根据当前工作空间授权验明身份，且审核员必须与本实例发起人不同。流程须声明 `wait.reviewer`。导入文件携带角色名，具体成员由目标工作空间授权。 |
| `actions`、`label` | 列出本节点允许的非空、无重复动作和面向处理人的任务名称。动作的字段与提交渠道取自顶层 `review.actions`。`MATCH $event.action` 须恰好覆盖本节点的动作，每个分支进入作者指定的后继。 |
| 省略 `interaction` | 等待发起人，并沿用顶层表单的全部动作。 |

进入等待点时，执行器保存编译指令中的处理人契约、候选、来源版本和内容摘要。提交动作时服务端验证身份、动作、字段与提交渠道，并且逐项核对 `instance_id`、`wait_id`、`candidate_id`、`source_revision`、`payload_sha256`。退回后再次补交会经过新的等待点，之前的审核事件不能处理新的稿件。工作流读取 `$event.fields` 可以把退回理由带给发起人，或把新材料交给下一个节点。

浏览器 HTTP 支持 `form` 和 `explicit_confirmation`，从相应动作路径确定渠道。若声明 `interpreted_text`，由宿主提供该渠道的交互和身份。运行时对入口文本、枚举、记录和文件各有独立的值校验，文件通过 MIME 类型和 Base64 内容传递。 [Orchpact HTTP 接口](/docs/api/)

若需要把独立审核生成的显式确认作为正式接收凭证，`ACCEPT` 的策略应声明 `actor = workspace.reviewer` 并引用该确认动作，流程须允许 `accept.reviewer`。发起人确认对应 `instance.owner` 与 `accept.owner`。两种策略都要求确认与当前候选完全绑定。`Accepted<T>` 的只读字段 `candidate` 为已接收的候选，后继可以用 `$approved.candidate.payload` 直接将审核通过的内容交给插件，这项读取需要 `read.review_subject`。

## 组合工作流库

将下面的库保存为 `text-kit.orchflow`。它只公开 `echo`，外部调用方通过这个名字选择入口。

```text
orchflow 1
plugin text-kit@1 { exports = { echo = return-text@1 } }
flow return-text@1 {
  inputs = { value = Text }
  output = Text
  effects = { allow = [read.args] }
  entry = done
  node done { RETURN $in.value }
}
```

将调用方保存为 `memo.orchflow`。调用处把应用的 `material` 接到库的 `value`，再把返回值接到本地节点。

```text
orchflow 1
app memo { entry = main@1 }
use echo@1 { package = text-kit@1 export = echo }
flow main@1 {
  inputs = { material = Text }
  output = Text
  effects = { allow = [read.args] }
  entry = enter
  node enter { CALL echo@1(value=$in.material) -> done(value=$out) }
  node done(value=Text) { RETURN $value }
}
```

```sh
uv run --no-sync python -m orchpact compile memo.orchflow --library text-kit.orchflow
```

`--library` 可重复以提供传递依赖。使用已初始化的 PostgreSQL 时，也可依次执行以下命令。按依赖顺序安装库；同一工作空间的同一版本可重复登记相同内容。内容变更须使用新版本。

```sh
uv run --no-sync python -m orchpact plugins install-flow text-kit.orchflow --workspace team
uv run --no-sync python -m orchpact plugins list-flows --workspace team
uv run --no-sync python -m orchpact compile memo.orchflow --workspace team
```

链接器检查库版本、公开入口、可选内容摘要和循环依赖。各文件的同名资源和类型须定义一致，引用方端口的自定义类型须显式声明。使用审核的多个文件须约定相同的审核契约。展开后，整个应用沿用同一套端口、影响、候选和事件检查。

## 导入、导出与诊断

以当前产品仓库的报告助手测试材料为例。转换的输出路径须为新文件。前两行将应用在 DSL 和 JSON 源定义间往返，第三行把出稿子流程及其私有依赖导出为具名单入口库。

```sh
uv run --no-sync python -m orchpact import tests/fixtures/report-assistant/report-assistant.orchflow -o report.json
uv run --no-sync python -m orchpact export report.json -o report.orchflow
uv run --no-sync python -m orchpact export-plugin report.orchflow --workflow write@2 --package report-writing@1 --entry draft -o writing.orchflow
```

- 画布导入应用时提供新的应用标识，宿主解析本地已安装库，生成可编辑草稿。语法错误指向从 1 开始的行列，连线、类型或影响错误带有定义路径。未接完线的草稿可以保存，试运行须通过编译。
- 从库列表选入版本和入口时，宿主核对摘要并展开该入口需要的流程、提示词及声明。作者可以调整连线，在本工作空间绑定所需原生能力。[插件接口与开发](/docs/plugins/)
- 从画布导出读取**选中的试运行**。宿主重编译并核对冻结的指令表和摘要。展开后的应用可交给其他空间；文件携带资源契约和提示词，接收方使用自己的模型、渠道和模板配置。[试运行、对比与发布](/docs/tutorials/releases/)

## 独立 App 的文件打开契约

当前产品提供命令行编译、可选 Web 画布导入和已发布的浏览器应用页。独立桌面 App 的文件关联仍属于后续客户端工作。客户端可先解析文件，按种类展示应用或库入口，链接依赖并编译。运行应用时，按输入分区核对本地绑定、创建实例，并按等待点支持的动作继续。打开库文件时可显示公开入口，供应用组合。
