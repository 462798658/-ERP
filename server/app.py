"""HTTP 入口：静态 SPA + REST API（零第三方依赖）。"""
import json
import mimetypes
import os
import re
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


def json_body(body):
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
    role = payload["role"]
    own_store = int(payload.get("store") or 0)
    all_ids = [s["id"] for s in db.get_stores(tenant_no)]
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
                    tenant_no=str(data["tenantNo"]).strip(), tenant_name=str(data["tenantName"]).strip(),
                    contact_name=str(data.get("contactName", "")).strip(), contact_phone=str(data.get("contactPhone", "")).strip(),
                    industry=str(data.get("industry", "便利店")).strip(), package_code=str(data.get("packageCode", "BASIC")).strip().upper(),
                    admin_username=str(data["adminUsername"]).strip(), admin_password=str(data["adminPassword"]),
                    store_name=str(data.get("storeName", "")).strip())
            except ValueError as e:
                raise ApiError(400, str(e))
        db.log(str(data["tenantNo"]), tid, 0, str(data["adminUsername"]), "TENANT_CREATED",
               f"开通租户 {data['tenantName']}", ip)
        return 200, {"tenantNo": str(data["tenantNo"]).strip(), "tenantName": str(data["tenantName"]).strip(),
                     "accounts": [
                         {"role": "总部运营", "username": str(data["adminUsername"]).strip(), "password": str(data["adminPassword"])},
                         {"role": "门店店长", "username": "manager01", "password": "Manager@123"},
                         {"role": "门店收银员", "username": "cashier01", "password": "Cashier@123"}]}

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
            payload = {"uid": user["id"], "tid": tenant["id"], "tno": tenant_no, "role": user["role_code"],
                       "store": user["store_id"], "scope": profile["role"]["scope"], "name": user["real_name"] or user["username"]}
            db.log(tenant_no, tenant["id"], user["id"], username, "LOGIN", f"{profile['role']['name']}登录", ip)
        return 200, {"token": sign_token(payload), "profile": profile, "home": HOME_ROUTE[payload["role"]]}

    if path == "/api/auth/profile" and method == "GET":
        payload = verify_token(bearer(headers))
        if not payload:
            raise ApiError(401, "登录已失效，请重新登录")
        profile = db.platform_profile(payload["uid"]) if payload["role"] == "PLATFORM_ADMIN" else db.user_profile(payload["tno"], payload["uid"])
        if not profile:
            raise ApiError(401, "账号不存在或已停用")
        return 200, {"profile": profile, "home": HOME_ROUTE[payload["role"]]}

    if path == "/api/auth/menus" and method == "GET":
        payload = verify_token(bearer(headers))
        if not payload:
            raise ApiError(401, "登录已失效，请重新登录")
        profile = db.platform_profile(payload["uid"]) if payload["role"] == "PLATFORM_ADMIN" else db.user_profile(payload["tno"], payload["uid"])
        return 200, {"menus": profile["menus"] if profile else []}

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
        biz_line = (query.get("bizLine", [""])[0] or "").strip() or None
        if biz_line not in ("门店零售", "O2O外卖", "批发"):
            biz_line = None
        rank_dim = query.get("rankDim", ["product"])[0]
        if rank_dim not in ("product", "category"):
            rank_dim = "product"
        rank_metric = query.get("rankMetric", ["amount"])[0]
        if rank_metric not in ("amount", "qty"):
            rank_metric = "amount"
        data = db.dashboard(tenant_no, store_ids, query.get("range", ["today"])[0], role,
                            biz_line=biz_line, rank_dim=rank_dim, rank_metric=rank_metric)
        profile = db.user_profile(tenant_no, payload["uid"])
        data["scope"] = {"role": role, "role_name": profile["role"]["name"], "scope_label": profile["role"]["scope_label"],
                         "own_store": payload.get("store", 0), "stores": profile["stores"], "active_stores": store_ids}
        return 200, data

    if path == "/api/sales/orders" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        store_ids = resolve_scope(payload, tenant["tenant_no"], query.get("storeId", [""])[0])
        try:
            limit = min(int(query.get("limit", ["50"])[0]), 200)
        except ValueError:
            limit = 50
        return 200, {"orders": db.list_orders(tenant["tenant_no"], store_ids, limit), "storeIds": store_ids}

    if path == "/api/platform/summary" and method == "GET":
        platform_ctx(headers)
        return 200, db.platform_summary()

    if path == "/api/platform/tenants" and method == "GET":
        platform_ctx(headers)
        return 200, {"tenants": db.list_tenants()}

    # ===== 区域管理 =====
    if path == "/api/basedata/areas" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        if not db.role_menu_access(tenant["tenant_no"], payload["role"], "basedata:store:area"):
            raise ApiError(403, "当前角色无区域管理菜单权限")
        return 200, {"areas": db.list_areas(tenant["tenant_no"])}

    if path == "/api/basedata/areas" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:store:area"):
            raise ApiError(403, "当前角色无区域管理菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:store:area:add"):
            raise ApiError(403, "按钮权限校验未通过：无新增区域权限")
        data = json_body(body)
        try:
            area = db.create_area(tenant_no, data.get("parentId") or 0, data.get("areaCode"), data.get("areaName"), data.get("remark", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "AREA_CREATED", f"[{area['area_code']}]{area['area_name']}", ip)
        return 200, {"area": area}

    if path == "/api/basedata/areas/import" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:store:area"):
            raise ApiError(403, "当前角色无区域管理菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:store:area:import"):
            raise ApiError(403, "按钮权限校验未通过：无批量导入区域权限")
        data = json_body(body)
        try:
            result = db.import_areas(tenant_no, data.get("parentId") or 0, data.get("text", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "AREA_IMPORTED",
               f"新增 {result['created']} 跳过 {result['skipped']}", ip)
        return 200, result

    area_match = re.match(r"^/api/basedata/areas/(\d+)$", path)
    if area_match and method in ("PUT", "DELETE"):
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:store:area"):
            raise ApiError(403, "当前角色无区域管理菜单权限")
        area_id = int(area_match.group(1))
        if method == "PUT":
            if not db.role_has_button(tenant_no, payload["role"], "basedata:store:area:edit"):
                raise ApiError(403, "按钮权限校验未通过：无编辑区域权限")
            data = json_body(body)
            try:
                area = db.update_area(tenant_no, area_id, data.get("parentId") or 0, data.get("areaCode"), data.get("areaName"), data.get("remark", ""))
            except ValueError as e:
                raise ApiError(400, str(e))
            db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "AREA_UPDATED", f"[{area['area_code']}]{area['area_name']}", ip)
            return 200, {"area": area}
        if not db.role_has_button(tenant_no, payload["role"], "basedata:store:area:delete"):
            raise ApiError(403, "按钮权限校验未通过：无删除区域权限")
        try:
            db.delete_area(tenant_no, area_id)
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "AREA_DELETED", f"区域 #{area_id}", ip)
        return 200, {"ok": True, "id": area_id}

    # ===== 商品分类管理 =====
    if path == "/api/basedata/categories" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        if not db.role_menu_access(tenant["tenant_no"], payload["role"], "basedata:product:category"):
            raise ApiError(403, "当前角色无商品分类菜单权限")
        return 200, {"categories": db.list_categories(tenant["tenant_no"])}

    if path == "/api/basedata/categories" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:category"):
            raise ApiError(403, "当前角色无商品分类菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:category:add"):
            raise ApiError(403, "按钮权限校验未通过：无新增分类权限")
        data = json_body(body)
        try:
            category = db.create_category(tenant_no, data.get("parentId") or 0, data.get("categoryCode"),
                                          data.get("categoryName"), data.get("status", 1), data.get("remark", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "CATEGORY_CREATED",
               f"[{category['category_code']}]{category['category_name']}", ip)
        return 200, {"category": category}

    if path == "/api/basedata/categories/import" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:category"):
            raise ApiError(403, "当前角色无商品分类菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:category:import"):
            raise ApiError(403, "按钮权限校验未通过：无批量导入分类权限")
        data = json_body(body)
        try:
            result = db.import_categories(tenant_no, data.get("parentId") or 0, data.get("text", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "CATEGORY_IMPORTED",
               f"新增 {result['created']} 跳过 {result['skipped']}", ip)
        return 200, result

    if path == "/api/basedata/categories/batch-delete" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:category"):
            raise ApiError(403, "当前角色无商品分类菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:category:delete"):
            raise ApiError(403, "按钮权限校验未通过：无删除分类权限")
        data = json_body(body)
        try:
            result = db.batch_delete_categories(tenant_no, data.get("ids") or [])
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "CATEGORY_BATCH_DELETED",
               f"删除 {result['deleted']} 条", ip)
        return 200, result

    category_status_match = re.match(r"^/api/basedata/categories/(\d+)/status$", path)
    if category_status_match and method == "PUT":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:category"):
            raise ApiError(403, "当前角色无商品分类菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:category:toggle"):
            raise ApiError(403, "按钮权限校验未通过：无停用/启用分类权限")
        data = json_body(body)
        category_id = int(category_status_match.group(1))
        try:
            result = db.set_category_status(tenant_no, category_id, data.get("status", 1))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "CATEGORY_STATUS_CHANGED",
               f"分类 #{category_id} 状态 {result['status']}", ip)
        return 200, result

    category_match = re.match(r"^/api/basedata/categories/(\d+)$", path)
    if category_match and method in ("PUT", "DELETE"):
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:category"):
            raise ApiError(403, "当前角色无商品分类菜单权限")
        category_id = int(category_match.group(1))
        if method == "PUT":
            if not db.role_has_button(tenant_no, payload["role"], "basedata:product:category:edit"):
                raise ApiError(403, "按钮权限校验未通过：无编辑分类权限")
            data = json_body(body)
            try:
                category = db.update_category(tenant_no, category_id, data.get("parentId") or 0, data.get("categoryCode"),
                                              data.get("categoryName"), data.get("status", 1), data.get("remark", ""))
            except ValueError as e:
                raise ApiError(400, str(e))
            db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "CATEGORY_UPDATED",
                   f"[{category['category_code']}]{category['category_name']}", ip)
            return 200, {"category": category}
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:category:delete"):
            raise ApiError(403, "按钮权限校验未通过：无删除分类权限")
        try:
            db.delete_category(tenant_no, category_id)
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "CATEGORY_DELETED",
               f"分类 #{category_id}", ip)
        return 200, {"ok": True, "id": category_id}

    # ===== 门店管理 =====
    if path == "/api/basedata/stores" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        if not db.role_menu_access(tenant["tenant_no"], payload["role"], "basedata:store:list"):
            raise ApiError(403, "当前角色无门店管理菜单权限")
        keyword = (query.get("keyword", [""])[0] or "").strip()
        return 200, {"stores": db.list_stores(tenant["tenant_no"], keyword)}

    store_match = re.match(r"^/api/basedata/stores/(\d+)$", path)
    if store_match and method == "GET":
        payload, tenant = tenant_ctx(headers)
        if not db.role_menu_access(tenant["tenant_no"], payload["role"], "basedata:store:list"):
            raise ApiError(403, "当前角色无门店管理菜单权限")
        try:
            store = db.get_store(tenant["tenant_no"], int(store_match.group(1)))
        except ValueError as e:
            raise ApiError(404, str(e))
        return 200, {"store": store}

    if path == "/api/basedata/stores" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:store:list"):
            raise ApiError(403, "当前角色无门店管理菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:store:list:add"):
            raise ApiError(403, "按钮权限校验未通过：无新增门店权限")
        data = json_body(body)
        try:
            store = db.create_store(tenant_no, data, creator=payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "STORE_CREATED", f"[{store['store_no']}]{store['store_name']}", ip)
        return 200, {"store": store}

    if path == "/api/basedata/stores/import" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:store:list"):
            raise ApiError(403, "当前角色无门店管理菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:store:list:import"):
            raise ApiError(403, "按钮权限校验未通过：无批量导入门店权限")
        data = json_body(body)
        try:
            result = db.import_stores(tenant_no, data.get("text", ""), creator=payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "STORE_IMPORTED",
               f"新增 {result['created']} 跳过 {result['skipped']}", ip)
        return 200, result

    if store_match and method in ("PUT", "DELETE"):
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:store:list"):
            raise ApiError(403, "当前角色无门店管理菜单权限")
        store_id = int(store_match.group(1))
        if method == "PUT":
            if not db.role_has_button(tenant_no, payload["role"], "basedata:store:list:edit"):
                raise ApiError(403, "按钮权限校验未通过：无编辑门店权限")
            data = json_body(body)
            try:
                store = db.update_store(tenant_no, store_id, data)
            except ValueError as e:
                raise ApiError(400, str(e))
            db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "STORE_UPDATED", f"[{store['store_no']}]{store['store_name']}", ip)
            return 200, {"store": store}
        if not db.role_has_button(tenant_no, payload["role"], "basedata:store:list:delete"):
            raise ApiError(403, "按钮权限校验未通过：无删除门店权限")
        try:
            db.delete_store(tenant_no, store_id)
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""), "STORE_DELETED", f"门店 #{store_id}", ip)
        return 200, {"ok": True, "id": store_id}

    if path == "/api/demo/action" and method == "POST":
        payload = verify_token(bearer(headers))
        if not payload:
            raise ApiError(401, "登录已失效，请重新登录")
        code = str(json_body(body).get("permissionCode", "")).strip()
        if not code:
            raise ApiError(400, "缺少按钮权限码")
        tenant_no = payload["tno"]
        allowed = db.platform_has_button(code) if payload["role"] == "PLATFORM_ADMIN" else db.role_has_button(tenant_no, payload["role"], code)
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

    def _send(self, status, payload, content_type="application/json; charset=utf-8"):
        raw = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store" if content_type.startswith("application/json") else "no-cache")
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

    def do_PUT(self):
        self._route("PUT")

    def do_DELETE(self):
        self._route("DELETE")

    def do_HEAD(self):
        self._route("GET")

    def _serve_static(self, path):
        if path in ("/", ""):
            target = WEB_DIR / "index.html"
        else:
            target = (WEB_DIR / path.lstrip("/")).resolve()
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
