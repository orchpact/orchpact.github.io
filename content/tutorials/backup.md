# 11 · 备份与恢复演练

本页从标准 Docker Compose 实例做一份完整备份，再恢复到另一个本机实例。数据库、交付文件与配置必须对应同一个停止时刻。教程使用 macOS/Linux/WSL 的 shell，命令在 Orchpact 主仓库执行。

示例假设原实例用默认 Compose 项目名、文件 `docker/.env` 和端口 8780。自定义项目名需要在原实例的每条 Compose 命令加原 `-p`；使用其他环境文件则替换对应路径。先准备足够空间保存原数据和一份演练副本。

## 第一步：记录当前状态并停止接单

1. 在管理台确认没有排队、执行中、尚未决定的外部写操作或待确认的付费请求。维护期间暂停提交，先处理在途调用。
2. 记下当前源码提交、镜像和运行服务。有现成的已完成任务，可以记一个 run ID，下载对应产物，作为恢复对照。

```sh
git rev-parse HEAD
docker compose --env-file docker/.env ps
docker compose --env-file docker/.env images
```

3. 只停止 Orchpact，保留 PostgreSQL 在线：

```sh
docker compose --env-file docker/.env stop orchpact
docker compose --env-file docker/.env ps
```

停止实例后，数据库仍然健康，管理台暂时打不开。这时可以生成与文件卷一致的 PostgreSQL 备份。

## 第二步：建立私有备份

逐段执行，任一命令失败先读错误，确认备份完整后再进入恢复。下面变量只在当前终端有效。

```sh
umask 077
backup_name="orchpact-$(date +%Y%m%d-%H%M%S)"
backup_dir="$HOME/orchpact-backups/$backup_name"
backup_volume="${backup_name}-staging"
mkdir -p "$HOME/orchpact-backups"
mkdir -m 700 "$backup_dir"
docker volume create "$backup_volume"
```

临时备份卷用于让容器中的 Orchpact 写文件，随后把完整快照导出到宿主机。不要用实例文件卷当备份目标。

```sh
docker compose --env-file docker/.env run --rm --no-deps -T \
  --user 0 --entrypoint sh -v "$backup_volume:/backup" orchpact \
  -ec 'chown 10001:10001 /backup; chmod 700 /backup'

docker compose --env-file docker/.env run --rm --no-deps -T \
  -v "$backup_volume:/backup" orchpact backup /backup/snapshot

docker compose --env-file docker/.env run --rm --no-deps -T \
  --user 0 --entrypoint tar -v "$backup_volume:/backup:ro" orchpact \
  -C /backup -cf - snapshot > "$backup_dir/snapshot.tar"

cp -p docker/.env "$backup_dir/compose.env"
chmod 600 "$backup_dir/snapshot.tar" "$backup_dir/compose.env"
git rev-parse HEAD > "$backup_dir/source-commit.txt"
```

检查归档：

```sh
tar -tf "$backup_dir/snapshot.tar" | grep -E '^snapshot/(database.dump|var/database-instance|config/)'
```

应包含 `snapshot/database.dump`、`snapshot/var/database-instance` 和 `snapshot/config/`。备份也包含原产物、回执、证据及配套私有文件。环境凭据单独保存在 `compose.env`。这两份文件都有敏感内容，请一同存放于受保护的位置，不上传 Git 仓库。

确认归档可读取、配置已保存后，可清理本次专用的临时备份卷。仅对上面 `docker volume create` 创建的临时卷使用 `docker volume rm "$backup_volume"`。

确认归档已保存后，原实例可重新启动：

```sh
docker compose --env-file docker/.env up -d --wait
```

## 第三步：创建隔离的恢复目标

恢复演练使用新项目名、新数据库卷和新文件卷。保持原实例可用，务必检查下方项目名此前未使用。不要把恢复命令指向原项目。

```sh
docker compose ls --all
restore_project="orchpact-restore-$(date +%Y%m%d-%H%M%S)"
restore_env="$backup_dir/restore-drill.env"
cp "$backup_dir/compose.env" "$restore_env"
```

用编辑器打开 `restore-drill.env`，把端口改为 `ORCHPACT_PORT=8788`，并确认 8788 未占用。演练采用与原实例匹配的源码和本机镜像。如果同一电脑上仍有原镜像，可继续使用。开始前可把练习的外部网络与模型调用隔离，本次只做状态与历史结果核验。

```sh
docker compose --env-file "$restore_env" -p "$restore_project" up -d --wait postgres
docker compose --env-file "$restore_env" -p "$restore_project" ps
```

此时只应有新目标的 PostgreSQL，状态为 healthy。此步骤需要空卷生成的空库。

## 第四步：成对恢复数据库和文件

在同一个终端运行以下命令。这里的密码只通过容器中已有的环境提供。

```sh
tar -xOf "$backup_dir/snapshot.tar" snapshot/database.dump | \
  docker compose --env-file "$restore_env" -p "$restore_project" exec -T postgres \
  sh -ec 'export PGPASSWORD="$ORCHPACT_POSTGRES_PASSWORD"; exec pg_restore -h 127.0.0.1 -U orchpact -d orchpact --exit-on-error --no-owner --no-acl'
```

如果导入报错，停在这里。检查目标是否为本次新项目和空库，重新准备隔离目标。避免对半恢复的库叠加导入。

```sh
docker compose --env-file "$restore_env" -p "$restore_project" run \
  --rm --no-deps -T --user 0 --entrypoint sh orchpact -ec '
    target=/var/lib/orchpact
    test ! -e "$target/var" && test ! -e "$target/config"
    scratch=$(mktemp -d)
    tar -xf - -C "$scratch"
    test -f "$scratch/snapshot/var/database-instance"
    cp -a "$scratch/snapshot/var" "$scratch/snapshot/config" "$target/"
    chown -R 10001:10001 "$target/var" "$target/config"
  ' < "$backup_dir/snapshot.tar"
```

现在启动恢复的 Orchpact：

```sh
docker compose --env-file "$restore_env" -p "$restore_project" up -d --no-build --wait
docker compose --env-file "$restore_env" -p "$restore_project" ps
```

## 第五步：验证恢复结果

1. 在浏览器地址栏打开 `http://127.0.0.1:8788/readyz`，确认状态为 `ready`。
2. 用备份中原管理员的账号与密码登录恢复实例。确认账号、空间、目录修订与安装版本符合备份时记录。
3. 打开之前记下的 run，核对状态、付款人、调用记录和已验收结果。下载产物，对照备份前保存的文件。将两个文件分别命名为 `before.json` 和 `restored.json` 后，macOS 可用 `shasum -a 256 before.json restored.json`，Linux/WSL 可用 `sha256sum before.json restored.json`。文件类型不限，文件名换成实际名称。两行摘要应相同。
4. 不通过重新调用供应商来验收历史。用只读核验检查旧产物、回执和权限。
5. 记录本次备份时间、源码、镜像和结果，再停止恢复演练项目：

```sh
docker compose --env-file "$restore_env" -p "$restore_project" stop
```

若启动提示库和文件目录不匹配，重新检查两份材料是否来自同一 `snapshot.tar`，并核对末次恢复使用的 Compose 项目。不要重新生成文件标识掩盖错配。真实迁移或回滚前评估备份之后新增的执行、产物和费用。[PostgreSQL 存储与运维](/docs/postgresql/)。
