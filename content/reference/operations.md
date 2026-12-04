# 团队部署、备份与恢复

共享宿主服务一个工作空间，在同一台机器上提供两个回环监听。作者在 HTTPS 工作台创建草稿、试运行和发布。读者在另一个 HTTPS 入口使用发布版、继续自己的运行或处理审核待办。PostgreSQL 保存草稿、发布、执行进度、账户、会话和模型回执。模型密钥保存在宿主的私有文件中。

如果你要在一台电脑上试用报告助手，可先完成[安装与首次交付](/docs/getting-started/)。团队部署需要专用的持久数据库和分别可访问的两个 HTTPS 主机名。

## 部署前的配置

在产品仓库根目录运行 `uv sync --frozen`。若该环境已安装独立插件，日常同步使用 `uv sync --frozen --inexact` 保留它们。

| 配置项 | 用途 |
| --- | --- |
| `ORCHPACT_DATABASE_URL` | 共享宿主与运维 CLI 使用的专用 PostgreSQL 连接串，从服务进程的私有环境加载。`host init` 和 `serve` 都会执行可重复的初始化 DDL，连接角色需要相应权限。 |
| `ORCHPACT_MODEL_SECRET_DIR` | 服务账号持有的绝对目录，权限 `0700`。各历史模型版本引用的密钥文件权限为 `0600`。备份需要配对保存。 |
| `--definition` | 宿主内置应用的 `.orchflow` 或 JSON 源定义。启动时编译。作者随后可以创建或导入自己的草稿。 |
| `--workspace` | 运行进程服务的工作空间标识。启动、成员授权、配额和模型对账命令使用同一标识。 |
| `--author-origin`、`--app-origin` | 两个不同的 HTTPS 主机名，填写完整来源，例如 `https://apps.example.org`，省略尾部斜杠和路径。发布链接使用读者来源。 |
| `--author-port`、`--app-port` | 两个回环监听端口，默认 `8765`、`8766`。变更后同步调整代理。 |

## 启动与验证

为服务进程加载上述环境变量。下面的例子为 `team` 初始化存储，配置累计额度，授予首位管理员并启动报告助手。将主机名改成你实际部署的入口。

```sh
uv run --frozen python -m orchpact host init
uv run --frozen python -m orchpact host quota set --workspace team --credits 100
uv run --frozen python -m orchpact host members grant --workspace team --principal editor01 --role admin
uv run --frozen python -m orchpact serve \
  --definition examples/report-assistant/report-assistant.orchflow --workspace team \
  --author-origin https://author.example.org --app-origin https://apps.example.org
```

由同一主机上的反向代理终止 HTTPS。配置两个虚拟主机，将 `author.example.org` 转发到 `127.0.0.1:8765`，将 `apps.example.org` 转发到 `127.0.0.1:8766`。保留原始 `Host` 和 `Origin`。下方是作者 HTTPS 虚拟主机里的 Nginx 片段。配置读者虚拟主机时，将上游端口换成 `8766`。

```nginx
location / {
    client_max_body_size 32m;
    proxy_pass http://127.0.0.1:8765;
    proxy_set_header Host $http_host;
    proxy_read_timeout 180s;
}
```

```sh
curl -fsS https://author.example.org/healthz
curl -fsS https://apps.example.org/healthz
```

两侧返回 HTTP 200 和 `{"status":"ready"}` 表示数据库可查询且已设置该工作空间额度。接着分两侧登录，在作者工作台完成编译、试运行和发布，在读者端用发布链接实际运行并确认候选。如果应用有独立审核，由另一位成员登录并从待办处理。包含模型或插件的流程也要核对实际资源是否可用。

## 成员、审核岗位与会话

以代表组织内唯一人员的稳定账号标识授权。共享模式下，运行和审核归属使用 `account:<principal>`。成员权限决定可进入哪些工作台，工作流声明的审核岗位还需单独授予。

| 成员权限 | 可执行操作 |
| --- | --- |
| `reader` | 打开工作空间的发布应用并查看自己的运行。拥有当前等待所需的审核角色时，可处理其他发起人的相关待办。 |
| `author` | 拥有读者权限，也可进入作者工作台创建自己的草稿、试运行和发布。 |
| `admin` | 拥有作者权限，也可在工作台配置模型和绑定已安装的插件。成员、会话和额度由受信宿主 CLI 管理。 |

