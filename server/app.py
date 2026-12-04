"""HTTP 入口：静态 SPA + REST API（零第三方依赖）。"""
import json
import mimetypes
import os
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import db
from auth import sign_token, verify_token

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
REGISTER_LOCK = threading.Lock()

HOME_ROUTE = {
    "PLATFORM_ADMIN": "/platform/dashboard",
    "HQ_OPERATOR": "/dashboard",
    "STORE_MANAGER": "/store/dashboard",
    "CASHIER": "/store/pos",
}


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def json_body(body: bytes):
    if not body:
        return {}
    try:
        return json.loads(body.decode("utf-8"))
    except Exception:
        raise ApiError(400, "请求体不是合法 JSON")


def bearer(headers):
    raw = headers.get("Authorization", "")
    return raw[7:].strip() if raw.lower().startswith("bearer ") else ""


def tenant_ctx(headers):
    payload = verify_token(bearer(headers))
    if not payload:
        raise ApiError(401, "登录已失效，请重新登录")
    if payload.get("tno") == "platform":
        raise ApiError(403, "平台账号不能访问租户业务接口")
    tenant = db.get_tenant(payload["tno"])
    if not tenant or tenant["status"] != 1:
        raise ApiError(403, "租户不存在或已停用")
    return payload, tenant


def platform_ctx(headers):
    payload = verify_token(bearer(headers))
    if not payload:
        raise ApiError(401, "登录已失效，请重新登录")
    if payload.get("role") != "PLATFORM_ADMIN":
        raise ApiError(403, "仅平台管理员可访问")
    return payload


def resolve_scope(payload, tenant_no, requested_store):
    """数据范围过滤：门店账号只能访问本店；总部可访问本租户全部门店。"""
    role = payload["role"]
    own_store = int(payload.get("store") or 0)
    stores = db.get_stores(tenant_no)
    all_ids = [s["id"] for s in stores]
    if role in ("HQ_OPERATOR", "PLATFORM_ADMIN"):
        if requested_store not in (None, "", "all"):
            try:
                sid = int(requested_store)
            except ValueError:
                raise ApiError(400, "门店参数不合法")
            if sid not in all_ids:
                raise ApiError(403, f"数据权限拦截：门店 #{sid} 不属于当前租户")
            return [sid]
        return all_ids
    # 门店店长 / 收银员
    if requested_store not in (None, "", "all"):
        try:
            sid = int(requested_store)
        except ValueError:
            raise ApiError(400, "门店参数不合法")
        if sid != own_store:
            db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
                   "DATA_SCOPE_DENIED", f"{role} 尝试访问门店 #{sid}（本店 #{own_store}）")
            raise ApiError(403, f"数据权限拦截：当前账号仅可查看本门店（#{own_store}）数据，禁止访问门店 #{sid}")
    return [own_store]


