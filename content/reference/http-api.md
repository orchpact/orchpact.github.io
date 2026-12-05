# HTTP API 与表单

本页记录本机画布和共享宿主的 HTTP 接口。调用前核对部署代码的行为。读者接口固定到已发布的应用版本，作者接口操作当前工作空间里自己创建或导入的草稿。宿主也可显式指定一份起始定义。路径中的 `{version}` 是发布记录里的正整数，`{run}` 是服务器返回的 UUID。

## HTTP 会话与请求

| 模式 | 作者端 | 读者端 |
| --- | --- | --- |
| 本机演示 | 画布监听回环地址，使用宿主配置的一位固定作者。 | 访问读者端的 `/api/session` 或打开发布页获得浏览器身份 cookie。包含独立审核的工作流要求运维用 `identities link` 登记对应账号，再用 `roles grant` 授权审核岗位。 |
| 共享宿主 | 使用 `author` 或 `admin` 成员账号，在作者 HTTPS 入口兑换一次性登录码。 | 在读者 HTTPS 入口兑换对应登录码。各发起人与审核员使用各自的成员账号，审核岗位单独分配。 |

安装可选前端后，共享宿主的 `GET /login` 返回登录页面。`POST /login` 接收 `application/x-www-form-urlencoded` 的 `code` 和 `next` 字段。兑换成功返回 HTTP 303，跳转至相应入口或应用发布页，并设置本入口的 `Secure`、`HttpOnly`、`SameSite=Lax` cookie。每个入口的 cookie 和登录码各自独立。两侧 `GET /healthz` 无需登录，检查能否连接数据库并找到已初始化的运行表。部署步骤见[团队部署、备份与恢复](/docs/operations/)。

同源客户端可直接请求 `GET /api/session` 取得 `{"surface":"author","token":"…"}` 或 `{"surface":"app","token":"…"}`。共享模式先向对应入口 `POST /login` 兑换登录码并保存 cookie。业务 POST 使用 UTF-8 JSON 和 `Content-Type: application/json`，作者端把该入口令牌填入 `X-Canvas-Token`，读者端填入 `X-App-Token`。共享模式 POST 的 `Origin` 须与配置的 HTTPS 来源完全匹配。进程重启后可再次取得令牌。无前端部署也可使用这些 API。[宿主配置](/docs/operations/)

## 读者 API

发布页是 `GET /apps/{app}/v/{version}`。下列 API 路径均以 `/api/apps/{app}/v/{version}` 为前缀。它们使用所选版本的程序、呈现声明和审核契约。发布页可以带 `?run=<运行号>&wait=<等待号>` 指向某次待办，读取和处理仍会核对登录身份与等待状态。

| 方法 | 相对路径 | 请求与响应 |
| --- | --- | --- |
| `GET` | 根路径 | 返回 `app_id`、`version`、`program_sha256`。通用表单含 `kind: "workflow"`、`title`、`inputs`、`types`、`input_labels` 和 `actions`。页面使用发布快照的 `presentation`，`requirements` 逐分区给出 `inputs` 和 `missing`。 |
| `GET` | `/me` | 返回 `actor_id`，以及适用时的登记状态 `identity_required`、`linked` 和浏览器 `reader_id`。 |
| `GET` | `/inbox` | 返回当前账号在该发布版可处理的审核待办 `items`。 |
| `POST` | `/runs` | 提交 `inputs` 和可选的 `request_key`。使用真实模型的启动须给请求键。响应包含 `run_id`、`status` 和当前可读的候选或结果。 |
| `GET` | `/runs/{run}` | 读取当前运行、候选或最终结果。审核员只可读取当前角色能处理的等待，候选不携带其他源输入。 |
| `POST` | `/runs/{run}/actions` | 提交声明了 `form` 渠道的动作。 |
| `POST` | `/runs/{run}/confirm` | 提交声明了 `explicit_confirmation` 渠道的动作。 |

