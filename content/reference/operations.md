# 团队部署、备份与恢复

共享宿主服务一个工作空间，在同一台机器上提供两个回环监听。作者在 HTTPS 工作台创建草稿、试运行和发布。读者在另一个 HTTPS 入口使用发布版、继续自己的运行或处理审核待办。PostgreSQL 保存草稿、发布、执行进度、账户、会话和模型回执。模型密钥保存在宿主的私有文件中。

如果你要在一台电脑上试用报告助手，可先完成[安装与首次交付](/docs/getting-started/)。团队部署需要专用的持久数据库和分别可访问的两个 HTTPS 主机名。

## 部署前的配置

在产品仓库根目录以 Python 3.11 或以上版本运行 `uv sync --frozen` 安装核心。若需要浏览器工作台和应用页，另执行 `uv pip install --python .venv/bin/python ./frontend`。已有独立插件或前端包的环境，日常同步用 `uv sync --frozen --inexact`，执行 CLI 用 `uv run --no-sync`，以保留这些独立安装。

| 配置项 | 用途 |
| --- | --- |
| `ORCHPACT_DATABASE_URL` | 共享宿主与运维 CLI 使用的专用 PostgreSQL 连接串，从服务进程的私有环境加载。`host init` 和 `serve` 都会执行可重复的初始化 DDL，连接角色需要相应权限。 |
| `ORCHPACT_MODEL_SECRET_DIR` | 共享宿主读写模型密钥时需要。使用服务账号持有的绝对目录，权限 `0700`。各历史模型版本引用的密钥文件权限为 `0600`。备份需要配对保存。 |
| `--definition` | 可选，显式指定起始应用的 `.orchflow` 或 JSON 定义。省略时从空白应用目录开始。 |
| `ORCHPACT_FRONTEND_DIR` | 可选，指向宿主可读取的已构建前端资源绝对目录。常规安装从 `orchpact-frontend` 包读取。 |
| `--workspace` | 运行进程服务的工作空间标识。启动、成员授权、插件绑定和模型对账命令使用同一标识。 |
| `--author-origin`、`--app-origin` | 两个不同的 HTTPS 主机名，填写完整来源，例如 `https://apps.example.org`，省略尾部斜杠和路径。发布链接使用读者来源。 |
| `--author-port`、`--app-port` | 两个回环监听端口，默认 `8765`、`8766`。变更后同步调整代理。 |

## 启动与验证

为服务进程加载上述环境变量。下面的例子初始化数据库，再为 `team` 授予首位管理员并启动空白工作空间。将主机名改成你实际部署的入口。

