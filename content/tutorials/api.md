# 08 · 用程序调用工作流

本页用 Python 标准库运行已安装的「工单摘要」，拿到 run ID 后查询状态和下载交付。先完成[制作第一个工作流](/docs/tutorials/first-workflow/)，并给发起账号分配额度。首次练习用本机实例与合成业务输入。

## 第一步：确认调用目标和账号

| 要确认的信息 | 本例 |
| --- | --- |
| 实例地址 | `http://127.0.0.1:8780`，改过端口就改脚本首行配置 |
| 工作流标识 | `ticket-summary` |
| 操作 | `generate` |
| Workspace | 脚本先读当前账号的默认空间，也可输入已授权的空间 ID |
| 凭据 | 使用有目标 Workspace 权限的账号和密码登录 |

下面脚本在终端用隐藏输入读取密码，登录后通过会话 Cookie 调用 API。它只连接脚本中配置的本机地址。自己的远程实例应使用正确的 HTTPS 地址。

## 第二步：保存脚本并运行

把下方代码保存成 `run-ticket.py`。脚本每次只提交一个请求，之后只查询状态。实际执行会产生模型调用。

```python
import getpass
from http.cookiejar import CookieJar
import json
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, build_opener, HTTPCookieProcessor

BASE = "http://127.0.0.1:8780/api/v1"
WORKFLOW = "ticket-summary"
client = build_opener(HTTPCookieProcessor(CookieJar()))
workspace = ""
key = input("本次请求标识 [tutorial-ticket-001]: ").strip() or "tutorial-ticket-001"

def request(method, path, value=None, idempotency_key=None):
    headers = {}
    if workspace:
        headers["X-Workspace-Id"] = workspace
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key
    body = None
    if value is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(value, ensure_ascii=False).encode()
    try:
        with client.open(Request(BASE + path, data=body, headers=headers, method=method), timeout=30) as response:
            return response.read()
    except HTTPError as error:
        raise SystemExit(f"HTTP {error.code}，请检查当前实例、空间和接口返回状态") from None

request("POST", "/auth/login", {
    "username": input("账号：").strip(),
    "password": getpass.getpass("密码："),
})
me = json.loads(request("GET", "/auth/me"))
for space in me["workspaces"]:
    print(space["name"], space["id"])
workspace = input(f"Workspace ID [{me['workspace_id']}]: ").strip() or me["workspace_id"]

workflow = f"/workflows/{WORKFLOW}"
installation = json.loads(request("GET", workflow + "/installation"))
print("已安装目录修订", installation["workflow_revision"])
payload = {
    "operation": "generate",
    "input": {"ticket": "客户反馈付款后订单仍显示待支付，未提供订单编号。"},
    "context": {},
}
run = json.loads(request("POST", workflow + "/runs", payload, key))
run_id = run["id"]
print("请求标识", key, "执行编号", run_id)
for _ in range(60):
    run = json.loads(request("GET", "/runs/" + run_id))
    if run["status"] == "completed":
        data = request("GET", "/artifacts/" + run["artifact_id"] + "/download")
        target = Path("ticket-" + run_id + ".json")
        if target.exists():
            print("结果文件已存在", target)
        else:
            target.write_bytes(data)
            print("已下载", target)
        break
    if run["status"] not in {"queued", "running"}:
        print("当前状态", run["status"], "请查询此执行或打开管理台检查")
        break
    time.sleep(2)
else:
    print("本地等待结束，请继续 GET /runs/" + run_id)
```

运行：

```sh
python3 run-ticket.py
```

Windows 可用 `py -3 run-ticket.py`。选择与管理台安装一致的 Workspace。终端输出 run ID 表示平台已受理；运行和验收成功后，会下载 `ticket-执行编号.json`。同一目录下如已有同名文件，脚本保留它。

## 第三步：保存幂等键和原输入

1. 程序准备发出 POST 前，保存本次业务请求唯一的 `Idempotency-Key`、工作流 ID、Workspace 和提交内容。
2. HTTP 超时或连接中断时，同一个业务请求用原键和原输入确认。已经受理时会得到原 run ID。
3. 已知 run ID 后用 `GET /api/v1/runs/{id}` 继续查询。脚本停止等待并不代表服务端已取消。
4. 同键改输入会冲突。只有确认要创建另一项业务请求时才换键。外部结果未知时先使用原调用的回执恢复程序。

## 用个人账号调用时

个人集成用一个支持 Cookie 的 HTTP 客户端。先向 `POST /api/v1/auth/login` 提交 `{"username":"your-user","password":"your-password"}`，保留响应的会话 Cookie。随后请求同一个实例：

1. `GET /api/v1/auth/me`，确认账号与可用空间。
2. 给业务请求带 `X-Workspace-Id`，使用有访问权限的空间。
3. `GET /api/v1/workflows/{id}/installation`，检查管理员或空间所有者已经安装。
4. `POST /api/v1/workflows/{id}/runs`，带幂等键和操作输入。
5. `GET /api/v1/runs/{id}`，成功时以 `artifact_id` 下载。离开时可调用 `DELETE /api/v1/session` 结束会话。

管理台用来发布定义、配置资源和查验运行。个人请求继续受成员权限与发起人余额限制。跨账号不要复用会话 Cookie。

## 从程序登记和安装时

第一次集成建议先在管理台完成安装，再让程序只提交运行。确实需要把发布与安装接入自动化时，分别保存每一步返回的修订号：

1. 管理员向 `POST /api/v1/workflows?revision=0` 发送完整定义。已有工作流更新时，将查询参数改为你读取到的当前目录修订。保存响应中的 `revision`。
2. 带目标 `X-Workspace-Id` 调用 `POST /api/v1/workflows/{id}/preview`。请求提交刚发布的修订和绑定，例如 `{"workflow_revision":1,"bindings":{"models":{"reasoning":"reasoning"}}}`。最后一个 `reasoning` 是实例配置 ID。
3. 核对预览里的实际模型、工具与目标修订。向 `/api/v1/workflows/{id}/install` 发送同一对象，并增加 `expected_revision`，取预览响应的 `installed_revision`。首次尚未安装时，该值为 `0`。并发冲突时重新预览，再决定是否提交。
4. 读 `/api/v1/workflows/{id}/installation`，核对当前空间引用。到这一步才可以发出本页的运行请求。发布和安装都不会发起模型调用。

## 错误速查

| 信号 | 排查方向 |
| --- | --- |
| 401 / 403 | 核对当前账号的会话、空间权限及请求是否发给原实例 |
| 404 | 核对工作流标识、空间是否安装、原运行是否属于当前空间 |
| 409 | 检查定义或安装修订冲突、幂等键与输入，或缺少固定执行计划 |
| 422 | 对照定义的输入契约，检查操作名和 JSON 字段类型 |
| 已返回 run ID，但后来失败 | 以该 run 的工作项、调用和验收记录为准，参照[执行排错](/docs/tutorials/delivery/) |

接口的完整路径、查询和控制参数见[直接运行 API](/docs/applications/)。