### 输入值与文件

按表单声明的名称提供必填输入。内联枚举和具名枚举都用声明中的字符串传值。有默认值的内联枚举可省略。记录用 JSON 对象，字段集合与对应记录声明完全一致，嵌套记录同样递归校验。发布后表单跟随固定版本。客户端应先读取表单，再根据其类型填值。

文件值使用下方对象。`media_type` 与类型的 `file_media` 一致，`data` 使用标准 Base64，解码后大小为 1 字节至 8 MiB。结果中的文件使用同样的载荷格式。`files_media` 接收上述对象组成的数组，每个文件须匹配声明允许的 MIME；每组 1 至 32 个文件，解码后总量至多 20 MiB。

```json
{
  "media_type": "text/plain",
  "data": "SGVsbG8="
}
```

启动请求与作者端插件绑定请求各允许 32 MiB，包含 JSON、Base64 以及请求携带的定义或模板。普通业务请求体上限为 2 MiB。导入 `.orchflow` 时，UTF-8 源文档上限为 2 MiB，HTTP 层另给 JSON 转义预留空间。反向代理的请求体限制也会影响大文件上传。

### 候选和请求重放

- 动作请求包含 `kind`、`binding`、`fields` 和 `request_key`。`binding` 原样提交，包含 `instance_id`、`wait_id`、`candidate_id`、`source_revision` 和 `payload_sha256`。动作没有字段时传 `{}`。
- 通过相应端点选择动作渠道。报告助手用 `/actions` 提交 `revise`，用 `/confirm` 提交 `confirm`。通用表单按发布定义与当前等待返回允许的动作。`interpreted_text` 渠道由其他受信宿主集成提供。
- 为每个新命令生成稳定键，非空且最大 512 字节。传输失败后保留原键，重放时用同一账号、同一版本、同一请求体和同一端点。成功的回执重放返回原响应，可能早于运行的当前状态。继续操作前通过 `GET /runs/{run}` 读取当前候选与动作。换输入、版本、候选或渠道使用新的命令键。
- `status: "waiting"` 表示还有等待操作。发起人可读取自己的进度，独立审核员须拥有当前角色且与发起人不同。审核提交成功对审核员返回 `status: "submitted"`、`event_id` 和 `action`。发起人可再次查询是否进入补件、下一步审核或完成。
- `status: "completed"` 表示执行完成。普通流程返回 `result`。返回验收交付的流程会提供 `candidate`、`binding` 和 `acceptance`，其中 `acceptance` 记录接受该候选的 `event_id`、`actor_id` 和 `policy`。
- 明确失败的人工动作可以经授权重试。先重发原命令取得 `failed_call_id`，随后沿用原候选、动作、字段和端点，使用新的 `request_key`，并将失败编号填入 `retry_failed`。已成功的模型步骤复用回执。新调用的供应商费用依插件和供应商约定处理。通用应用页提供失败动作的重试入口。结果仍未知时，由运维先核实供应商记录。[模型调用对账](/docs/operations/#对账未知的模型调用)

### 示例：启动报告、修改并确认

先按[安装与首次交付](/docs/getting-started/)发布报告助手，打开对应的读者页面。共享宿主需要先登录。在该页的浏览器开发者工具中，以下 JavaScript 会读取当前发布版表单并创建一份纯文本报告。

```javascript
const prefix = '/api' + location.pathname.replace(/\/$/, '')
const token = (await (await fetch('/api/session')).json()).token

async function send(path, body) {
  const response = await fetch(prefix + path, body === undefined ? {} : {
    method: 'POST',
    headers: {'Content-Type': 'application/json', 'X-App-Token': token},
    body: JSON.stringify(body),
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`)
  return data
}

