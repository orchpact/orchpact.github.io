(function (root) {
  'use strict';

  // These are local, illustrative records. This page never calls a runtime or provider.
  const unit = {
    key: 'analysis', name: '分析团队', purpose: '核对记录并交付结果', model: 'reasoning',
    crew: {process: 'sequential', members: [
      {key: 'analyst', name: '分析员', role: '核对原始记录', instruction: '提交有依据的工作记录', capabilities: ['text', 'json']},
      {key: 'writer', name: '编写员', role: '形成最终交付', instruction: '依据团队记录交付 result.json', capabilities: ['text', 'json']}
    ]}
  };
  const contracts = {
    definition: {file: 'workflow.json · units[] 片段', value: unit, caption: 'reasoning 是能力槽位。实际模型标识留在使用方绑定中。'},
    binding: {file: 'POST /api/v1/workflows/{id}/install', value: {
      workflow_revision: 1, expected_revision: 0, bindings: {models: {reasoning: 'local-text-profile'}}
    }, caption: '先预览固定的工作流修订与资源绑定，再将预览返回的 installed_revision 作为 expected_revision 提交安装。'},
    invocation: {file: 'POST /api/v1/workflows/{id}/runs', value: {
      operation: 'calculate', input: {records: [{id: 'source-a', amount: 3}, {id: 'source-b', amount: 5}]}, context: {}
    }, caption: '使用平台会话和 Idempotency-Key 发起执行。服务使用当前 Workspace 已安装的修订，默认要求所选操作声明固定计划。'},
    snapshot: {file: 'GET /api/v1/runs/{id} · 选取字段', value: {
      workflow: {id: 'department-review', revision: 1, sha256: '<definition-sha256>', installation_revision: 1, bindings: {models: {reasoning: 'local-text-profile'}}},
      crew_runs: [{id: '<crew-id>', status: 'completed', roster: [{key: 'analyst', agent_id: '<agent-id>'}, {key: 'writer', agent_id: '<another-agent-id>'}]}]
    }, caption: '运行保留来源与资源绑定。crew_runs 将本次岗位与真实 Crew、Agent ID 关联；此处为字段示意。'}
  };

  const admission = {
    label: '身份与准入', badge: 'ADMISSION', title: '先明确这是谁的委托。',
    description: '服务端核对平台会话、Workspace 成员身份、幂等键与输入契约，并记录发起执行的账号为付款人。',
    recordLabel: '准入边界 · 概念示意', record: {workflow: 'department-review', workspace: 'workspace-a', idempotency: 'key + content fingerprint', payer: 'initiating user'},
    note: '同一 Workspace 与工作流中，相同幂等键和输入在安装升级后仍返回原执行。'
  };
  const snapshot = {
    label: '冻结工作快照', badge: 'SNAPSHOT', title: '保存本次执行所依据的约定。',
    description: '冻结工作项的职责、岗位、模型和限制，并保存工作流来源与原付款人。后来修改声明，不会改写这份快照。',
    recordLabel: '工作项快照 · 概念示意', record: {workflow_revision: 1, participants: ['analyst', 'writer'], profile: 'local-text-profile', limits: {model_steps: 12, tool_steps: 8, seconds: 300}},
    note: '同一 attempt 的全部成员与辅助 Crew 共享执行额度。'
  };
  const crew = {
    label: '启动执行团队', badge: 'CREWAI', title: '为当前工作装配新的 Crew。',
    description: '为参与岗位创建独立 Agent 和 Task。CrewAI 顺序推进任务，前一岗位的 notes 经 Task context 交给后一岗位，最后一岗提交候选 JSON。',
    recordLabel: '运行对象 · 概念示意', record: {crew: 'fresh instance', process: 'sequential', tasks: ['analyst', 'writer'], context: 'previous Tasks', result: 'candidate JSON'},
    note: '长期复用的是声明；上下文、工具缓存和 Agent 对象不跨运行共享。'
  };
  const effect = {
    label: '受控外部调用', badge: 'EFFECT', title: '每一次外部调用都重新过边界。',
    description: 'BaseLLM 与 BaseTool 回到平台服务。检查当前身份、岗位能力、授权和额度，再预留费用、发出请求、保存回执并按实际用量结算。',
    recordLabel: '调用与账务 · 选取字段示意', record: {request: {kind: 'model', status: 'completed'}, accounting: {state: 'settled'}, receipt: 'persisted', payer: 'original initiating user'},
    note: '模型步骤与实际 API 请求分开记录；协议修正的请求也分别计费。'
  };
  const artifact = {
    label: '登记当前产物', badge: 'CONTRACT', title: '把候选输出变成可核验产物。',
    description: '平台校验 JSON Schema、文件约束与已声明的一致性规则，再登记不可变产物。独立审校读取当前实际依赖，结构通过仍须等待对应验收。',
    recordLabel: '产物身份 · 概念示意', record: {artifact: 'artifact-a', file: 'result.json', sha256: '<content-sha256>', generation: 1, review: 'pending'},
    note: '产物与原始回执保存在配套文件中；权限检查覆盖下载与读取。'
  };
  const accepted = {
    label: '审校后接受交付', badge: 'ACCEPTED', title: '验收的是这份产物的这个版本。',
    description: '独立审校通过当前产物，适用的验收规则满足后，平台才接受最终交付。完成状态、产物身份与账务记录各自保留。',
    recordLabel: '验收关联 · 概念示意', record: {artifact: 'artifact-a', generation: 1, review: {passed: true, reviewed_artifact_ids: ['artifact-a']}, run_status: 'completed'},
    note: '专业内容的可靠性仍需具体评估，平台保证的是已声明规则的执行。'
  };
  const rejection = {
    label: '审校定位缺口', badge: 'REWORK', tone: 'warning', title: '审校失败，定向回到负责的阶段。',
    description: '审校记录具体问题和责任节点，平台在返工额度内重做受影响的上游与下游。已有产物保留，旧稿不会被新稿覆盖。',
    recordLabel: '缺陷反馈 · 概念示意', record: {artifact: 'artifact-a', review: {passed: false, issues: [{node_key: 'analysis', field: 'total', reason: '与原始记录不一致'}]}, next: 'bounded targeted rework'},
    note: '审校是独立工作项；返工继续受项目预算与生命周期上限约束。'
  };
  const revised = {
    label: '登记修订产物', badge: 'GENERATION 2', title: '新产物需要与它对应的新验收。',
    description: '新的团队启动重新完成受影响工作，交付 artifact-b。保留 artifact-a 和它的审校记录；旧的通过或拒绝结论不能代替新稿验收。',
    recordLabel: '修订身份 · 概念示意', record: {previous_artifact: 'artifact-a', artifact: 'artifact-b', generation: 2, sha256: '<new-content-sha256>', review: 'pending'},
    note: '同一个文件名可以对应多个不可变版本，身份和哈希明确区分。'
  };
  const reaccepted = {
    ...accepted, title: '重新审校，再接受修订稿。',
    description: '审校读取最新产物与依赖，填写当前产物 ID。generation 2 经过对应的新验收后，平台交付 artifact-b，旧稿及其记录仍可核验。',
    record: {artifact: 'artifact-b', generation: 2, review: {passed: true, reviewed_artifact_ids: ['artifact-b']}, run_status: 'completed'}
  };
  const pending = {
    label: '请求已经发出', badge: 'IN FLIGHT', title: '请求发出后，取消也可能已产生费用。',
    description: '平台已经完成授权与预留，并向供应商发送请求。外部系统与本地事务不是同一个原子边界，响应尚未确认时不能推断调用没有发生。',
    recordLabel: '在途请求 · 选取字段示意', record: {request: {kind: 'model', status: 'started'}, accounting: {state: 'held', settled_points: null}, response: 'not yet confirmed'},
    note: '预留与实际费用分开；未知用量不会写成零。'
  };
  const unknown = {
    label: '先核对真实回执', badge: 'UNKNOWN', tone: 'warning', title: '未知结果，先恢复证据。',
    description: '重启后先恢复已保存的回执与结算。缺少确认回执的步骤保留 unknown，工作项为 interrupted；平台不自动重发未知的付费请求。',
    recordLabel: '恢复边界 · 选取字段示意', record: {request: {status: 'unknown'}, accounting: {state: 'held', settled_points: null}, work_item: 'interrupted', automatic_replay: false},
    note: '核对真实回执后再作明确决定；重试保留原付款人与幂等边界。'
  };
  const scenarios = {
    normal: [admission, snapshot, crew, effect, artifact, accepted],
    repair: [admission, snapshot, crew, effect, artifact, rejection, revised, reaccepted],
    unknown: [admission, snapshot, crew, pending, unknown]
  };
  const initialState = () => ({scenario: 'normal', index: 0});
  function transition(state, action) {
    if (action.type === 'scenario' && Object.hasOwn(scenarios, action.value)) return {scenario: action.value, index: 0};
    const frames = scenarios[state.scenario] || scenarios.normal;
    let index = state.index;
    if (action.type === 'next') index += 1;
    if (action.type === 'previous') index -= 1;
    if (action.type === 'select' && Number.isInteger(action.index)) index = action.index;
    return {...state, index: Math.min(frames.length - 1, Math.max(0, index))};
  }

  const examples = {contracts, scenarios, initialState, transition};
  if (typeof module === 'object' && module.exports) module.exports = examples;
  else root.OrchpactExamples = examples;
})(typeof globalThis === 'undefined' ? this : globalThis);