下面使用独立审核示例声明的 `recovery_reviewer`。授权其他应用时，将角色值换成该应用对应等待点声明的角色。

```sh
uv run --frozen python -m orchpact host members grant --workspace team --principal staff02 --role reader
uv run --frozen python -m orchpact roles grant --workspace team --actor account:staff02 --role recovery_reviewer
uv run --frozen python -m orchpact host sessions issue --workspace team --principal editor01 --surface author
uv run --frozen python -m orchpact host sessions issue --workspace team --principal staff02 --surface app
```

签发命令返回 `session_id`、`code` 和 `login_deadline`。通过私密渠道交付登录码。它只在签发的入口使用一次，有效期 15 分钟。兑换后浏览器会话持续 12 小时。同一成员更换浏览器或访问另一入口时需另签登录码。作者验收自己的发布版也需要读者入口的登录码。保留会话编号以便撤销。

按需在宿主终端撤销具体会话、一个审核岗位、成员或整个工作空间的会话。撤销从下一次请求起生效。变更成员权限时会作废该成员的会话和未使用登录码，移除成员也会移除其审核岗位授权。

```sh
uv run --frozen python -m orchpact host sessions revoke --workspace team --session-id SESSION_UUID
uv run --frozen python -m orchpact roles revoke --workspace team --actor account:staff02 --role recovery_reviewer
uv run --frozen python -m orchpact host members revoke --workspace team --principal staff02
uv run --frozen python -m orchpact host sessions revoke-all --workspace team
```

## 模型、插件与累计额度

在作者工作台打开「工作空间模型」。填写完整的兼容 Chat Completions 请求端点和供应商模型标识。使用远程端点并携带密钥时必须使用 HTTPS，将 API 密钥填入单独的密钥字段。保存修改通常产生新的模型配置版本。新运行使用当前配置，已经启动的运行仍按冻结的实现编号解析密钥与端点。共享宿主里的模型节点使用已配置的模型，纯数据流程可在无模型时运行。

安装插件使用与宿主相同的 Python 环境。以下命令构建并安装报告助手的 Word 导出插件。安装后刷新作者工作台的「工作空间插件」，保留资源别名 `word`，再绑定到当前工作空间。也可以用 CLI 执行绑定。

```sh
uv build --wheel plugins/word-export --out-dir artifacts/wheels
uv run --frozen python -m orchpact plugins install artifacts/wheels/orchpact_word_export-1.0.0-py3-none-any.whl
uv run --frozen python -m orchpact plugins bind word-export --workspace team --as word
uv run --frozen python -m orchpact plugins list --workspace team
```

插件在宿主进程内执行，绑定会固定其发行包、版本、入口和内容指纹。升级已加载的插件需要重启宿主并重新绑定。原运行按冻结实现恢复，升级前在隔离环境演练待审实例能否继续。报告助手的 Word 路径在启动前就检查绑定，纯文本路径可独立运行。

```sh
uv run --frozen python -m orchpact host quota show --workspace team
```

`credit_limit` 为累计上限，`used_credits` 为当前占用。作者自然语言生成、试运行和读者运行共享同一个累计额度，每次真实模型调用预留一单位。`host quota set` 可以调整上限，设置为 `0` 可停止新增模型调用。已保存的回执仍可重放。运行自己的 `max_credits` 独立生效并由该实例的所有子流程共享。结果未知和经核实无法使用的结果仍占用额度。确证未执行的调用释放预留。供应商账户按实际资费结算。

## 对账未知的模型调用

页面或 HTTP 错误返回模型调用编号时，先在宿主终端查出它冻结的实现编号。等正在发送的请求结束，再核对供应商请求记录、实际响应或调查工单。供应商记录暂时缺失时保留未知状态和额度，继续核实。

```sh
uv run --frozen python -m orchpact model-calls pending --workspace team --call CALL_UUID
uv run --frozen python -m orchpact model-calls reconcile --workspace team \
  --call CALL_UUID --implementation IMPLEMENTATION_ID --receipt PROVIDER_RECEIPT \
  --outcome success --result-file /path/to/private/verified-result.json
```

