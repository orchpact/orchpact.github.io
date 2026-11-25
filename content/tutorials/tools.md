# 09 · 连接工具并审批外部写入

先让一个只读工具返回结果，再练习由人确认的外部写入。本页适合已经能发布、安装和运行普通工作流的管理员。需要一个**由你控制的测试 HTTPS 接口**。如果只有真实业务接口，先完成只读环节，或者在源码的隔离测试中观察审批机制。

## 第一步：确认测试接口的约定

Orchpact 会向你配置的完整工具地址发送 POST。业务参数在请求 JSON 的 `arguments` 字段中。每次调用还携带 `tool_call_id`、`idempotency_key`、`interface` 和 `version`。本例约定接收 `{"ticket_id":"TEST-001"}`，成功返回：

```json
{"files":{"result.json":{"found":true}}}
```

试用接口使用隔离数据。先确认 HTTPS 证书、响应 JSON 和服务端日志都正常。工具地址的主机、端口、重定向与网络范围由提供者策略和运行时检查，默认不开放私有地址。需要认证时，测试服务使用托管 Bearer 密钥。

## 第二步：在提供者配置登记工具

先确认实例已有一个可用的文本提供者，参见[模型与积分](/docs/tutorials/models/)。管理台「提供者配置」→「编辑配置」，把下面对象追加到现有的 `providers` 数组。保留原有配置。改 `base_url`、主机白名单和空间 ID，确认没有同名提供者。Workspace ID 可用管理台「API」中的 `GET /api/v1/auth/me` 查到。

```json
{
  "id": "tool:ticket-lookup",
  "category": "tool",
  "label": "测试工单查询",
  "enabled": true,
  "adapter": "http",
  "base_url": "https://tools.example.com/sandbox/ticket-lookup",
  "model": "",
  "key_env": "",
  "secondary_key_env": "",
  "priority": 100,
  "search": false,
  "thinking_disabled": false,
  "image_options": {},
  "pricing": {"unit": "request", "unit_size": 1, "points": 0},
  "tool_interface": "ticket.lookup",
  "tool_interface_version": "1.0.0",
  "implementation_version": "1.0.0",
  "tool_policy": {
    "workspace_ids": ["replace-with-workspace-id"],
    "workflow_ids": ["ticket-tool-demo"],
    "require_credential": false,
    "max_concurrency": 1,
    "network": {"allowed_hosts": ["tools.example.com"], "allowed_ports": [443], "allow_private": false}
  }
}
```

若接口要求凭据，把 `require_credential` 改为 `true`，并在这个对象新增 `secret`。价格 0 表示这次测试的**内部积分计价**，接口自己的费用由对方决定。保存后提供者应显示可用。

## 第三步：登记一份确定性工具工作流

进入「工作流目录」→「登记工作流」，替换为完整定义：

```json
{
  "format": "orchpact-workflow",
  "id": "ticket-tool-demo",
  "name": "测试工单查询",
  "version": "1.0.0",
  "resources": {
    "tools": {
      "lookup": {
        "interface": "ticket.lookup",
        "version": "1.0.0",
        "effect": "read",
        "input_schema": {
          "type": "object",
          "required": ["ticket_id"],
          "properties": {"ticket_id": {"type": "string"}}
        },
        "output_schema": {
          "type": "object",
          "required": ["files"],
          "properties": {
            "files": {
              "type": "object",
              "required": ["result.json"],
              "properties": {"result.json": {"type": "object"}}
            }
          }
        }
      }
    }
  },
  "units": [{"key": "entry", "name": "查询组", "purpose": "查询测试工单"}],
  "operations": {
    "lookup": {
      "unit": "entry",
      "instruction": "查询输入指定的测试工单",
      "input_schema": {
        "type": "object",
        "required": ["ticket_id"],
        "properties": {"ticket_id": {"type": "string"}}
      },
      "output_schema": {"type": "object"},
      "output_file": "result.json",
      "tool_limit": 1,
      "execution_plan": {
        "result_node": "lookup",
        "nodes": [{
          "key": "lookup",
          "unit": "entry",
          "kind": "tool",
          "tool_ref": "lookup",
          "description": "调用测试工单查询",
          "expected": "result.json",
          "arguments": {"ticket_id": {"$ref": "input", "path": "ticket_id"}},
          "outputs": {"result.json": {"type": "object"}}
        }]
      }
    }
  }
}
```

