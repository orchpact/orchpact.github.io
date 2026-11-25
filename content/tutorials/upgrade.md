# 12 · 安全升级已有实例

本页给已经在 Docker 里使用 Orchpact 的管理员。目标是在保留数据的情况下验证新代码，然后有依据地切换。应用接入方式、工作流安装版本和平台镜像由不同步骤管理。

最初从空白安装请使用[安装与登录](/docs/tutorials/install/)。如果当前实例用了自己的镜像、域名、部署脚本或扩展，以下命令只作为标准独立 Compose 的参考，先确认这些接入在新版本仍被支持。

## 第一步：记录正在运行的基线

1. 在现有实例的源码目录运行：

```sh
git status --short
git rev-parse HEAD
docker compose --env-file docker/.env ps
docker compose --env-file docker/.env images
```

2. 记录源码提交、当前镜像 ID、卷名、入口和正在使用的工作流修订。逐个列出必须继续可用的调用者和扩展。
3. 在升级前查阅[公开接口与版本策略](/docs/compatibility/)。记录可能影响启动、授权、查询和业务调用的变更。

## 第二步：处理旧签名网关的兼容性

如果现有接入有如下任一特征，先验证接入改造，再升级服务：

- 配置中有 `products` / `frontends`。
- 应用依赖 Ed25519 签名或发送旧 `X-Orchpact-*` 签名头。
- 主业务入口调用 `/api/v1/apps/{id}/runs`。
- 工作流操作依赖动态规划，没有固定 `execution_plan`。

在隔离环境让客户端改用平台会话、明确的 Workspace 和 `/api/v1/workflows/{id}/runs`。已登记定义应核对是否包含固定执行计划；发布并安装兼容修订后再试跑。验证每个必要入口的登录、权限、状态查询和文件下载。旧数据仍需按原边界保存与核对。历史兼容接口不提供新签名接入。[兼容细节](/docs/applications/#子应用功能移除与历史兼容)。

## 第三步：构建并在隔离环境演练

1. 在备份前先选定明确的目标提交或标签。在另一个目录检出，保留现有运行副本。
2. 使用唯一镜像标签。例如在候选环境的私有 env 文件中设 `ORCHPACT_IMAGE=orchpact-standalone:upgrade-candidate`。候选项目、端口、数据库及文件卷与生产不同。
3. 在候选目录执行（将环境文件名换成实际路径）：

```sh
docker compose --env-file docker/.env config --quiet
docker compose --env-file docker/.env build orchpact
```

4. 按[恢复演练](/docs/tutorials/backup/)把数据恢复到一个隔离实例，用候选镜像启动。观察 PostgreSQL 和管理台是否健康，核对原工作流、安装、历史运行和产物，记录日志及镜像 ID。
5. 在隔离环境按目标业务跑通新入口。模型请求可能产生费用，可先用模拟提供者。遇到迁移或权限失败，保留隔离日志，先修复再重复验证。

## 第四步：在维护窗口切换

1. 保留旧源码、旧镜像和旧配置。确认候选通过。
2. 暂停接单并等待在途工作结束。处理未知外部请求与占用的预留，再停止主进程。
3. 按[备份教程](/docs/tutorials/backup/)保存本次停止时刻的 PostgreSQL、配套文件及环境配置，并完成恢复核验。跳过备份教程中「重新启动原实例」的命令，业务实例留待下一步切换。
4. 使用同一实例的 Compose 项目、数据库及文件卷；保留已有密钥。依据你的部署方式切换到已验证镜像并启动。标准 Compose 在目标源码目录中更新实例私有 env 的 `ORCHPACT_IMAGE` 后可运行：

```sh
docker compose --env-file docker/.env config --quiet
docker compose --env-file docker/.env up -d --no-build --wait
docker compose --env-file docker/.env ps
docker compose --env-file docker/.env logs --tail=80 orchpact
```

5. 核对实际容器使用的镜像和 `/readyz`，登录管理台读取历史。按清单验证既有客户端、账号和空间，确认成功后恢复业务提交。工作流新修订需要另按[版本教程](/docs/tutorials/revisions/)选择性升级空间。

任何时候都只让一个 Orchpact 主进程持有同一数据库和配套文件卷。数据库迁移要求配对的备份，切换时不要删除卷或用新空库重新初始化。

## 第五步：决定如何回退

- **只发生可兼容的代码问题**：先确认旧镜像读得懂当前 Schema 与配置，再用旧镜像及其配置启动，保留现有数据。
- **发生不兼容的迁移**：先停止写入并保存当前库、文件和费用证据。用隔离恢复验证旧镜像需要的备份。正式回退前评估快照后新增的写入是否需要另行处理。
- **外部结果不明**：保留原任务、幂等键和回执。不要通过再提交来验证升级结果。

升级记录应包含备份位置、候选与旧镜像、恢复演练结果、实际切换时间、验收证据和遗留限制。