| 已核实终态 | 登记方式与后续操作 |
| --- | --- |
| `success` | 提供 `--result-file`。运行调用用原始结果解码后的 JSON 对象，作者描述转工作流调用用包含原始消息的 JSON 字符串。登记后发原命令恢复。 |
| `not-executed`、`rejected` | 用供应商证据确认未执行且未计费。省略结果文件，登记后释放预留额度。 |
| `invalid-response` | 用实际返回证明其无法满足原输出契约。省略结果文件，保留预留额度。 |

对账本身只登记证据，重复登记须与原凭据和终态一致。核实失败后可在仍开放的等待处选择其他获准动作。要重试已明确失败的人工动作，先重放原命令取得 `failed_call_id`，再通过通用页面的重试操作或 HTTP 提交关联的重试命令。原来成功的模型步骤复用回执，新调用可能计费。具体字段见[候选和请求重放](/docs/api/#候选和请求重放)。

## 配对备份与恢复

备份同时保存 PostgreSQL 快照和该快照引用的各版本模型密钥，生成 `database.dump`、`model-secrets/` 和用于核对摘要的 `manifest.json`。另行保管宿主参数、反向代理配置、PostgreSQL 角色和授权，以及插件包和版本。备份中包含用户数据和密钥，应按私有运维数据管理。

1. 使用与服务端兼容的 `pg_dump` 和 `pg_restore`，在 `PATH` 中放置同一套工具。通过 libpq 的 `PGSERVICE`、私有 `PGSERVICEFILE` 和 `PGPASSFILE` 选择数据库，也可以配置 `PGDATABASE`、`PGHOST`、`PGPORT`、`PGUSER` 和私有 `PGPASSFILE`。恢复模块要求明确提供 `PGSERVICE` 或 `PGDATABASE`。
2. 备份前在代理移开流量，等正在处理的请求结束。使用拥有当前密钥文件的服务账号，选择仓库外、与在线密钥目录互不包含的新备份路径。父目录应已存在。

   ```sh
   PGSERVICE=orchpact-source uv run --frozen python -m orchpact.recovery backup \
     /private/backups/orchpact-001 --model-secrets /srv/orchpact/model-secrets
   ```

3. 在隔离环境准备空库和新的密钥目录路径。此时先运行 `restore`，待恢复完成后再启动宿主。恢复程序核对数据库档案和密钥摘要，检查空库并在单事务中恢复数据库。恢复的密钥文件由执行恢复的账号持有，使用复用这些密钥的宿主账号执行。

   ```sh
   PGSERVICE=orchpact-restore uv run --frozen python -m orchpact.recovery restore \
     /private/backups/orchpact-001 --model-secrets /srv/orchpact-rehearsal/model-secrets
   ```

4. 用恢复库及其配对密钥启动隔离宿主。核对原发布链接对应的程序摘要，打开已存在的待审运行并核对候选，重放已知回执，验证恢复点中的旧模型实现和插件可用。还原报错时，保留目标密钥目录供核对数据库状态，用另一套空库和新路径再次演练。
5. 开通真实流量前，对照组织当前名单检查成员、审核角色和额度。撤销工作空间从备份恢复的会话和未使用登录码，为现有成员重新签发。核对备份点之后的已派发付费调用。对账命令只能匹配恢复库仍有的记录。丢失记录的原请求键可能被当作新命令，先通过源库、保留的数据库日志或供应商记录核实，再恢复付费流量。

## 常见问题

| 现象 | 检查方式 |
| --- | --- |
| `/healthz` 返回 503 | 检查数据库连接及初始化，同一工作空间应已执行 `host quota set`。 |
| 登录接口报主机或来源不匹配 | 确认两个 HTTPS 来源与浏览器地址完全一致，反向代理保留 `Host` 和 `Origin`，且转发到各自正确的端口。 |
| 登录码无效或过期 | 验证工作空间、入口、成员权限和签发时间，确认未兑换或撤销。必要时重新签发。 |
| 审核员待办为空 | 检查应用发布版、审核账号和工作流角色授权，运行必须停在该角色的开放等待点，且审核员与发起人是不同的账号。 |
| Word 格式显示不可用 | 先确认插件安装在运行宿主的 Python 环境，在正确的工作空间绑定 `word` 后刷新并启动新的运行。 |
| 工作空间模型调用达到上限 | 执行 `host quota show` 查看累计用量，再核对执行错误和待对账调用。若仅一个实例额度不足，查看其流程预算。 |

查看读者、作者接口的完整路径与错误码。[HTTP API 与表单](/docs/api/)
