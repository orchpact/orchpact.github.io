# 13 · 把重复步骤做成可复用组件

当两个工作流都要做同一项工作，例如摘要或格式检查，可以把那段执行计划提取成一个本地 JSON 组件。组件在发布**之前**展开。管理台收到的是普通工作流，资源仍由 Workspace 安装。本例在主仓库根目录操作，需要已经安装 uv。

## 第一步：创建组件文件

在主仓库根目录新建 `tutorial-components` 文件夹。把下方内容保存为 `tutorial-components/ticket.summary@1.0.0.json`。文件名必须和组件 ID、版本对应。

```json
{
  "format": "orchpact-component",
  "component_id": "ticket.summary",
  "version": "1.0.0",
  "parameters_schema": {
    "type": "object",
    "additionalProperties": false,
    "required": ["instruction"],
    "properties": {"instruction": {"type": "string"}}
  },
  "inputs": {},
  "outputs": {"result": {"node": "summarize", "file": "result.json"}},
  "resources": {"models": {"reasoning": {"capabilities": ["text", "json"]}}, "tools": {}},
  "units": [{"key": "entry", "name": "摘要组", "purpose": "提炼工单事实", "model": "reasoning"}],
  "operation": {
    "unit": "entry",
    "instruction": "摘要交付",
    "input_schema": {"type": "object"},
    "output_schema": {"type": "object"},
    "output_file": "result.json",
    "execution_plan": {
      "result_node": "summarize",
      "nodes": [{
        "key": "summarize",
        "unit": "entry",
        "description": {"$param": "instruction"},
        "expected": "result.json",
        "staff": {
          "name": "摘要员",
          "role": "提炼工单事实",
          "reason": "固定负责摘要交付",
          "model": "reasoning",
          "capabilities": ["text", "json"]
        },
        "outputs": {"result.json": {"type": "object"}}
      }]
    }
  }
}
```

在终端计算组件的规范 SHA-256，复制输出的 64 位字符串。这里用 Orchpact 的摘要算法，普通文件哈希不能代替它。

```sh
uv sync --frozen
uv run python -c "import json; from pathlib import Path; from orchpact.kernel.workflows import definition_digest; print(definition_digest(json.loads(Path('tutorial-components/ticket.summary@1.0.0.json').read_text(encoding='utf-8'))))"
```

## 第二步：创建引用组件的作者文件

把下方内容保存为主仓库根目录的 `tutorial-author.json`，将 `替换为组件摘要` 换成上一步输出。

```json
{
  "format": "orchpact-component-workflow",
  "id": "ticket-summary-component-demo",
  "name": "复用工单摘要",
  "version": "1.0.0",
  "components": {
    "ticket": {
      "use": "ticket.summary@1.0.0",
      "sha256": "替换为组件摘要",
      "with": {"instruction": "读取工单，提炼事实和待核实事项，交付摘要 JSON。"},
      "inputs": {},
      "ports": {"result.json": "result"}
    }
  },
  "workflow": {
    "resources": {"models": {"reasoning": {"capabilities": ["text", "json"]}}},
    "units": [{"key": "root", "name": "客服组", "purpose": "整理工单", "model": "reasoning"}],
    "operations": {
      "generate": {
        "unit": "root",
        "instruction": "读取输入中的 ticket，交付工单摘要。",
        "input_schema": {
          "type": "object",
          "required": ["ticket"],
          "properties": {"ticket": {"type": "string"}}
        },
        "output_schema": {"type": "object"},
        "output_file": "result.json",
        "execution_plan": {
          "result_node": "ticket",
          "nodes": [{"component": "ticket", "outputs": {"result.json": {"type": "object"}}}]
        }
      }
    }
  }
}
```

`ticket` 是本次使用这个组件的名字。`ports` 左边是宿主要接收的文件名，右边是组件 `outputs` 里的端口名。`with.instruction` 的值将替换组件节点中的 `$param` 对象。

## 第三步：展开并检查

```sh
uv run orchpact component-expand tutorial-author.json --components-dir tutorial-components --output tutorial-expanded.json --report tutorial-expand-report.json
uv run orchpact workflow-check tutorial-expanded.json
```

输出文件必须是两个不同的**新文件**。如果先前已生成，另用新的文件名。展开不连接实例、数据库和模型。

打开展开结果，检查顶层 `format` 为 `orchpact-workflow`，节点 `ticket__summarize` 和模型槽位 `ticket__reasoning` 存在。展开报告的 `source_map` 可以追溯到原组件节点。管理台要登记的是 `tutorial-expanded.json`，作者文件、组件文件和报告留作源码材料。

## 第四步：登记、安装和试跑

1. 选择试用 Workspace。打开「工作流库 → 平台目录 → 导入 JSON」，粘贴展开结果，在画布中打开。核对节点和交付后，点「校验并预览」和「发布工作流」。
2. 预览安装时，把定义列出的**每个**模型槽位绑定到已启用的文本模型配置。这个例子里的根槽位和组件槽位都可以指向同一个 `reasoning` 实例提供者。
3. 用已安装画布的「发起运行」提交[工单示例输入](/docs/tutorials/first-workflow/#第四步粘贴输入并验收)，核对 `result.json`。
4. 组件逻辑需要改时，另存新版本文件，更新引用和摘要，输出新的展开文件。验证后再发布新工作流修订并升级目标空间。

遇到找不到组件、摘要不匹配、参数缺失或端口不匹配时，分别检查文件名、规范摘要、`with` 和输出契约。需要将上一节点的结构化结果传入组件时，继续阅读[组件输入端口与定义约束](/docs/workflows/#编译期-json-组件)。