保存后选择授权的 Workspace，打开这张卡片的「预览与安装资源」。首次登记时可将预览 JSON 替换为：

```json
{
  "workflow_revision": 1,
  "bindings": {
    "models": {},
    "tools": {
      "lookup": {"endpoint_ref": "tool:ticket-lookup", "implementation_version": "1.0.0"}
    }
  }
}
```

若卡片上是其他修订，填那个明确值。保存预览，再保存确认。这个工作流只有工具节点，运行无需选择模型。点「直接运行」，提交：

```json
{"operation":"lookup","input":{"ticket_id":"TEST-001"},"context":{}}
```

在执行详情刷新。成功应看到工具调用与 `result.json`。在测试服务日志核对实际收到的 `ticket_id` 和调用次数。

## 第四步：在隔离环境练习外部写入审批

1. 在你控制的测试服务建独立端点，只写测试记录。例如接收同样的 `ticket_id`，返回 `{"files":{"result.json":{"recorded":true}}}`。复制只读提供者的配置，在列表中新增一条，不改原有查询提供者：

   | 字段 | 新值 |
   | --- | --- |
   | `id` | `tool:ticket-test-write` |
   | `label` | 测试工单写入 |
   | `base_url` | 你自己的测试写入 HTTPS 地址 |
   | `tool_interface` | `ticket.test_write` |
   | `tool_policy.workflow_ids` | `["ticket-write-demo"]` |

   主机白名单与实际地址一致，保留对测试 Workspace 的限制。接口版本和实现版本可继续用 `1.0.0`。

2. 复制第三步的整份定义。把顶层 `id` 改为 `ticket-write-demo`，名称改为「测试工单写入」。在 `resources.tools.lookup` 中，将 `interface` 改为 `ticket.test_write`，`effect` 改为 `external_write`，并添加 `"requires_approval": true`。同步修改操作指令和节点描述，将含义从「查询」改为「写入测试记录」。为便于跟着练习，保留槽位名 `lookup`、操作名 `lookup` 和节点的 `kind: "tool"`。
3. 登记并在测试空间安装。预览时把 `bindings.tools.lookup.endpoint_ref` 改为 `tool:ticket-test-write`，核对实现版本并确认。点「直接运行」，沿用这页的输入结构，把工单编号改为 `TEST-WRITE-001`。
4. 刷新执行，从「待处理」或项目的「外部写操作审批」选「查看目标与参数」。核对提供者、实现版本和 `ticket_id`。此时服务端应该还没收到写入，平台也没有为这笔待批写入预留费用。
5. 先做一轮「拒绝调用」，确认测试服务无写入。用 `TEST-WRITE-002` 另开一条新的测试任务，再核对并点「批准并排队」。确认测试服务仅收到这次批准对应的请求。执行前仍会复查权限与预算。
6. 如果外部写入结果未知，保留原业务键与调用编号，查目标系统或受支持的只读对账接口。不要再批准新的等价写入来探测原结果。

## 预览或运行失败时

- **没有日志**：检查当前空间、工作流白名单、模型与工具槽位是否绑定齐全、是否在等待审批。
- **接口不匹配**：定义 `interface/version` 必须匹配提供者 `tool_interface/tool_interface_version`，绑定中的实现版本单独填写。
- **响应不合约定**：检查返回的是 `files` 外层包裹，且内部有节点声明的精确文件名。
- **不能接入私有地址或证书报错**：检查 DNS、HTTPS 证书、允许的主机和端口。保持测试接口和生产接口隔离。

更多字段见[工具定义](/docs/workflows/#确定性工具节点)、[可信工具提供者](/docs/providers/#可信工具提供者)和[审批接口](/docs/applications/#查询与控制)。
