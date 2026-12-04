# 01 · 安装与登录

本页适用于已有旧版 Docker 项目源码的环境。安装当前 `main` 请使用 [V1 试用与部署指南](/docs/v1/)。

目标是在自己电脑上启动 Orchpact 和 PostgreSQL，并打开管理台。安装到这一步无需模型密钥，也无需单独安装 PostgreSQL。已有数据的实例请走[升级教程](/docs/tutorials/upgrade/)。

## 第一步：安装工具并确认能用

1. macOS、Windows 安装并打开 [Docker Desktop](https://docs.docker.com/get-docker/)。Windows 可以使用 [WSL 2 后端](https://docs.docker.com/desktop/features/wsl/)。Linux 安装 Docker Engine 和 Compose 插件。
2. 安装 [Git](https://git-scm.com/install/) 和 [Python 3](https://www.python.org/downloads/)。Python 用于运行启动脚本，Orchpact 在容器里运行。
3. 打开终端（Windows 可用 PowerShell），逐条运行：

```sh
docker info
docker compose version
git --version
python3 --version
```

Windows 若找不到 `python3`，试 `py -3 --version`。如果 `docker info` 显示无法连接，等 Docker Desktop 启动，或检查 Linux 上的 Docker 服务及当前用户权限。

## 启动并登录

在终端逐行执行：

```sh
cd /path/to/legacy-orchpact
python3 docker/start.py
```

Windows 可将最后一行换成 `py -3 docker/start.py`。首次启动时，在终端为默认账号 `admin` 设置至少 12 个字符的密码。等待脚本显示启动完成，打开它给出的地址并登录。

脚本生成 `docker/.env` 中的数据库连接配置。重复运行时会沿用此文件和已有管理员。安装成功后，从[入门教程的模型步骤](/docs/quickstart/)继续运行履约示例。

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
| 登录失败 | 确认访问的是本次终端显示的地址，使用首次初始化的账号与密码 |

```sh
docker compose --env-file docker/.env ps
docker compose --env-file docker/.env logs --tail=80 orchpact postgres
```

有源码开发或独立数据库需求时，参考[PostgreSQL 参考](/docs/postgresql/)。