```sh
uv run --no-sync python -m orchpact host init
uv run --no-sync python -m orchpact host members grant --workspace team --principal editor01 --role admin
uv run --no-sync python -m orchpact serve \
  --workspace team \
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

两侧返回 HTTP 200 和 `{"status":"ready"}` 表示数据库可连接且运行表已初始化。接着分两侧登录，在作者工作台完成编译、试运行和发布，在读者端用发布链接实际运行并确认候选。如果应用有独立审核，由另一位成员登录并从待办处理。部署验收应覆盖所需输入分区，例如用 Word 模板试运行并从该次记录发布，确保读者能在所选版本实际下载文件。只提供 API 的部署可在两个入口分别登录并读取 `GET /api/session`，再通过 JSON 端点执行相同步骤。

## 成员、审核岗位与会话

以代表组织内唯一人员的稳定账号标识授权。共享模式下，运行和审核归属使用 `account:<principal>`。成员权限决定可进入哪些工作台，工作流声明的审核岗位还需单独授予。

| 成员权限 | 可执行操作 |
| --- | --- |
| `reader` | 打开工作空间的发布应用并查看自己的运行。拥有当前等待所需的审核角色时，可处理其他发起人的相关待办。 |
| `author` | 拥有读者权限，也可进入作者工作台创建自己的草稿、试运行和发布。 |
| `admin` | 拥有作者权限，也可在工作台配置模型和绑定已安装的插件。成员与会话由受信宿主 CLI 管理。 |

下面使用独立审核示例声明的 `recovery_reviewer`。授权其他应用时，将角色值换成该应用对应等待点声明的角色。

```sh
uv run --no-sync python -m orchpact host members grant --workspace team --principal staff02 --role reader
uv run --no-sync python -m orchpact roles grant --workspace team --actor account:staff02 --role recovery_reviewer
uv run --no-sync python -m orchpact host sessions issue --workspace team --principal editor01 --surface author
uv run --no-sync python -m orchpact host sessions issue --workspace team --principal staff02 --surface app
```

签发命令返回 `session_id`、`code` 和 `login_deadline`。通过私密渠道交付登录码。它只在签发的入口使用一次，有效期 15 分钟。兑换后浏览器会话持续 12 小时。同一成员更换浏览器或访问另一入口时需另签登录码。作者验收自己的发布版也需要读者入口的登录码。保留会话编号以便撤销。

按需在宿主终端撤销具体会话、一个审核岗位、成员或整个工作空间的会话。撤销从下一次请求起生效。变更成员权限时会作废该成员的会话和未使用登录码，移除成员也会移除其审核岗位授权。

```sh
uv run --no-sync python -m orchpact host sessions revoke --workspace team --session-id SESSION_UUID
uv run --no-sync python -m orchpact roles revoke --workspace team --actor account:staff02 --role recovery_reviewer
uv run --no-sync python -m orchpact host members revoke --workspace team --principal staff02
uv run --no-sync python -m orchpact host sessions revoke-all --workspace team
```

## 配置模型、插件与模板

1. 在与宿主相同的 Python 环境安装受信 wheel。运行 `plugins list` 可见已发现的入口；每个工作空间单独绑定所需实现。Python 插件在宿主进程内运行。
2. 管理员在「工作空间模型」保存完整的兼容 Chat Completions 请求端点、模型标识及可选密钥。带密钥访问远程端点时使用 HTTPS。将返回的 `implementation_id` 填入文本模型插件的安装配置 `connection`，例如 `{"connection":"workspace-model:<连接修订 UUID>"}`。把 `text-model` 绑定到工作流的 `writer`。日后更换连接时，重新绑定指定修订后试运行。
3. 四插件报告助手还要求将 `nonempty-text` 绑定到 `check`、`local-inbox` 绑定到 `inbox`。Word 分区额外要求将 `word-template` 绑定到 `word`。模板主文档的段落或表格中要有完整的 `{{title}}` 和 `{{body}}` 槽位。
4. 在作者工作台上传模板，或在宿主外部私有路径准备配置文件。JSON 配置键为 `template`，值含 `media_type`（完整 DOCX MIME）和 `data`（模板二进制的标准 Base64）。节点在运行时仅传本次稿件的标题和正文。[插件契约](/docs/plugins/)

以下在产品仓库根目录构建、安装并核对 Word 模板插件。将示例配置路径替换为实际文件。

```sh
uv build --wheel plugins/word-export --out-dir artifacts/wheels
uv run --no-sync python -m orchpact plugins install artifacts/wheels/orchpact_word_export-1.1.0-py3-none-any.whl
uv run --no-sync python -m orchpact plugins bind word-template --workspace team --as word --config /private/orchpact/word.json
uv run --no-sync python -m orchpact plugins list --workspace team
```

绑定固定发行包、版本、入口、内容指纹和安装配置修订。新模板绑定后需重新试运行并发布，原发布版沿用其已固定的模板。升级已经加载的 Python 插件需要重启宿主，演练原实现是否仍可用。工作流库使用另一种安装方式：`plugins install-flow 库.orchflow --workspace team` 将声明文件登记到空间，然后用 `plugins list-flows --workspace team` 核对版本、公开入口和摘要。[工作流库](/docs/orchflow/#组合工作流库)

## 历史计量部署

新工作空间和四插件报告助手均可直接执行，模型供应商或插件可按各自约定记录费用。对于**已有额度约束的运行**，在同一环境安装 `compat/legacy-metering`，以保留原付款方和原有约束。维护前应核对对应历史工作空间。

```sh
uv pip install --python .venv/bin/python ./compat/legacy-metering
uv run --no-sync python -m orchpact host legacy-quota show --workspace team
```

查看结果中的 `credit_limit` 和 `used_credits`。维护历史限额使用 `host legacy-quota set --workspace team --credits <上限>`。需要按原约束执行的旧运行在缺少历史组件时会拒绝继续。供应商回执与故障对账同样适用于现在的文本模型插件。

## 对账未知的模型调用

页面或 HTTP 错误返回模型调用编号时，先在宿主终端查出它冻结的实现编号。等正在发送的请求结束，再核对供应商请求记录、实际响应或调查工单。供应商记录暂时缺失时保留未知状态，待证据明确再处置。

```sh
uv run --no-sync python -m orchpact model-calls pending --workspace team --call CALL_UUID
uv run --no-sync python -m orchpact model-calls reconcile --workspace team \
  --call CALL_UUID --implementation IMPLEMENTATION_ID --receipt PROVIDER_RECEIPT \
  --outcome success --result-file /path/to/private/verified-result.json
