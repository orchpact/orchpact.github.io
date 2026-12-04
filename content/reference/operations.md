# 团队部署、备份与恢复

本机演示适合在同一浏览器完成第一份报告。共享宿主为一个工作空间提供持久 PostgreSQL、成员账号、两个独立的 HTTPS 入口和累计模型调用额度。

## 启动共享宿主

安装 Orchpact 后，用受控的服务环境设置 `ORCHPACT_DATABASE_URL` 和 `ORCHPACT_MODEL_SECRET_DIR`。数据库应专用，密钥目录使用绝对路径并仅服务账号可访问。以下命令在产品仓库根目录运行。

```sh
uv run --frozen python -m orchpact host init
uv run --frozen python -m orchpact host quota set --workspace team --credits 100
uv run --frozen python -m orchpact host members grant --workspace team --principal editor01 --role admin
uv run --frozen python -m orchpact serve \
  --definition examples/report-assistant/report-assistant.orchflow --workspace team \
  --author-origin https://author.example.org --app-origin https://apps.example.org
```

在同一主机配置 HTTPS 反向代理，将两个主机名分别转发到 `127.0.0.1:8765` 和 `127.0.0.1:8766`，保留 `Host` 和 `Origin`。访问两侧 `/healthz`，确认数据库可查询并已设置额度。[代理配置和启动参数](https://github.com/orchpact/orchpact/blob/main/docs/shared-host.md#启动)

## 登录、授权与模型额度

用 `host sessions issue --workspace team --principal editor01 --surface author` 发放作者登录码。登录码仅适用于指定入口，15 分钟内只能使用一次。读者使用 `--surface app`，其审核岗位通过 `roles grant` 单独授予。撤销会话和成员由受信宿主执行。

管理员登录作者工作台后配置兼容 Chat Completions 的模型，按需安装和绑定插件。累计额度和单次运行预算同时生效。用 `host quota show --workspace team` 查看累计上限和已占用单位。将额度设为 0 会停止新增模型调用，已有回执仍可复用。[成员、会话和额度命令](https://github.com/orchpact/orchpact/blob/main/docs/shared-host.md)

## 对账与配对备份

- **结果未知时**，先核实供应商记录，用 `model-calls pending` 查找冻结的实现编号，再用 `model-calls reconcile` 登记已核实的终态。未核实的请求保留预留，后续操作仍受原运行和候选约束。[对账命令与终态](https://github.com/orchpact/orchpact/blob/main/README.md#核对模型调用)
- **备份与恢复**使用 `python -m orchpact.recovery backup` 和 `restore`。数据库与引用的模型密钥取自同一快照。恢复到空库与新的密钥目录后，核对发布版本、待审候选和回执，再开通流量。[备份和恢复命令](https://github.com/orchpact/orchpact/blob/main/README.md#配对备份与恢复演练)
- **恢复到较早的备份点**时，单独核对其后的付费调用与权限变更。对账工具只能匹配数据库已有的调用记录。源库记录缺失时，保持停流并根据外部账单和运营记录核实未决请求。[对账记录范围](https://github.com/orchpact/orchpact/blob/main/src/orchpact/model_calls.py#L349)
