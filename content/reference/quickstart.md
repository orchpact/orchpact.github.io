# 快速开始：从安装到第一次运行

本指南适合在自己电脑上**首次安装 Orchpact**。先用 Docker 启动服务、登录管理台，再任选是否接入自己的模型跑一个示例。第 1 到 3 步无需模型账号或 API Key。

如果你已经有运行中的 Orchpact，升级前请先阅读[版本兼容说明](/docs/compatibility/)和[备份恢复指南](/docs/postgresql/)。

## 1. 准备工具

1. macOS 或 Windows 安装并打开 **Docker Desktop**。Windows 可使用 [WSL 2 后端](https://docs.docker.com/desktop/features/wsl/)。Linux 安装 **Docker Engine 和 Compose 插件**。按系统选择 [Docker 官方安装教程](https://docs.docker.com/get-docker/)。
2. 安装 [Git](https://git-scm.com/install/) 和 [Python 3](https://www.python.org/downloads/)。Python 在这条路径里只用来生成本机配置。
3. 打开终端，Windows 可用 PowerShell。逐条运行：

```sh
docker info
docker compose version
git --version
python3 --version
```

如果 Windows 找不到 `python3`，用 `py -3 --version` 检查 Python。四项都能显示版本或信息后继续。如果 `docker info` 显示无法连接，请先启动 Docker，等它就绪。

## 2. 下载并启动

在终端逐行复制。运行 `cd orchpact` 后，后续命令都在这个目录执行。

```sh
git clone https://github.com/orchpact/orchpact.git
cd orchpact
python3 docker/configure.py
```

用 Windows Python 启动器时，第三行换成 `py -3 docker/configure.py`。成功后会看到「本地 Compose 配置已创建」。它把本机所需的凭据写进 `docker/.env`。若提示文件已存在，保留该文件并继续。

```sh
docker compose --env-file docker/.env config --quiet
docker compose --env-file docker/.env up -d --build --wait
docker compose --env-file docker/.env ps
```

第一条检查命令成功时不输出内容。首次构建需要联网下载镜像和依赖，请等启动命令执行完。`ps` 应显示 `orchpact` 和 `postgres` 都是 `healthy`。PostgreSQL 和数据卷由 Compose 创建。

## 3. 登录管理台

1. 用文本编辑器打开项目下的 `docker/.env`。如果文件管理器隐藏了点文件，从编辑器的「打开文件」中输入路径。
2. 找到 `ORCHPACT_API_TOKEN=` 那一行，只复制等号右边的值。
3. 在浏览器打开 [本机管理台](http://127.0.0.1:8780/admin/)，把值粘贴到 **API Token**，点击「验证并进入」。出现「工作总览」即安装完成。也可打开 [本机就绪检查](http://127.0.0.1:8780/readyz)，确认返回 `{"status":"ready"}`。

把 `docker/.env` 留在本机。管理凭据只粘贴到自己实例的登录页。若只想搭好服务，可以到这一步为止。

## 4. 配置第一个文本模型（可选）

这一步需要一个提供 OpenAI 兼容 `chat/completions` 接口、支持 JSON 输出的文本模型。从供应商控制台拿到 **HTTPS 基础地址、模型 ID、API Key**。

1. 在管理台点「提供者配置」→「编辑配置」。在编辑器里的 `providers` 列表中找到 `"id": "reasoning"` 的配置块，保留其他配置项。下面是要修改的字段示例：

   ```json
   {
     "enabled": true,
     "base_url": "https://api.example.com/v1",
     "model": "替换为供应商的模型ID",
     "secret": "替换为供应商的API Key"
   }
   ```

   把示例中的域名、模型 ID 和密钥替换成自己的值。`base_url` 填供应商给出的基础地址，Orchpact 会自动追加 `/chat/completions`。已有的三个字段就地修改。`secret` 是新字段，放在这条 `reasoning` 记录里，例如添加到 `"model": "…",` 后面，行末保留逗号。请勿用上面的片段覆盖整个编辑器。

2. 点击「保存」。列表中 `Text` 显示「可用」后继续。这个状态表示启用开关与凭据已配置，真正的模型调用在下一节发生。
3. 点击顶部「账号与积分」。用管理会话找到 `platform-admin`，点「积分管理」。填 **1000** 和调整原因（例如「首次运行示例」），点击「保存积分调整」。这是给当前发起账号分配的内部额度。模型供应商按自己的账户计费。

## 5. 跑通第一个工作流（会调用模型）

这个例子用两条记录计算总额，再由另一支团队检查结果。全程使用同一个 Workspace，初次试用可沿用顶部默认的「平台工作空间」。

1. 打开仓库里的 [department-review.json](https://github.com/orchpact/orchpact/blob/85f1ca19969b57eaf5a391db14bc4b2c3103b59d/examples/workflows/department-review.json)，复制整个文件内容。回到管理台，进入「工作流目录」→「登记工作流」，全选并替换编辑器内容，再点「保存」。应出现 **Department collaboration** 工作流卡片。
2. 在这张卡片点「预览与安装资源」。首次安装时，模型应该自动选中刚配置的 `reasoning`。若 `bindings.models.reasoning` 为空，填入 `reasoning` 后点「保存」。下一窗是「确认安装资源」，再点一次「保存」。第一次是预览，第二次把工作流修订与模型绑定安装到当前空间。
3. 在同一张卡片点「直接运行」，将编辑器内容替换为下列输入，点击「保存」一次。这个动作会创建执行，并消耗所配置模型的额度。

   ```json
   {
     "operation": "calculate",
     "input": {
       "records": [
         { "id": "source-a", "amount": 3 },
         { "id": "source-b", "amount": 5 }
       ]
     },
     "context": {}
   }
   ```

4. 跳到执行详情后，稍等再点右上角「刷新」。验收成功时，项目为「已完成」，「已验收结果」中的 `total` 为 **8**，`source_ids` 包含 `source-a` 和 `source-b`。也可以在对应工作项点击「下载交付」，查看 `result.json` 或审校文件。若执行失败，先在详情页看工作项错误和调用记录。

想从自己的需求开始，可以接着看[第一次制作工作流](/docs/workflows/#第一次制作工作流)，用表单从零做一个「工单摘要」。

## 停止、再次打开与排错

在同一个 `orchpact` 目录运行以下命令。用完先等项目结束，再停止服务。下次打开 Docker 后用第二条命令启动。两条命令分别运行，停止会保留数据库和文件卷。

```sh
docker compose --env-file docker/.env stop
docker compose --env-file docker/.env up -d --wait
```

| 遇到的问题 | 怎么处理 |
| --- | --- |
| 找不到 `docker/.env` 或 `compose.yaml` | 先进入下载的 `orchpact` 目录，完成第 2 步的配置生成，再启动。 |
| 端口 8780 已被占用 | 打开 `docker/.env`，把 `ORCHPACT_PORT=8780` 改为 `ORCHPACT_PORT=8781`，重跑启动命令，浏览器也使用 8781。 |
| 启动失败或打不开网页 | 在仓库目录运行 `docker compose --env-file docker/.env ps`，再用 `docker compose --env-file docker/.env logs --tail=80 orchpact postgres` 查看日志。首次构建卡在下载时，检查 Docker 的网络后重试启动命令。 |
| 登录提示凭据无效 | 确认使用当前目录 `docker/.env` 的 `ORCHPACT_API_TOKEN`，复制时不要带字段名或空格。 |
| 预览说模型不可用 | 检查 `reasoning` 是否已启用并保存了密钥，`bindings.models.reasoning` 是否填写了配置 ID `reasoning`。 |
| 无法运行或积分不足 | 检查页面顶部 Workspace 是否选对、安装是否已确认，以及当前发起账号是否有可用积分。 |
| 供应商返回 401 或 404 | 在提供者配置检查密钥、基础地址和模型 ID。检查原项目的调用状态后，再决定如何处理。 |

长期使用时，保留同一份 Compose 凭据和两个数据卷。备份与恢复详见 [Docker 运维](/docs/docker/)和 [PostgreSQL 运维](/docs/postgresql/)。

## 可选：从 Python 源码运行

需要 Python 3.11–3.13、uv、专用 PostgreSQL 数据库及匹配的 PostgreSQL 客户端。PostgreSQL 18 是当前验证基线。

```sh
git clone https://github.com/orchpact/orchpact.git
cd orchpact
uv sync --frozen
uv run orchpact --root /absolute/private/orchpact-instance init
# 在该实例 .env 中设置 ORCHPACT_DATABASE_URL，使用专用空库。
uv run orchpact --root /absolute/private/orchpact-instance check
uv run orchpact --root /absolute/private/orchpact-instance serve --host 127.0.0.1 --port 8780
```

`init` 为新实例生成权限 600 的私有配置，不打印管理凭据。`check` 校验配置和数据库连接；服务启动时才取得实例独占锁、执行必要的初始化和迁移。不要为同一库启动多个 Uvicorn worker。数据库、文件目录与恢复流程见 [PostgreSQL 运维](/docs/postgresql/)。

## 可选：不用模型密钥体验完整执行

需要独立测试 PostgreSQL：安装本地二进制并配置 ORCHPACT_PG_BIN，或指定有 CREATEDB 权限的专用 ORCHPACT_TEST_DATABASE_URL；备份客户端通过 ORCHPACT_PG_DUMP 指定。不要指向业务库。

```sh
uv run python examples/verified-delivery.py
uv run python evals/verify_contracts.py --output /absolute/new/contracts.json
uv run python scripts/smoke_release.py --output /absolute/new/smoke.json
```

`verified-delivery.py` 展示通过、拒绝、修复和证据不足四种验收结果。`verify_contracts.py` 检查授权、验收、未知结果与幂等结算。`smoke_release.py` 在临时实例中通过 CLI 启动服务，用管理员 Bearer Token 调用直接工作流 HTTP 接口，并在重启后核验历史记录。这些脚本使用隔离存储和合成供应商响应。

接下来阅读 [架构](/docs/architecture/)、[公开接口](/docs/compatibility/)与[管理台](/docs/console/)。
