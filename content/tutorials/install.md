# 01 · 安装与登录

目标是在自己电脑上启动 Orchpact 和 PostgreSQL，并打开管理台。安装到这一步无需模型密钥，也无需单独安装 PostgreSQL。已有数据的实例请走[升级教程](/docs/tutorials/upgrade/)。

## 第一步：安装工具并确认能用

1. macOS、Windows 安装并打开 [Docker Desktop](https://docs.docker.com/get-docker/)。Windows 可以使用 [WSL 2 后端](https://docs.docker.com/desktop/features/wsl/)。Linux 安装 Docker Engine 和 Compose 插件。
2. 安装 [Git](https://git-scm.com/install/) 和 [Python 3](https://www.python.org/downloads/)。本教程里 Python 负责生成配置，Orchpact 在容器里运行。
3. 打开终端（Windows 可用 PowerShell），逐条运行：

```sh
docker info
docker compose version
git --version
python3 --version
```

Windows 若找不到 `python3`，试 `py -3 --version`。如果 `docker info` 显示无法连接，等 Docker Desktop 启动，或检查 Linux 上的 Docker 服务及当前用户权限。

## 第二步：下载、生成配置、启动

在终端进入你用来放项目的目录，然后逐条运行：

```sh
git clone https://github.com/orchpact/orchpact.git
cd orchpact
python3 docker/configure.py
```

使用 Windows Python 启动器时，把第三条换成 `py -3 docker/configure.py`。成功会出现「本地 Compose 配置已创建」。如果提示文件已存在，保留原 `docker/.env`。这个文件里有当前实例的管理员凭据和数据库密码。

从现在起，Compose 命令都在包含 `compose.yaml` 的目录执行。

```sh
docker compose --env-file docker/.env config --quiet
docker compose --env-file docker/.env up -d --build --wait
docker compose --env-file docker/.env ps
```

第一条成功时没有输出。第一次构建需要联网获取基础镜像和依赖。等第二条退出后看第三条，`orchpact` 和 `postgres` 应都显示 `healthy`。

## 第三步：打开管理台

1. 用文本编辑器打开本项目的 `docker/.env`。文件夹隐藏点文件时，直接在编辑器中打开该路径。
2. 找到 `ORCHPACT_API_TOKEN=`，复制等号后面的值。
3. 在自己的浏览器地址栏输入 `http://127.0.0.1:8780/admin/`。在 **API Token** 框粘贴该值，点「验证并进入」。看到「工作总览」就说明登录成功。
4. 也可在地址栏打开 `http://127.0.0.1:8780/readyz`，应返回 `{"status":"ready"}`。这个检查无需登录。

管理凭据只用于自己实例的登录。保持 `docker/.env` 私有，备份时还需保留数据库和文件卷。

## 怎么停机或再次打开

等当前执行结束，再运行第一条。以后要继续使用，先打开 Docker，再单独运行第二条。

```sh
docker compose --env-file docker/.env stop
docker compose --env-file docker/.env up -d --wait
```

停止后数据还在。后续使用同一个项目、凭据文件和卷。需要备份时参考[备份和恢复](/docs/tutorials/backup/)。

## 卡住了怎么办

| 看到的情况 | 下一步 |
| --- | --- |
| Docker 无法连接 | 打开 Docker Desktop，或检查 Docker Engine，再运行 `docker info` |
| Compose 找不到配置 | 运行 `cd orchpact`，确认目录内有 `compose.yaml`，并生成 `docker/.env` |
| 8780 端口被占用 | 将 `docker/.env` 的 `ORCHPACT_PORT` 改为 `8781`，重跑启动命令，浏览器同样使用 8781 |
| 容器未健康 | 运行下面的日志命令，寻找最先出现的错误。下载超时先检查 Docker 网络 |
| Token 无效 | 核对浏览器访问的端口和本次 `docker/.env` 是否匹配，复制凭据时去掉字段名及多余空格 |

```sh
docker compose --env-file docker/.env ps
docker compose --env-file docker/.env logs --tail=80 orchpact postgres
```

下一步：[接入模型与分配积分](/docs/tutorials/models/)。有源码开发或独立数据库需求时，参考[快速开始](/docs/quickstart/)和[PostgreSQL 参考](/docs/postgresql/)。