const reportForm = await send('')
const start = {
  inputs: {topic: '研发进展', material: '迁移已完成，仍需回归测试。', format: 'text'},
  request_key: crypto.randomUUID(),
}
const initial = await send('/runs', start)
const runPath = '/runs/' + initial.run_id
```

阅读 `initial.candidate`，需要修改时提交意见。可用 `send(runPath)` 再读取当前候选。

```javascript
const revision = {
  kind: 'revise',
  binding: initial.binding,
  fields: {note: '明确回归测试仍未完成。'},
  request_key: crypto.randomUUID(),
}
const edited = await send(runPath + '/actions', revision)
```

查看 `edited.candidate` 并决定接受后，用这份已阅读稿件的绑定确认。

```javascript
const confirmation = {
  kind: 'confirm',
  binding: edited.binding,
  fields: {},
  request_key: crypto.randomUUID(),
}
const delivery = await send(runPath + '/confirm', confirmation)
```

在 `delivery` 查看保存的验收记录。需要重放时，分别重用保存的 `start`、`revision` 或 `confirmation` 对象及对应端点。重新生成键会产生新命令。

## 作者工作台 API

使用作者入口。下表中的 `{base}` 指当前作者草稿的 `/api/applications/{app}`。使用 `--definition` 明确提供起始定义时，它的工作流端点以 `/api` 为前缀。空白宿主在 `GET /api/workflow` 返回 `{"definition":null}`，可直接通过 `/api/model`、`/api/plugins`、`/api/plugins/bind` 和 `/api/libraries` 管理工作空间资源。试运行查询会核对作者、工作空间、应用和试运行编号。

| 方法 | 路径 | 请求与响应 |
| --- | --- | --- |
| `GET` | `/api/applications` | 列出当前作者的草稿；有起始定义时一并列出。 |
| `POST` | `/api/applications` | 用 `id`、`title` 创建空白应用，可指定 `input_name`、`input_label`。 |
| `POST` | `/api/applications/import` | 用 `id`、`document` 导入 `.orchflow` 源字符串，可指定 `title`。 |
| `POST` | `/api/applications/{app}/draft` | 用 `definition`、`revision` 保存草稿，返回新的修订号。修订过期返回 409，读取新定义后再应用修改。 |
| `GET` | `{base}/workflow` | 返回源 `definition`、资源 `catalog` 和自然语言 `parser` 能力。草稿还包括 `revision`。 |
| `POST` | `{base}/compile` | 用 `definition` 编译返回程序摘要 `program_sha256` 及资源需求或诊断。 |
| `POST` | `{base}/parse` | 用 `description`、`definition` 从自然语言生成流程草稿。接入真实模型时提供 `request_key`。 |
| `POST` | `{base}/runs` | 用 `definition`、`program_sha256`、`inputs` 发起试运行。接入真实模型时提供 `request_key`。 |
| `POST` | `{base}/runs/failed-start-inputs` | 用 `program_sha256`、`request_keys` 查询已明确返回无效模型结果的试运行输入，每次最多 32 个请求键。 |
| `GET` | `{base}/runs/{run}` | 读取试运行状态。 |
| `POST` | `{base}/runs/{run}/actions` 或 `/confirm` | 以读者动作相同的结构处理试运行等待。 |
| `GET` | `{base}/trials` | 返回 `runs`、`next_cursor`。查询参数支持 `limit`（1 至 100，默认 25）与 `cursor`。 |
| `GET` | `{base}/trials/{run}/inputs` 或 `/nodes` | 读取冻结输入或模型节点列表。 |
| `GET` | `{base}/runs/{run}/trace/{workflow}/{node}` | 读取该次试运行中指定模型节点的调用记录。`{workflow}` 为带修订号的流程标识。 |
| `GET` | `{base}/trials/{run}/export` | 用 `document` 字符串返回试运行快照的 `.orchflow` 文档，附建议文件名和程序摘要。 |
| `POST` | `{base}/trials/{run}/publish` | 提交 `program_sha256` 和 `confirmed: true`，发布已产生预览或已完成的试运行快照。 |
| `GET` | `{base}/releases` | 列出该应用的发布版本及访问链接。 |
| `POST` | `/api/releases` | 显式配置起始定义时，可用该应用的 `definition`、`program_sha256` 直接发布。作者草稿用试运行发布入口。 |
| `GET` | `{base}/model` 或 `{base}/plugins` | 读取模型配置摘要或插件目录。模型摘要包含 `has_api_key`，密钥通过宿主私有文件管理。 |
| `POST` | `{base}/model` | 用 `endpoint`、`model` 设置完整的模型请求端点和模型标识，可提交 `api_key`。端点保持不变且省略 `api_key` 时沿用保存的密钥，传空字符串会清除密钥。共享宿主需要管理员权限。 |
| `POST` | `{base}/plugins/bind` | 用 `plugin_id`、`alias`、可选 `configuration` 绑定已安装的插件。配置键由目录中的 `install_inputs` 决定，共享宿主需要管理员权限。 |
| `GET` | `{base}/libraries` | 列出本工作空间已登记的工作流库、公开入口和内容摘要。库文件由宿主 CLI 安装。 |
| `POST` | `{base}/libraries/materialize` | 传 `definition`、`package`、`export`、`digest`。响应中的 `definition` 为含库入口的草稿，`target` 可填入调用目标。作者接线后用草稿保存端点提交修订。 |

四插件报告助手先在 `/model` 登记连接，再将 `text-model` 的 `configuration.connection` 设为返回的 `implementation_id` 并绑定到 `writer`。`word-template` 绑定到 `word` 时，`configuration.template` 为含 DOCX MIME 和标准 Base64 数据的文件对象。作者自然语言解析与运行使用已绑定的文本模型。新应用的保存、导入、试运行和发布入口拒绝旧的 `core.text` 资源。

发布接口返回应用标识、版本、摘要和读者链接。将返回的 `url` 交给读者，即可打开该应用的具体发布版。

## 响应与诊断

业务成功返回 HTTP 200 和 JSON。常见业务错误返回 `error`，执行错误可能返回 `code` 与 `failed_call_id`，编译错误可返回 `diagnostics`。先根据错误码和请求上下文决定如何恢复。

| HTTP | 常见原因 | 处理方式 |
| --- | --- | --- |
| 400 | 请求 JSON 无效、字段不匹配或动作渠道错误。 | 核对 JSON 键和当前等待支持的端点。 |
| 401 | 共享宿主未登录或会话已失效。 | 在当前入口重新登录。 |
| 403 | 来源、写令牌或操作权限不符。 | 重新加载页面获得写令牌，检查同源请求和角色授权。 |
| 404 | 资源不在调用方可访问的工作空间、版本或身份范围内。 | 核对发布链接、运行编号和登录账号。 |
| 409 | 候选已变更、等待已关闭、草稿或编译摘要过期、请求键冲突或模型结果未知。 | 重读当前快照。模型结果未知时保留原请求键，待运营核对。 |
| 413 / 415 | 请求体尺寸或内容类型不符合限制。 | 检查代理和服务上限及 `Content-Type`。 |
| 422 | 输入或输出类型不符、编译校验失败、模型或插件缺少绑定、原实现不可用。 | 阅读返回的执行或编译诊断，检查工作流定义、端口与资源绑定。 |
| 429 | 历史计量工作空间累计额度达到上限。 | 安装历史计量组件的部署可用 `host legacy-quota show --workspace <工作空间>` 核对。 |
| 503 | 宿主未准备好、访问未安装的前端资源，或历史计量运行缺少额度配置。 | 检查健康状态、前端安装或原运行的配置。 |

对于已编译的发布版，程序和表单固定在各自版本，运行还会冻结当次输入与资源实现。了解这些状态如何保存与恢复。[执行架构](/docs/architecture/)