def handle(method, path, query, body, headers, ip):
    if path == "/api/health":
        return 200, {"ok": True, "time": db.fmt(db.now_cn())}

    # ---------------- 认证 ----------------
    if path == "/api/auth/register" and method == "POST":
        data = json_body(body)
        for key in ("tenantName", "tenantNo", "adminUsername", "adminPassword"):
            if not str(data.get(key, "")).strip():
                raise ApiError(400, f"缺少必填项：{key}")
        if str(data.get("tenantNo", "")).lower() in ("platform", "demo"):
            raise ApiError(400, "该租户编码为系统保留，请更换")
        with REGISTER_LOCK:
            try:
                tid = db.create_tenant(
                    tenant_no=str(data["tenantNo"]).strip(),
                    tenant_name=str(data["tenantName"]).strip(),
                    contact_name=str(data.get("contactName", "")).strip(),
                    contact_phone=str(data.get("contactPhone", "")).strip(),
                    industry=str(data.get("industry", "便利店")).strip(),
                    package_code=str(data.get("packageCode", "BASIC")).strip().upper(),
                    admin_username=str(data["adminUsername"]).strip(),
                    admin_password=str(data["adminPassword"]),
                    store_name=str(data.get("storeName", "")).strip(),
                )
            except ValueError as e:
                raise ApiError(400, str(e))
        db.log(str(data["tenantNo"]), tid, 0, str(data["adminUsername"]), "TENANT_CREATED",
               f"开通租户 {data['tenantName']}", ip)
        return 200, {
            "tenantNo": str(data["tenantNo"]).strip(),
            "tenantName": str(data["tenantName"]).strip(),
            "accounts": [
                {"role": "总部运营", "username": str(data["adminUsername"]).strip(), "password": str(data["adminPassword"])},
                {"role": "门店店长", "username": "manager01", "password": "Manager@123"},
                {"role": "门店收银员", "username": "cashier01", "password": "Cashier@123"},
            ],
        }

    if path == "/api/auth/login" and method == "POST":
        data = json_body(body)
        tenant_no = str(data.get("tenantNo", "")).strip()
        username = str(data.get("username", "")).strip()
        password = str(data.get("password", ""))
        if not tenant_no or not username or not password:
            raise ApiError(400, "请输入企业编码、账号和密码")
        if tenant_no.lower() == "platform":
            user = db.authenticate_platform(username, password)
            if not user:
                raise ApiError(401, "账号或密码错误")
            profile = db.platform_profile(user["id"])
            payload = {"uid": user["id"], "tid": 0, "tno": "platform", "role": "PLATFORM_ADMIN",
                       "store": 0, "scope": "ALL", "name": user["real_name"] or user["username"]}
            db.log("platform", 0, user["id"], username, "LOGIN", "平台管理员登录", ip)
        else:
            result, err = db.authenticate_tenant(tenant_no, username, password)
            if err:
                raise ApiError(401, err)
            tenant, user = result["tenant"], result["user"]
            profile = db.user_profile(tenant_no, user["id"])
            payload = {"uid": user["id"], "tid": tenant["id"], "tno": tenant_no,
                       "role": user["role_code"], "store": user["store_id"],
                       "scope": profile["role"]["scope"], "name": user["real_name"] or user["username"]}
            db.log(tenant_no, tenant["id"], user["id"], username, "LOGIN",
                   f"{profile['role']['name']}登录", ip)
        token = sign_token(payload)
        return 200, {"token": token, "profile": profile, "home": HOME_ROUTE[payload["role"]]}

    if path == "/api/auth/profile" and method == "GET":
        token = bearer(headers)
        payload = verify_token(token)
        if not payload:
            raise ApiError(401, "登录已失效，请重新登录")
        if payload["role"] == "PLATFORM_ADMIN":
            profile = db.platform_profile(payload["uid"])
        else:
            profile = db.user_profile(payload["tno"], payload["uid"])
        if not profile:
            raise ApiError(401, "账号不存在或已停用")
        return 200, {"profile": profile, "home": HOME_ROUTE[payload["role"]]}

    if path == "/api/auth/menus" and method == "GET":
        payload = verify_token(bearer(headers))
        if not payload:
            raise ApiError(401, "登录已失效，请重新登录")
        profile = db.platform_profile(payload["uid"]) if payload["role"] == "PLATFORM_ADMIN" else db.user_profile(payload["tno"], payload["uid"])
        return 200, {"menus": profile["menus"] if profile else []}

    # ---------------- 租户业务 ----------------
    if path == "/api/stores" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        profile = db.user_profile(tenant["tenant_no"], payload["uid"])
        return 200, {"stores": profile["stores"] if profile else []}

    if path == "/api/dashboard/overview" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        role = payload["role"]
        required = "dashboard:overview" if role == "HQ_OPERATOR" else "store:dashboard:overview"
        if not db.role_menu_access(tenant_no, role, required):
            raise ApiError(403, "当前角色无首页看板访问权限")
        store_ids = resolve_scope(payload, tenant_no, query.get("storeId", [""])[0])
        range_code = query.get("range", ["today"])[0]
        data = db.dashboard(tenant_no, store_ids, range_code, role)
        profile = db.user_profile(tenant_no, payload["uid"])
        data["scope"] = {
            "role": role,
            "role_name": profile["role"]["name"],
            "scope_label": profile["role"]["scope_label"],
            "own_store": payload.get("store", 0),
            "stores": profile["stores"],
            "active_stores": store_ids,
        }
        return 200, data

    if path == "/api/sales/orders" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        store_ids = resolve_scope(payload, tenant["tenant_no"], query.get("storeId", [""])[0])
        try:
            limit = min(int(query.get("limit", ["50"])[0]), 200)
        except ValueError:
            limit = 50
        return 200, {"orders": db.list_orders(tenant["tenant_no"], store_ids, limit),
                     "storeIds": store_ids}

    # ---------------- 平台端 ----------------
    if path == "/api/platform/summary" and method == "GET":
        platform_ctx(headers)
        return 200, db.platform_summary()

    if path == "/api/platform/tenants" and method == "GET":
        platform_ctx(headers)
        return 200, {"tenants": db.list_tenants()}

    # ---------------- 按钮权限演示 ----------------
    if path == "/api/demo/action" and method == "POST":
        payload = verify_token(bearer(headers))
        if not payload:
            raise ApiError(401, "登录已失效，请重新登录")
        data = json_body(body)
        code = str(data.get("permissionCode", "")).strip()
        if not code:
            raise ApiError(400, "缺少按钮权限码")
        tenant_no = payload["tno"]
        if payload["role"] == "PLATFORM_ADMIN":
            allowed = db.platform_has_button(code)
        else:
            allowed = db.role_has_button(tenant_no, payload["role"], code)
        if not allowed:
            db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
                   "BUTTON_PERMISSION_DENIED", code, ip)
            raise ApiError(403, f"按钮权限校验未通过：当前角色不具备 {code}")
        name = db.button_name(tenant_no, code)
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "BUTTON_PERMISSION_PASSED", f"{name}（{code}）", ip)
        return 200, {"ok": True, "button": name, "message": f"按钮权限校验通过，已模拟执行「{name}」"}

    raise ApiError(404, "接口不存在")


