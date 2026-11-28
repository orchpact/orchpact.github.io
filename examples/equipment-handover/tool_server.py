"""Serve the demo's four deterministic Orchpact tools over HTTPS."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from hmac import compare_digest
from http import HTTPStatus
import json
import os
from pathlib import Path
import re
import ssl
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile

from openpyxl.utils.exceptions import InvalidFileException

from handover import (
    CHECKS, VALIDATORS, VERSION, build_package, decode_tool_input, load_input, require, verify_package,
)

WORKFLOW_ID = "equipment-handover"
PACKAGE = "handover.zip"
MIME = "application/zip"

def read_source(folder, source_id):
    require(re.fullmatch("[a-f0-9]{64}", source_id), "资料引用无效")
    raw = (folder / (source_id + ".json")).read_bytes()
    require(sha256(raw).hexdigest() == source_id, "已登记资料摘要不匹配")
    return decode_tool_input(json.loads(raw))

def store_source(folder, raw):
    workbook, photos = decode_tool_input(json.loads(raw))
    require(len(workbook) <= 1024 ** 2, "Excel 超过 1 MiB")
    require(all(re.fullmatch(r"[A-Za-z0-9_-]{1,48}\.(jpg|jpeg|png)", name) for name in photos), "照片名称无效")
    source_id = sha256(raw).hexdigest()
    with NamedTemporaryFile(dir=folder) as stream:
        stream.write(raw)
        stream.flush()
        try:
            os.link(stream.name, folder / (source_id + ".json"))
        except FileExistsError:
            pass
    return {"source_id": source_id}

def tool_result(interface, arguments, folder):
    workbook, photos = read_source(folder, arguments["source_id"])
    slot = interface.removeprefix("handover.")
    if slot in VALIDATORS:
        try:
            project, sheets = load_input(workbook)
            detail = VALIDATORS[slot](project, sheets, photos)
            status = "PASS"
        except (BadZipFile, InvalidFileException, ValueError, OSError, KeyError) as error:
            detail = str(error)
            status = "FAIL"
        return {"files": {f"{slot}.json": {"status": status, "message": detail}}}
    require(interface == "handover.render", "接口不存在")
    require(all(arguments[slot]["status"] == "PASS" for slot in CHECKS), "存在未通过的检查，阻断交付")
    _, package = build_package(workbook, photos)
    require(package is not None, "源资料独立复核未通过")
    verify_package(package)
    return {"artifacts": {PACKAGE: {
        "media_type": MIME, "sha256": sha256(package).hexdigest(), "data_base64": b64encode(package).decode()
    }}}

def handler(secret, folder):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            correct = compare_digest(self.headers.get("Authorization", ""), "Bearer " + secret)
            if not correct:
                self.send_error(HTTPStatus.UNAUTHORIZED)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                require(0 < size <= 3_100_000, "请求大小无效")
                raw = self.rfile.read(size)
                if self.path == "/sources":
                    result = store_source(folder, raw)
                else:
                    data = json.loads(raw)
                    require(data["version"] == VERSION, "版本不匹配")
                    require(self.path == "/" + data["interface"].removeprefix("handover."), "工具路径不匹配")
                    result = tool_result(data["interface"], data["arguments"], folder)
            except (KeyError, ValueError, TypeError, OSError, BadZipFile, InvalidFileException):
                self.send_error(HTTPStatus.UNPROCESSABLE_ENTITY)
                return
            raw = json.dumps(result, ensure_ascii=False).encode()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
    return Handler

def server(host, port, cert, key, secret, folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(folder.is_dir() and not folder.is_symlink() and folder.stat().st_mode & 0o077 == 0,
            "资料目录须为私有目录，权限 700")
    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ssl_context.load_cert_chain(cert, key)
    result = ThreadingHTTPServer((host, port), handler(secret, folder))
    result.socket = ssl_context.wrap_socket(result.socket, server_side=True)
    return result

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9443)
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--cert", required=True, type=Path)
    parser.add_argument("--key", required=True, type=Path)
    args = parser.parse_args()
    secret = os.environ.get("HANDOVER_TOOL_SECRET", "")
    if len(secret) < 32:
        parser.error("HANDOVER_TOOL_SECRET 至少 32 个字符")
    with server(args.host, args.port, args.cert, args.key, secret, args.data_dir) as service:
        service.serve_forever()

if __name__ == "__main__":
    main()
