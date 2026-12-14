"""HTTP 入口：静态 SPA + REST API（零第三方依赖）。"""
import csv
import io
import json
import mimetypes
import os
import re
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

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


class BinaryResponse:
    """直接输出字节流的响应（CSV 导出、图片文件）。"""

    def __init__(self, content, content_type, headers=None, status=200):
        self.content = content
        self.content_type = content_type
        self.headers = headers or {}
        self.status = status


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

    # ===== 新品申请 =====
    if path == "/api/files/applies" or path.startswith("/api/files/applies/"):
        files_match = re.match(r"^/api/files/applies/([A-Za-z0-9_-]+)/(\d+)/(.+)$", path)
        if not files_match:
            raise ApiError(404, "图片不存在")
        if method != "GET":
            raise ApiError(404, "接口不存在")
        tenant_no, apply_id, filename = files_match.group(1), int(files_match.group(2)), files_match.group(3)
        token = bearer(headers) or (query.get("token", [""])[0] or "")
        payload = verify_token(token)
        if not payload or payload.get("tno") != tenant_no or tenant_no == "platform":
            raise ApiError(401, "登录已失效，请重新登录")
        try:
            content, content_type = db.apply_image_file(tenant_no, apply_id, filename)
        except ValueError as e:
            raise ApiError(404, str(e))
        return 200, BinaryResponse(content, content_type, {"Cache-Control": "private, max-age=3600"})

    if path == "/api/basedata/product-apply/list" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:new-apply"):
            raise ApiError(403, "当前角色无新品申请菜单权限")
        store_ids = resolve_scope(payload, tenant_no, query.get("storeId", [""])[0])
        if payload["role"] in ("HQ_OPERATOR", "PLATFORM_ADMIN") and not query.get("storeId", [""])[0]:
            store_ids = None
        try:
            page = int(query.get("page", ["1"])[0] or 1)
            page_size = int(query.get("pageSize", ["20"])[0] or 20)
        except ValueError:
            page, page_size = 1, 20
        return 200, db.list_product_applies(
            tenant_no,
            keyword=(query.get("keyword", [""])[0] or "").strip(),
            store_ids=store_ids,
            status=query.get("status", [""])[0] or None,
            start_time=query.get("startTime", [""])[0] or None,
            end_time=query.get("endTime", [""])[0] or None,
            page=page, page_size=page_size,
            sort=query.get("sort", ["applyAt"])[0],
            order=query.get("order", ["desc"])[0],
        )

    if path == "/api/basedata/product-apply/export" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:new-apply"):
            raise ApiError(403, "当前角色无新品申请菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:new-apply:export"):
            raise ApiError(403, "按钮权限校验未通过：无导出新品申请权限")
        store_ids = resolve_scope(payload, tenant_no, query.get("storeId", [""])[0])
        if payload["role"] in ("HQ_OPERATOR", "PLATFORM_ADMIN") and not query.get("storeId", [""])[0]:
            store_ids = None
        data = db.export_product_applies(
            tenant_no,
            keyword=(query.get("keyword", [""])[0] or "").strip(),
            store_ids=store_ids,
            status=query.get("status", [""])[0] or None,
            start_time=query.get("startTime", [""])[0] or None,
            end_time=query.get("endTime", [""])[0] or None,
            sort=query.get("sort", ["applyAt"])[0],
            order=query.get("order", ["desc"])[0],
        )
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(data["headers"])
        writer.writerows(data["rows"])
        content = ("\ufeff" + buf.getvalue()).encode("utf-8")
        filename = f"product_applies_{db.now_cn().strftime('%Y%m%d')}.csv"
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_APPLY_EXPORTED", f"导出 {len(data['rows'])} 条", ip)
        return 200, BinaryResponse(content, "text/csv; charset=utf-8",
                                   {"Content-Disposition": f'attachment; filename="{filename}"'})

    if path == "/api/basedata/product-apply/barcode-check" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:new-apply"):
            raise ApiError(403, "当前角色无新品申请菜单权限")
        try:
            exclude_apply_id = int(query.get("excludeApplyId", ["0"])[0] or 0)
        except ValueError:
            exclude_apply_id = 0
        return 200, db.check_apply_barcode(tenant_no, (query.get("barcode", [""])[0] or "").strip(), exclude_apply_id)

    if path == "/api/basedata/product-apply/submit" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:new-apply"):
            raise ApiError(403, "当前角色无新品申请菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:new-apply:submit"):
            raise ApiError(403, "按钮权限校验未通过：无提交权限")
        data = json_body(body)
        try:
            return 200, db.submit_product_applies(tenant_no, data.get("ids") or [], payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))

    if path == "/api/basedata/product-apply/audit" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:new-apply"):
            raise ApiError(403, "当前角色无新品申请菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:new-apply:audit"):
            raise ApiError(403, "按钮权限校验未通过：无审核权限")
        data = json_body(body)
        try:
            return 200, db.audit_product_applies(tenant_no, data.get("ids") or [], payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))

    if path == "/api/basedata/product-apply/reject" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:new-apply"):
            raise ApiError(403, "当前角色无新品申请菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:new-apply:reject"):
            raise ApiError(403, "按钮权限校验未通过：无驳回权限")
        data = json_body(body)
        try:
            return 200, db.reject_product_applies(tenant_no, data.get("ids") or [], data.get("reason", ""),
                                                  payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))

    apply_clone_match = re.match(r"^/api/basedata/product-apply/(\d+)/clone$", path)
    if apply_clone_match and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:new-apply:add"):
            raise ApiError(403, "按钮权限校验未通过：无复制权限")
        store_map = {s["id"]: (s.get("store_name") or s.get("name") or "") for s in db.get_stores(tenant_no)}
        sid = int(payload.get("store") or 0)
        try:
            return 200, db.clone_product_apply(tenant_no, int(apply_clone_match.group(1)),
                                               payload.get("name", ""), sid, store_map.get(sid, ""))
        except ValueError as e:
            raise ApiError(400, str(e))

    apply_match = re.match(r"^/api/basedata/product-apply/(\d+)$", path)
    if apply_match and method == "GET":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:new-apply"):
            raise ApiError(403, "当前角色无新品申请菜单权限")
        detail = db.get_product_apply(tenant_no, int(apply_match.group(1)))
        if payload["role"] not in ("HQ_OPERATOR", "PLATFORM_ADMIN") and detail.get("storeId") != int(payload.get("store") or 0):
            raise ApiError(403, "数据权限拦截：仅可查看本门店申请")
        return 200, detail

    if apply_match and method == "PUT":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:new-apply:add"):
            raise ApiError(403, "按钮权限校验未通过：无编辑权限")
        data = json_body(body)
        detail = db.get_product_apply(tenant_no, int(apply_match.group(1)))
        if payload["role"] not in ("HQ_OPERATOR", "PLATFORM_ADMIN") and detail.get("storeId") != int(payload.get("store") or 0):
            raise ApiError(403, "数据权限拦截：仅可编辑本门店申请")
        try:
            return 200, db.update_product_apply(tenant_no, int(apply_match.group(1)), data,
                                                payload.get("name", ""), submit=bool(data.get("submit")))
        except db.OptimisticLockError:
            raise ApiError(409, "申请已被他人修改，请刷新后重试")
        except ValueError as e:
            raise ApiError(400, str(e))

    if apply_match and method == "DELETE":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:new-apply:delete"):
            raise ApiError(403, "按钮权限校验未通过：无删除权限")
        detail = db.get_product_apply(tenant_no, int(apply_match.group(1)))
        if payload["role"] not in ("HQ_OPERATOR", "PLATFORM_ADMIN") and detail.get("storeId") != int(payload.get("store") or 0):
            raise ApiError(403, "数据权限拦截：仅可删除本门店申请")
        try:
            return 200, db.delete_product_apply(tenant_no, int(apply_match.group(1)), payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))

    if path == "/api/basedata/product-apply" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:new-apply:add"):
            raise ApiError(403, "按钮权限校验未通过：无新增权限")
        data = json_body(body)
        store_map = {s["id"]: (s.get("store_name") or s.get("name") or "") for s in db.get_stores(tenant_no)}
        sid = int(payload.get("store") or 0)
        try:
            return 200, db.create_product_apply(tenant_no, data, payload.get("name", ""), sid,
                                                store_map.get(sid, ""), submit=bool(data.get("submit")))
        except ValueError as e:
            raise ApiError(400, str(e))

    # ===== 商品管理 =====
    if path == "/api/files/products" or path.startswith("/api/files/products/"):
        files_match = re.match(r"^/api/files/products/([A-Za-z0-9_-]+)/(\d+)/(.+)$", path)
        if not files_match:
            raise ApiError(404, "图片不存在")
        if method != "GET":
            raise ApiError(404, "接口不存在")
        tenant_no, product_id, filename = files_match.group(1), int(files_match.group(2)), files_match.group(3)
        token = bearer(headers) or (query.get("token", [""])[0] or "")
        payload = verify_token(token)
        if not payload or payload.get("tno") != tenant_no or tenant_no == "platform":
            raise ApiError(401, "登录已失效，请重新登录")
        try:
            content, content_type = db.product_image_file(tenant_no, product_id, filename)
        except ValueError as e:
            raise ApiError(404, str(e))
        return 200, BinaryResponse(content, content_type, {"Cache-Control": "private, max-age=3600"})

    # === 商品组模板 ===
    GROUP_MENU = "basedata:product:group"

    if path == "/api/basedata/product-groups" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], GROUP_MENU):
            raise ApiError(403, "当前角色无商品组模板菜单权限")
        try:
            page = int(query.get("page", ["1"])[0] or 1)
            page_size = int(query.get("pageSize", ["10"])[0] or 10)
        except ValueError:
            page, page_size = 1, 10
        return 200, db.list_product_groups(
            tenant_no, keyword=(query.get("keyword", [""])[0] or "").strip(),
            page=page, page_size=page_size)

    if path == "/api/basedata/product-groups" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], GROUP_MENU):
            raise ApiError(403, "当前角色无商品组模板菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], f"{GROUP_MENU}:add"):
            raise ApiError(403, "按钮权限校验未通过：无新增商品组模板权限")
        data = json_body(body)
        try:
            result = db.create_product_group(tenant_no, data.get("name", ""), data.get("remark", ""),
                                             payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_GROUP_CREATED", f"新增模板 {result['name']}", ip)
        return 200, result

    if path == "/api/basedata/product-groups/batch-delete" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], GROUP_MENU):
            raise ApiError(403, "当前角色无商品组模板菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], f"{GROUP_MENU}:delete"):
            raise ApiError(403, "按钮权限校验未通过：无删除商品组模板权限")
        data = json_body(body)
        try:
            result = db.delete_product_groups(tenant_no, data.get("ids") or [], payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_GROUP_DELETED", f"删除 {result['deleted']} 个模板", ip)
        return 200, result

    if path == "/api/basedata/product-groups/import-template" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], GROUP_MENU):
            raise ApiError(403, "当前角色无商品组模板菜单权限")
        data = db.group_import_template_rows()
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(data["headers"])
        writer.writerows(data["rows"])
        content = ("\ufeff" + buf.getvalue()).encode("utf-8")
        return 200, BinaryResponse(content, "text/csv; charset=utf-8",
                                   {"Content-Disposition": 'attachment; filename="product_group_import_template.csv"'})

    group_products_match = re.match(r"^/api/basedata/product-groups/(\d+)/products$", path)
    if group_products_match:
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        group_id = int(group_products_match.group(1))
        if not db.role_menu_access(tenant_no, payload["role"], GROUP_MENU):
            raise ApiError(403, "当前角色无商品组模板菜单权限")
        if method == "GET":
            try:
                page = int(query.get("page", ["1"])[0] or 1)
                page_size = int(query.get("pageSize", ["10"])[0] or 10)
            except ValueError:
                page, page_size = 1, 10
            try:
                return 200, db.list_group_products(
                    tenant_no, group_id, keyword=(query.get("keyword", [""])[0] or "").strip(),
                    page=page, page_size=page_size)
            except ValueError as e:
                raise ApiError(404, str(e))
        if method == "POST":
            if not db.role_has_button(tenant_no, payload["role"], f"{GROUP_MENU}:bind"):
                raise ApiError(403, "按钮权限校验未通过：无绑定商品权限")
            data = json_body(body)
            try:
                result = db.bind_group_products(tenant_no, group_id, data.get("productIds") or [],
                                                payload.get("name", ""))
            except ValueError as e:
                raise ApiError(400, str(e))
            return 200, result
        raise ApiError(405, "请求方法不支持")

    group_products_remove_match = re.match(r"^/api/basedata/product-groups/(\d+)/products/remove$", path)
    if group_products_remove_match and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], GROUP_MENU):
            raise ApiError(403, "当前角色无商品组模板菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], f"{GROUP_MENU}:bind"):
            raise ApiError(403, "按钮权限校验未通过：无解除绑定权限")
        data = json_body(body)
        try:
            result = db.unbind_group_products(tenant_no, int(group_products_remove_match.group(1)),
                                              data.get("productIds") or [])
        except ValueError as e:
            raise ApiError(400, str(e))
        return 200, result

    group_import_match = re.match(r"^/api/basedata/product-groups/(\d+)/import$", path)
    if group_import_match and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], GROUP_MENU):
            raise ApiError(403, "当前角色无商品组模板菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], f"{GROUP_MENU}:import"):
            raise ApiError(403, "按钮权限校验未通过：无导入商品权限")
        data = json_body(body)
        try:
            result = db.import_group_products(tenant_no, int(group_import_match.group(1)),
                                              data.get("barcodes") or [], payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_GROUP_IMPORTED", f"绑定 {result['bound']} 条", ip)
        return 200, result

    group_match = re.match(r"^/api/basedata/product-groups/(\d+)$", path)
    if group_match:
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        group_id = int(group_match.group(1))
        if not db.role_menu_access(tenant_no, payload["role"], GROUP_MENU):
            raise ApiError(403, "当前角色无商品组模板菜单权限")
        if method == "GET":
            try:
                return 200, db.get_product_group(tenant_no, group_id)
            except ValueError as e:
                raise ApiError(404, str(e))
        if method == "PUT":
            if not db.role_has_button(tenant_no, payload["role"], f"{GROUP_MENU}:edit"):
                raise ApiError(403, "按钮权限校验未通过：无编辑商品组模板权限")
            data = json_body(body)
            try:
                result = db.update_product_group(tenant_no, group_id, data.get("name", ""),
                                                 data.get("remark", ""), payload.get("name", ""))
            except ValueError as e:
                raise ApiError(400, str(e))
            return 200, result
        if method == "DELETE":
            if not db.role_has_button(tenant_no, payload["role"], f"{GROUP_MENU}:delete"):
                raise ApiError(403, "按钮权限校验未通过：无删除商品组模板权限")
            try:
                result = db.delete_product_groups(tenant_no, [group_id], payload.get("name", ""))
            except ValueError as e:
                raise ApiError(400, str(e))
            return 200, result
        raise ApiError(405, "请求方法不支持")

    if path == "/api/basedata/products" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        try:
            category_id = int(query.get("categoryId", ["0"])[0] or 0)
        except ValueError:
            category_id = 0
        try:
            page = int(query.get("page", ["1"])[0] or 1)
            page_size = int(query.get("pageSize", ["20"])[0] or 20)
        except ValueError:
            page, page_size = 1, 20
        return 200, db.list_products(
            tenant_no,
            keyword=(query.get("keyword", [""])[0] or "").strip(),
            category_id=category_id,
            status=query.get("status", [""])[0] or None,
            audit_status=query.get("auditStatus", [""])[0] or None,
            page=page, page_size=page_size,
            sort=query.get("sort", ["created_at"])[0],
            order=query.get("order", ["desc"])[0],
            supplier_id=query.get("supplierId", [""])[0] or None,
            brand_id=query.get("brandId", [""])[0] or None,
            product_type=query.get("productType", [""])[0] or None,
            pricing_mode=query.get("pricingMode", [""])[0] or None,
            logistics_mode=query.get("logisticsMode", [""])[0] or None,
            ids_text=query.get("idsText", [""])[0] or None,
            create_by=query.get("createBy", [""])[0] or None,
        )

    if path == "/api/basedata/products/export" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:list:export"):
            raise ApiError(403, "按钮权限校验未通过：无导出商品权限")
        try:
            category_id = int(query.get("categoryId", ["0"])[0] or 0)
        except ValueError:
            category_id = 0
        data = db.export_products(
            tenant_no,
            keyword=(query.get("keyword", [""])[0] or "").strip(),
            category_id=category_id,
            status=query.get("status", [""])[0] or None,
            audit_status=query.get("auditStatus", [""])[0] or None,
            sort=query.get("sort", ["created_at"])[0],
            order=query.get("order", ["desc"])[0],
        )
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(data["headers"])
        writer.writerows(data["rows"])
        content = ("\ufeff" + buf.getvalue()).encode("utf-8")
        filename = f"products_{db.now_cn().strftime('%Y%m%d')}.csv"
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_EXPORTED", f"导出 {len(data['rows'])} 条", ip)
        return 200, BinaryResponse(content, "text/csv; charset=utf-8",
                                   {"Content-Disposition": f'attachment; filename="{filename}"'})

    if path == "/api/basedata/products/import" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:list:import"):
            raise ApiError(403, "按钮权限校验未通过：无批量导入商品权限")
        data = json_body(body)
        try:
            result = db.import_products(tenant_no, data.get("text", ""), username=payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_IMPORTED", f"新增 {result['created']} 跳过 {result['skipped']}", ip)
        return 200, result

    if path == "/api/basedata/products" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:list:add"):
            raise ApiError(403, "按钮权限校验未通过：无新增商品权限")
        try:
            product = db.create_product(tenant_no, json_body(body), username=payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_CREATED", f"[{product['code']}]{product['name']}", ip)
        return 200, {"product": product}

    # ===== 复制商品 =====
    product_clone_match = re.match(r"^/api/basedata/products/(\d+)/clone$", path)
    if product_clone_match and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:list:clone"):
            raise ApiError(403, "按钮权限校验未通过：无复制商品权限")
        product_id = int(product_clone_match.group(1))
        try:
            product = db.clone_product(tenant_no, product_id, username=payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_CLONED", f"从 #{product_id} 复制 → [{product['code']}]{product['name']}", ip)
        return 200, {"product": product}

    # ===== 批量修改商品 =====
    if path == "/api/basedata/products/batch-update" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:list:batch"):
            raise ApiError(403, "按钮权限校验未通过：无批量修改权限")
        try:
            result = db.batch_update_products(tenant_no, json_body(body), username=payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_BATCH_UPDATED", f"批量修改成功 {result['updated']} 失败 {len(result['failed'])}", ip)
        return 200, result

    # ===== 货商 / 品牌 基础资料 =====
    if path == "/api/basedata/suppliers" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        return 200, {"suppliers": db.list_suppliers(tenant_no, keyword=(query.get("keyword", [""])[0] or "").strip())}

    if path == "/api/basedata/suppliers" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_has_button(tenant_no, payload["role"], "basedata:supplier:list:add"):
            raise ApiError(403, "按钮权限校验未通过：无新增货商权限")
        try:
            item = db.create_supplier(tenant_no, json_body(body))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "SUPPLIER_CREATED", f"[{item['supplier_code']}]{item['supplier_name']}", ip)
        return 200, {"supplier": item}

    supplier_match = re.match(r"^/api/basedata/suppliers/(\d+)$", path)
    if supplier_match:
        supplier_id = int(supplier_match.group(1))
        if method == "PUT":
            payload, tenant = tenant_ctx(headers)
            tenant_no = tenant["tenant_no"]
            if not db.role_has_button(tenant_no, payload["role"], "basedata:supplier:list:edit"):
                raise ApiError(403, "按钮权限校验未通过：无编辑货商权限")
            try:
                item = db.update_supplier(tenant_no, supplier_id, json_body(body))
            except ValueError as e:
                raise ApiError(400, str(e))
            return 200, {"supplier": item}
        if method == "DELETE":
            payload, tenant = tenant_ctx(headers)
            tenant_no = tenant["tenant_no"]
            if not db.role_has_button(tenant_no, payload["role"], "basedata:supplier:list:delete"):
                raise ApiError(403, "按钮权限校验未通过：无删除货商权限")
            try:
                db.delete_supplier(tenant_no, supplier_id)
            except ValueError as e:
                raise ApiError(400, str(e))
            return 200, {"ok": True, "id": supplier_id}

    if path == "/api/basedata/brands" and method == "GET":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        return 200, {"brands": db.list_brands(tenant_no, keyword=(query.get("keyword", [""])[0] or "").strip())}

    if path == "/api/basedata/brands" and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_has_button(tenant_no, payload["role"], "basedata:brand:list:add"):
            raise ApiError(403, "按钮权限校验未通过：无新增品牌权限")
        try:
            item = db.create_brand(tenant_no, json_body(body))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "BRAND_CREATED", f"[{item['brand_code']}]{item['brand_name']}", ip)
        return 200, {"brand": item}

    brand_match = re.match(r"^/api/basedata/brands/(\d+)$", path)
    if brand_match:
        brand_id = int(brand_match.group(1))
        if method == "PUT":
            payload, tenant = tenant_ctx(headers)
            tenant_no = tenant["tenant_no"]
            if not db.role_has_button(tenant_no, payload["role"], "basedata:brand:list:edit"):
                raise ApiError(403, "按钮权限校验未通过：无编辑品牌权限")
            try:
                item = db.update_brand(tenant_no, brand_id, json_body(body))
            except ValueError as e:
                raise ApiError(400, str(e))
            return 200, {"brand": item}
        if method == "DELETE":
            payload, tenant = tenant_ctx(headers)
            tenant_no = tenant["tenant_no"]
            if not db.role_has_button(tenant_no, payload["role"], "basedata:brand:list:delete"):
                raise ApiError(403, "按钮权限校验未通过：无删除品牌权限")
            try:
                db.delete_brand(tenant_no, brand_id)
            except ValueError as e:
                raise ApiError(400, str(e))
            return 200, {"ok": True, "id": brand_id}

    product_audit_match = re.match(r"^/api/basedata/products/(\d+)/audit$", path)
    if product_audit_match and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:list:audit"):
            raise ApiError(403, "按钮权限校验未通过：无商品审核权限")
        product_id = int(product_audit_match.group(1))
        data = json_body(body)
        try:
            row = db.audit_product(tenant_no, product_id, data.get("result"), data.get("remark", ""),
                                   payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_AUDITED", f"商品 #{product_id} 审核结果 {row['audit_status']}", ip)
        return 200, {"ok": True, "product": row}

    product_issue_match = re.match(r"^/api/basedata/products/(\d+)/issue$", path)
    if product_issue_match and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:list:issue"):
            raise ApiError(403, "按钮权限校验未通过：无下发门店权限")
        product_id = int(product_issue_match.group(1))
        data = json_body(body)
        try:
            result = db.issue_product(tenant_no, product_id, data.get("storeIds") or [],
                                      username=payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_ISSUED", f"商品 #{product_id} 下发 {result['issued']} 家门店", ip)
        return 200, result

    product_status_match = re.match(r"^/api/basedata/products/(\d+)/status$", path)
    if product_status_match and method == "PUT":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:list:edit"):
            raise ApiError(403, "按钮权限校验未通过：无编辑商品权限")
        product_id = int(product_status_match.group(1))
        data = json_body(body)
        try:
            result = db.set_product_status(tenant_no, product_id, data.get("status"))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_STATUS_CHANGED", f"商品 #{product_id} 状态 {result['status']}", ip)
        return 200, result

    product_image_match = re.match(r"^/api/basedata/products/(\d+)/images$", path)
    if product_image_match and method == "POST":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:list:edit"):
            raise ApiError(403, "按钮权限校验未通过：无编辑商品权限")
        product_id = int(product_image_match.group(1))
        data = json_body(body)
        try:
            image = db.save_product_image(tenant_no, product_id, data.get("filename"), data.get("data"),
                                          bool(data.get("isMain")))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_IMAGE_UPLOADED", f"商品 #{product_id} 图片 {image['id']}", ip)
        return 200, {"image": image}

    product_image_delete_match = re.match(r"^/api/basedata/products/(\d+)/images/(\d+)$", path)
    if product_image_delete_match and method == "DELETE":
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:list:edit"):
            raise ApiError(403, "按钮权限校验未通过：无编辑商品权限")
        product_id = int(product_image_delete_match.group(1))
        image_id = int(product_image_delete_match.group(2))
        try:
            result = db.delete_product_image(tenant_no, product_id, image_id)
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_IMAGE_DELETED", f"商品 #{product_id} 图片 #{image_id}", ip)
        return 200, result

    product_match = re.match(r"^/api/basedata/products/(\d+)$", path)
    if product_match and method == "GET":
        payload, tenant = tenant_ctx(headers)
        if not db.role_menu_access(tenant["tenant_no"], payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        try:
            product = db.get_product(tenant["tenant_no"], int(product_match.group(1)))
        except ValueError as e:
            raise ApiError(404, str(e))
        return 200, {"product": product}

    if product_match and method in ("PUT", "DELETE"):
        payload, tenant = tenant_ctx(headers)
        tenant_no = tenant["tenant_no"]
        if not db.role_menu_access(tenant_no, payload["role"], "basedata:product:list"):
            raise ApiError(403, "当前角色无商品资料菜单权限")
        product_id = int(product_match.group(1))
        if method == "PUT":
            if not db.role_has_button(tenant_no, payload["role"], "basedata:product:list:edit"):
                raise ApiError(403, "按钮权限校验未通过：无编辑商品权限")
            try:
                product = db.update_product(tenant_no, product_id, json_body(body), username=payload.get("name", ""))
            except db.OptimisticLockError:
                raise ApiError(409, "商品已被他人修改，请刷新后重试")
            except ValueError as e:
                raise ApiError(400, str(e))
            db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
                   "PRODUCT_UPDATED", f"[{product['code']}]{product['name']}", ip)
            return 200, {"product": product}
        if not db.role_has_button(tenant_no, payload["role"], "basedata:product:list:delete"):
            raise ApiError(403, "按钮权限校验未通过：无删除商品权限")
        try:
            db.delete_product(tenant_no, product_id, username=payload.get("name", ""))
        except ValueError as e:
            raise ApiError(400, str(e))
        db.log(tenant_no, payload.get("tid", 0), payload.get("uid", 0), payload.get("name", ""),
               "PRODUCT_DELETED", f"商品 #{product_id}", ip)
        return 200, {"ok": True, "id": product_id}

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
    def parse_request(self):
        try:
            line = self.raw_requestline.decode("utf-8")
            if any(ord(ch) > 127 for ch in line):
                parts = line.rstrip("\r\n").split(" ")
                if len(parts) == 3:
                    method, target, version = parts
                    target = quote(target, safe="/?&=%:+,;@!$'()*~[]-._")
                    self.raw_requestline = f"{method} {target} {version}\r\n".encode("ascii")
        except (UnicodeDecodeError, UnicodeEncodeError):
            pass
        return super().parse_request()
    server_version = "RetailSaaS/1.0"

    def log_message(self, fmt, *args):
        pass

    def _send(self, status, payload, content_type="application/json; charset=utf-8", headers=None):
        raw = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store" if content_type.startswith("application/json") else "no-cache")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(raw)

    def _route(self, method):
        raw_path = self.path
        try:
            raw_path = raw_path.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
        parsed = urlparse(raw_path)
        path = unquote(parsed.path)
        query = parse_qs(parsed.query)
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        ip = self.headers.get("X-Forwarded-For", self.client_address[0]).split(",")[0].strip()
        try:
            if path.startswith("/api/"):
                result = handle(method, path, query, body, self.headers, ip)
                if isinstance(result, BinaryResponse):
                    self._send(result.status, result.content, result.content_type, result.headers)
                else:
                    status, data = result
                    if isinstance(data, BinaryResponse):
                        self._send(data.status, data.content, data.content_type, data.headers)
                    else:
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