```

| 已核实终态 | 登记方式与后续操作 |
| --- | --- |
| `success` | 提供 `--result-file`。运行调用用原始结果解码后的 JSON 对象，作者描述转工作流调用用包含原始消息的 JSON 字符串。登记后发原命令恢复。 |
| `not-executed`、`rejected` | 用供应商证据确认未执行且未计费。省略结果文件；启用历史配额时释放对应预留。 |
| `invalid-response` | 用实际返回证明其无法满足原输出契约。省略结果文件；已产生的无效响应记为明确失败。 |

对账本身只登记证据，重复登记须与原凭据和终态一致。核实失败后可在仍开放的等待处选择其他获准动作。要重试已明确失败的人工动作，先重放原命令取得 `failed_call_id`，再通过通用页面的重试操作或 HTTP 提交关联的重试命令。原来成功的模型步骤复用回执，新调用可能计费。具体字段见[候选和请求重放](/docs/api/#候选和请求重放)。

## 配对备份与恢复

备份同时保存 PostgreSQL 快照和该快照引用的各版本模型密钥，生成 `database.dump`、`model-secrets/` 和用于核对摘要的 `manifest.json`。另行保管宿主参数、反向代理配置、PostgreSQL 角色和授权，各插件 wheel、版本指纹和可选前端包。模型连接修订与绑定配置（包括已绑定的 Word 模板）保存在数据库中。备份中包含用户数据和密钥，应按私有运维数据管理。

1. 使用与服务端兼容的 `pg_dump` 和 `pg_restore`，在 `PATH` 中放置同一套工具。通过 libpq 的 `PGSERVICE`、私有 `PGSERVICEFILE` 和 `PGPASSFILE` 选择数据库，也可以配置 `PGDATABASE`、`PGHOST`、`PGPORT`、`PGUSER` 和私有 `PGPASSFILE`。恢复模块要求明确提供 `PGSERVICE` 或 `PGDATABASE`。
2. 备份前在代理移开流量，等正在处理的请求结束。使用拥有当前密钥文件的服务账号，选择仓库外、与在线密钥目录互不包含的新备份路径。父目录应已存在。

   ```sh
   PGSERVICE=orchpact-source uv run --no-sync python -m orchpact.recovery backup \
     /private/backups/orchpact-001 --model-secrets /srv/orchpact/model-secrets
   ```

3. 在隔离环境准备空库和新的密钥目录路径。此时先运行 `restore`，待恢复完成后再启动宿主。恢复程序核对数据库档案和密钥摘要，检查空库并在单事务中恢复数据库。恢复的密钥文件由执行恢复的账号持有，使用复用这些密钥的宿主账号执行。

   ```sh
   PGSERVICE=orchpact-restore uv run --no-sync python -m orchpact.recovery restore \
     /private/backups/orchpact-001 --model-secrets /srv/orchpact-rehearsal/model-secrets
   ```

4. 用恢复库及其配对密钥启动隔离宿主。核对原发布链接对应的程序摘要，打开已存在的待审运行并核对候选，重放已知回执，验证恢复点中的旧模型实现和插件可用。还原报错时，保留目标密钥目录供核对数据库状态，用另一套空库和新路径再次演练。
5. 开通真实流量前，对照组织当前名单检查成员、审核岗位和插件授权；启用历史计量时检查相应额度。撤销工作空间从备份恢复的会话和未使用登录码，为现有成员重新签发。核对备份点之后的已派发付费调用。对账命令只能匹配恢复库仍有的记录。丢失记录的原请求键可能被当作新命令，先通过源库、保留的数据库日志或供应商记录核实，再恢复付费流量。

## 常见问题

| 现象 | 检查方式 |
| --- | --- |
| `/healthz` 返回 503 | 用宿主的连接参数检查数据库连通性与初始化运行表，必要时执行 `host init`。 |
| 登录接口报主机或来源不匹配 | 确认两个 HTTPS 来源与浏览器地址完全一致，反向代理保留 `Host` 和 `Origin`，且转发到各自正确的端口。 |
| 登录码无效或过期 | 验证工作空间、入口、成员权限和签发时间，确认未兑换或撤销。必要时重新签发。 |
| 审核员待办为空 | 检查应用发布版、审核账号和工作流角色授权，运行必须停在该角色的开放等待点，且审核员与发起人是不同的账号。 |
| Word 格式显示不可用 | 在宿主 Python 环境和目标工作空间核对 `word-template`、`word` 别名及模板修订。从 Word 分区试运行并确认发布，打开新版本链接。 |
| 模型配置已保存，出稿提示缺少绑定 | 在插件目录核对 `writer` 是否绑定到 `text-model` 及正确的连接修订，核对该次试运行和发布的绑定。 |
| 网页返回 503，但 API 可用 | 核对 `orchpact-frontend` 已安装至宿主环境，或 `ORCHPACT_FRONTEND_DIR` 指向可读的静态资源。 |

查看读者、作者接口的完整路径与错误码。[HTTP API 与表单](/docs/api/)
