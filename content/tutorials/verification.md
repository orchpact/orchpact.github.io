# 10 · 为交付添加验证

本页教你把「看起来对」拆成可以验证的检查。先用工单摘要增加结构契约，再观察独立审校和可信 Verifier。动手前请准备一个仅用于试用的 Workspace。

## 第一步：把结果结构写进 Schema

1. 打开「工单摘要」的「发布新修订」弹窗。把作者版本改为下一版，保留工作流标识。
2. 找到 `operations.generate.output_schema`，将它的对象值替换为：

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["title", "summary", "next_steps"],
  "properties": {
    "title": {"type": "string", "minLength": 1},
    "summary": {"type": "string", "minLength": 1},
    "next_steps": {"type": "array", "items": {"type": "string"}}
  }
}
```

3. 找到操作的 `execution_plan.nodes` 中 key 为 `deliver` 的节点，把 `outputs` 里 `"result.json"` 的值也替换为同一个 Schema。保留外层文件名和其余定义。
4. 如还想在发出模型调用前拒绝缺少工单内容的输入，把 `input_schema` 的值替换为：

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["ticket"],
  "properties": {"ticket": {"type": "string", "minLength": 1}}
}
```

5. 保存新修订，并按[版本教程](/docs/tutorials/revisions/)只升级试用空间。用原工单运行一次，下载成果检查三个字段。随后把输入对象改成空对象 `{}` 再尝试，平台应在接单校验阶段拒绝这份输入。
6. 若验收失败，先看工作项的错误。Schema 可以检查字段、类型和部分结构，发现不了假称已经扣款的问题。

## 第二步：给事实和业务结论单独复核

用[部门协作示例](/docs/tutorials/teams/)观察独立审校。生产节点交付 `result.json`，审校节点读取输入和本次候选重新核算，交付 `audit.json`。核对以下三项：

1. 审校报告引用本次产物 ID。
2. 业务算式、数据来源与预期一致。
3. 返工后检查的是新代次文件，旧审校结果不能用于接受新文件。

设计自己的审核环节时，先写明「哪里不合格应返工」「返工改哪个工作项」「最多返工几次」。如果还需要独立人工接受，在执行详情按[人工验收](/docs/tutorials/delivery/)办理。

## 第三步：用隔离示例观察可信验证

主仓库内置一个不需要真实模型密钥的金额汇总演示。先在本机安装 uv 和 PostgreSQL 18 的本地二进制，或按[测试数据库说明](/docs/postgresql/#测试与-ci)配置专用测试库。macOS Homebrew 的 PostgreSQL 18 安装路径通常可由测试自动找到；其他系统可按实际位置设置 `ORCHPACT_PG_BIN`。不要把生产连接地址传给测试。

从主仓库根目录运行：

```sh
uv sync --frozen
uv run python examples/verified-delivery.py
```

单独看一次返工：

```sh
uv run python examples/verified-delivery.py --scenario repair
```

| 场景 | 应观察到 |
| --- | --- |
| pass | 结果金额为 8，记录 PASS 并接受当前产物 |
| fail | 错误结果用尽返工次数，交付被拒绝 |
| repair | 先出现 FAIL，下一代次得到 PASS，最终金额为 8 |
| inconclusive | 无法确认，证据不足以放行，未自动返工 |

这些示例使用真实的隔离 PostgreSQL 和模拟模型响应，目的是观察验收行为。阅读输出的 `generation`、产物 ID 和证据状态，确认哪一版被接受。

## 第四步：接入自己的可信 Verifier

1. 先在测试环境准备只读验证接口。明确它能给出哪些检查，例如格式、引用关系、文件是否可读取。给同一份合格和不合格样例分别测试。
2. 在工作流 `resources.tools` 声明逻辑验证器槽位，使用只读 `effect`。管理员按[可信 Verifier 配置](/docs/providers/#可信-verifier-配置)登记提供者及其接口、版本、媒体类型与支持的检查。
3. 给需要验收的节点或固定操作根输出加 `verification`。在其中选择 `tool_ref`，列出 `required_checks` 并填写必要参数。要求的检查必须被提供者声明支持。
4. 发布并在试用 Workspace 预览安装，绑定实际验证器与实现版本。先分别跑合格、不合格和证据不足三类输入。
5. 从运行详情的 API 读取 `verification_evidence`，核对候选的产物 ID、SHA-256、代次、验证器版本和 tool_call_id。只有当前候选取得满足契约的 PASS 才能通过这道验证。HTTP 成功只表示接口返回。
6. 配置改变时发新定义修订并重新安装。保留历史证据，不用新配置替旧结果补写 PASS。

完整返回结构、限制和定向返工规则见[可信验证协议](/docs/workflows/#可信-verifier-与验收)。