class Handler(BaseHTTPRequestHandler):
    server_version = "RetailSaaS/1.0"

    def log_message(self, fmt, *args):
        pass

    def _send(self, status, payload, content_type="application/json; charset=utf-8", extra=None):
        raw = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store" if content_type.startswith("application/json") else "no-cache")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(raw)

    def _route(self, method):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        query = parse_qs(parsed.query)
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        ip = self.headers.get("X-Forwarded-For", self.client_address[0]).split(",")[0].strip()
        try:
            if path.startswith("/api/"):
                status, data = handle(method, path, query, body, self.headers, ip)
                self._send(status, data)
            else:
                self._serve_static(path)
        except ApiError as e:
            self._send(e.status, {"error": e.message, "status": e.status})
        except Exception:
            traceback.print_exc()
            self._send(500, {"error": "服务器内部错误", "status": 500})

    def do_GET(self):
        self._route("GET")

    def do_POST(self):
        self._route("POST")

    def do_HEAD(self):
        self._route("GET")

    def _serve_static(self, path):
        if path in ("/", ""):
            target = WEB_DIR / "index.html"
        else:
            rel = path.lstrip("/")
            target = (WEB_DIR / rel).resolve()
            if not str(target).startswith(str(WEB_DIR.resolve())):
                self._send(403, b"forbidden", "text/plain; charset=utf-8")
                return
            if not target.is_file():
                if "." in Path(path).name:
                    self._send(404, b"not found", "text/plain; charset=utf-8")
                    return
                target = WEB_DIR / "index.html"
        if not target.is_file():
            self._send(404, b"not found", "text/plain; charset=utf-8")
            return
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        self._send(200, target.read_bytes(), ctype)


def main():
    port = int(os.environ.get("PORT", "8000"))
    db.init()
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"[retail-saas] serving on http://0.0.0.0:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
