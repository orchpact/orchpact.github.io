"""Install and run the site handover in an isolated Orchpact Workspace."""
from argparse import ArgumentParser
from getpass import getpass
from hashlib import sha256
from http.cookiejar import CookieJar
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPCookieProcessor, HTTPRedirectHandler, Request, build_opener

from handover import VERSION, json_bytes, read_files, require, tool_input
from tool_server import WORKFLOW_ID

REVIEW_TEAM = "交付验收组"

class FixedEndpoint(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("示例接口不允许重定向")


class Api:
    def __init__(self, base):
        parsed = urlsplit(base)
        require(parsed.scheme == "https" or (parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost", "::1"}),
                "Orchpact 地址须为 HTTPS，或使用本机回环 HTTP")
        require(not parsed.username and not parsed.password and parsed.path in {"","/"} and not parsed.query and not parsed.fragment, "请输入实例根地址")
        self.origin = base.rstrip("/")
        self.session = build_opener(FixedEndpoint(), HTTPCookieProcessor(CookieJar()))
        self.workspace = None

    def request(self, path, method="GET", value=None, key=None):
        headers = {"Origin":self.origin}
        if self.workspace:
            headers["X-Workspace-Id"] = self.workspace
        if key:
            headers["Idempotency-Key"] = key
        if value is not None:
            headers["Content-Type"] = "application/json"
        try:
            with self.session.open(Request(self.origin + "/api/v1/" + path, method=method,
                          headers=headers, data=json_bytes(value) if value is not None else None), timeout=35) as response:
                return json.load(response)
        except HTTPError as error:
            raise ValueError(f"{method} {path} 返回 HTTP {error.code}") from None

def install(api, tool_url, secret):
    """Create only the demo workspace, review policy and workspace-scoped provider rows."""
    tool_url = tool_url.rstrip("/")
    endpoint = urlsplit(tool_url)
    require(endpoint.scheme == "https" and endpoint.hostname and endpoint.path in {"","/"} and
            not endpoint.username and not endpoint.password and not endpoint.query and not endpoint.fragment, "请输入工具的 HTTPS 根地址")
    require(len(secret) >= 32, "工具令牌至少 32 个字符")
    definition = json.loads(Path(__file__).with_name("workflow.json").read_text())
    catalog = api.request("workflows")
    entry = next((item for item in catalog if item["id"] == WORKFLOW_ID), None)
    if entry:
        revision = entry["revision"]
        published = api.request(f"workflows/{WORKFLOW_ID}?revision={revision}")
        expected = api.request("workflows/validate", "POST", definition)
        require(published["sha256"] == expected["sha256"], "目录中的同名工作流与示例不一致")
    else:
        revision = api.request("workflows", "POST", definition)["revision"]
    space = api.request("workspaces", "POST", {"name":"设备交付示例"})["id"]
    api.workspace = space
    config = api.request("admin/configuration")
    bindings = {"models":{}, "tools":{}}
    for slot, tool in definition["resources"]["tools"].items():
        local_id = "tool:handover-" + space[:8] + "-" + slot
        config["value"]["providers"].append({
            "id":local_id, "category":"tool", "label":tool["description"], "enabled":True,
            "adapter":"http", "base_url":tool_url+"/"+slot, "model":"",
            "priority":100, "search":False, "thinking_disabled":False, "image_options":{},
            "pricing":{"unit":"request", "unit_size":1, "points":0}, "secret":secret,
            "tool_interface":tool["interface"], "tool_interface_version":VERSION, "implementation_version":VERSION,
            "tool_policy":{"workspace_ids":[space], "workflow_ids":[WORKFLOW_ID],
               "require_credential":True, "max_concurrency":2,
               "network":{"allowed_hosts":[endpoint.hostname], "allowed_ports":[endpoint.port or 443],
                          "allow_private":endpoint.hostname in {"127.0.0.1", "localhost", "::1"}}},
        })
        bindings["tools"][slot] = {"endpoint_ref":local_id,"implementation_version":VERSION}
    api.request("admin/configuration","PUT",{key:config[key] for key in ("revision","value")})
    installed = api.request(f"workflows/{WORKFLOW_ID}/install","POST",
                          {"workflow_revision":revision, "expected_revision":0, "bindings":bindings})
    units = api.request("workbench/organizations")["units"]
    root_unit, = [unit for unit in units if unit["name"] == REVIEW_TEAM]
    policy = api.request("policies/unit:"+root_unit["id"])
    policy["policy"]["independent_review"] = True
    api.request("policies/unit:"+root_unit["id"], "PUT", policy)
    return {"workspace":space, "installation_revision":installed["revision"]}

def stage_source(tool_url, secret, workbook, photo_dir):
    endpoint = urlsplit(tool_url)
    require(endpoint.scheme == "https" and endpoint.hostname and endpoint.path in {"","/"} and
            not endpoint.username and not endpoint.password and not endpoint.query and not endpoint.fragment, "请输入工具的 HTTPS 根地址")
    data = json_bytes(tool_input(*read_files(workbook, photo_dir)))
    opener = build_opener(FixedEndpoint())
    try:
        request = Request(tool_url.rstrip("/") + "/sources", data=data, headers={
            "Content-Type":"application/json", "Authorization":"Bearer " + secret,
        })
        with opener.open(request, timeout=30) as response:
            source = json.load(response)["source_id"]
    except HTTPError as error:
        raise ValueError(f"资料登记返回 HTTP {error.code}") from None
    require(source == sha256(data).hexdigest(), "资料登记摘要与本地资料不匹配")
    return source

def submit(api, source):
    install = api.request(f"workflows/{WORKFLOW_ID}/installation")
    run = api.request(f"workflows/{WORKFLOW_ID}/runs?installation_revision={install['revision']}", "POST",
                      {"operation":"handover","input":{"source_id":source},"context":{}}, key="handover-"+source)
    return api.origin + "/admin/?" + urlencode({"workspace":api.workspace}) + "#projects/" + quote(run["id"])

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8780")
    parser.add_argument("--username", default="admin")
    commands = parser.add_subparsers(dest="action", required=True)
    configure = commands.add_parser("install")
    configure.add_argument("--tool-url", required=True)
    run = commands.add_parser("run")
    run.add_argument("--tool-url", required=True)
    run.add_argument("--workspace", required=True)
    run.add_argument("workbook", type=Path)
    run.add_argument("photos", type=Path)
    args = parser.parse_args()
    try:
        api = Api(args.url)
        api.request("auth/login", "POST", {"username":args.username, "password":getpass("管理员密码：")})
        try:
            if args.action == "install":
                print(json_bytes(install(api, args.tool_url, getpass("工具令牌："))).decode(), end="")
            else:
                api.workspace = args.workspace
                source = stage_source(args.tool_url, getpass("工具令牌："), args.workbook, args.photos)
                print(submit(api, source))
        finally:
            api.request("session", "DELETE")
    except (ValueError, OSError, KeyError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
