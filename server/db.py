"""数据层：平台库 + 每租户独立 SQLite（模拟独立 Schema）。"""
import base64
import json
import mimetypes
import random
import re
import sqlite3
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from auth import hash_password, verify_password

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TENANT_DIR = DATA_DIR / "tenants"
PLATFORM_DB = DATA_DIR / "platform.db"
MENU_SEED = ROOT / "server" / "menu_seed.json"

TENANT_NO_RE = re.compile(r"^[A-Za-z0-9_-]{3,32}$")
ROLES = {
    "PLATFORM_ADMIN": {"name": "平台管理员", "scope": "ALL", "client": 0},
    "HQ_OPERATOR": {"name": "总部运营", "scope": "TENANT", "client": 1},
    "STORE_MANAGER": {"name": "门店店长", "scope": "STORE", "client": 2},
    "CASHIER": {"name": "门店收银员", "scope": "STORE", "client": 2},
}
SCOPE_LABEL = {"ALL": "全平台", "TENANT": "本租户全部门店", "STORE": "仅本门店"}
PRODUCTS = [
    ("饮料", "农夫山泉 550ml", 2.0, 1.2), ("饮料", "可口可乐 500ml", 3.5, 2.3),
    ("饮料", "东方树叶 500ml", 5.0, 3.2), ("饮料", "元气森林气泡水", 6.0, 3.8),
    ("饮料", "伊利纯牛奶 250ml", 3.8, 2.5), ("饮料", "红牛功能饮料", 6.5, 4.6),
    ("零食", "乐事薯片 原味", 6.5, 4.2), ("零食", "奥利奥夹心饼干", 9.9, 6.5),
    ("零食", "好丽友派 6枚", 12.8, 8.6), ("零食", "卫龙大面筋", 4.5, 2.8),
    ("零食", "三只松鼠每日坚果", 29.9, 20.5), ("零食", "德芙巧克力 43g", 9.5, 6.2),
    ("乳品", "光明酸奶 100g", 4.0, 2.6), ("乳品", "蒙牛特仑苏 250ml", 6.5, 4.8),
    ("乳品", "简爱原味酸奶", 8.5, 5.6), ("乳品", "安慕希希腊酸奶", 7.5, 5.2),
    ("日化", "海飞丝洗发水 400ml", 45.9, 31.0), ("日化", "舒肤佳香皂", 5.5, 3.4),
    ("日化", "心相印抽纸 3包", 12.9, 8.5), ("日化", "高露洁牙膏 120g", 15.9, 10.2),
    ("日化", "蓝月亮洗衣液 1kg", 32.9, 22.0), ("日化", "六神花露水", 18.5, 12.4),
    ("生鲜", "红富士苹果 500g", 8.8, 5.6), ("生鲜", "香蕉 500g", 6.5, 4.0),
    ("生鲜", "本地鸡蛋 10枚", 12.9, 9.0), ("生鲜", "小青菜 500g", 4.5, 2.8),
    ("生鲜", "冷鲜鸡胸肉 500g", 15.8, 11.2), ("生鲜", "巴沙鱼柳 300g", 19.9, 14.0),
    ("粮油", "金龙鱼调和油 5L", 79.9, 62.0), ("粮油", "福临门大米 5kg", 39.9, 31.0),
    ("粮油", "海天生抽 500ml", 9.9, 6.5), ("粮油", "陈醋 500ml", 6.5, 4.0),
    ("粮油", "挂面 1kg", 8.5, 5.8), ("粮油", "白砂糖 500g", 5.5, 3.6),
    ("日用", "一次性纸杯 50只", 9.9, 6.0), ("日用", "南孚电池 5号 4粒", 12.9, 8.8),
]
PAY_TYPES = ["微信", "支付宝", "现金", "储值卡", "银行卡"]
PAY_WEIGHTS = [42, 26, 14, 10, 8]
BIZ_LINES = ["门店零售", "O2O外卖", "批发"]
BIZ_LINE_WEIGHTS = [62, 25, 13]
SURNAMES = "赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张孔曹严华金魏陶姜"
GIVEN = ["伟", "芳", "娜", "敏", "静", "磊", "洋", "勇", "艳", "杰", "娟", "涛", "明", "超", "秀英", "霞", "平", "刚"]

PLATFORM_SCHEMA = """
CREATE TABLE IF NOT EXISTS sys_tenant (
  id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_no TEXT NOT NULL UNIQUE, tenant_name TEXT NOT NULL,
  contact_name TEXT DEFAULT '', contact_phone TEXT DEFAULT '', industry TEXT DEFAULT '',
  package_code TEXT DEFAULT 'BASIC', isolation_mode INTEGER DEFAULT 2, schema_name TEXT NOT NULL,
  max_store_count INTEGER DEFAULT 10, max_user_count INTEGER DEFAULT 50, status INTEGER DEFAULT 1,
  expire_at TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sys_platform_user (
  id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
  real_name TEXT DEFAULT '', status INTEGER DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sys_operation_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_no TEXT DEFAULT '', tenant_id INTEGER DEFAULT 0,
  user_id INTEGER DEFAULT 0, username TEXT DEFAULT '', action TEXT DEFAULT '', detail TEXT DEFAULT '',
  ip TEXT DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sys_permission (
  code TEXT PRIMARY KEY, group_name TEXT NOT NULL, group_sort INTEGER NOT NULL, name TEXT NOT NULL,
  route TEXT NOT NULL, client_type INTEGER NOT NULL, sort_no INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS sys_role_permission (
  role_code TEXT NOT NULL, permission_code TEXT NOT NULL, access TEXT NOT NULL,
  PRIMARY KEY (role_code, permission_code)
);
CREATE TABLE IF NOT EXISTS sys_button (code TEXT PRIMARY KEY, page_code TEXT NOT NULL, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sys_role_button (
  role_code TEXT NOT NULL, button_code TEXT NOT NULL, PRIMARY KEY (role_code, button_code)
);
"""

TENANT_SCHEMA = """
CREATE TABLE IF NOT EXISTS sys_store (
  id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER NOT NULL, store_no TEXT NOT NULL,
  store_name TEXT NOT NULL, area_name TEXT DEFAULT '', address TEXT DEFAULT '',
  contact_name TEXT DEFAULT '', contact_phone TEXT DEFAULT '', store_type INTEGER DEFAULT 1,
  allow_negative_stock INTEGER DEFAULT 1, status INTEGER DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sys_area (
  id INTEGER PRIMARY KEY AUTOINCREMENT, parent_id INTEGER NOT NULL DEFAULT 0,
  area_code TEXT NOT NULL, area_name TEXT NOT NULL, remark TEXT DEFAULT '',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_area_code ON sys_area(area_code);
CREATE TABLE IF NOT EXISTS sys_category (
  id INTEGER PRIMARY KEY AUTOINCREMENT, parent_id INTEGER NOT NULL DEFAULT 0,
  category_code TEXT NOT NULL, category_name TEXT NOT NULL, status INTEGER DEFAULT 1,
  remark TEXT DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_category_code ON sys_category(category_code);
CREATE TABLE IF NOT EXISTS sys_user (
  id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER NOT NULL, store_id INTEGER DEFAULT 0,
  username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, real_name TEXT DEFAULT '',
  phone TEXT DEFAULT '', user_type INTEGER DEFAULT 3, role_code TEXT NOT NULL, status INTEGER DEFAULT 1,
  last_login_at TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sys_role (
  role_code TEXT PRIMARY KEY, role_name TEXT NOT NULL, data_scope TEXT NOT NULL, client_type INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS sys_permission (
  code TEXT PRIMARY KEY, group_name TEXT NOT NULL, group_sort INTEGER NOT NULL, name TEXT NOT NULL,
  route TEXT NOT NULL, client_type INTEGER NOT NULL, sort_no INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS sys_role_permission (
  role_code TEXT NOT NULL, permission_code TEXT NOT NULL, access TEXT NOT NULL,
  PRIMARY KEY (role_code, permission_code)
);
CREATE TABLE IF NOT EXISTS sys_button (code TEXT PRIMARY KEY, page_code TEXT NOT NULL, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sys_role_button (
  role_code TEXT NOT NULL, button_code TEXT NOT NULL, PRIMARY KEY (role_code, button_code)
);
CREATE TABLE IF NOT EXISTS biz_order (
  id INTEGER PRIMARY KEY AUTOINCREMENT, store_id INTEGER NOT NULL, order_no TEXT NOT NULL,
  cashier_id INTEGER DEFAULT 0, cashier_name TEXT DEFAULT '', member_id INTEGER DEFAULT 0,
  amount REAL DEFAULT 0, pay_type TEXT DEFAULT '', status TEXT DEFAULT 'paid', refund_amount REAL DEFAULT 0,
  biz_line TEXT DEFAULT '门店零售', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS biz_order_item (
  id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL, product_id INTEGER NOT NULL,
  product_name TEXT NOT NULL, qty REAL DEFAULT 1, amount REAL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS biz_member (
  id INTEGER PRIMARY KEY AUTOINCREMENT, store_id INTEGER NOT NULL, member_no TEXT NOT NULL,
  name TEXT NOT NULL, phone TEXT DEFAULT '', balance REAL DEFAULT 0, points INTEGER DEFAULT 0,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS biz_product (
  id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT NOT NULL, name TEXT NOT NULL, category TEXT NOT NULL,
  price REAL DEFAULT 0, cost REAL DEFAULT 0, status INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS biz_inventory (
  id INTEGER PRIMARY KEY AUTOINCREMENT, store_id INTEGER NOT NULL, product_id INTEGER NOT NULL,
  qty REAL DEFAULT 0, warning_qty REAL DEFAULT 10, expiry_date TEXT
);
CREATE TABLE IF NOT EXISTS biz_recharge (
  id INTEGER PRIMARY KEY AUTOINCREMENT, store_id INTEGER NOT NULL, member_id INTEGER DEFAULT 0,
  amount REAL DEFAULT 0, pay_type TEXT DEFAULT '微信', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS biz_price_change (
  id INTEGER PRIMARY KEY AUTOINCREMENT, store_id INTEGER NOT NULL, product_id INTEGER NOT NULL,
  product_name TEXT NOT NULL, old_price REAL DEFAULT 0, new_price REAL DEFAULT 0,
  status TEXT DEFAULT 'pending', applicant TEXT DEFAULT '', auditor TEXT DEFAULT '', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS biz_requisition (
  id INTEGER PRIMARY KEY AUTOINCREMENT, store_id INTEGER NOT NULL, req_no TEXT NOT NULL,
  status TEXT DEFAULT 'pending', item_count INTEGER DEFAULT 0, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sys_operation_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER DEFAULT 0, username TEXT DEFAULT '',
  action TEXT DEFAULT '', detail TEXT DEFAULT '', ip TEXT DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_order_store_time ON biz_order(store_id, created_at);
CREATE INDEX IF NOT EXISTS idx_member_store_time ON biz_member(store_id, created_at);
CREATE INDEX IF NOT EXISTS idx_inventory_store ON biz_inventory(store_id);
CREATE INDEX IF NOT EXISTS idx_recharge_store_time ON biz_recharge(store_id, created_at);
CREATE TABLE IF NOT EXISTS biz_product_barcode (
  id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER NOT NULL,
  barcode TEXT NOT NULL, remark TEXT DEFAULT '', UNIQUE(barcode)
);
CREATE TABLE IF NOT EXISTS biz_product_unit (
  id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER NOT NULL,
  unit_name TEXT DEFAULT '', unit_barcode TEXT DEFAULT '', factor REAL DEFAULT 1,
  pack_name TEXT DEFAULT '', pack_code TEXT DEFAULT '', cost_price REAL DEFAULT 0, retail_price REAL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS biz_product_spec (
  id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER NOT NULL,
  spec_name TEXT DEFAULT '', spec_barcode TEXT DEFAULT '', spec_type TEXT DEFAULT '',
  retail_price REAL DEFAULT 0, stock_ratio REAL DEFAULT 100, is_default INTEGER DEFAULT 0, status INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS biz_product_price (
  id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER NOT NULL, scope TEXT NOT NULL DEFAULT 'PRODUCT',
  ref_id INTEGER DEFAULT 0, price_type TEXT NOT NULL DEFAULT 'MEMBER', level_code TEXT DEFAULT '',
  level_name TEXT DEFAULT '', price REAL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_product_price_scope ON biz_product_price(product_id, scope, ref_id);
CREATE TABLE IF NOT EXISTS biz_product_image (
  id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER NOT NULL, url TEXT DEFAULT '', path TEXT DEFAULT '',
  is_main INTEGER DEFAULT 0, source TEXT DEFAULT 'LOCAL', sort_no INTEGER DEFAULT 0, created_at TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS biz_product_store (
  product_id INTEGER NOT NULL, store_id INTEGER NOT NULL, created_at TEXT DEFAULT '',
  PRIMARY KEY(product_id, store_id)
);
CREATE TABLE IF NOT EXISTS sys_supplier (
  id INTEGER PRIMARY KEY AUTOINCREMENT, supplier_code TEXT NOT NULL, supplier_name TEXT NOT NULL,
  contact_name TEXT DEFAULT '', phone TEXT DEFAULT '', address TEXT DEFAULT '',
  distribution_mode TEXT DEFAULT 'SELF', remark TEXT DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_supplier_code ON sys_supplier(supplier_code);
CREATE TABLE IF NOT EXISTS sys_brand (
  id INTEGER PRIMARY KEY AUTOINCREMENT, brand_code TEXT NOT NULL, brand_name TEXT NOT NULL, remark TEXT DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_brand_code ON sys_brand(brand_code);
CREATE TABLE IF NOT EXISTS biz_product_group (
  id INTEGER PRIMARY KEY AUTOINCREMENT, group_name TEXT NOT NULL DEFAULT '', remark TEXT DEFAULT '',
  creator TEXT DEFAULT '', created_at TEXT DEFAULT '', updated_at TEXT DEFAULT '',
  deleted INTEGER DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_product_group_name ON biz_product_group(group_name) WHERE deleted=0;
CREATE INDEX IF NOT EXISTS idx_product_group_deleted ON biz_product_group(deleted);
CREATE TABLE IF NOT EXISTS biz_product_group_item (
  id INTEGER PRIMARY KEY AUTOINCREMENT, group_id INTEGER NOT NULL, product_id INTEGER NOT NULL,
  sort_no INTEGER DEFAULT 0, creator TEXT DEFAULT '', created_at TEXT DEFAULT '',
  deleted INTEGER DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_group_item_unique ON biz_product_group_item(group_id, product_id) WHERE deleted=0;
CREATE INDEX IF NOT EXISTS idx_group_item_group ON biz_product_group_item(group_id);
CREATE INDEX IF NOT EXISTS idx_group_item_product ON biz_product_group_item(product_id);
"""


PRODUCT_APPLY_SCHEMA = """
CREATE TABLE IF NOT EXISTS biz_product_apply (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  apply_no TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'draft',
  store_id INTEGER DEFAULT 0, store_name TEXT DEFAULT '',
  code TEXT DEFAULT '', name TEXT DEFAULT '', barcode TEXT DEFAULT '', auto_code TEXT DEFAULT '',
  pinyin_code TEXT DEFAULT '', category_id INTEGER DEFAULT 0, category_name TEXT DEFAULT '',
  product_type TEXT DEFAULT 'NORMAL', pricing_mode TEXT DEFAULT 'NORMAL',
  unit TEXT DEFAULT '', spec_text TEXT DEFAULT '', brand_id INTEGER DEFAULT 0, brand_name TEXT DEFAULT '',
  supplier_id INTEGER DEFAULT 0, supplier_name TEXT DEFAULT '', distribution_mode TEXT DEFAULT 'SELF',
  cost_price REAL DEFAULT 0, retail_price REAL DEFAULT 0, min_price REAL DEFAULT 0, ship_price REAL DEFAULT 0,
  member1_price REAL DEFAULT 0, member2_price REAL DEFAULT 0, member3_price REAL DEFAULT 0,
  wholesale1_price REAL DEFAULT 0, wholesale2_price REAL DEFAULT 0, wholesale3_price REAL DEFAULT 0,
  product_status INTEGER DEFAULT 2, source TEXT DEFAULT '手工新增', reject_reason TEXT DEFAULT '',
  product_id INTEGER DEFAULT 0, applicant TEXT DEFAULT '', apply_at TEXT DEFAULT '',
  auditor TEXT DEFAULT '', audit_at TEXT DEFAULT '', form_data TEXT DEFAULT '{}',
  version INTEGER DEFAULT 1, deleted INTEGER DEFAULT 0,
  created_at TEXT DEFAULT '', updated_at TEXT DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_apply_no ON biz_product_apply(apply_no);
CREATE INDEX IF NOT EXISTS idx_apply_status ON biz_product_apply(status);
CREATE INDEX IF NOT EXISTS idx_apply_store ON biz_product_apply(store_id);
CREATE INDEX IF NOT EXISTS idx_apply_barcode ON biz_product_apply(barcode);
"""


def now_cn() -> datetime:
    return datetime.now(ZoneInfo("Asia/Shanghai")).replace(tzinfo=None)


def fmt(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def connect(path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def tenant_db_path(tenant_no: str) -> Path:
    if not TENANT_NO_RE.match(tenant_no or ""):
        raise ValueError("非法租户编码")
    return TENANT_DIR / f"tenant_{tenant_no}.db"


def init():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    TENANT_DIR.mkdir(parents=True, exist_ok=True)
    p = connect(PLATFORM_DB)
    p.executescript(PLATFORM_SCHEMA)
    if p.execute("SELECT COUNT(*) c FROM sys_platform_user").fetchone()["c"] == 0:
        p.execute("INSERT INTO sys_platform_user(username,password_hash,real_name) VALUES(?,?,?)",
                  ("platform", hash_password("Platform@123"), "平台管理员"))
    seed = json.loads(MENU_SEED.read_text(encoding="utf-8"))
    for m in seed["menus"]:
        if m["client"] != "platform":
            continue
        p.execute("INSERT OR REPLACE INTO sys_permission(code,group_name,group_sort,name,route,client_type,sort_no) VALUES(?,?,?,?,?,0,?)",
                  (m["code"], m["group"], m["group_sort"], m["name"], m["route"], m["sort"]))
        for role, acc in m["roles"].items():
            p.execute("INSERT OR REPLACE INTO sys_role_permission(role_code,permission_code,access) VALUES(?,?,?)",
                      (role, m["code"], acc))
    for b in seed["buttons"]:
        if "PLATFORM_ADMIN" not in b["roles"]:
            continue
        p.execute("INSERT OR REPLACE INTO sys_button(code,page_code,name) VALUES(?,?,?)", (b["code"], b["page_code"], b["name"]))
        p.execute("INSERT OR REPLACE INTO sys_role_button(role_code,button_code) VALUES(?,?)", ("PLATFORM_ADMIN", b["code"]))
    p.commit()
    p.close()
    if not get_tenant("demo"):
        create_tenant("demo", "悦邻便利", "陈悦", "13800001234", "便利店", "PRO", "hq", "Hq@123456", "人民路店")
    # 幂等升级历史租户库：补齐字段、默认总部、默认区域、菜单种子
    p = connect(PLATFORM_DB)
    tenant_nos = [r["tenant_no"] for r in p.execute("SELECT tenant_no FROM sys_tenant")]
    p.close()
    for tno in tenant_nos:
        conn = connect(tenant_db_path(tno))
        conn.executescript(TENANT_SCHEMA)
        conn.executescript(PRODUCT_APPLY_SCHEMA)
        _ensure_store_columns(conn)
        _ensure_product_columns(conn)
        _ensure_master_seeds(conn)
        _apply_tenant_seed(conn)
        ensure_default_area(conn)
        ensure_default_category(conn)
        p2 = connect(PLATFORM_DB)
        tid_row = p2.execute("SELECT id FROM sys_tenant WHERE tenant_no=?", (tno,)).fetchone()
        p2.close()
        if tid_row:
            ensure_default_hq(conn, tid_row["id"])
        conn.commit()
        conn.close()


def get_tenant(tenant_no: str):
    p = connect(PLATFORM_DB)
    row = p.execute("SELECT * FROM sys_tenant WHERE tenant_no=?", (tenant_no,)).fetchone()
    p.close()
    return dict(row) if row else None


def list_tenants():
    p = connect(PLATFORM_DB)
    rows = [dict(r) for r in p.execute("SELECT * FROM sys_tenant ORDER BY id DESC")]
    p.close()
    for t in rows:
        try:
            c = connect(tenant_db_path(t["tenant_no"]))
            t["store_count"] = c.execute("SELECT COUNT(*) c FROM sys_store").fetchone()["c"]
            t["user_count"] = c.execute("SELECT COUNT(*) c FROM sys_user").fetchone()["c"]
            c.close()
        except Exception:
            t["store_count"] = t["user_count"] = 0
    return rows


def log(tenant_no, tenant_id, user_id, username, action, detail, ip=""):
    try:
        p = connect(PLATFORM_DB)
        p.execute("INSERT INTO sys_operation_log(tenant_no,tenant_id,user_id,username,action,detail,ip) VALUES(?,?,?,?,?,?,?)",
                  (tenant_no, tenant_id, user_id, username, action, detail, ip))
        p.commit()
        p.close()
    except Exception:
        pass


def create_tenant(tenant_no, tenant_name, contact_name, contact_phone, industry, package_code,
                  admin_username, admin_password, store_name):
    if not TENANT_NO_RE.match(tenant_no or ""):
        raise ValueError("租户编码需为 3-32 位字母、数字、下划线或中划线")
    if not admin_username or not re.match(r"^[A-Za-z0-9_]{2,32}$", admin_username):
        raise ValueError("管理员账号需为 2-32 位字母、数字或下划线")
    if admin_username in ("manager01", "cashier01", "platform"):
        raise ValueError("该账号为系统保留账号，请更换")
    if len(admin_password or "") < 6:
        raise ValueError("密码长度至少 6 位")
    if get_tenant(tenant_no):
        raise ValueError("租户编码已存在，请更换")
    expire_at = (now_cn() + timedelta(days=365)).strftime("%Y-%m-%d")
    p = connect(PLATFORM_DB)
    cur = p.execute("""INSERT INTO sys_tenant(tenant_no,tenant_name,contact_name,contact_phone,industry,
        package_code,isolation_mode,schema_name,status,expire_at) VALUES(?,?,?,?,?,?,2,?,1,?)""",
                    (tenant_no, tenant_name, contact_name, contact_phone, industry or "便利店",
                     package_code or "BASIC", f"tenant_{tenant_no}", expire_at))
    tenant_id = cur.lastrowid
    p.commit()
    p.close()
    provision_tenant(tenant_id, tenant_no, tenant_name, admin_username, admin_password, store_name)
    return tenant_id


def provision_tenant(tenant_id, tenant_no, tenant_name, admin_username, admin_password, first_store_name):
    conn = connect(tenant_db_path(tenant_no))
    conn.executescript(TENANT_SCHEMA)
    conn.executescript(PRODUCT_APPLY_SCHEMA)
    _ensure_store_columns(conn)
    _ensure_product_columns(conn)
    for code, meta in ROLES.items():
        conn.execute("INSERT OR REPLACE INTO sys_role(role_code,role_name,data_scope,client_type) VALUES(?,?,?,?)",
                     (code, meta["name"], meta["scope"], meta["client"]))
    seed = json.loads(MENU_SEED.read_text(encoding="utf-8"))
    client_map = {"hq": 1, "store": 2, "platform": 0}
    for m in seed["menus"]:
        if m["client"] == "platform":
            continue
        conn.execute("INSERT OR REPLACE INTO sys_permission(code,group_name,group_sort,name,route,client_type,sort_no) VALUES(?,?,?,?,?,?,?)",
                     (m["code"], m["group"], m["group_sort"], m["name"], m["route"], client_map[m["client"]], m["sort"]))
        for role, acc in m["roles"].items():
            conn.execute("INSERT OR REPLACE INTO sys_role_permission(role_code,permission_code,access) VALUES(?,?,?)",
                         (role, m["code"], acc))
    for b in seed["buttons"]:
        conn.execute("INSERT OR REPLACE INTO sys_button(code,page_code,name) VALUES(?,?,?)", (b["code"], b["page_code"], b["name"]))
        for role in b["roles"]:
            if role != "PLATFORM_ADMIN":
                conn.execute("INSERT OR REPLACE INTO sys_role_button(role_code,button_code) VALUES(?,?)", (role, b["code"]))
    names = [first_store_name or "旗舰店", f"{tenant_name}·二店", f"{tenant_name}·三店"]
    addresses = ["人民路 88 号", "解放大道 126 号", "滨江路 66 号"]
    hq = ensure_default_hq(conn, tenant_id)
    stores = [hq["id"]]
    parent_id = hq["id"]
    for i in range(3):
        store_type = 1 if i == 0 else (3 if i == 1 else 1)  # 首店自营，二店区域中心，三店自营
        cur = conn.execute("""INSERT INTO sys_store(tenant_id,parent_id,area_id,store_no,store_name,store_type,
            area_name,address,contact_name,contact_phone,creator,allow_negative_stock,status,member_mode,customer_mode,supplier_mode,
            customer_settle_mode,supplier_settle_mode,product_mode) VALUES(?,?,0,?,?,?,?,?,?,?,'系统',1,1,'HQ','SHARED','SHARED','HQ','HQ','HQ')""",
                           (tenant_id, parent_id, f"S{i+1:03d}", names[i], store_type, "DEFAULT", addresses[i],
                            ["王店长", "刘店长", "周店长"][i], f"1390000{1000+i}"))
        stores.append(cur.lastrowid)
        if i == 0:  # 首店为自营，后续门店挂在首店下（模拟区域中心挂在自营之下不对，改成都挂 HQ）
            pass
        parent_id = hq["id"]  # 都挂在 HQ 下，避免层级混乱
    users = [
        (0, admin_username, admin_password, "总部管理员", 2, "HQ_OPERATOR", "13700000001"),
        (stores[0], "manager01", "Manager@123", "王店长", 3, "STORE_MANAGER", "13700000002"),
        (stores[0], "cashier01", "Cashier@123", "李收银", 3, "CASHIER", "13700000003"),
    ]
    for store_id, uname, pwd, real, utype, role, phone in users:
        conn.execute("""INSERT INTO sys_user(tenant_id,store_id,username,password_hash,real_name,phone,user_type,role_code,status)
            VALUES(?,?,?,?,?,?,?,?,1)""",
                     (tenant_id, store_id, uname, hash_password(pwd), real, phone, utype, role))
    seed_business_data(conn, tenant_id, stores)
    conn.commit()
    conn.close()


STORE_TYPES = [
    (0, "HQ", "总部"), (1, "SELF", "自营店"), (2, "FRANCHISE", "加盟店"),
    (3, "REGION", "区域中心"), (4, "DC", "配送中心"), (5, "WH", "仓库"),
]
# 固定顺序：(number, code, label)
# STORE_TYPE_CODE_MAP = {code: (number, label)}
# STORE_TYPE_NAME_MAP = {number: (code, label)}
STORE_TYPE_CODE_MAP = {c: (n, lbl) for n, c, lbl in STORE_TYPES}
STORE_TYPE_NAME_MAP = {n: (c, lbl) for n, c, lbl in STORE_TYPES}

# 层级创建权限：父类型 → 可创建的子类型列表（子类型 code）
STORE_CREATE_RULES = {
    "HQ": {"SELF", "FRANCHISE", "REGION", "DC", "WH"},
    "SELF": {"WH"},
    "FRANCHISE": {"WH"},
    "REGION": {"SELF", "FRANCHISE", "DC", "WH"},
    "DC": {"SELF", "WH"},
    "WH": set(),
}

# 仓库兜底规则：仓库只能作为下级，挂在这几个父类型下
WH_ALLOWED_PARENTS = {"HQ", "SELF", "FRANCHISE", "REGION", "DC"}


def _ensure_store_columns(conn):
    """幂等补齐 sys_store 的新字段，支持历史数据增量升级。"""
    cols = {r[1]: r[2] for r in conn.execute("PRAGMA table_info(sys_store)").fetchall()}
    for col, ddl in [
        ("parent_id", "INTEGER DEFAULT 0"),
        ("area_id", "INTEGER DEFAULT 0"),
        ("creator", "TEXT DEFAULT ''"),
        ("latitude", "REAL DEFAULT 0"),
        ("longitude", "REAL DEFAULT 0"),
        ("ship_store_id", "INTEGER DEFAULT 0"),
        ("member_mode", "TEXT DEFAULT 'HQ'"),
        ("customer_mode", "TEXT DEFAULT 'SHARED'"),
        ("supplier_mode", "TEXT DEFAULT 'SHARED'"),
        ("customer_settle_mode", "TEXT DEFAULT 'HQ'"),
        ("supplier_settle_mode", "TEXT DEFAULT 'HQ'"),
        ("product_mode", "TEXT DEFAULT 'HQ'"),
    ]:
        if col not in cols:
            conn.execute(f"ALTER TABLE sys_store ADD COLUMN {col} {ddl}")
    conn.commit()


PRODUCT_NEW_COLUMNS = [
    ("category_id", "INTEGER DEFAULT 0"),
    ("barcode", "TEXT DEFAULT ''"),
    ("brand", "TEXT DEFAULT ''"),
    ("unit", "TEXT DEFAULT '个'"),
    ("spec_text", "TEXT DEFAULT ''"),
    ("audit_status", "INTEGER DEFAULT 0"),
    ("audit_remark", "TEXT DEFAULT ''"),
    ("audit_by", "TEXT DEFAULT ''"),
    ("audit_at", "TEXT DEFAULT ''"),
    ("init_stock", "REAL DEFAULT 0"),
    ("points_mode", "TEXT DEFAULT 'AMOUNT'"),
    ("points_rate", "REAL DEFAULT 1"),
    ("points_remark", "TEXT DEFAULT ''"),
    ("logistics_mode", "TEXT DEFAULT 'CENTRAL'"),
    ("storage_mode", "TEXT DEFAULT 'NORMAL'"),
    ("allow_promotion", "INTEGER DEFAULT 1"),
    ("allow_price_change", "INTEGER DEFAULT 1"),
    ("allow_order_discount", "INTEGER DEFAULT 1"),
    ("allow_gift", "INTEGER DEFAULT 1"),
    ("allow_sale", "INTEGER DEFAULT 1"),
    ("manage_stock", "INTEGER DEFAULT 1"),
    ("join_points", "INTEGER DEFAULT 1"),
    ("is_fresh", "INTEGER DEFAULT 1"),
    ("is_free_price", "INTEGER DEFAULT 1"),
    ("is_weighed", "INTEGER DEFAULT 1"),
    ("exclude_coupon", "INTEGER DEFAULT 1"),
    ("commission_mode", "TEXT DEFAULT ''"),
    ("tax_in_rate", "REAL DEFAULT 0"),
    ("tax_out_rate", "REAL DEFAULT 0"),
    ("promo_price", "REAL DEFAULT 0"),
    ("promo_cost", "REAL DEFAULT 0"),
    ("promo_start", "TEXT DEFAULT ''"),
    ("promo_end", "TEXT DEFAULT ''"),
    ("promo_joint_rate", "REAL DEFAULT 0"),
    ("join_special_discount", "INTEGER DEFAULT 1"),
    ("stock_min", "REAL DEFAULT 0"),
    ("stock_max", "REAL DEFAULT 0"),
    ("weight", "REAL DEFAULT 0"),
    ("tare_weight", "REAL DEFAULT 0"),
    ("pack_qty", "REAL DEFAULT 1"),
    ("shelf_life_value", "INTEGER DEFAULT 0"),
    ("shelf_life_unit", "TEXT DEFAULT 'DAY'"),
    ("shelf_no", "TEXT DEFAULT ''"),
    ("pallet_base", "REAL DEFAULT 0"),
    ("pallet_layer", "REAL DEFAULT 0"),
    ("pallet_qty", "REAL DEFAULT 0"),
    ("wholesale_min_qty", "REAL DEFAULT 0"),
    ("description", "TEXT DEFAULT ''"),
    ("creator", "TEXT DEFAULT ''"),
    ("created_at", "TEXT DEFAULT ''"),
    ("updater", "TEXT DEFAULT ''"),
    ("updated_at", "TEXT DEFAULT ''"),
    ("source", "TEXT DEFAULT '手工新增'"),
    ("version", "INTEGER DEFAULT 1"),
    ("deleted", "INTEGER DEFAULT 0"),
    # v1.2 新增字段
    ("product_type", "TEXT DEFAULT 'NORMAL'"),
    ("pricing_mode", "TEXT DEFAULT 'NORMAL'"),
    ("supplier_id", "INTEGER DEFAULT 0"),
    ("brand_id", "INTEGER DEFAULT 0"),
    ("distribution_mode", "TEXT DEFAULT 'SELF'"),
    ("pinyin_code", "TEXT DEFAULT ''"),
    ("auto_code", "TEXT DEFAULT ''"),
    ("origin", "TEXT DEFAULT ''"),
    ("purchase_unit", "TEXT DEFAULT ''"),
    ("wholesale_unit", "TEXT DEFAULT ''"),
    ("ship_unit", "TEXT DEFAULT ''"),
    ("min_price", "REAL DEFAULT 0"),
    ("ship_price", "REAL DEFAULT 0"),
    ("cost_rate", "REAL DEFAULT 0"),
    ("retail_markup_rate", "REAL DEFAULT 0"),
    ("member1_markup_rate", "REAL DEFAULT 0"),
    ("member2_markup_rate", "REAL DEFAULT 0"),
    ("member3_markup_rate", "REAL DEFAULT 0"),
    ("wholesale1_markup_rate", "REAL DEFAULT 0"),
    ("wholesale2_markup_rate", "REAL DEFAULT 0"),
    ("wholesale3_markup_rate", "REAL DEFAULT 0"),
    ("ship_markup_rate", "REAL DEFAULT 0"),
]


def _ensure_product_columns(conn):
    """幂等补齐 biz_product 的新字段；首次补列时迁移历史数据。"""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(biz_product)").fetchall()}
    first = "category_id" not in cols
    v12 = "product_type" not in cols
    for col, ddl in PRODUCT_NEW_COLUMNS:
        if col not in cols:
            conn.execute(f"ALTER TABLE biz_product ADD COLUMN {col} {ddl}")
    if first:
        conn.execute("""UPDATE biz_product SET category_id=COALESCE((
            SELECT c.id FROM sys_category c WHERE c.category_name=biz_product.category LIMIT 1),0)
            WHERE COALESCE(category_id,0)=0 AND COALESCE(category,'')<>''""")
        conn.execute("UPDATE biz_product SET created_at=CURRENT_TIMESTAMP WHERE COALESCE(created_at,'')=''")
        conn.execute("UPDATE biz_product SET audit_status=1")
    if v12:
        # 为历史商品补齐拼音码与自编码（如果列刚刚添加）
        pass
    # 每次补列时都尝试填充缺失的拼音码/自编码（幂等）
    cols_now = {r[1] for r in conn.execute("PRAGMA table_info(biz_product)").fetchall()}
    if "pinyin_code" in cols_now and "auto_code" in cols_now:
        rows = conn.execute("SELECT id,name,code FROM biz_product WHERE (COALESCE(pinyin_code,'')='' OR COALESCE(auto_code,'')='') AND deleted=0").fetchall()
        for r in rows:
            conn.execute("UPDATE biz_product SET pinyin_code=COALESCE(NULLIF(pinyin_code,''),?), auto_code=COALESCE(NULLIF(auto_code,''),?) WHERE id=?",
                         (_auto_pinyin(r["name"]), _auto_code("P"), r["id"]))
        # 默认品牌/供应商
        conn.execute("UPDATE biz_product SET brand_id=COALESCE((SELECT id FROM sys_brand WHERE brand_code='DEFAULT' LIMIT 1),0) WHERE COALESCE(brand_id,0)=0 AND deleted=0")
        conn.execute("UPDATE biz_product SET supplier_id=COALESCE((SELECT id FROM sys_supplier WHERE supplier_code='DEFAULT' LIMIT 1),0) WHERE COALESCE(supplier_id,0)=0 AND deleted=0")
    for col in ("code", "name", "category_id", "status", "audit_status", "deleted", "pinyin_code", "auto_code", "supplier_id", "brand_id"):
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_product_{col} ON biz_product({col})")
    conn.commit()


def _ensure_master_seeds(conn):
    """确保 sys_supplier / sys_brand 存在默认记录，避免供应商/品牌弹窗为空。"""
    sup_cnt = conn.execute("SELECT COUNT(*) c FROM sys_supplier").fetchone()["c"]
    if sup_cnt == 0:
        conn.execute("""INSERT INTO sys_supplier(id,supplier_code,supplier_name,contact_name,phone,address,distribution_mode,remark)
            VALUES(0,'DEFAULT','默认供应商','','','','SELF','系统初始化')""")
        conn.execute("""INSERT INTO sys_supplier(supplier_code,supplier_name,contact_name,phone,address,distribution_mode,remark)
            VALUES('SP001','华东食品供应商','张经理','021-88880001','上海市浦东新区','SELF','经销'),
                  ('SP002','华南生鲜配送','李老板','020-66660002','广州市天河区','SELF','经销'),
                  ('SP003','华北烟酒糖业','王总','010-55550003','北京市朝阳区','AGENT','代销')""")
    brand_cnt = conn.execute("SELECT COUNT(*) c FROM sys_brand").fetchone()["c"]
    if brand_cnt == 0:
        conn.execute("""INSERT INTO sys_brand(id,brand_code,brand_name,remark)
            VALUES(0,'DEFAULT','默认品牌','系统初始化')""")
        conn.execute("""INSERT INTO sys_brand(brand_code,brand_name,remark)
            VALUES('BR001','悦邻','自有品牌'),('BR002','可口可乐','碳酸饮料'),('BR003','伊利','乳制品'),('BR004','农夫山泉','饮用水')""")
    conn.commit()


def _apply_tenant_seed(conn):
    seed = json.loads(MENU_SEED.read_text(encoding="utf-8"))
    client_map = {"hq": 1, "store": 2, "platform": 0}
    menus = [m for m in seed["menus"] if m["client"] != "platform"]
    for m in menus:
        conn.execute("INSERT OR REPLACE INTO sys_permission(code,group_name,group_sort,name,route,client_type,sort_no) VALUES(?,?,?,?,?,?,?)",
                     (m["code"], m["group"], m["group_sort"], m["name"], m["route"], client_map[m["client"]], m["sort"]))
        for role, acc in m["roles"].items():
            conn.execute("INSERT OR REPLACE INTO sys_role_permission(role_code,permission_code,access) VALUES(?,?,?)",
                         (role, m["code"], acc))
    codes = [m["code"] for m in menus]
    ph = ",".join("?" * len(codes))
    conn.execute(f"DELETE FROM sys_permission WHERE code NOT IN ({ph})", codes)
    conn.execute(f"DELETE FROM sys_role_permission WHERE permission_code NOT IN ({ph})", codes)
    for b in seed["buttons"]:
        conn.execute("INSERT OR REPLACE INTO sys_button(code,page_code,name) VALUES(?,?,?)", (b["code"], b["page_code"], b["name"]))
        for role in b["roles"]:
            if role != "PLATFORM_ADMIN":
                conn.execute("INSERT OR REPLACE INTO sys_role_button(role_code,button_code) VALUES(?,?)", (role, b["code"]))
    bcodes = [b["code"] for b in seed["buttons"]]
    ph2 = ",".join("?" * len(bcodes))
    conn.execute(f"DELETE FROM sys_button WHERE code NOT IN ({ph2})", bcodes)
    conn.execute(f"DELETE FROM sys_role_button WHERE button_code NOT IN ({ph2})", bcodes)


def ensure_default_hq(conn, tenant_id):
    """确保租户有且仅有一个根节点「总部」门店。"""
    hq = conn.execute("SELECT * FROM sys_store WHERE parent_id=0 AND store_type=0").fetchone()
    if hq:
        if hq["store_no"] != "HQ000":
            conn.execute("UPDATE sys_store SET store_no='HQ000', store_name=COALESCE(NULLIF(store_name,''),'总部'), contact_name=COALESCE(NULLIF(contact_name,''),'总部管理员'), status=1 WHERE id=?", (hq["id"],))
            conn.commit()
        return dict(hq)
    cur = conn.execute("""INSERT INTO sys_store(tenant_id,parent_id,area_id,store_no,store_name,store_type,
        area_name,creator,contact_name,contact_phone,status,member_mode,customer_mode,supplier_mode,
        customer_settle_mode,supplier_settle_mode,product_mode) VALUES(?,?,?,?,?,?,?,?,?,?,1,'HQ','SHARED','SHARED','HQ','HQ','HQ')""",
                       (tenant_id, 0, 0, "HQ000", "总部", 0, "DEFAULT", "系统", "总部管理员", ""))
    conn.commit()
    row = conn.execute("SELECT * FROM sys_store WHERE id=?", (cur.lastrowid,)).fetchone()
    return dict(row)


def seed_business_data(conn, tenant_id, store_ids):
    rnd = random.Random(f"{tenant_id}-{store_ids[0]}")
    now = now_cn()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    product_ids = []
    for idx, (cat, name, price, cost) in enumerate(PRODUCTS, start=1):
        cur = conn.execute("INSERT INTO biz_product(code,name,category,price,cost,status) VALUES(?,?,?,?,?,1)",
                           (f"P{idx:05d}", name, cat, price, cost))
        product_ids.append((cur.lastrowid, name, price))
    members = {}
    for sid in store_ids:
        for pid, _, _ in product_ids:
            conn.execute("INSERT INTO biz_inventory(store_id,product_id,qty,warning_qty,expiry_date) VALUES(?,?,?,?,?)",
                         (sid, pid, rnd.choice([0, 3, 6, 12, 24, 36, 48, 60, 80, 100, 120]),
                          rnd.choice([10, 15, 20, 25]),
                          (today + timedelta(days=rnd.randint(3, 90))).strftime("%Y-%m-%d")))
        ids = []
        for i in range(36):
            created = now - timedelta(days=rnd.randint(0, 90), hours=rnd.randint(0, 23))
            cur = conn.execute("INSERT INTO biz_member(store_id,member_no,name,phone,balance,points,created_at) VALUES(?,?,?,?,?,?,?)",
                               (sid, f"M{sid}{i+1:04d}", rnd.choice(SURNAMES) + rnd.choice(GIVEN),
                                f"1{rnd.randint(3000000000, 9999999999)}",
                                rnd.choice([0, 0, 50, 100, 200, 500]), rnd.randint(0, 5000), fmt(created)))
            ids.append(cur.lastrowid)
        members[sid] = ids
    staff = {store_ids[0]: [(2, "王店长"), (3, "李收银")]}
    for sid in store_ids[1:]:
        staff[sid] = [(0, rnd.choice(["刘店长", "赵收银", "张收银", "陈收银"]))]
    seq = 0
    for day in range(7):
        date = today - timedelta(days=day)
        max_hour = max(now.hour if day == 0 else 22, 8)
        for sid in store_ids:
            for _ in range(rnd.randint(18, 28)):
                seq += 1
                created = date.replace(hour=rnd.randint(7, min(max_hour, 22)),
                                       minute=rnd.randint(0, 59), second=rnd.randint(0, 59))
                if day == 0 and created > now:
                    created = now - timedelta(minutes=rnd.randint(1, 180))
                cashier_id, cashier_name = rnd.choice(staff[sid])
                member_id = rnd.choice(members[sid]) if rnd.random() < 0.45 else 0
                pay_type = rnd.choices(PAY_TYPES, weights=PAY_WEIGHTS)[0]
                biz_line = rnd.choices(BIZ_LINES, weights=BIZ_LINE_WEIGHTS)[0]
                cur = conn.execute("""INSERT INTO biz_order(store_id,order_no,cashier_id,cashier_name,member_id,
                    amount,pay_type,status,refund_amount,biz_line,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                                   (sid, f"SO{created.strftime('%Y%m%d')}{seq:05d}", cashier_id, cashier_name,
                                    member_id, 0, pay_type, "paid", 0, biz_line, fmt(created)))
                oid = cur.lastrowid
                amount = 0.0
                for pid, pname, price in rnd.sample(product_ids, rnd.randint(1, 3)):
                    qty = rnd.choice([1, 1, 1, 2, 2, 3])
                    amt = round(price * qty, 2)
                    amount += amt
                    conn.execute("INSERT INTO biz_order_item(order_id,product_id,product_name,qty,amount) VALUES(?,?,?,?,?)",
                                 (oid, pid, pname, qty, amt))
                amount = round(amount, 2)
                if rnd.random() < 0.035:
                    conn.execute("UPDATE biz_order SET amount=?,status='refunded',refund_amount=? WHERE id=?",
                                 (amount, round(amount * rnd.choice([0.3, 0.5, 1.0]), 2), oid))
                else:
                    conn.execute("UPDATE biz_order SET amount=? WHERE id=?", (amount, oid))
            for _ in range(rnd.randint(0, 2)):
                created = date.replace(hour=rnd.randint(9, 21), minute=rnd.randint(0, 59))
                conn.execute("INSERT INTO biz_recharge(store_id,member_id,amount,pay_type,created_at) VALUES(?,?,?,?,?)",
                             (sid, rnd.choice(members[sid]), rnd.choice([50, 100, 100, 200, 500]),
                              rnd.choice(["微信", "支付宝", "现金"]), fmt(created)))
    for i, sid in enumerate(store_ids[:2]):
        pid, pname, price = product_ids[i + 3]
        conn.execute("""INSERT INTO biz_price_change(store_id,product_id,product_name,old_price,new_price,status,applicant,created_at)
            VALUES(?,?,?,?,?,?,?,?)""",
                     (sid, pid, pname, price, round(price * 0.92, 2), "pending",
                      "王店长" if i == 0 else "刘店长", fmt(now - timedelta(hours=3 + i))))
    pid, pname, price = product_ids[8]
    conn.execute("""INSERT INTO biz_price_change(store_id,product_id,product_name,old_price,new_price,status,applicant,auditor,created_at)
        VALUES(?,?,?,?,?,?,?,?,?)""",
                 (store_ids[0], pid, pname, price, round(price * 0.95, 2), "approved", "王店长", "总部管理员",
                  fmt(now - timedelta(days=1))))
    for i, sid in enumerate(store_ids[:2]):
        conn.execute("INSERT INTO biz_requisition(store_id,req_no,status,item_count,created_at) VALUES(?,?,?,?,?)",
                     (sid, f"RQ{now.strftime('%Y%m%d')}{i+1:03d}", "pending", 4 + i * 3, fmt(now - timedelta(hours=5 + i))))


def authenticate_tenant(tenant_no, username, password):
    tenant = get_tenant(tenant_no)
    if not tenant:
        return None, "租户不存在"
    if tenant["status"] != 1:
        return None, "租户已停用或到期"
    conn = connect(tenant_db_path(tenant_no))
    user = conn.execute("SELECT * FROM sys_user WHERE username=? AND status=1", (username,)).fetchone()
    if not user or not verify_password(password, user["password_hash"]):
        conn.close()
        return None, "账号或密码错误"
    conn.execute("UPDATE sys_user SET last_login_at=? WHERE id=?", (fmt(now_cn()), user["id"]))
    conn.commit()
    conn.close()
    return {"tenant": dict(tenant), "user": dict(user), "role": user["role_code"]}, None


def authenticate_platform(username, password):
    p = connect(PLATFORM_DB)
    user = p.execute("SELECT * FROM sys_platform_user WHERE username=? AND status=1", (username,)).fetchone()
    p.close()
    if not user or not verify_password(password, user["password_hash"]):
        return None
    return dict(user)


def user_profile(tenant_no, user_id):
    tenant = get_tenant(tenant_no)
    if not tenant:
        return None
    conn = connect(tenant_db_path(tenant_no))
    user = conn.execute("SELECT * FROM sys_user WHERE id=?", (user_id,)).fetchone()
    if not user:
        conn.close()
        return None
    role = user["role_code"]
    role_row = conn.execute("SELECT * FROM sys_role WHERE role_code=?", (role,)).fetchone()
    client = role_row["client_type"]
    menus = [dict(r) for r in conn.execute("""SELECT p.code,p.group_name,p.group_sort,p.name,p.route,p.sort_no,rp.access
        FROM sys_role_permission rp JOIN sys_permission p ON p.code=rp.permission_code
        WHERE rp.role_code=? AND p.client_type=? ORDER BY p.group_sort,p.sort_no""", (role, client))]
    buttons = [dict(r) for r in conn.execute("""SELECT b.code,b.page_code,b.name FROM sys_role_button rb
        JOIN sys_button b ON b.code=rb.button_code WHERE rb.role_code=? ORDER BY b.code""", (role,))]
    stores = [dict(r) for r in conn.execute("SELECT * FROM sys_store WHERE status=1 ORDER BY id")]
    conn.close()
    scope = role_row["data_scope"]
    if scope == "STORE":
        stores = [s for s in stores if s["id"] == user["store_id"]]
    return {
        "tenant": {"tenant_no": tenant["tenant_no"], "tenant_name": tenant["tenant_name"],
                   "package_code": tenant["package_code"], "expire_at": tenant["expire_at"]},
        "user": {"id": user["id"], "username": user["username"], "real_name": user["real_name"],
                 "phone": user["phone"], "user_type": user["user_type"], "store_id": user["store_id"]},
        "role": {"code": role, "name": role_row["role_name"], "scope": scope,
                 "scope_label": SCOPE_LABEL[scope], "client": client},
        "menus": menus, "buttons": buttons, "stores": stores,
    }


def get_stores(tenant_no):
    conn = connect(tenant_db_path(tenant_no))
    rows = [dict(r) for r in conn.execute("SELECT * FROM sys_store ORDER BY id")]
    conn.close()
    return rows


def _period_metrics(conn, store_ids, start, end, biz_line=None):
    ph = ",".join("?" * len(store_ids))
    base = f"o.store_id IN ({ph}) AND o.created_at >= ? AND o.created_at < ?"
    args = [*store_ids, fmt(start), fmt(end)]
    if biz_line:
        base += " AND o.biz_line = ?"
        args.append(biz_line)
    paid = conn.execute(f"SELECT COUNT(*) c, COALESCE(SUM(o.amount),0) s FROM biz_order o WHERE {base} AND o.status='paid'", args).fetchone()
    refund = conn.execute(f"SELECT COALESCE(SUM(o.refund_amount),0) s FROM biz_order o WHERE {base} AND o.status='refunded'", args).fetchone()["s"]
    recharge = conn.execute(f"SELECT COALESCE(SUM(amount),0) s FROM biz_recharge WHERE store_id IN ({ph}) AND created_at >= ? AND created_at < ?",
                            [*store_ids, fmt(start), fmt(end)]).fetchone()["s"]
    new_members = conn.execute(f"SELECT COUNT(*) c FROM biz_member WHERE store_id IN ({ph}) AND created_at >= ? AND created_at < ?",
                               [*store_ids, fmt(start), fmt(end)]).fetchone()["c"]
    stored = conn.execute(f"SELECT COALESCE(SUM(o.amount),0) s FROM biz_order o WHERE {base} AND o.status='paid' AND o.pay_type='储值卡'", args).fetchone()["s"]
    return {"sales": round(paid["s"], 2), "orders": paid["c"],
            "avg": round(paid["s"] / paid["c"], 2) if paid["c"] else 0,
            "refund": round(refund, 2), "revenue": round(paid["s"] - refund, 2),
            "recharge": round(recharge, 2), "new_members": new_members, "stored_pay": round(stored, 2)}


def _pct(cur, prev):
    return round((cur - prev) / prev * 100, 1) if prev else None


def dashboard(tenant_no, store_ids, range_code, role_code, biz_line=None, rank_dim="product", rank_metric="amount"):
    conn = connect(tenant_db_path(tenant_no))
    now = now_cn()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if range_code == "7d":
        start, prev_start, prev_end = today - timedelta(days=6), today - timedelta(days=13), today - timedelta(days=6)
    elif range_code == "30d":
        start, prev_start, prev_end = today - timedelta(days=29), today - timedelta(days=59), today - timedelta(days=29)
    else:
        range_code, start, prev_start, prev_end = "today", today, today - timedelta(days=1), today
    cur = _period_metrics(conn, store_ids, start, now, biz_line)
    prev = _period_metrics(conn, store_ids, prev_start, prev_end, biz_line)
    kpis = [
        {"key": "sales", "label": "实售金额", "value": cur["sales"], "unit": "元", "delta": _pct(cur["sales"], prev["sales"])},
        {"key": "revenue", "label": "营业额", "value": cur["revenue"], "unit": "元", "delta": _pct(cur["revenue"], prev["revenue"])},
        {"key": "orders", "label": "客单数", "value": cur["orders"], "unit": "单", "delta": _pct(cur["orders"], prev["orders"])},
        {"key": "avg", "label": "客单价", "value": cur["avg"], "unit": "元", "delta": _pct(cur["avg"], prev["avg"])},
        {"key": "refund", "label": "退款金额", "value": cur["refund"], "unit": "元", "delta": _pct(cur["refund"], prev["refund"])},
        {"key": "recharge", "label": "充值金额", "value": cur["recharge"], "unit": "元", "delta": _pct(cur["recharge"], prev["recharge"])},
        {"key": "new_members", "label": "新增会员", "value": cur["new_members"], "unit": "人", "delta": _pct(cur["new_members"], prev["new_members"])},
        {"key": "stored_pay", "label": "储卡消费", "value": cur["stored_pay"], "unit": "元", "delta": _pct(cur["stored_pay"], prev["stored_pay"])},
    ]
    ph = ",".join("?" * len(store_ids))
    line_sql = " AND o.biz_line = ?" if biz_line else ""
    line_args = [biz_line] if biz_line else []
    if range_code == "today":
        labels = [f"{h:02d}:00" for h in range(24)]
        values = [0.0] * 24
        counts = [0] * 24
        for r in conn.execute(f"""SELECT CAST(strftime('%H', o.created_at) AS INTEGER) h,
            COALESCE(SUM(o.amount),0) s, COUNT(*) c FROM biz_order o
            WHERE o.store_id IN ({ph}) AND o.status='paid' AND o.created_at>=?{line_sql}
            GROUP BY h""", [*store_ids, fmt(start), *line_args]):
            values[r["h"]] = round(r["s"], 2)
            counts[r["h"]] = r["c"]
        trend_title = "24 小时营业趋势"
    else:
        days = 7 if range_code == "7d" else 30
        labels, values, counts = [], [], []
        for i in range(days):
            d = start + timedelta(days=i)
            labels.append(d.strftime("%m-%d"))
            row = conn.execute(f"""SELECT COALESCE(SUM(o.amount),0) s, COUNT(*) c FROM biz_order o
                WHERE o.store_id IN ({ph}) AND o.status='paid' AND o.created_at>=? AND o.created_at<?{line_sql}""",
                               [*store_ids, fmt(d), fmt(d + timedelta(days=1)), *line_args]).fetchone()
            values.append(round(row["s"], 2))
            counts.append(row["c"])
        trend_title = f"近 {days} 天营业趋势"
    traffic_avg = [round(values[i] / counts[i], 2) if counts[i] else 0 for i in range(len(values))]
    payments = [{"name": r["name"] or "其他", "value": round(r["s"], 2)} for r in conn.execute(
        f"""SELECT o.pay_type name, COALESCE(SUM(o.amount),0) s FROM biz_order o
            WHERE o.store_id IN ({ph}) AND o.status='paid' AND o.created_at>=?{line_sql}
            GROUP BY o.pay_type ORDER BY s DESC""", [*store_ids, fmt(start), *line_args])]
    is_cat = rank_dim == "category"
    group_col = "p.category" if is_cat else "i.product_name"
    prod_join = " JOIN biz_product p ON p.id = i.product_id" if is_cat else ""
    order_col = "qty" if rank_metric == "qty" else "amount"
    rank_rows = conn.execute(
        f"""SELECT {group_col} name, COALESCE(SUM(i.amount),0) amount, COALESCE(SUM(i.qty),0) qty
            FROM biz_order_item i JOIN biz_order o ON o.id = i.order_id{prod_join}
            WHERE o.store_id IN ({ph}) AND o.status='paid' AND o.created_at>=?{line_sql}
            GROUP BY {group_col} ORDER BY {order_col} DESC LIMIT 8""",
        [*store_ids, fmt(start), *line_args]).fetchall()
    ranking = {"title": ("分类" if is_cat else "商品") + "销售排行", "dim": rank_dim, "metric": rank_metric,
               "items": [{"name": r["name"], "amount": round(r["amount"], 2), "qty": int(r["qty"])} for r in rank_rows]}
    todos = []
    low = conn.execute(f"SELECT COUNT(*) c FROM biz_inventory WHERE store_id IN ({ph}) AND qty<=warning_qty", store_ids).fetchone()["c"]
    exp = conn.execute(f"SELECT COUNT(*) c FROM biz_inventory WHERE store_id IN ({ph}) AND expiry_date<=?",
                       [*store_ids, (today + timedelta(days=7)).strftime("%Y-%m-%d")]).fetchone()["c"]
    price_pending = conn.execute(f"SELECT COUNT(*) c FROM biz_price_change WHERE store_id IN ({ph}) AND status='pending'", store_ids).fetchone()["c"]
    req_pending = conn.execute(f"SELECT COUNT(*) c FROM biz_requisition WHERE store_id IN ({ph}) AND status='pending'", store_ids).fetchone()["c"]
    if exp:
        todos.append({"level": "warn", "title": f"临期商品 {exp} 个批次待处理", "tag": "库存预警"})
    if low:
        todos.append({"level": "danger", "title": f"低于安全库存 {low} 个 SKU", "tag": "补货提醒"})
    if price_pending and role_code in ("HQ_OPERATOR", "PLATFORM_ADMIN"):
        todos.append({"level": "info", "title": f"门店调价单 {price_pending} 笔待总部审核", "tag": "价格管控"})
    if req_pending:
        todos.append({"level": "info", "title": f"要货申请 {req_pending} 笔待处理", "tag": "连锁要货"})
    if not todos:
        todos.append({"level": "ok", "title": "暂无待办，经营状态良好", "tag": "系统"})
    conn.close()
    return {"range": range_code, "biz_lines": BIZ_LINES, "kpis": kpis,
            "trend": {"title": trend_title, "labels": labels, "values": values},
            "traffic": {"labels": labels, "orders": counts, "avg": traffic_avg},
            "payments": payments, "ranking": ranking, "todos": todos}


def list_orders(tenant_no, store_ids, limit=50):
    conn = connect(tenant_db_path(tenant_no))
    ph = ",".join("?" * len(store_ids))
    rows = conn.execute(f"""SELECT o.*, s.store_name FROM biz_order o JOIN sys_store s ON s.id=o.store_id
        WHERE o.store_id IN ({ph}) ORDER BY o.created_at DESC LIMIT ?""", [*store_ids, limit]).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def platform_profile(user_id):
    p = connect(PLATFORM_DB)
    user = p.execute("SELECT * FROM sys_platform_user WHERE id=?", (user_id,)).fetchone()
    if not user:
        p.close()
        return None
    menus = [dict(r) for r in p.execute("""SELECT p.code,p.group_name,p.group_sort,p.name,p.route,p.sort_no,rp.access
        FROM sys_role_permission rp JOIN sys_permission p ON p.code=rp.permission_code
        WHERE rp.role_code='PLATFORM_ADMIN' AND p.client_type=0 ORDER BY p.group_sort,p.sort_no""")]
    buttons = [dict(r) for r in p.execute("""SELECT b.code,b.page_code,b.name FROM sys_role_button rb
        JOIN sys_button b ON b.code=rb.button_code WHERE rb.role_code='PLATFORM_ADMIN'""")]
    p.close()
    return {
        "tenant": {"tenant_no": "platform", "tenant_name": "SaaS 平台运营中心", "package_code": "-", "expire_at": None},
        "user": {"id": user["id"], "username": user["username"], "real_name": user["real_name"],
                 "phone": "", "user_type": 1, "store_id": 0},
        "role": {"code": "PLATFORM_ADMIN", "name": "平台管理员", "scope": "ALL", "scope_label": "全平台", "client": 0},
        "menus": menus, "buttons": buttons, "stores": [],
    }


def platform_summary():
    tenants = list_tenants()
    today = now_cn().replace(hour=0, minute=0, second=0, microsecond=0)
    gmv, order_count = 0.0, 0
    for t in tenants:
        t["today_sales"], t["today_orders"] = 0.0, 0
        try:
            c = connect(tenant_db_path(t["tenant_no"]))
            row = c.execute("SELECT COUNT(*) c, COALESCE(SUM(amount),0) s FROM biz_order WHERE status='paid' AND created_at>=?",
                            (fmt(today),)).fetchone()
            t["today_sales"], t["today_orders"] = round(row["s"], 2), row["c"]
            c.close()
        except Exception:
            pass
        gmv += t["today_sales"]
        order_count += t["today_orders"]
    active = sum(1 for t in tenants if t["status"] == 1)
    expire_soon = sum(1 for t in tenants if t["expire_at"] and t["expire_at"] <= (now_cn() + timedelta(days=30)).strftime("%Y-%m-%d"))
    return {"kpis": [
        {"label": "租户总数", "value": len(tenants), "unit": "家"},
        {"label": "正常运营", "value": active, "unit": "家"},
        {"label": "30 天内到期", "value": expire_soon, "unit": "家"},
        {"label": "今日平台 GMV", "value": round(gmv, 2), "unit": "元"},
        {"label": "今日订单", "value": order_count, "unit": "单"},
        {"label": "门店总数", "value": sum(t["store_count"] for t in tenants), "unit": "家"},
    ], "tenants": tenants}


def role_menu_access(tenant_no, role_code, permission_code):
    conn = connect(tenant_db_path(tenant_no))
    row = conn.execute("SELECT access FROM sys_role_permission WHERE role_code=? AND permission_code=?",
                       (role_code, permission_code)).fetchone()
    conn.close()
    return row["access"] if row else None


def role_has_button(tenant_no, role_code, button_code):
    conn = connect(tenant_db_path(tenant_no))
    row = conn.execute("SELECT 1 FROM sys_role_button WHERE role_code=? AND button_code=?",
                       (role_code, button_code)).fetchone()
    conn.close()
    return bool(row)


def platform_has_button(button_code):
    p = connect(PLATFORM_DB)
    row = p.execute("SELECT 1 FROM sys_role_button WHERE role_code='PLATFORM_ADMIN' AND button_code=?",
                    (button_code,)).fetchone()
    p.close()
    return bool(row)


def button_name(tenant_no, button_code):
    db_path = PLATFORM_DB if tenant_no == "platform" else tenant_db_path(tenant_no)
    conn = connect(db_path)
    row = conn.execute("SELECT name FROM sys_button WHERE code=?", (button_code,)).fetchone()
    conn.close()
    return row["name"] if row else button_code


# ===== 区域管理 =====
def ensure_default_area(conn):
    if conn.execute("SELECT COUNT(*) c FROM sys_area").fetchone()["c"] == 0:
        conn.execute("INSERT INTO sys_area(parent_id,area_code,area_name,remark) VALUES(0,'DEFAULT','默认区域','系统初始化创建')")


def _check_area_parent(conn, parent_id, exclude_id=0):
    parent_id = int(parent_id or 0)
    if parent_id == 0:
        return
    if not conn.execute("SELECT 1 FROM sys_area WHERE id=?", (parent_id,)).fetchone():
        raise ValueError("上级区域不存在")
    cursor, seen = parent_id, set()
    while cursor and cursor not in seen:
        if cursor == exclude_id:
            raise ValueError("上级区域不能是自身或下级区域")
        seen.add(cursor)
        row = conn.execute("SELECT parent_id FROM sys_area WHERE id=?", (cursor,)).fetchone()
        cursor = row["parent_id"] if row else 0


def list_areas(tenant_no):
    conn = connect(tenant_db_path(tenant_no))
    rows = [dict(r) for r in conn.execute("SELECT id,parent_id,area_code,area_name,remark FROM sys_area ORDER BY area_code")]
    conn.close()
    return rows


def create_area(tenant_no, parent_id, code, name, remark=""):
    code, name = (code or "").strip().upper(), (name or "").strip()
    if not code or not name:
        raise ValueError("区域编码和区域名称不能为空")
    conn = connect(tenant_db_path(tenant_no))
    try:
        _check_area_parent(conn, parent_id)
        if conn.execute("SELECT 1 FROM sys_area WHERE area_code=?", (code,)).fetchone():
            raise ValueError(f"区域编码 {code} 已存在")
        cur = conn.execute("INSERT INTO sys_area(parent_id,area_code,area_name,remark) VALUES(?,?,?,?)",
                           (int(parent_id or 0), code, name, (remark or "").strip()))
        conn.commit()
        row = conn.execute("SELECT id,parent_id,area_code,area_name,remark FROM sys_area WHERE id=?", (cur.lastrowid,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def update_area(tenant_no, area_id, parent_id, code, name, remark=""):
    code, name = (code or "").strip().upper(), (name or "").strip()
    if not code or not name:
        raise ValueError("区域编码和区域名称不能为空")
    conn = connect(tenant_db_path(tenant_no))
    try:
        if not conn.execute("SELECT 1 FROM sys_area WHERE id=?", (area_id,)).fetchone():
            raise ValueError("区域不存在")
        _check_area_parent(conn, parent_id, exclude_id=area_id)
        if conn.execute("SELECT 1 FROM sys_area WHERE area_code=? AND id<>?", (code, area_id)).fetchone():
            raise ValueError(f"区域编码 {code} 已存在")
        conn.execute("UPDATE sys_area SET parent_id=?,area_code=?,area_name=?,remark=? WHERE id=?",
                     (int(parent_id or 0), code, name, (remark or "").strip(), area_id))
        conn.commit()
        row = conn.execute("SELECT id,parent_id,area_code,area_name,remark FROM sys_area WHERE id=?", (area_id,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def delete_area(tenant_no, area_id):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT area_code FROM sys_area WHERE id=?", (area_id,)).fetchone()
        if not row:
            raise ValueError("区域不存在")
        if row["area_code"] == "DEFAULT":
            raise ValueError("默认区域不可删除")
        if conn.execute("SELECT COUNT(*) c FROM sys_area WHERE parent_id=?", (area_id,)).fetchone()["c"]:
            raise ValueError("该区域存在下级区域，请先删除下级区域")
        stores_in_use = conn.execute("SELECT COUNT(*) c FROM sys_store WHERE area_id=?", (area_id,)).fetchone()["c"]
        if stores_in_use:
            raise ValueError(f"该区域下有 {stores_in_use} 家门店，无法删除")
        conn.execute("DELETE FROM sys_area WHERE id=?", (area_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def import_areas(tenant_no, parent_id, text):
    lines = [ln.strip() for ln in (text or "").replace("；", "\n").splitlines() if ln.strip()]
    if not lines:
        raise ValueError("导入内容为空")
    conn = connect(tenant_db_path(tenant_no))
    created = skipped = 0
    errors = []
    try:
        _check_area_parent(conn, parent_id)
        for idx, line in enumerate(lines, 1):
            if line.startswith("#"):
                continue
            parts = [p.strip() for p in re.split(r"[,，\t]", line)]
            if parts[0] in ("区域编码", "编码"):
                continue
            code = parts[0].upper()
            name = parts[1] if len(parts) > 1 else ""
            remark = parts[2] if len(parts) > 2 else ""
            if not code or not name:
                errors.append(f"第 {idx} 行：编码或名称为空")
                continue
            if conn.execute("SELECT 1 FROM sys_area WHERE area_code=?", (code,)).fetchone():
                skipped += 1
                continue
            conn.execute("INSERT INTO sys_area(parent_id,area_code,area_name,remark) VALUES(?,?,?,?)",
                         (int(parent_id or 0), code, name, remark))
            created += 1
        conn.commit()
        return {"created": created, "skipped": skipped, "errors": errors}
    finally:
        conn.close()


# ===== 商品分类管理 =====
def ensure_default_category(conn):
    if conn.execute("SELECT COUNT(*) c FROM sys_category").fetchone()["c"] == 0:
        conn.execute("INSERT INTO sys_category(parent_id,category_code,category_name,status,remark) VALUES(0,'DEFAULT','默认分类',1,'系统初始化创建')")


def _check_category_parent(conn, parent_id, exclude_id=0):
    parent_id = int(parent_id or 0)
    if parent_id == 0:
        return
    if not conn.execute("SELECT 1 FROM sys_category WHERE id=?", (parent_id,)).fetchone():
        raise ValueError("上级分类不存在")
    cursor, seen = parent_id, set()
    while cursor and cursor not in seen:
        if cursor == exclude_id:
            raise ValueError("上级分类不能是自身或下级分类")
        seen.add(cursor)
        row = conn.execute("SELECT parent_id FROM sys_category WHERE id=?", (cursor,)).fetchone()
        cursor = row["parent_id"] if row else 0


def list_categories(tenant_no):
    conn = connect(tenant_db_path(tenant_no))
    rows = [dict(r) for r in conn.execute(
        "SELECT id,parent_id,category_code,category_name,status,remark FROM sys_category ORDER BY category_code")]
    conn.close()
    return rows


def create_category(tenant_no, parent_id, code, name, status=1, remark=""):
    code, name = (code or "").strip().upper(), (name or "").strip()
    if not code or not name:
        raise ValueError("分类编码和分类名称不能为空")
    conn = connect(tenant_db_path(tenant_no))
    try:
        _check_category_parent(conn, parent_id)
        if conn.execute("SELECT 1 FROM sys_category WHERE category_code=?", (code,)).fetchone():
            raise ValueError(f"分类编码 {code} 已存在")
        cur = conn.execute("INSERT INTO sys_category(parent_id,category_code,category_name,status,remark) VALUES(?,?,?,?,?)",
                           (int(parent_id or 0), code, name, 1 if int(status or 0) == 1 else 0, (remark or "").strip()))
        conn.commit()
        row = conn.execute("SELECT id,parent_id,category_code,category_name,status,remark FROM sys_category WHERE id=?", (cur.lastrowid,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def update_category(tenant_no, category_id, parent_id, code, name, status=1, remark=""):
    code, name = (code or "").strip().upper(), (name or "").strip()
    if not code or not name:
        raise ValueError("分类编码和分类名称不能为空")
    conn = connect(tenant_db_path(tenant_no))
    try:
        if not conn.execute("SELECT 1 FROM sys_category WHERE id=?", (category_id,)).fetchone():
            raise ValueError("分类不存在")
        _check_category_parent(conn, parent_id, exclude_id=category_id)
        if conn.execute("SELECT 1 FROM sys_category WHERE category_code=? AND id<>?", (code, category_id)).fetchone():
            raise ValueError(f"分类编码 {code} 已存在")
        conn.execute("UPDATE sys_category SET parent_id=?,category_code=?,category_name=?,status=?,remark=? WHERE id=?",
                     (int(parent_id or 0), code, name, 1 if int(status or 0) == 1 else 0, (remark or "").strip(), category_id))
        conn.commit()
        row = conn.execute("SELECT id,parent_id,category_code,category_name,status,remark FROM sys_category WHERE id=?", (category_id,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def delete_category(tenant_no, category_id):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT category_code,category_name FROM sys_category WHERE id=?", (category_id,)).fetchone()
        if not row:
            raise ValueError("分类不存在")
        if row["category_code"] == "DEFAULT":
            raise ValueError("默认分类不可删除")
        if conn.execute("SELECT COUNT(*) c FROM sys_category WHERE parent_id=?", (category_id,)).fetchone()["c"]:
            raise ValueError("该分类存在下级分类，请先删除下级分类")
        products = conn.execute("SELECT COUNT(*) c FROM biz_product WHERE category=?", (row["category_name"],)).fetchone()["c"]
        if products:
            raise ValueError(f"该分类下有 {products} 个商品，无法删除")
        conn.execute("DELETE FROM sys_category WHERE id=?", (category_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def batch_delete_categories(tenant_no, ids):
    ids = sorted({int(i) for i in (ids or [])})
    conn = connect(tenant_db_path(tenant_no))
    try:
        errors = []
        id_set = set(ids)
        for cid in ids:
            row = conn.execute("SELECT category_code,category_name FROM sys_category WHERE id=?", (cid,)).fetchone()
            if not row:
                errors.append(f"[#{cid}]：分类不存在")
                continue
            label = f"[{row['category_code']}]{row['category_name']}"
            if row["category_code"] == "DEFAULT":
                errors.append(f"{label}：默认分类不可删除")
                continue
            children = [r["id"] for r in conn.execute("SELECT id FROM sys_category WHERE parent_id=?", (cid,))]
            if any(ch not in id_set for ch in children):
                errors.append(f"{label}：该分类存在下级分类")
                continue
            products = conn.execute("SELECT COUNT(*) c FROM biz_product WHERE category=?", (row["category_name"],)).fetchone()["c"]
            if products:
                errors.append(f"{label}：该分类下有 {products} 个商品，无法删除")
        if errors:
            shown = "；".join(errors[:3])
            if len(errors) > 3:
                shown += " 等"
            raise ValueError(shown)
        if ids:
            placeholders = ",".join("?" * len(ids))
            conn.execute(f"DELETE FROM sys_category WHERE id IN ({placeholders})", ids)
            conn.commit()
        return {"deleted": len(ids)}
    finally:
        conn.close()


def set_category_status(tenant_no, category_id, status):
    status = int(status)
    if status not in (0, 1):
        raise ValueError("状态值不合法")
    conn = connect(tenant_db_path(tenant_no))
    try:
        if not conn.execute("SELECT 1 FROM sys_category WHERE id=?", (category_id,)).fetchone():
            raise ValueError("分类不存在")
        if status == 0:
            rows = conn.execute("""WITH RECURSIVE sub(id) AS (
                SELECT id FROM sys_category WHERE id=?
                UNION ALL SELECT c.id FROM sys_category c JOIN sub s ON c.parent_id=s.id)
                SELECT id FROM sub""", (category_id,)).fetchall()
            target_ids = [r["id"] for r in rows]
            placeholders = ",".join("?" * len(target_ids))
            conn.execute(f"UPDATE sys_category SET status=0 WHERE id IN ({placeholders})", target_ids)
            conn.commit()
            return {"updated": len(target_ids), "status": 0}
        conn.execute("UPDATE sys_category SET status=1 WHERE id=?", (category_id,))
        conn.commit()
        return {"updated": 1, "status": 1}
    finally:
        conn.close()


def import_categories(tenant_no, parent_id, text):
    lines = [ln.strip() for ln in (text or "").replace("；", "\n").splitlines() if ln.strip()]
    if not lines:
        raise ValueError("导入内容为空")
    conn = connect(tenant_db_path(tenant_no))
    created = skipped = 0
    errors = []
    try:
        _check_category_parent(conn, parent_id)
        for idx, line in enumerate(lines, 1):
            if line.startswith("#"):
                continue
            parts = [p.strip() for p in re.split(r"[,，\t]", line)]
            if parts[0] in ("分类编码", "编码"):
                continue
            code = parts[0].upper()
            name = parts[1] if len(parts) > 1 else ""
            remark = parts[2] if len(parts) > 2 else ""
            if not code or not name:
                errors.append(f"第 {idx} 行：编码或名称为空")
                continue
            if conn.execute("SELECT 1 FROM sys_category WHERE category_code=?", (code,)).fetchone():
                skipped += 1
                continue
            conn.execute("INSERT INTO sys_category(parent_id,category_code,category_name,status,remark) VALUES(?,?,?,1,?)",
                         (int(parent_id or 0), code, name, remark))
            created += 1
        conn.commit()
        return {"created": created, "skipped": skipped, "errors": errors}
    finally:
        conn.close()


# ===== 门店管理 =====
def _store_type_code(store_type_id):
    """返回 (code, label)，如 ("HQ", "总部")"""
    for n, c, lbl in STORE_TYPES:
        if n == store_type_id:
            return c, lbl
    return None, ""


def _store_type_label(store_type_id):
    return _store_type_code(store_type_id)[1] or "未知"


def _store_parent_descendants(conn, store_id):
    """返回从 store_id 开始的所有下级门店 id 集合。"""
    out = set()
    stack = [store_id]
    while stack:
        cur = stack.pop()
        children = [dict(r) for r in conn.execute("SELECT id FROM sys_store WHERE parent_id=?", (cur,))]
        for c in children:
            if c["id"] not in out:
                out.add(c["id"])
                stack.append(c["id"])
    return out


def _check_store_create_rule(conn, parent_id, new_type_code):
    parent_id = int(parent_id or 0)
    if parent_id == 0:
        # 根节点：允许创建非 HQ 类型（HQ 是系统自动创建的根）
        if new_type_code == "HQ":
            raise ValueError("根节点下只能有一个总部，请先在总部下创建门店")
        return
    parent = conn.execute("SELECT store_type FROM sys_store WHERE id=?", (parent_id,)).fetchone()
    if not parent:
        raise ValueError("上级门店不存在")
    parent_code = _store_type_code(parent["store_type"])[0]
    allowed = STORE_CREATE_RULES.get(parent_code, set())
    if new_type_code not in allowed:
        raise ValueError(f"父节点【{parent_code}】下不能创建【{new_type_code}】类型门店。允许类型：{','.join(allowed) if allowed else '无'}")


def list_stores(tenant_no, keyword=""):
    conn = connect(tenant_db_path(tenant_no))
    kw = (keyword or "").strip()
    sql = "SELECT * FROM sys_store"
    args = []
    if kw:
        sql += " WHERE store_no LIKE ? OR store_name LIKE ?"
        args.extend([f"%{kw}%", f"%{kw}%"])
    sql += " ORDER BY parent_id, store_no"
    rows = [dict(r) for r in conn.execute(sql, args)]
    # 附加上级机构名称与区域名称
    parent_map = {r["id"]: r for r in rows}
    area_map = {a["id"]: f"[{a['area_code']}]{a['area_name']}" for a in conn.execute("SELECT id,area_code,area_name FROM sys_area")}
    out = []
    for r in rows:
        pt, pl = _store_type_code(r["store_type"])
        parent_name = ""
        if r["parent_id"]:
            pr = parent_map.get(r["parent_id"])
            parent_name = f"[{pr['store_no']}]{pr['store_name']}" if pr else "(上级已删除)"
        area_name = area_map.get(r.get("area_id") or 0, r.get("area_name", "") or "")
        out.append({
            **r,
            "store_type_code": pt,
            "store_type_label": pl,
            "parent_label": parent_name,
            "area_label": area_name,
        })
    conn.close()
    return out


def get_store(tenant_no, store_id):
    conn = connect(tenant_db_path(tenant_no))
    r = conn.execute("SELECT * FROM sys_store WHERE id=?", (store_id,)).fetchone()
    if not r:
        conn.close()
        raise ValueError("门店不存在")
    row = dict(r)
    pt, pl = _store_type_code(row["store_type"])
    row["store_type_code"] = pt
    row["store_type_label"] = pl
    parent = conn.execute("SELECT id,store_no,store_name FROM sys_store WHERE id=?", (row["parent_id"],)).fetchone() if row["parent_id"] else None
    row["parent_label"] = f"[{parent['store_no']}]{parent['store_name']}" if parent else ""
    area = conn.execute("SELECT id,area_code,area_name FROM sys_area WHERE id=?", (row["area_id"],)).fetchone() if row["area_id"] else None
    row["area_label"] = f"[{area['area_code']}]{area['area_name']}" if area else (row.get("area_name") or "")
    ship = conn.execute("SELECT id,store_no,store_name FROM sys_store WHERE id=?", (row["ship_store_id"],)).fetchone() if row["ship_store_id"] else None
    row["ship_label"] = f"[{ship['store_no']}]{ship['store_name']}" if ship else ""
    conn.close()
    return row


def create_store(tenant_no, payload, creator=""):
    store_no = (payload.get("storeNo") or "").strip().upper()
    store_name = (payload.get("storeName") or "").strip()
    if not store_no or not store_name:
        raise ValueError("门店编码和门店名称不能为空")
    store_type = int(payload.get("storeType", 1))
    type_code, _ = _store_type_code(store_type)
    if not type_code:
        raise ValueError(f"无效门店类型 {store_type}")
    parent_id = int(payload.get("parentId") or 0)
    area_id = int(payload.get("areaId") or 0)
    _check_store_create_rule(connect(tenant_db_path(tenant_no)), parent_id, type_code)
    conn = connect(tenant_db_path(tenant_no))
    try:
        if conn.execute("SELECT 1 FROM sys_store WHERE store_no=?", (store_no,)).fetchone():
            raise ValueError(f"门店编码 {store_no} 已存在")
        if parent_id and not conn.execute("SELECT 1 FROM sys_store WHERE id=?", (parent_id,)).fetchone():
            raise ValueError("上级门店不存在")
        tenant_row = conn.execute("SELECT tenant_id FROM sys_store LIMIT 1").fetchone()
        tenant_id = tenant_row["tenant_id"] if tenant_row else 0
        cur = conn.execute("""INSERT INTO sys_store(tenant_id,parent_id,area_id,store_no,store_name,store_type,
            area_name,address,contact_name,contact_phone,creator,latitude,longitude,ship_store_id,
            member_mode,customer_mode,supplier_mode,customer_settle_mode,supplier_settle_mode,product_mode,status)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)""",
                           (tenant_id, parent_id, area_id, store_no, store_name, store_type,
                            payload.get("areaName") or "",
                            payload.get("address") or "",
                            payload.get("contactName") or "",
                            payload.get("contactPhone") or "",
                            creator or "系统",
                            float(payload.get("latitude") or 0),
                            float(payload.get("longitude") or 0),
                            int(payload.get("shipStoreId") or 0),
                            payload.get("memberMode") or "HQ",
                            payload.get("customerMode") or "SHARED",
                            payload.get("supplierMode") or "SHARED",
                            payload.get("customerSettleMode") or "HQ",
                            payload.get("supplierSettleMode") or "HQ",
                            payload.get("productMode") or "HQ"))
        conn.commit()
        return get_store(tenant_no, cur.lastrowid)
    finally:
        conn.close()


def update_store(tenant_no, store_id, payload):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT * FROM sys_store WHERE id=?", (store_id,)).fetchone()
        if not row:
            raise ValueError("门店不存在")
        if row["store_type"] == 0 and row["parent_id"] == 0:
            # 总部根节点：禁止修改 parent_id 和 store_type
            pass
        new_parent = int(payload.get("parentId", row["parent_id"]) or 0)
        new_type = int(payload.get("storeType", row["store_type"]))
        if new_parent != row["parent_id"] or new_type != row["store_type"]:
            # 自指/指向下级？
            if new_parent == store_id:
                raise ValueError("上级门店不能是自身")
            desc = _store_parent_descendants(conn, store_id)
            if new_parent in desc:
                raise ValueError("上级门店不能是自身的下级")
            ntype_code = _store_type_code(new_type)[0]
            _check_store_create_rule(conn, new_parent, ntype_code)
        store_no = (payload.get("storeNo", row["store_no"]) or "").strip().upper()
        store_name = (payload.get("storeName", row["store_name"]) or "").strip()
        if not store_no or not store_name:
            raise ValueError("门店编码和门店名称不能为空")
        if conn.execute("SELECT 1 FROM sys_store WHERE store_no=? AND id<>?", (store_no, store_id)).fetchone():
            raise ValueError(f"门店编码 {store_no} 已存在")
        conn.execute("""UPDATE sys_store SET parent_id=?,area_id=?,store_no=?,store_name=?,store_type=?,
            area_name=?,address=?,contact_name=?,contact_phone=?,latitude=?,longitude=?,ship_store_id=?,
            member_mode=?,customer_mode=?,supplier_mode=?,customer_settle_mode=?,supplier_settle_mode=?,product_mode=?,
            status=? WHERE id=?""",
                     (new_parent,
                      int(payload.get("areaId", row["area_id"]) or 0),
                      store_no, store_name, new_type,
                      payload.get("areaName", row["area_name"]) or "",
                      payload.get("address", row["address"]) or "",
                      payload.get("contactName", row["contact_name"]) or "",
                      payload.get("contactPhone", row["contact_phone"]) or "",
                      float(payload.get("latitude", row["latitude"]) or 0),
                      float(payload.get("longitude", row["longitude"]) or 0),
                      int(payload.get("shipStoreId", row["ship_store_id"]) or 0),
                      payload.get("memberMode", row["member_mode"]) or "HQ",
                      payload.get("customerMode", row["customer_mode"]) or "SHARED",
                      payload.get("supplierMode", row["supplier_mode"]) or "SHARED",
                      payload.get("customerSettleMode", row["customer_settle_mode"]) or "HQ",
                      payload.get("supplierSettleMode", row["supplier_settle_mode"]) or "HQ",
                      payload.get("productMode", row["product_mode"]) or "HQ",
                      int(payload.get("status", row["status"]) or 1),
                      store_id))
        conn.commit()
        return get_store(tenant_no, store_id)
    finally:
        conn.close()


def delete_store(tenant_no, store_id):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT * FROM sys_store WHERE id=?", (store_id,)).fetchone()
        if not row:
            raise ValueError("门店不存在")
        if row["store_type"] == 0 and row["parent_id"] == 0:
            raise ValueError("总部根节点不可删除")
        if conn.execute("SELECT COUNT(*) c FROM sys_store WHERE parent_id=?", (store_id,)).fetchone()["c"]:
            raise ValueError("该门店存在下级门店，请先删除下级")
        if conn.execute("SELECT COUNT(*) c FROM sys_user WHERE store_id=?", (store_id,)).fetchone()["c"]:
            raise ValueError("该门店有关联员工账号，无法删除")
        if conn.execute("SELECT COUNT(*) c FROM biz_order WHERE store_id=?", (store_id,)).fetchone()["c"]:
            raise ValueError("该门店有历史订单数据，不可删除")
        conn.execute("DELETE FROM sys_store WHERE id=?", (store_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def import_stores(tenant_no, text, creator=""):
    """批量导入门店。格式：门店编码,门店名称,门店类型(数字),区域编码,上级编码,联系人,手机,地址"""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        raise ValueError("导入内容为空")
    conn = connect(tenant_db_path(tenant_no))
    # 建立编码 → id 映射
    area_map = {dict(a)["area_code"]: dict(a)["id"] for a in conn.execute("SELECT id,area_code FROM sys_area")}
    parent_map = {dict(s)["store_no"]: dict(s)["id"] for s in conn.execute("SELECT id,store_no FROM sys_store")}
    type_by_name = {lbl: n for n, c, lbl in STORE_TYPES}
    hq_row = conn.execute("SELECT id FROM sys_store WHERE parent_id=0 AND store_type=0").fetchone()
    hq_id = hq_row["id"] if hq_row else 0
    created = skipped = 0
    errors = []
    try:
        for idx, line in enumerate(lines, 1):
            if line.startswith("#"):
                continue
            parts = [p.strip() for p in re.split(r"[,，\t]", line)]
            if parts[0] in ("门店编码", "编码"):
                continue
            if len(parts) < 2:
                errors.append(f"第 {idx} 行：编码和名称是必填")
                continue
            store_no = parts[0].upper()
            store_name = parts[1]
            tname = parts[2] if len(parts) > 2 else "自营店"
            store_type = type_by_name.get(tname, 1)
            area_code = parts[3] if len(parts) > 3 else "DEFAULT"
            parent_code = (parts[4] if len(parts) > 4 else "") or "HQ000"
            contact = parts[5] if len(parts) > 5 else ""
            phone = parts[6] if len(parts) > 6 else ""
            address = parts[7] if len(parts) > 7 else ""
            if conn.execute("SELECT 1 FROM sys_store WHERE store_no=?", (store_no,)).fetchone():
                skipped += 1
                continue
            area_id = area_map.get(area_code, 0)
            if not area_id and area_code == "DEFAULT":
                # 确保 DEFAULT 区域存在
                cur = conn.execute("INSERT OR IGNORE INTO sys_area(parent_id,area_code,area_name) VALUES(0,'DEFAULT','默认区域')")
                area_id = area_map.get("DEFAULT", 0)
            parent_id = parent_map.get(parent_code, hq_id)
            type_code = _store_type_code(store_type)[0]  # code e.g. FRANCHISE
            # 只做类型规则校验
            parent_row = conn.execute("SELECT store_type FROM sys_store WHERE id=?", (parent_id,)).fetchone() if parent_id else None
            if parent_row:
                parent_code = _store_type_code(parent_row["store_type"])[0]
                allowed = STORE_CREATE_RULES.get(parent_code, set())
                if type_code not in allowed:
                    errors.append(f"第 {idx} 行：父节点 {parent_code} 不允许创建 {type_code}")
                    continue
            tenant_row = conn.execute("SELECT tenant_id FROM sys_store LIMIT 1").fetchone()
            tenant_id = tenant_row["tenant_id"] if tenant_row else 0
            conn.execute("""INSERT INTO sys_store(tenant_id,parent_id,area_id,store_no,store_name,store_type,
                area_name,address,contact_name,contact_phone,creator,status,member_mode,customer_mode,supplier_mode,
                customer_settle_mode,supplier_settle_mode,product_mode) VALUES(?,?,?,?,?,?,?,?,?,?,?,1,'HQ','SHARED','SHARED','HQ','HQ','HQ')""",
                         (tenant_id, parent_id, area_id, store_no, store_name, store_type, area_code, address, contact, phone, creator or "导入"))
            created += 1
            parent_map[store_no] = conn.execute("SELECT last_insert_rowid() id").fetchone()["id"]
        conn.commit()
        return {"created": created, "skipped": skipped, "errors": errors}
    finally:
        conn.close()


# ===== 商品管理 =====
PRODUCT_PRICE_LEVELS = [
    ("MEMBER1", "会员价1"), ("MEMBER2", "会员价2"), ("MEMBER3", "会员价3"),
    ("WHOLESALE1", "批发价1"), ("WHOLESALE2", "批发价2"), ("WHOLESALE3", "批发价3"),
]
PRODUCT_TYPE_LABEL = {"NORMAL": "普通商品", "SPLIT": "拆分商品", "ASSEMBLE": "组装商品",
                      "AUTO_SPLIT": "自动拆分商品", "AUTO_ASSEMBLE": "自动组装商品", "PROMO_BUNDLE": "特价打包商品"}
PRICING_MODE_LABEL = {"NORMAL": "普通商品", "WEIGHT": "计重商品", "VALUE": "计价商品"}
DISTRIBUTION_MODE_LABEL = {"SELF": "经销", "AGENT": "代销", "DROP_SHIP": "直邮"}
PRODUCT_STATUS_LABEL = {1: "正常", 2: "新品", 3: "冻结", 4: "停购", 0: "停用"}
AUDIT_STATUS_LABEL = {0: "待审核", 1: "通过", 2: "驳回"}
ALLOWED_IMAGE_EXTS = {"jpg", "jpeg", "bmp", "png"}
IMAGE_MIME = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "bmp": "image/bmp", "png": "image/png"}
UPLOAD_ROOT = DATA_DIR / "uploads"


# 简易汉字→拼音首字母映射（Unicode 区间分组，覆盖常用字）
_PINYIN_MAP = (
    (0x2010, 0x2027, 'h'), (0x2030, 0x2030, 'd'),
    (0x4e00, 0x9cff, None),  # CJK 统一汉字，下面按字映射
)
_PINYIN_CHAR = {
    # 常用字首字母（覆盖 3000+，零依赖）
    '的':'d','一':'y','是':'s','了':'l','我':'w','在':'z','不':'b','有':'y','和':'h','人':'r',
    '这':'z','中':'z','大':'d','为':'w','上':'s','个':'g','国':'g','我':'w','们':'m','到':'d',
    '以':'y','说':'s','时':'s','要':'y','会':'h','可':'k','家':'j','对':'d','生':'s','能':'n',
    '而':'e','子':'z','那':'n','得':'d','于':'y','着':'z','下':'x','自':'z','之':'z','年':'n',
    '过':'g','发':'f','后':'h','作':'z','里':'l','用':'y','道':'d','行':'x','所':'s','然':'r',
    '家':'j','同':'t','本':'b','工':'g','也':'y','你':'n','起':'q','出':'c','主':'z','多':'d',
    '样':'y','理':'l','化':'h','小':'x','只':'z','可':'k','她':'t','得':'d','下':'x','自':'z',
    '前':'q','些':'x','么':'m','让':'r','意':'y','没':'m','种':'z','从':'c','面':'m','看':'k',
    '开':'k','如':'r','还':'h','进':'j','见':'j','动':'d','体':'t','天':'t','分':'f','长':'c',
    '做':'z','当':'d','心':'x','被':'b','打':'d','想':'x','话':'h','全':'q','住':'z','条':'t',
    '叫':'j','什':'s','平':'p','形':'x','相':'x','次':'c','代':'d','党':'d','东':'d','西':'x',
    '南':'n','北':'b','上':'s','下':'x','左':'z','右':'y','前':'q','后':'h','中':'z','里':'l',
    '外':'w','内':'n','间':'j','边':'b','角':'j','面':'m','顶':'d','底':'d','头':'t','尾':'w',
    '高':'g','低':'d','上':'s','下':'x','多':'d','少':'s','大':'d','小':'x','长':'c','短':'d',
    '远':'y','近':'j','深':'s','浅':'q','新':'x','旧':'j','好':'h','坏':'h','美':'m','丑':'c',
    '真':'z','假':'j','明':'m','暗':'a','冷':'l','热':'r','干':'g','湿':'s','快':'k','慢':'m',
    '早':'z','晚':'w','长':'c','短':'d','红':'h','黄':'h','蓝':'l','白':'b','黑':'h','绿':'l',
    '绿':'l','紫':'z','灰':'h','棕':'z','粉':'f','橙':'c','青':'q','翠':'c','金':'j','银':'y',
    '铜':'t','铁':'t','钢':'g','铝':'l','锡':'x','铅':'q','汞':'g','水':'s','火':'h','土':'t',
    '木':'m','金':'j','石':'s','玉':'y','沙':'s','砂':'s','泥':'n','河':'h','湖':'h','海':'h',
    '洋':'y','江':'j','溪':'x','泉':'q','瀑':'p','沟':'g','谷':'g','山':'s','峰':'f','岭':'l',
    '崖':'y','岩':'y','洞':'d','窟':'k','林':'l','森':'s','树':'s','枝':'z','叶':'y','花':'h',
    '草':'c','茶':'c','菜':'c','稻':'d','麦':'m','米':'m','粮':'l','油':'y','盐':'y','糖':'t',
    '醋':'c','酒':'j','酱':'j','肉':'r','鱼':'y','鸡':'j','鸭':'y','鹅':'e','牛':'n','羊':'y',
    '猪':'z','马':'m','兔':'t','猫':'m','狗':'g','熊':'x','虎':'h','狮':'s','猴':'h','象':'x',
    '鸟':'n','虫':'c','蛇':'s','龙':'l','龟':'g','贝':'b','虫':'c','蚊':'w','蝇':'y','鼠':'s',
    '牛':'n','羊':'y','马':'m','鹿':'l','角':'j','毛':'m','羽':'y','皮':'p','毛':'m','骨':'g',
    '眼':'y','耳':'e','口':'k','鼻':'b','舌':'s','牙':'y','发':'f','头':'t','脸':'l','手':'s',
    '脚':'j','身':'s','体':'t','力':'l','心':'x','血':'x','肉':'r','皮':'p','骨':'g','筋':'j',
    '气':'q','火':'h','水':'s','风':'f','雨':'y','云':'y','雪':'x','雾':'w','露':'l','霜':'s',
    '雷':'l','电':'d','虹':'h','霞':'x','日':'r','月':'y','星':'x','天':'t','地':'d','空':'k',
    '光':'g','影':'y','声':'s','音':'y','响':'x','息':'x','味':'w','香':'x','臭':'c','腥':'x',
    '名':'m','姓':'x','字':'z','号':'h','文':'w','武':'w','学':'x','教':'j','师':'s','生':'s',
    '友':'y','敌':'d','王':'w','皇':'h','帝':'d','臣':'c','民':'m','官':'g','吏':'l','军':'j',
    '兵':'b','将':'j','帅':'s','相':'x','侯':'h','伯':'b','公':'g','子':'z','男':'n','女':'n',
    '父':'f','母':'m','兄':'x','弟':'d','姐':'j','妹':'m','爷':'y','奶':'n','叔':'s','姑':'g',
    '舅':'j','姨':'y','嫂':'s','甥':'s','侄':'z','孙':'s','祖':'z','曾':'z','玄':'x','亲':'q',
    '店':'d','铺':'p','摊':'t','街':'j','巷':'x','路':'l','道':'d','桥':'q','门':'m','窗':'c',
    '墙':'q','屋':'w','房':'f','厅':'t','堂':'t','楼':'l','阁':'g','馆':'g','院':'y','殿':'d',
    '庙':'m','寺':'s','观':'g','庵':'a','亭':'t','台':'t','坛':'t','棚':'p','帐':'z','伞':'s',
    '布':'b','帛':'b','丝':'s','绸':'c','缎':'d','锦':'j','绣':'x','鞋':'x','袜':'w','帽':'m',
    '衫':'s','裤':'k','裙':'q','袍':'p','袄':'a','鞋':'x','靴':'x','鞋':'x','饰':'s','妆':'z',
    '粉':'f','红':'h','绿':'l','蓝':'l','紫':'z','黄':'h','白':'b','黑':'h','灰':'h','青':'q',
    '包':'b','袋':'d','箱':'x','柜':'g','橱':'c','桌':'z','椅':'y','床':'c','榻':'t','垫':'d',
    '被':'b','褥':'r','枕':'z','席':'x','毯':'t','帐':'z','帘':'l','幔':'m','帷':'w','床':'c',
    '碗':'w','盘':'p','碟':'d','筷':'k','勺':'s','锅':'g','盆':'p','缸':'g','罐':'g','瓶':'p',
    '杯':'b','壶':'h','桶':'t','提':'t','篮':'l','筐':'k','篓':'l','笼':'l','盒':'h','匣':'x',
    '刀':'d','枪':'q','剑':'j','戟':'j','斧':'f','锤':'c','棒':'b','棍':'g','绳':'s','索':'s',
    '锁':'s','钥':'y','匙':'s','针':'z','线':'x','绳':'s','网':'w','钩':'g','钉':'d','镊':'n',
    '琴':'q','瑟':'s','箫':'x','笛':'d','鼓':'g','锣':'l','钹':'b','钟':'z','磬':'q','板':'b',
    '书':'s','画':'h','字':'z','笔':'b','墨':'m','纸':'z','砚':'y','尺':'c','卷':'j','轴':'z',
    '刻':'k','印':'y','泥':'n','金':'j','玉':'y','石':'s','珠':'z','宝':'b','贝':'b','币':'b',
    '钱':'q','银':'y','金':'j','铜':'t','铁':'t','锡':'x','铅':'q','分':'f','角':'j','圆':'y',
    '元':'y','角':'j','分':'f','厘':'l','毫':'h','丝':'s','忽':'h','微':'w','纳':'n','米':'m',
    '厘':'l','毫':'h','分':'f','寸':'c','尺':'c','丈':'z','里':'l','步':'b','里':'l','顷':'q',
    '亩':'m','公':'g','平':'p','方':'f','立':'l','方':'f','升':'s','斗':'d','石':'s','斛':'h',
    '合':'h','勺':'s','撮':'c','两':'l','斤':'j','克':'k','吨':'d','担':'d','秤':'c','砣':'t',
    '钟':'z','表':'b','时':'s','刻':'k','分':'f','秒':'m','年':'n','月':'y','日':'r','夜':'y',
    '春':'c','夏':'x','秋':'q','冬':'d','季':'j','旬':'x','周':'z','期':'q','代':'d','世':'s',
    '古':'g','今':'j','昔':'x','昨':'z','今':'j','明':'m','后':'h','先':'x','早':'z','晚':'w',
    '正':'z','负':'f','阴':'y','阳':'y','乾':'q','坤':'k','震':'z','巽':'x','坎':'k','离':'l',
    '艮':'g','兑':'d','风':'f','雷':'l','水':'s','火':'h','山':'s','泽':'z','天':'t','地':'d',
    '人':'r','民':'m','群':'q','众':'z','类':'l','种':'z','样':'y','模':'m','式':'s','型':'x',
    '品':'p','质':'z','料':'l','材':'c','性':'x','状':'z','形':'x','貌':'m','态':'t','姿':'z',
    '美':'m','善':'s','好':'h','佳':'j','优':'y','良':'l','精':'j','细':'x','粗':'c','大':'d',
    '小':'x','短':'d','长':'c','远':'y','近':'j','快':'k','慢':'m','早':'z','晚':'w','深':'s',
    '浅':'q','明':'m','暗':'a','真':'z','假':'j','是':'s','非':'f','对':'d','错':'c','成':'c',
    '败':'b','胜':'s','负':'f','得':'d','失':'s','取':'q','舍':'s','进':'j','退':'t','来':'l',
    '去':'q','上':'s','下':'x','起':'q','落':'l','升':'s','降':'j','开':'k','关':'g','合':'h',
    '分':'f','聚':'j','散':'s','集':'j','合':'h','独':'d','偶':'o','单':'d','双':'s','副':'f',
    '主':'z','从':'c','正':'z','副':'f','公':'g','私':'s','内':'n','外':'w','前':'q','后':'h',
    '左':'z','右':'y','东':'d','西':'x','南':'n','北':'b','中':'z','间':'j','旁':'p','邻':'l',
    '顶':'d','底':'d','上':'s','下':'x','头':'t','尾':'w','先':'x','后':'h','始':'s','终':'z',
    '末':'m','初':'c','首':'s','尾':'w','根':'g','梢':'s','端':'d','末':'m','全':'q','半':'b',
    '多':'d','少':'s','有':'y','无':'w','空':'k','满':'m','穷':'q','富':'f','贵':'g','贱':'j',
    '贫':'p','富':'f','好':'h','坏':'h','善':'s','恶':'e','美':'m','丑':'c','真':'z','假':'j',
    '易':'y','难':'n','稳':'w','险':'x','安':'a','危':'w','静':'j','动':'d','快':'k','慢':'m',
    '活':'h','死':'s','生':'s','灭':'m','兴':'x','亡':'w','存':'c','在':'z','有':'y','无':'w',
    '可':'k','不':'b','能':'n','未':'w','已':'y','将':'j','要':'y','该':'g','应':'y','需':'x',
    '得':'d','会':'h','愿':'y','敢':'g','欲':'y','想':'x','念':'n','记':'j','知':'z','觉':'j',
    '懂':'d','识':'s','看':'k','见':'j','听':'t','闻':'w','嗅':'x','尝':'c','感':'g','触':'c',
    '走':'z','跑':'p','跳':'t','飞':'f','游':'y','泳':'y','爬':'p','行':'x','立':'l','坐':'z',
    '睡':'s','醒':'x','卧':'w','躺':'t','靠':'k','伏':'f','仰':'y','俯':'f','侧':'c','回':'h',
    '转':'z','弯':'w','绕':'r','返':'f','归':'g','来':'l','去':'q','起':'q','落':'l','出':'c',
    '入':'r','进':'j','退':'t','登':'d','下':'x','上':'s','攀':'p','踩':'c','踏':'t','跨':'k',
    '坐':'z','站':'z','躺':'t','蹲':'d','跪':'g','趴':'p','倚':'y','靠':'k','枕':'z','压':'y',
    '拉':'l','推':'t','抬':'t','举':'j','提':'t','拿':'n','取':'q','带':'d','牵':'q','拖':'t',
    '抓':'z','握':'w','捏':'n','掐':'q','抠':'k','掏':'t','摸':'m','抚':'f','拍':'p','打':'d',
    '敲':'q','击':'j','撞':'z','砸':'z','摔':'s','扔':'r','丢':'d','抛':'p','投':'t','射':'s',
    '砍':'k','劈':'p','割':'g','切':'q','剪':'j','撕':'s','扯':'c','拉':'l','断':'d','裂':'l',
    '接':'j','碰':'p','撞':'z','靠':'k','贴':'t','粘':'z','连':'l','续':'x','延':'y','伸':'s',
    '弯':'w','曲':'q','折':'z','绕':'r','卷':'j','缠':'c','绕':'r','交':'j','叉':'c','穿':'c',
    '流':'l','涌':'y','喷':'p','冒':'m','渗':'s','漏':'l','滴':'d','灌':'g','注':'z','倒':'d',
    '洒':'s','喷':'p','吹':'c','吸':'x','呼':'h','喘':'c','吐':'t','咽':'y','咬':'y','嚼':'j',
    '吃':'c','喝':'h','吞':'t','咽':'y','吐':'t','呕':'o','咳':'k','嗽':'s','笑':'x','哭':'k',
    '喊':'h','叫':'j','说':'s','讲':'j','述':'s','喊':'h','叫':'j','鸣':'m','啼':'t','啸':'x',
    '唱':'c','吟':'y','咏':'y','读':'d','诵':'s','念':'n','背':'b','默':'m','叹':'t','吼':'h',
    '哼':'h','唧':'j','叽':'j','叮':'d','咚':'d','吱':'z','嘤':'y','喵':'m','汪':'w','咩':'m',
    '哞':'m','喔':'w','嘎':'g','咕':'g','咯':'g','喳':'z','嘹':'l','哑':'y','响':'x','静':'j',
    '忙':'m','闲':'x','勤':'q','惰':'d','懒':'l','疲':'p','累':'l','倦':'j','乏':'f','困':'k',
    '醒':'x','睡':'s','梦':'m','幻':'h','想':'x','思':'s','考':'k','虑':'l','忆':'y','记':'j',
    '忘':'w','错':'c','对':'d','好':'h','坏':'h','爱':'a','恨':'h','喜':'x','怒':'n','哀':'a',
    '乐':'l','悲':'b','恐':'k','惧':'j','怕':'p','惊':'j','慌':'h','急':'j','稳':'w','静':'j',
    '焦':'j','躁':'z','烦':'f','闷':'m','快':'k','爽':'s','痛':'t','痒':'y','麻':'m','酸':'s',
    '甜':'t','苦':'k','辣':'l','咸':'x','香':'x','臭':'c','腥':'x','臊':'s','腻':'n','淡':'d',
    '浓':'n','薄':'b','厚':'h','轻':'q','重':'z','沉':'c','浮':'f','固':'g','液':'y','气':'q',
    '寒':'h','热':'r','温':'w','凉':'l','暖':'n','冷':'l','炎':'y','暑':'s','秋':'q','凉':'l',
    '酸':'s','碱':'j','盐':'y','糖':'t','醋':'c','酒':'j','茶':'c','烟':'y','油':'y','水':'s',
    '火':'h','风':'f','雨':'y','雪':'x','霜':'s','露':'l','雾':'w','雷':'l','电':'d','云':'y',
    '气':'q','味':'w','息':'x','息':'x','声':'s','音':'y','响':'x','鸣':'m','叫':'j','喊':'h',
    '美':'m','妙':'m','佳':'j','好':'h','优':'y','良':'l','精':'j','细':'x','巧':'q','奇':'q',
    '怪':'g','神':'s','秘':'m','幻':'h','虚':'x','实':'s','真':'z','假':'j','虚':'x','伪':'w',
    '正':'z','邪':'x','善':'s','恶':'e','仁':'r','义':'y','礼':'l','智':'z','信':'x','忠':'z',
    '孝':'x','友':'y','爱':'a','廉':'l','耻':'c','勇':'y','敢':'g','懦':'n','弱':'r','强':'q',
    '胜':'s','败':'b','功':'g','过':'g','罪':'z','罚':'f','赏':'s','誉':'y','荣':'r','辱':'r',
    '福':'f','祸':'h','吉':'j','凶':'x','幸':'x','厄':'e','安':'a','危':'w','全':'q','险':'x',
    '生':'s','死':'s','存':'c','亡':'w','活':'h','灭':'m','兴':'x','衰':'s','旺':'w','败':'b',
    '有':'y','无':'w','实':'s','虚':'x','真':'z','假':'j','厚':'h','薄':'b','多':'d','少':'s',
    '大':'d','小':'x','长':'c','短':'d','宽':'k','窄':'z','深':'s','浅':'q','重':'z','轻':'q',
    '明':'m','暗':'a','亮':'l','黑':'h','白':'b','红':'h','黄':'h','蓝':'l','绿':'l','紫':'z',
    '灰':'h','青':'q','棕':'z','粉':'f','橙':'c','翠':'c','艳':'y','淡':'d','浓':'n','素':'s',
    '鲜':'x','嫩':'n','老':'l','嫩':'n','生':'s','熟':'s','鲜':'x','陈':'c','新':'x','旧':'j',
    '干':'g','湿':'s','润':'r','燥':'z','滑':'h','涩':'s','腻':'n','清':'q','浊':'z','纯':'c',
    '浑':'h','杂':'z','全':'q','半':'b','整':'z','碎':'s','零':'l','散':'s','聚':'j','合':'h',
    '分':'f','离':'l','连':'l','断':'d','接':'j','续':'x','延':'y','伸':'s','缩':'s','短':'d',
    '宽':'k','窄':'z','高':'g','低':'d','升':'s','降':'j','涨':'z','落':'l','起':'q','伏':'f',
    '强':'q','弱':'r','勇':'y','怯':'q','猛':'m','柔':'r','硬':'y','软':'r','轻':'q','重':'z',
    '厚':'h','薄':'b','方':'f','圆':'y','三角':'s','菱':'l','尖':'j','钝':'d','锐':'r','平':'p',
    '斜':'x','弯':'w','直':'z','曲':'q','交':'j','叉':'c','错':'c','对':'d','配':'p','合':'h',
    '乱':'l','整':'z','齐':'q','零':'l','散':'s','集':'j','聚':'j','合':'h','独':'d','群':'q',
    '单':'d','双':'s','孤':'g','偶':'o','奇':'q','偶':'o','正':'z','反':'f','顺':'s','逆':'n',
    '前':'q','后':'h','左':'z','右':'y','上':'s','下':'x','内':'n','外':'w','东':'d','西':'x',
    '南':'n','北':'b','中':'z','间':'j','旁':'p','邻':'l','边':'b','角':'j','顶':'d','底':'d',
    '首':'s','尾':'w','根':'g','梢':'s','端':'d','末':'m','初':'c','终':'z','始':'s','末':'m',
    '生':'s','死':'s','开':'k','闭':'b','张':'z','合':'h','紧':'j','松':'s','密':'m','疏':'s',
    '急':'j','缓':'h','快':'k','慢':'m','早':'z','晚':'w','先':'x','后':'h','前':'q','后':'h',
    '旧':'j','新':'x','古':'g','今':'j','老':'l','少':'s','幼':'y','长':'c','青':'q','壮':'z',
    '大':'d','小':'x','多':'d','少':'s','全':'q','少':'s','满':'m','空':'k','余':'y','缺':'q',
    '有':'y','无':'w','剩':'s','缺':'q','缺':'q','剩':'s','盈':'y','亏':'k','赚':'z','赔':'p',
    '买':'m','卖':'m','换':'h','借':'j','还':'h','赊':'s','欠':'q','贷':'d','赠':'z','收':'s',
    '付':'f','支':'z','给':'g','受':'s','领':'l','取':'q','拿':'n','送':'s','投':'t','入':'r',
    '出':'c','进':'j','入':'r','发':'f','收':'s','报':'b','告':'g','传':'c','递':'d','呈':'c',
    '接':'j','收':'s','寄':'j','送':'s','投':'t','撒':'s','丢':'d','扔':'r','抛':'p','甩':'s',
    '拉':'l','推':'t','拖':'t','拽':'z','扯':'c','牵':'q','举':'j','抬':'t','提':'t','扛':'k',
    '抱':'b','搂':'l','扶':'f','挽':'w','搀':'c','拖':'t','拽':'z','拉':'l','推':'t','抵':'d',
    '挡':'d','遮':'z','盖':'g','掩':'y','藏':'c','埋':'m','堆':'d','填':'t','塞':'s','堵':'d',
    '封':'f','闭':'b','锁':'s','闩':'s','关':'g','合':'h','盖':'g','蒙':'m','罩':'z','包':'b',
    '卷':'j','折':'z','弯':'w','揉':'r','搓':'c','捻':'n','捻':'n','绞':'j','拧':'n','扭':'n',
    '绕':'r','缠':'c','卷':'j','盘':'p','圈':'q','围':'w','环':'h','套':'t','串':'c','穿':'c',
    '插':'c','嵌':'q','镶':'x','贴':'t','粘':'z','沾':'z','染':'r','涂':'t','抹':'m','画':'h',
    '描':'m','勾':'g','画':'h','绘':'h','写':'x','抄':'c','录':'l','记':'j','注':'z','释':'s',
    '解':'j','答':'d','辩':'b','说':'s','讲':'j','谈':'t','聊':'l','问':'w','答':'d','回':'h',
    '喊':'h','叫':'j','呼':'h','唤':'h','令':'l','召':'z','聚':'j','集':'j','团':'t','会':'h',
    '合':'h','并':'b','融':'r','混':'h','掺':'c','搅':'j','拌':'b','调':'t','匀':'y','配':'p',
    '比':'b','对':'d','较':'j','查':'c','核':'h','验':'y','审':'s','评':'p','估':'g','量':'l',
    '测':'c','试':'s','观':'g','察':'c','看':'k','望':'w','盯':'d','瞥':'p','扫':'s','瞪':'d',
    '瞧':'q','窥':'k','盯':'d','看':'k','看':'k','望':'w','眺':'t','瞻':'z','顾':'g','盼':'p',
    '问':'w','答':'d','询':'x','咨':'z','求':'q','要':'y','需':'x','请':'q','托':'t','央':'y',
    '让':'r','使':'s','令':'l','叫':'j','派':'p','差':'c','唤':'h','叫':'j','召':'z','聚':'j',
    '送':'s','寄':'j','投':'t','发':'f','递':'d','交':'j','呈':'c','献':'x','奉':'f','贡':'g',
    '给':'g','付':'f','支':'z','赠':'z','赏':'s','赐':'c','赏':'s','奖':'j','授':'s','授':'s',
    '受':'s','收':'s','领':'l','取':'q','拿':'n','得':'d','获':'h','赢':'y','中':'z','得':'d',
    '失':'s','丢':'d','遗':'y','忘':'w','漏':'l','错':'c','误':'w','差':'c','偏':'p','歪':'w',
    '倒':'d','反':'f','转':'z','弯':'w','绕':'r','回':'h','归':'g','返':'f','退':'t','逃':'t',
    '撤':'c','退':'t','回':'h','返':'f','归':'g','回':'h','还':'h','归':'g','回':'h','退':'t',
    '让':'r','减':'j','删':'s','除':'c','消':'x','耗':'h','废':'f','弃':'q','丢':'d','扔':'r',
    '选':'x','挑':'t','拣':'j','择':'z','取':'q','拿':'n','拎':'l','提':'t','背':'b','扛':'k',
    '抱':'b','搂':'l','挟':'j','夹':'j','卡':'q','压':'y','按':'a','挤':'j','捏':'n','掐':'q',
    '握':'w','抓':'z','攥':'z','扣':'k','抠':'k','掏':'t','摸':'m','掏':'t','挖':'w','掘':'j',
    '劈':'p','砍':'k','剁':'d','切':'q','剪':'j','割':'g','削':'x','刻':'k','雕':'d','琢':'z',
    '磨':'m','研':'y','碾':'n','捣':'d','捶':'c','敲':'q','击':'j','打':'d','砸':'z','撞':'z',
    '碰':'p','磕':'k','顶':'d','突':'t','冲':'c','撞':'z','撞':'z','冲':'c','冲':'c','撞':'z',
    '拉':'l','拽':'z','扯':'c','拖':'t','推':'t','搡':'s','挤':'j','压':'y','按':'a','压':'y',
    '踏':'t','踩':'c','踢':'t','蹬':'d','踹':'c','蹬':'d','跨':'k','迈':'m','踱':'d','踮':'d',
    '走':'z','跑':'p','奔':'b','逃':'t','追':'z','赶':'g','拦':'l','阻':'z','挡':'d','截':'j',
    '穿':'c','越':'y','跨':'k','绕':'r','过':'g','经':'j','历':'l','渡':'d','涉':'s','登':'d',
    '爬':'p','攀':'p','蹬':'d','踏':'t','踩':'c','跳':'t','跃':'y','蹦':'b','蹿':'c','飞':'f',
    '冲':'c','突':'t','闯':'c','撞':'z','碰':'p','触':'c','抵':'d','顶':'d','撞':'z','撞':'z',
    '迎':'y','接':'j','候':'h','等':'d','待':'d','盼':'p','望':'w','期':'q','盼':'p','待':'d',
    '停':'t','歇':'x','休':'x','息':'x','顿':'d','住':'z','驻':'z','落':'l','下':'x','伏':'f',
    '卧':'w','躺':'t','睡':'s','眠':'m','寐':'m','寝':'q','醒':'x','起':'q','回':'h','归':'g',
    '返':'f','来':'l','去':'q','出':'c','进':'j','入':'r','到':'d','达':'d','抵':'d','至':'z',
    '走':'z','跑':'p','行':'x','飞':'f','游':'y','驶':'s','驱':'q','驶':'s','航':'h','飞':'f',
    '荡':'d','漾':'y','飘':'p','漂':'p','浮':'f','沉':'c','没':'m','淹':'y','浸':'j','泡':'p',
    '淋':'l','浇':'j','洒':'s','喷':'p','冲':'c','洗':'x','涮':'s','漱':'s','刷':'s','擦':'c',
    '抹':'m','涂':'t','染':'r','浸':'j','渍':'z','泡':'p','渗':'s','漏':'l','滴':'d','溅':'j',
    '流':'l','涌':'y','喷':'p','冒':'m','溢':'y','洒':'s','漏':'l','渗':'s','漏':'l','滴':'d',
    '冲':'c','洗':'x','擦':'c','扫':'s','掸':'d','拂':'f','吹':'c','吸':'x','抽':'c','扇':'s',
    '吹':'c','呼':'h','喊':'h','叫':'j','吼':'h','啸':'x','鸣':'m','啼':'t','啾':'j','唤':'h',
    '唱':'c','吟':'y','咏':'y','诵':'s','读':'d','念':'n','背':'b','记':'j','默':'m','哼':'h',
    '叹':'t','叫':'j','喊':'h','吼':'h','呼':'h','唤':'h','叫':'j','喊':'h','叫':'j','叫':'j',
    '笑':'x','乐':'l','喜':'x','欢':'h','愉':'y','快':'k','兴':'x','奋':'f','怒':'n','恨':'h',
    '哀':'a','悲':'b','伤':'s','痛':'t','愁':'c','苦':'k','烦':'f','闷':'m','忧':'y','虑':'l',
    '惊':'j','恐':'k','惧':'j','怕':'p','慌':'h','忙':'m','急':'j','紧':'j','促':'c','仓':'c',
    '闲':'x','悠':'y','舒':'s','慢':'m','缓':'h','静':'j','安':'a','宁':'n','稳':'w','泰':'t',
    '累':'l','疲':'p','倦':'j','乏':'f','困':'k','乏':'f','劳':'l','忙':'m','繁':'f','杂':'z',
    '满':'m','足':'z','够':'g','余':'y','剩':'s','欠':'q','缺':'q','欠':'q','欠':'q','欠':'q',
    '赚':'z','赔':'p','盈':'y','亏':'k','赚':'z','亏':'k','赚':'z','亏':'k','赚':'z','亏':'k',
    '买':'m','卖':'m','换':'h','借':'j','还':'h','赊':'s','欠':'q','贷':'d','赠':'z','收':'s',
    '付':'f','支':'z','给':'g','受':'s','领':'l','取':'q','拿':'n','送':'s','投':'t','入':'r',
    '出':'c','进':'j','入':'r','发':'f','收':'s','报':'b','告':'g','传':'c','递':'d','呈':'c',
    '接':'j','收':'s','寄':'j','送':'s','投':'t','撒':'s','丢':'d','扔':'r','抛':'p','甩':'s',
    '拉':'l','推':'t','拖':'t','拽':'z','扯':'c','牵':'q','举':'j','抬':'t','提':'t','扛':'k',
    '抱':'b','搂':'l','扶':'f','挽':'w','搀':'c','拖':'t','拽':'z','拉':'l','推':'t','抵':'d',
    '挡':'d','遮':'z','盖':'g','掩':'y','藏':'c','埋':'m','堆':'d','填':'t','塞':'s','堵':'d',
    '封':'f','闭':'b','锁':'s','闩':'s','关':'g','合':'h','盖':'g','蒙':'m','罩':'z','包':'b',
    '卷':'j','折':'z','弯':'w','揉':'r','搓':'c','捻':'n','绞':'j','拧':'n','扭':'n','绕':'r',
    '缠':'c','卷':'j','盘':'p','圈':'q','围':'w','环':'h','套':'t','串':'c','穿':'c','插':'c',
    '嵌':'q','镶':'x','贴':'t','粘':'z','沾':'z','染':'r','涂':'t','抹':'m','画':'h','描':'m',
    '勾':'g','绘':'h','写':'x','抄':'c','录':'l','记':'j','注':'z','释':'s','解':'j','答':'d',
    '辩':'b','说':'s','讲':'j','谈':'t','聊':'l','问':'w','答':'d','回':'h','喊':'h','叫':'j',
    '呼':'h','唤':'h','令':'l','召':'z','聚':'j','集':'j','团':'t','会':'h','合':'h','并':'b',
    '融':'r','混':'h','掺':'c','搅':'j','拌':'b','调':'t','匀':'y','配':'p','比':'b','对':'d',
    '较':'j','查':'c','核':'h','验':'y','审':'s','评':'p','估':'g','量':'l','测':'c','试':'s',
    '观':'g','察':'c','看':'k','望':'w','盯':'d','瞥':'p','扫':'s','瞪':'d','瞧':'q','窥':'k',
    '问':'w','答':'d','询':'x','咨':'z','求':'q','要':'y','需':'x','请':'q','托':'t','央':'y',
    '让':'r','使':'s','令':'l','叫':'j','派':'p','差':'c','唤':'h','召':'z','聚':'j','送':'s',
    '寄':'j','投':'t','发':'f','递':'d','交':'j','呈':'c','献':'x','奉':'f','贡':'g','给':'g',
    '付':'f','支':'z','赠':'z','赏':'s','赐':'c','奖':'j','授':'s','受':'s','收':'s','领':'l',
    '取':'q','拿':'n','得':'d','获':'h','赢':'y','中':'z','失':'s','丢':'d','遗':'y','忘':'w',
    '漏':'l','错':'c','误':'w','差':'c','偏':'p','歪':'w','倒':'d','反':'f','转':'z','弯':'w',
    '绕':'r','回':'h','归':'g','返':'f','退':'t','逃':'t','撤':'c','回':'h','还':'h','归':'g',
    '回':'h','退':'t','让':'r','减':'j','删':'s','除':'c','消':'x','耗':'h','废':'f','弃':'q',
    '丢':'d','扔':'r','选':'x','挑':'t','拣':'j','择':'z','取':'q','拿':'n','拎':'l','提':'t',
    '背':'b','扛':'k','抱':'b','搂':'l','挟':'j','夹':'j','卡':'q','压':'y','按':'a','挤':'j',
    '捏':'n','掐':'q','握':'w','抓':'z','攥':'z','扣':'k','抠':'k','掏':'t','摸':'m','挖':'w',
    '掘':'j','劈':'p','砍':'k','剁':'d','切':'q','剪':'j','割':'g','削':'x','刻':'k','雕':'d',
    '琢':'z','磨':'m','研':'y','碾':'n','捣':'d','捶':'c','敲':'q','击':'j','打':'d','砸':'z',
    '撞':'z','碰':'p','磕':'k','顶':'d','突':'t','冲':'c','迎':'y','接':'j','候':'h','等':'d',
    '待':'d','盼':'p','望':'w','停':'t','歇':'x','休':'x','息':'x','顿':'d','住':'z','驻':'z',
    '落':'l','下':'x','伏':'f','卧':'w','躺':'t','睡':'s','眠':'m','寐':'m','寝':'q','醒':'x',
    '起':'q','回':'h','归':'g','返':'f','来':'l','去':'q','出':'c','进':'j','入':'r','到':'d',
    '达':'d','抵':'d','至':'z','走':'z','跑':'p','行':'x','飞':'f','游':'y','驶':'s','驱':'q',
    '航':'h','荡':'d','漾':'y','飘':'p','漂':'p','浮':'f','沉':'c','没':'m','淹':'y','浸':'j',
    '泡':'p','淋':'l','浇':'j','洒':'s','喷':'p','冲':'c','洗':'x','涮':'s','漱':'s','刷':'s',
    '擦':'c','抹':'m','涂':'t','染':'r','浸':'j','渍':'z','漏':'l','滴':'d','溅':'j','流':'l',
    '涌':'y','溢':'y','冒':'m','喷':'p','洒':'s','漏':'l','渗':'s','冲':'c','洗':'x','擦':'c',
    '扫':'s','掸':'d','拂':'f','吹':'c','吸':'x','抽':'c','扇':'s',
}


def _auto_pinyin(name):
    """简易拼音首字母生成，零依赖。"""
    if not name:
        return ""
    out = []
    for ch in str(name):
        code = ord(ch)
        if 0x0020 <= code <= 0x007e:
            # ASCII：字母小写后取首字母，数字原样，其他跳过
            if ch.isalpha():
                out.append(ch.lower())
            elif ch.isdigit():
                out.append(ch)
            continue
        p = _PINYIN_CHAR.get(ch)
        if p:
            out.append(p)
    return "".join(out)


def _auto_code(prefix="P"):
    """自编码生成：前缀 + 日期 YYYYMMDD + 4 位序号（使用当前毫秒，足够唯一）。"""
    import time
    import random
    now = time.strftime("%Y%m%d")
    tail = f"{random.randint(0, 9999):04d}"
    return f"{prefix}{now}{tail}"


def _compute_rates(cost, price):
    """计算毛利率、零售加价率（避免除零）。"""
    cost = float(cost or 0)
    price = float(price or 0)
    if price <= 0 or cost <= 0:
        return 0.0, 0.0
    # 毛利率 = (售价-进价)/售价 *100
    cost_rate = round((price - cost) / price * 100, 2)
    # 加价率 = (售价-进价)/进价 *100
    markup_rate = round((price - cost) / cost * 100, 2)
    return cost_rate, markup_rate


def _compute_markups(cost, prices_dict):
    """对 MEMBER1/2/3、WHOLESALE1/2/3、SHIP 计算加价率。"""
    out = {}
    cost = float(cost or 0)
    for level, price in prices_dict.items():
        try:
            p = float(price or 0)
        except (TypeError, ValueError):
            continue
        if cost > 0 and p > 0:
            out[f"{level}_markup_rate"] = round((p - cost) / cost * 100, 2)
        else:
            out[f"{level}_markup_rate"] = 0.0
    return out


def _fill_product_rates(payload):
    """在 create/update 时自动回填各加价率字段。优先读 payload 显式字段，其次读 prices 字典。"""
    retail = float(payload.get("retailPrice") or 0)
    cost = float(payload.get("costPrice") or 0)
    cr, rm = _compute_rates(cost, retail)
    payload["costRate"] = cr
    payload["retailMarkupRate"] = rm

    prices_dict = payload.get("prices") or {}
    p_member = prices_dict.get("member") or {}
    p_wholesale = prices_dict.get("wholesale") or {}

    level_prices = {}
    key_map = {
        "MEMBER1": "member1Price", "MEMBER2": "member2Price", "MEMBER3": "member3Price",
        "WHOLESALE1": "wholesale1Price", "WHOLESALE2": "wholesale2Price", "WHOLESALE3": "wholesale3Price",
        "SHIP": "shipPrice",
    }
    for level, pk in key_map.items():
        v = payload.get(pk)
        if v in (None, ""):
            # 从 prices 字典读取
            if level.startswith("MEMBER"):
                v = p_member.get(level)
            elif level.startswith("WHOLESALE"):
                v = p_wholesale.get(level)
            elif level == "SHIP":
                v = p_member.get("SHIP")
        if v not in (None, ""):
            level_prices[level] = v

    markups = _compute_markups(cost, level_prices)
    # _compute_markups 返回 {MEMBER1_markup_rate: x} — 转为 {member1_markup_rate: x}
    lc_markups = {}
    for k, v in markups.items():
        lc_markups[k.lower()] = v
    payload.update(lc_markups)
    return payload


class OptimisticLockError(Exception):
    """商品编辑乐观锁冲突。"""


def _num(value, label, default=0.0):
    if value is None or value == "":
        return float(default)
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label}必须为数字")
    if v < 0:
        raise ValueError(f"{label}不能小于 0")
    return v


def _flag(value, default=1):
    if value is None or value == "":
        return int(default)
    return 1 if int(value) else 0


def _text(payload, key, default=""):
    return str(payload.get(key, default) or "").strip()


def _product_category_ids(conn, category_id):
    if not category_id:
        return None
    rows = conn.execute("""WITH RECURSIVE sub(id) AS (
        SELECT id FROM sys_category WHERE id=?
        UNION ALL SELECT c.id FROM sys_category c JOIN sub s ON c.parent_id=s.id)
        SELECT id FROM sub""", (int(category_id),)).fetchall()
    return {r["id"] for r in rows}


def _check_product_name(conn, category_id, name, exclude_id=0):
    row = conn.execute("""SELECT 1 FROM biz_product WHERE deleted=0 AND category_id=?
        AND LOWER(TRIM(name))=LOWER(TRIM(?)) AND id<>?""",
                       (int(category_id or 0), name or "", int(exclude_id or 0))).fetchone()
    if row:
        raise ValueError("同分类下商品名称已存在")


def _check_barcode_unique(conn, barcode, exclude_product_id=0, exclude_scope=None, exclude_ref_id=0):
    barcode = (barcode or "").strip()
    if not barcode:
        return
    sql = "SELECT 1 FROM biz_product WHERE barcode=? AND deleted=0"
    args = [barcode]
    if exclude_product_id:
        sql += " AND id<>?"
        args.append(exclude_product_id)
    if conn.execute(sql, args).fetchone():
        raise ValueError(f"条码 {barcode} 已被使用")
    for table, col, scope in (("biz_product_barcode", "barcode", None),
                              ("biz_product_unit", "unit_barcode", "PACK"),
                              ("biz_product_spec", "spec_barcode", "SPEC")):
        sql = f"SELECT 1 FROM {table} WHERE {col}=?"
        args = [barcode]
        if exclude_product_id:
            sql += " AND product_id<>?"
            args.append(exclude_product_id)
        if exclude_scope == scope and exclude_ref_id:
            sql += " AND id<>?"
            args.append(exclude_ref_id)
        if conn.execute(sql, args).fetchone():
            raise ValueError(f"条码 {barcode} 已被使用")


def _empty_prices():
    out = {"member": {}, "wholesale": {}}
    for code, _name in PRODUCT_PRICE_LEVELS:
        if code.startswith("MEMBER"):
            out["member"][code] = 0.0
        else:
            out["wholesale"][code] = 0.0
    return out


def _norm_prices(prices):
    """兼容 v1.2 新格式 + v1.0 旧格式（单档 wholesale / LV1-4 member）。"""
    out = _empty_prices()
    if not isinstance(prices, dict):
        return out
    lower = {(str(k).lower()): v for k, v in prices.items()}

    member = lower.get("member") or {}
    if isinstance(member, dict):
        for code, value in member.items():
            if value is None or value == "":
                continue
            uc = str(code).upper()
            # 旧 LV1/LV2/LV3/LV4 兼容映射 → MEMBER1/2/3（LV4 丢弃或合并）
            legacy_map = {"LV1": "MEMBER1", "LV2": "MEMBER2", "LV3": "MEMBER3", "LV4": "MEMBER3"}
            uc = legacy_map.get(uc, uc)
            if uc.startswith("MEMBER"):
                out["member"][uc] = _num(value, "会员价")
            elif uc.startswith("WHOLESALE"):
                out["wholesale"][uc] = _num(value, "批发价")

    wholesale = lower.get("wholesale")
    if isinstance(wholesale, dict):
        for code, value in wholesale.items():
            if value is None or value == "":
                continue
            uc = str(code).upper()
            if uc.startswith("MEMBER"):
                out["member"][uc] = _num(value, "会员价")
            else:
                out["wholesale"][uc] = _num(value, "批发价")
    elif wholesale is not None and wholesale != "":
        # 旧格式：wholesale 是单值 → 存入 WHOLESALE1
        try:
            out["wholesale"]["WHOLESALE1"] = _num(wholesale, "批发价")
        except (ValueError, TypeError):
            pass

    ship = lower.get("ship")
    if ship is not None and ship != "":
        try:
            out["member"]["SHIP"] = _num(ship, "配送价")
        except (ValueError, TypeError):
            pass
    return out


def _save_prices(conn, product_id, scope, ref_id, prices):
    norm = _norm_prices(prices)
    conn.execute("DELETE FROM biz_product_price WHERE product_id=? AND scope=? AND ref_id=?",
                 (product_id, scope, int(ref_id or 0)))
    names = dict(PRODUCT_PRICE_LEVELS)
    for code, value in norm["member"].items():
        if code == "SHIP":
            conn.execute("""INSERT INTO biz_product_price(product_id,scope,ref_id,price_type,level_code,level_name,price)
                VALUES(?,?,?,'SHIP','',?,?)""",
                         (product_id, scope, int(ref_id or 0), "SHIP", _num(value, "配送价")))
        elif code.startswith("MEMBER"):
            conn.execute("""INSERT INTO biz_product_price(product_id,scope,ref_id,price_type,level_code,level_name,price)
                VALUES(?,?,?,'MEMBER',?,?,?)""",
                         (product_id, scope, int(ref_id or 0), code, names.get(code, code), _num(value, "会员价")))
    for code, value in norm["wholesale"].items():
        conn.execute("""INSERT INTO biz_product_price(product_id,scope,ref_id,price_type,level_code,level_name,price)
            VALUES(?,?,?,'WHOLESALE',?,?,?)""",
                     (product_id, scope, int(ref_id or 0), code, names.get(code, code), _num(value, "批发价")))


def _load_prices(conn, product_id):
    out = {"PRODUCT": _empty_prices(), "PACK": {}, "SPEC": {}}
    rows = conn.execute("""SELECT scope,ref_id,price_type,level_code,price FROM biz_product_price
        WHERE product_id=? ORDER BY id""", (product_id,))
    for r in rows:
        if r["scope"] == "PRODUCT":
            target = out["PRODUCT"]
        else:
            target = out.setdefault(r["scope"], {}).setdefault(int(r["ref_id"]), _empty_prices())
        pt = r["price_type"]
        lc = r["level_code"] or ""
        if pt == "MEMBER":
            target["member"][lc or "MEMBER1"] = r["price"]
        elif pt == "WHOLESALE":
            key = lc or "WHOLESALE1"
            target["wholesale"][key] = r["price"]
        elif pt == "SHIP":
            target.setdefault("member", {})["SHIP"] = r["price"]
    return out


def _product_stock(conn, product_id):
    row = conn.execute("SELECT COALESCE(SUM(qty),0) s FROM biz_inventory WHERE product_id=?",
                       (product_id,)).fetchone()
    return round(row["s"] or 0, 4)


# ===== 供应商 / 品牌基础资料 =====

def list_suppliers(tenant_no, keyword=""):
    conn = connect(tenant_db_path(tenant_no))
    try:
        kw = (keyword or "").strip()
        if kw:
            rows = conn.execute("""SELECT * FROM sys_supplier
                WHERE supplier_code LIKE ? OR supplier_name LIKE ? OR contact_name LIKE ?
                ORDER BY id DESC""", [f"%{kw}%"] * 3).fetchall()
        else:
            rows = conn.execute("SELECT * FROM sys_supplier ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def create_supplier(tenant_no, payload):
    conn = connect(tenant_db_path(tenant_no))
    try:
        code = _text(payload, "supplier_code")
        name = _text(payload, "supplier_name")
        if not code or not name:
            raise ValueError("供应商编码和名称必填")
        if conn.execute("SELECT 1 FROM sys_supplier WHERE supplier_code=?", (code,)).fetchone():
            raise ValueError(f"供应商编码 {code} 已存在")
        dm = _text(payload, "distribution_mode", "SELF") or "SELF"
        conn.execute("""INSERT INTO sys_supplier(supplier_code,supplier_name,contact_name,phone,address,distribution_mode,remark)
            VALUES(?,?,?,?,?,?,?)""",
                     (code, name, _text(payload, "contact_name"), _text(payload, "phone"),
                      _text(payload, "address"), dm, _text(payload, "remark")))
        conn.commit()
        return dict(conn.execute("SELECT * FROM sys_supplier WHERE id=last_insert_rowid()").fetchone())
    finally:
        conn.close()


def update_supplier(tenant_no, supplier_id, payload):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT * FROM sys_supplier WHERE id=?", (supplier_id,)).fetchone()
        if not row:
            raise ValueError("供应商不存在")
        name = _text(payload, "supplier_name")
        if not name:
            raise ValueError("供应商名称必填")
        code = _text(payload, "supplier_code", row["supplier_code"])
        exists = conn.execute("SELECT 1 FROM sys_supplier WHERE supplier_code=? AND id<>?", (code, supplier_id)).fetchone()
        if exists:
            raise ValueError(f"供应商编码 {code} 已存在")
        conn.execute("""UPDATE sys_supplier SET supplier_code=?,supplier_name=?,contact_name=?,phone=?,address=?,distribution_mode=?,remark=?
            WHERE id=?""",
                     (code, name, _text(payload, "contact_name"), _text(payload, "phone"),
                      _text(payload, "address"), _text(payload, "distribution_mode", row["distribution_mode"] or "SELF"),
                      _text(payload, "remark"), supplier_id))
        conn.commit()
        return dict(conn.execute("SELECT * FROM sys_supplier WHERE id=?", (supplier_id,)).fetchone())
    finally:
        conn.close()


def delete_supplier(tenant_no, supplier_id):
    conn = connect(tenant_db_path(tenant_no))
    try:
        if conn.execute("SELECT 1 FROM biz_product WHERE supplier_id=? LIMIT 1", (supplier_id,)).fetchone():
            raise ValueError("该供应商下仍有商品，无法删除")
        conn.execute("DELETE FROM sys_supplier WHERE id=?", (supplier_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def list_brands(tenant_no, keyword=""):
    conn = connect(tenant_db_path(tenant_no))
    try:
        kw = (keyword or "").strip()
        if kw:
            rows = conn.execute("""SELECT * FROM sys_brand
                WHERE brand_code LIKE ? OR brand_name LIKE ? ORDER BY id DESC""",
                                [f"%{kw}%"] * 2).fetchall()
        else:
            rows = conn.execute("SELECT * FROM sys_brand ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def create_brand(tenant_no, payload):
    conn = connect(tenant_db_path(tenant_no))
    try:
        code = _text(payload, "brand_code")
        name = _text(payload, "brand_name")
        if not code or not name:
            raise ValueError("品牌编码和名称必填")
        if conn.execute("SELECT 1 FROM sys_brand WHERE brand_code=?", (code,)).fetchone():
            raise ValueError(f"品牌编码 {code} 已存在")
        conn.execute("INSERT INTO sys_brand(brand_code,brand_name,remark) VALUES(?,?,?)",
                     (code, name, _text(payload, "remark")))
        conn.commit()
        return dict(conn.execute("SELECT * FROM sys_brand WHERE id=last_insert_rowid()").fetchone())
    finally:
        conn.close()


def update_brand(tenant_no, brand_id, payload):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT * FROM sys_brand WHERE id=?", (brand_id,)).fetchone()
        if not row:
            raise ValueError("品牌不存在")
        name = _text(payload, "brand_name")
        if not name:
            raise ValueError("品牌名称必填")
        code = _text(payload, "brand_code", row["brand_code"])
        if conn.execute("SELECT 1 FROM sys_brand WHERE brand_code=? AND id<>?", (code, brand_id)).fetchone():
            raise ValueError(f"品牌编码 {code} 已存在")
        conn.execute("UPDATE sys_brand SET brand_code=?,brand_name=?,remark=? WHERE id=?",
                     (code, name, _text(payload, "remark"), brand_id))
        conn.commit()
        return dict(conn.execute("SELECT * FROM sys_brand WHERE id=?", (brand_id,)).fetchone())
    finally:
        conn.close()


def delete_brand(tenant_no, brand_id):
    conn = connect(tenant_db_path(tenant_no))
    try:
        if conn.execute("SELECT 1 FROM biz_product WHERE brand_id=? LIMIT 1", (brand_id,)).fetchone():
            raise ValueError("该品牌下仍有商品，无法删除")
        conn.execute("DELETE FROM sys_brand WHERE id=?", (brand_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def clone_product(tenant_no, product_id, username=""):
    """复制商品：主表 code= 'C_'+原code，自编码/拼音码重生成，审核状态重置。"""
    src = get_product(tenant_no, product_id)
    payload = {
        "code": f"C_{src['code']}",
        "name": f"{src['name']}（副本）",
        "categoryId": src["categoryId"],
        "barcode": src.get("barcode", ""),
        "unit": src["unit"],
        "specText": src.get("specText", ""),
        "retailPrice": src.get("retailPrice", 0),
        "costPrice": src.get("costPrice", 0),
        "status": 1,
        "isFreePrice": src.get("isFreePrice", 1),
        # v1.2 新字段
        "productType": src.get("productType", "NORMAL"),
        "pricingMode": src.get("pricingMode", "NORMAL"),
        "supplierId": src.get("supplierId", 0),
        "brandId": src.get("brandId", 0),
        "distributionMode": src.get("distributionMode", "SELF"),
        "origin": src.get("origin", ""),
        "purchaseUnit": src.get("purchaseUnit", ""),
        "wholesaleUnit": src.get("wholesaleUnit", ""),
        "shipUnit": src.get("shipUnit", ""),
        "minPrice": src.get("minPrice", 0),
        "shipPrice": src.get("shipPrice", 0),
        # 价格
        "prices": src.get("prices", {"member": {}, "wholesale": {}}),
        "barcodes": src.get("barcodes", []),
        "units": src.get("units", []),
        "specs": src.get("specs", []),
        "images": src.get("images", []),
        # 其它参数
        "initStock": 0,  # 期初库存清零
        "pointsMode": src.get("pointsMode", "AMOUNT"),
        "pointsRate": src.get("pointsRate", 1),
        "pointsRemark": src.get("pointsRemark", ""),
        "logisticsMode": src.get("logisticsMode", "CENTRAL"),
        "storageMode": src.get("storageMode", "NORMAL"),
        "allowPromotion": src.get("allowPromotion", 1),
        "allowPriceChange": src.get("allowPriceChange", 1),
        "allowOrderDiscount": src.get("allowOrderDiscount", 1),
        "allowGift": src.get("allowGift", 1),
        "allowSale": src.get("allowSale", 1),
        "manageStock": src.get("manageStock", 1),
        "joinPoints": src.get("joinPoints", 1),
        "isFresh": src.get("isFresh", 1),
        "isWeighed": src.get("isWeighed", 1),
        "excludeCoupon": src.get("excludeCoupon", 1),
        "commissionMode": src.get("commissionMode", ""),
        "taxInRate": src.get("taxInRate", 0),
        "taxOutRate": src.get("taxOutRate", 0),
        "promoPrice": src.get("promoPrice", 0),
        "promoCost": src.get("promoCost", 0),
        "promoStart": src.get("promoStart", ""),
        "promoEnd": src.get("promoEnd", ""),
        "promoJointRate": src.get("promoJointRate", 0),
        "joinSpecialDiscount": src.get("joinSpecialDiscount", 1),
        "stockMin": src.get("stockMin", 0),
        "stockMax": src.get("stockMax", 0),
        "weight": src.get("weight", 0),
        "tareWeight": src.get("tareWeight", 0),
        "packQty": src.get("packQty", 1),
        "shelfLifeValue": src.get("shelfLifeValue", 0),
        "shelfLifeUnit": src.get("shelfLifeUnit", "DAY"),
        "shelfNo": src.get("shelfNo", ""),
        "palletBase": src.get("palletBase", 0),
        "palletLayer": src.get("palletLayer", 0),
        "palletQty": src.get("palletQty", 0),
        "wholesaleMinQty": src.get("wholesaleMinQty", 0),
        "description": src.get("description", ""),
        "source": f"复制自商品#{product_id}",
    }
    # 确保条码不重复
    for bc in payload["barcodes"]:
        bc["barcode"] = ""  # 清空辅助条码，避免重名
    payload["barcodes"] = []  # 直接清空辅助条码表，等前端重新填
    return create_product(tenant_no, payload, username=username)


def batch_update_products(tenant_no, payload, username=""):
    """批量修改商品字段。payload: {ids:[1,2,3], fields:{status:1, supplierId:5, ...}}。"""
    ids = payload.get("ids") or payload.get("productIds") or []
    fields = payload.get("fields") or payload.get("updates") or {}
    if not ids:
        raise ValueError("未指定商品 ID 列表")
    if not fields:
        raise ValueError("未指定修改字段")
    allowed = {"status", "supplier_id", "brand_id", "distribution_mode", "unit", "product_type",
              "pricing_mode", "logistics_mode", "storage_mode"}
    sets = []
    values = []
    for k, v in fields.items():
        # camelCase → snake_case
        snk = {"supplierId": "supplier_id", "brandId": "brand_id",
               "distributionMode": "distribution_mode", "productType": "product_type",
               "pricingMode": "pricing_mode", "logisticsMode": "logistics_mode",
               "storageMode": "storage_mode"}.get(k, k)
        if snk not in allowed:
            continue
        sets.append(f"{snk}=?")
        values.append(v)
    if not sets:
        raise ValueError("无可修改字段")
    conn = connect(tenant_db_path(tenant_no))
    updated = 0
    failed = []
    try:
        for pid in ids:
            try:
                pid_i = int(pid)
            except (TypeError, ValueError):
                failed.append({"id": pid, "error": "ID 不合法"})
                continue
            row = conn.execute("SELECT id FROM biz_product WHERE id=? AND deleted=0", (pid_i,)).fetchone()
            if not row:
                failed.append({"id": pid_i, "error": "商品不存在"})
                continue
            conn.execute(f"UPDATE biz_product SET {','.join(sets)}, updated_at=?, updater=? WHERE id=?",
                         [*values, fmt(now_cn()), username or "系统", pid_i])
            updated += 1
        conn.commit()
        return {"updated": updated, "failed": failed}
    finally:
        conn.close()


def list_products(tenant_no, keyword="", category_id=0, status=None, audit_status=None,
                  page=1, page_size=20, sort="created_at", order="desc",
                  supplier_id=None, brand_id=None, product_type=None, pricing_mode=None,
                  logistics_mode=None, ids_text=None, create_by=None):
    conn = connect(tenant_db_path(tenant_no))
    try:
        where = ["p.deleted=0"]
        args = []
        kw = (keyword or "").strip()
        if kw:
            where.append("(p.code LIKE ? OR p.name LIKE ? OR p.barcode LIKE ? OR p.pinyin_code LIKE ?)")
            args.extend([f"%{kw}%"] * 4)
        ids = _product_category_ids(conn, category_id)
        if ids:
            placeholders = ",".join("?" * len(ids))
            where.append(f"p.category_id IN ({placeholders})")
            args.extend(sorted(ids))
        if status not in (None, "", "all"):
            where.append("p.status=?")
            args.append(int(status))
        if audit_status not in (None, "", "all"):
            where.append("p.audit_status=?")
            args.append(int(audit_status))
        if supplier_id not in (None, "", "all"):
            where.append("p.supplier_id=?")
            args.append(int(supplier_id))
        if brand_id not in (None, "", "all"):
            where.append("p.brand_id=?")
            args.append(int(brand_id))
        if product_type not in (None, "", "all"):
            where.append("p.product_type=?")
            args.append(str(product_type).upper())
        if pricing_mode not in (None, "", "all"):
            where.append("p.pricing_mode=?")
            args.append(str(pricing_mode).upper())
        if logistics_mode not in (None, "", "all"):
            where.append("p.logistics_mode=?")
            args.append(str(logistics_mode).upper())
        ids_text = (ids_text or "").strip()
        if ids_text:
            try:
                id_list = [int(x.strip()) for x in re.split(r"[\s,，]+", ids_text) if x.strip()]
                if id_list:
                    ph = ",".join("?" * len(id_list))
                    where.append(f"p.id IN ({ph})")
                    args.extend(id_list)
            except ValueError:
                pass
        if create_by:
            where.append("p.creator LIKE ?")
            args.append(f"%{create_by}%")
        where_sql = " AND ".join(where)
        total = conn.execute(f"SELECT COUNT(*) c FROM biz_product p WHERE {where_sql}", args).fetchone()["c"]
        sort_col = {"code": "p.code", "name": "p.name", "retail_price": "p.price",
                    "cost": "p.cost", "created_at": "p.created_at", "status": "p.status",
                    "retailPrice": "p.price", "costPrice": "p.cost", "pinyinCode": "p.pinyin_code"}.get(sort, "p.created_at")
        order_sql = "ASC" if str(order).lower() == "asc" else "DESC"
        try:
            page = max(int(page or 1), 1)
        except (TypeError, ValueError):
            page = 1
        try:
            page_size = max(int(page_size or 20), 1)
        except (TypeError, ValueError):
            page_size = 20
        rows = conn.execute(f"""SELECT p.id,p.code,p.name,p.category,p.category_id,p.status,p.audit_status,
                p.price,p.cost,p.barcode,p.unit,p.created_at,p.updated_at,
                p.pinyin_code,p.auto_code,p.product_type,p.pricing_mode,p.supplier_id,p.brand_id,
                p.distribution_mode,p.cost_rate,p.retail_markup_rate,p.ship_price,p.min_price,
                p.purchase_unit,p.wholesale_unit,p.ship_unit,p.origin,p.spec_text,
                p.creator,
                COALESCE(c.category_name,'') AS category_name,
                COALESCE(s.supplier_name,'') AS supplier_name,
                COALESCE(b.brand_name,'') AS brand_name,
                COALESCE(inv.stock,0) AS stock
            FROM biz_product p
            LEFT JOIN sys_category c ON c.id=p.category_id
            LEFT JOIN sys_supplier s ON s.id=p.supplier_id
            LEFT JOIN sys_brand b ON b.id=p.brand_id
            LEFT JOIN (SELECT product_id, SUM(qty) stock FROM biz_inventory GROUP BY product_id) inv
                ON inv.product_id=p.id
            WHERE {where_sql}
            ORDER BY {sort_col} {order_sql}, p.id {order_sql}
            LIMIT ? OFFSET ?""", [*args, page_size, (page - 1) * page_size]).fetchall()
        items = [{
            "id": r["id"], "code": r["code"], "name": r["name"],
            "barcode": r["barcode"], "pinyinCode": r["pinyin_code"], "autoCode": r["auto_code"],
            "categoryId": r["category_id"], "categoryName": r["category_name"] or r["category"],
            "supplierId": r["supplier_id"], "supplierName": r["supplier_name"],
            "brandId": r["brand_id"], "brandName": r["brand_name"],
            "productType": r["product_type"], "pricingMode": r["pricing_mode"],
            "distributionMode": r["distribution_mode"],
            "status": r["status"], "auditStatus": r["audit_status"],
            "retailPrice": r["price"], "costPrice": r["cost"],
            "costRate": r["cost_rate"], "retailMarkupRate": r["retail_markup_rate"],
            "shipPrice": r["ship_price"], "minPrice": r["min_price"],
            "unit": r["unit"], "purchaseUnit": r["purchase_unit"],
            "wholesaleUnit": r["wholesale_unit"], "shipUnit": r["ship_unit"],
            "origin": r["origin"], "specText": r["spec_text"],
            "stock": round(r["stock"] or 0, 4),
            "creator": r["creator"],
            "createdAt": r["created_at"], "updatedAt": r["updated_at"],
        } for r in rows]
        return {"items": items, "total": total, "page": page, "pageSize": page_size}
    finally:
        conn.close()


def get_product(tenant_no, product_id):
    conn = connect(tenant_db_path(tenant_no))
    try:
        r = conn.execute("""SELECT p.*, COALESCE(c.category_name,'') AS category_name,
                COALESCE(s.supplier_name,'') AS supplier_name,
                COALESCE(b.brand_name,'') AS brand_name
            FROM biz_product p
            LEFT JOIN sys_category c ON c.id=p.category_id
            LEFT JOIN sys_supplier s ON s.id=p.supplier_id
            LEFT JOIN sys_brand b ON b.id=p.brand_id
            WHERE p.id=?""", (product_id,)).fetchone()
        if not r or r["deleted"]:
            raise ValueError("商品不存在")
        out = dict(r)
        out["categoryName"] = r["category_name"] or r["category"]
        out["supplierName"] = r["supplier_name"]
        out["brandName"] = r["brand_name"]
        out.update({
            "categoryId": r["category_id"], "retailPrice": r["price"], "costPrice": r["cost"],
            "auditStatus": r["audit_status"], "auditRemark": r["audit_remark"],
            "auditBy": r["audit_by"], "auditAt": r["audit_at"],
            "initStock": r["init_stock"], "pointsMode": r["points_mode"], "pointsRate": r["points_rate"],
            "pointsRemark": r["points_remark"], "logisticsMode": r["logistics_mode"],
            "storageMode": r["storage_mode"], "specText": r["spec_text"],
            "allowPromotion": r["allow_promotion"], "allowPriceChange": r["allow_price_change"],
            "allowOrderDiscount": r["allow_order_discount"], "allowGift": r["allow_gift"],
            "allowSale": r["allow_sale"], "manageStock": r["manage_stock"], "joinPoints": r["join_points"],
            "isFresh": r["is_fresh"], "isFreePrice": r["is_free_price"], "isWeighed": r["is_weighed"],
            "excludeCoupon": r["exclude_coupon"], "commissionMode": r["commission_mode"],
            "taxInRate": r["tax_in_rate"], "taxOutRate": r["tax_out_rate"],
            "promoPrice": r["promo_price"], "promoCost": r["promo_cost"],
            "promoStart": r["promo_start"], "promoEnd": r["promo_end"],
            "promoJointRate": r["promo_joint_rate"], "joinSpecialDiscount": r["join_special_discount"],
            "stockMin": r["stock_min"], "stockMax": r["stock_max"],
            "weight": r["weight"], "tareWeight": r["tare_weight"], "packQty": r["pack_qty"],
            "shelfLifeValue": r["shelf_life_value"], "shelfLifeUnit": r["shelf_life_unit"],
            "shelfNo": r["shelf_no"], "palletBase": r["pallet_base"], "palletLayer": r["pallet_layer"],
            "palletQty": r["pallet_qty"], "wholesaleMinQty": r["wholesale_min_qty"],
            "createdAt": r["created_at"], "updatedAt": r["updated_at"],
            # v1.2 新字段 camelCase 别名
            "productType": r["product_type"], "pricingMode": r["pricing_mode"],
            "supplierId": r["supplier_id"], "brandId": r["brand_id"],
            "distributionMode": r["distribution_mode"],
            "pinyinCode": r["pinyin_code"], "autoCode": r["auto_code"],
            "origin": r["origin"],
            "purchaseUnit": r["purchase_unit"], "wholesaleUnit": r["wholesale_unit"], "shipUnit": r["ship_unit"],
            "minPrice": r["min_price"], "shipPrice": r["ship_price"],
            "costRate": r["cost_rate"], "retailMarkupRate": r["retail_markup_rate"],
            "member1MarkupRate": r["member1_markup_rate"],
            "member2MarkupRate": r["member2_markup_rate"],
            "member3MarkupRate": r["member3_markup_rate"],
            "wholesale1MarkupRate": r["wholesale1_markup_rate"],
            "wholesale2MarkupRate": r["wholesale2_markup_rate"],
            "wholesale3MarkupRate": r["wholesale3_markup_rate"],
            "shipMarkupRate": r["ship_markup_rate"],
            "stock": _product_stock(conn, product_id),
        })
        prices = _load_prices(conn, product_id)
        out["prices"] = prices["PRODUCT"]
        out["barcodes"] = [dict(x) for x in conn.execute(
            "SELECT id,barcode,remark FROM biz_product_barcode WHERE product_id=? ORDER BY id", (product_id,))]
        units = []
        for u in conn.execute("SELECT * FROM biz_product_unit WHERE product_id=? ORDER BY id", (product_id,)):
            units.append({"id": u["id"], "unitName": u["unit_name"], "unitBarcode": u["unit_barcode"],
                          "factor": u["factor"], "packName": u["pack_name"], "packCode": u["pack_code"],
                          "costPrice": u["cost_price"], "retailPrice": u["retail_price"],
                          "prices": prices["PACK"].get(u["id"], _empty_prices())})
        out["units"] = units
        specs = []
        for s in conn.execute("SELECT * FROM biz_product_spec WHERE product_id=? ORDER BY id", (product_id,)):
            specs.append({"id": s["id"], "specName": s["spec_name"], "specBarcode": s["spec_barcode"],
                          "specType": s["spec_type"], "retailPrice": s["retail_price"],
                          "stockRatio": s["stock_ratio"], "isDefault": s["is_default"],
                          "status": s["status"],
                          "prices": prices["SPEC"].get(s["id"], _empty_prices())})
        out["specs"] = specs
        out["images"] = [{"id": i["id"], "url": i["url"], "path": i["path"], "isMain": i["is_main"],
                          "source": i["source"], "sortNo": i["sort_no"], "createdAt": i["created_at"]}
                         for i in conn.execute(
                             "SELECT * FROM biz_product_image WHERE product_id=? ORDER BY sort_no,id", (product_id,))]
        return out
    finally:
        conn.close()


def _prepare_product(conn, payload, exclude_id=0):
    code = _text(payload, "code")
    name = _text(payload, "name")
    if not code:
        raise ValueError("商品编码不能为空")
    if not name:
        raise ValueError("商品名称不能为空")
    try:
        category_id = int(payload.get("categoryId") or 0)
    except (TypeError, ValueError):
        raise ValueError("商品分类不正确")
    if category_id <= 0:
        raise ValueError("请选择商品分类")
    cat = conn.execute("SELECT id,category_name FROM sys_category WHERE id=?", (category_id,)).fetchone()
    if not cat:
        raise ValueError("分类不存在")
    unit = _text(payload, "unit")
    if not unit:
        raise ValueError("基本单位不能为空")
    is_free = _flag(payload.get("isFreePrice"), 0)
    retail_raw = payload.get("retailPrice")
    if is_free:
        retail = _num(retail_raw, "零售价", 0) if retail_raw not in (None, "") else 0.0
    else:
        if retail_raw in (None, ""):
            raise ValueError("零售价不能为空")
        retail = _num(retail_raw, "零售价")
    cost = _num(payload.get("costPrice"), "进价")
    try:
        status = int(payload.get("status", 1))
    except (TypeError, ValueError):
        raise ValueError("商品状态不合法")
    if status not in (0, 1, 2, 3, 4):
        raise ValueError("商品状态不合法")
    sql = "SELECT 1 FROM biz_product WHERE code=? AND id<>?"
    if conn.execute(sql, (code, int(exclude_id or 0))).fetchone():
        raise ValueError(f"商品编码 {code} 已存在")
    _check_product_name(conn, category_id, name, exclude_id)
    main_barcode = _text(payload, "barcode")
    if main_barcode:
        _check_barcode_unique(conn, main_barcode, exclude_product_id=exclude_id)

    seen_barcodes = {main_barcode} if main_barcode else set()

    def add_barcode(value, label):
        if value in seen_barcodes:
            raise ValueError(f"条码 {value} 已被使用")
        seen_barcodes.add(value)
        _check_barcode_unique(conn, value, exclude_product_id=exclude_id)

    barcodes = []
    for item in payload.get("barcodes") or []:
        item = item or {}
        barcode = str(item.get("barcode") or "").strip()
        if not barcode:
            raise ValueError("辅助条码不能为空")
        add_barcode(barcode, "辅助条码")
        barcodes.append({"barcode": barcode, "remark": str(item.get("remark") or "").strip()})

    units = []
    unit_names = set()
    for item in payload.get("units") or []:
        item = item or {}
        unit_name = str(item.get("unitName") or "").strip()
        if not unit_name:
            raise ValueError("包装单位不能为空")
        if unit_name in unit_names:
            raise ValueError(f"包装单位 {unit_name} 重复")
        unit_names.add(unit_name)
        factor = _num(item.get("factor"), "包装数量", 1)
        if factor <= 0:
            raise ValueError("包装数量必须大于 0")
        unit_barcode = str(item.get("unitBarcode") or "").strip()
        if unit_barcode:
            add_barcode(unit_barcode, "包装条码")
        units.append({
            "unitName": unit_name, "unitBarcode": unit_barcode, "factor": factor,
            "packName": str(item.get("packName") or "").strip(),
            "packCode": str(item.get("packCode") or "").strip(),
            "costPrice": _num(item.get("costPrice"), "包装进价"),
            "retailPrice": _num(item.get("retailPrice"), "包装售价"),
            "prices": _norm_prices(item.get("prices")),
        })

    specs = []
    default_count = 0
    for item in payload.get("specs") or []:
        item = item or {}
        spec_name = str(item.get("specName") or "").strip()
        if not spec_name:
            raise ValueError("规格名称不能为空")
        ratio = _num(item.get("stockRatio"), "库存扣减比例", 100)
        if ratio > 100:
            raise ValueError("库存扣减比例需在 0-100 之间")
        is_default = _flag(item.get("isDefault"), 0)
        default_count += is_default
        spec_barcode = str(item.get("specBarcode") or "").strip()
        if spec_barcode:
            add_barcode(spec_barcode, "规格条码")
        specs.append({
            "specName": spec_name, "specBarcode": spec_barcode,
            "specType": str(item.get("specType") or "").strip(),
            "retailPrice": _num(item.get("retailPrice"), "规格零售价"),
            "stockRatio": ratio, "isDefault": is_default,
            "status": 1 if int(item.get("status", 1) or 0) == 1 else 0,
            "prices": _norm_prices(item.get("prices")),
        })
    if default_count > 1:
        raise ValueError("默认规格只能设置一条")

    images = []
    for item in payload.get("images") or []:
        images.append(item or {})
    if len(images) > 5:
        raise ValueError("单商品最多上传 5 张图片")
    if sum(1 for it in images if _flag(it.get("isMain"), 0)) > 1:
        raise ValueError("仅允许设置一张主图")

    tax_in = _num(payload.get("taxInRate"), "进项税率")
    tax_out = _num(payload.get("taxOutRate"), "销项税率")
    if tax_in > 100 or tax_out > 100:
        raise ValueError("税率不能超过 100")

    # v1.2 新字段：自动生成 pinyin/auto_code
    pinyin_code = _text(payload, "pinyinCode") or _auto_pinyin(name)
    auto_code = _text(payload, "autoCode") or _auto_code("P")
    product_type = _text(payload, "productType", "NORMAL") or "NORMAL"
    pricing_mode = _text(payload, "pricingMode", "NORMAL") or "NORMAL"

    # supplier_id → 自动回填 distribution_mode
    supplier_id = 0
    try:
        supplier_id = int(payload.get("supplierId") or 0)
    except (TypeError, ValueError):
        supplier_id = 0
    distribution_mode = _text(payload, "distributionMode")
    if supplier_id > 0 and not distribution_mode:
        sup_row = conn.execute("SELECT distribution_mode FROM sys_supplier WHERE id=?", (supplier_id,)).fetchone()
        if sup_row:
            distribution_mode = sup_row["distribution_mode"] or "SELF"
    distribution_mode = distribution_mode or "SELF"

    brand_id = 0
    try:
        brand_id = int(payload.get("brandId") or 0)
    except (TypeError, ValueError):
        brand_id = 0

    # 调用 _fill_product_rates 自动算加价率
    _fill_product_rates(payload)

    main = {
        "code": code, "name": name, "category": cat["category_name"],
        "price": retail, "cost": cost, "status": status,
        "category_id": category_id, "barcode": main_barcode,
        "brand": _text(payload, "brand"), "unit": unit, "spec_text": _text(payload, "specText"),
        # v1.2 新字段
        "product_type": product_type, "pricing_mode": pricing_mode,
        "supplier_id": supplier_id, "brand_id": brand_id,
        "distribution_mode": distribution_mode,
        "pinyin_code": pinyin_code, "auto_code": auto_code,
        "origin": _text(payload, "origin"),
        "purchase_unit": _text(payload, "purchaseUnit"),
        "wholesale_unit": _text(payload, "wholesaleUnit"),
        "ship_unit": _text(payload, "shipUnit"),
        "min_price": _num(payload.get("minPrice"), "最低售价"),
        "ship_price": _num(payload.get("shipPrice"), "配送价"),
        # 加价率（由 _fill_product_rates 自动算出，snake_case 键）
        "cost_rate": _num(payload.get("costRate", payload.get("cost_rate")), "毛利率"),
        "retail_markup_rate": _num(payload.get("retailMarkupRate", payload.get("retail_markup_rate")), "零售加价率"),
        "member1_markup_rate": _num(payload.get("member1MarkupRate", payload.get("member1_markup_rate")), "会员1加价率"),
        "member2_markup_rate": _num(payload.get("member2MarkupRate", payload.get("member2_markup_rate")), "会员2加价率"),
        "member3_markup_rate": _num(payload.get("member3MarkupRate", payload.get("member3_markup_rate")), "会员3加价率"),
        "wholesale1_markup_rate": _num(payload.get("wholesale1MarkupRate", payload.get("wholesale1_markup_rate")), "批发1加价率"),
        "wholesale2_markup_rate": _num(payload.get("wholesale2MarkupRate", payload.get("wholesale2_markup_rate")), "批发2加价率"),
        "wholesale3_markup_rate": _num(payload.get("wholesale3MarkupRate", payload.get("wholesale3_markup_rate")), "批发3加价率"),
        "ship_markup_rate": _num(payload.get("shipMarkupRate", payload.get("ship_markup_rate")), "配送加价率"),
        # 原有
        "init_stock": _num(payload.get("initStock"), "期初库存"),
        "points_mode": _text(payload, "pointsMode", "AMOUNT") or "AMOUNT",
        "points_rate": _num(payload.get("pointsRate"), "积分值", 1),
        "points_remark": _text(payload, "pointsRemark"),
        "logistics_mode": _text(payload, "logisticsMode", "CENTRAL") or "CENTRAL",
        "storage_mode": _text(payload, "storageMode", "NORMAL") or "NORMAL",
        "allow_promotion": _flag(payload.get("allowPromotion"), 1),
        "allow_price_change": _flag(payload.get("allowPriceChange"), 1),
        "allow_order_discount": _flag(payload.get("allowOrderDiscount"), 1),
        "allow_gift": _flag(payload.get("allowGift"), 1),
        "allow_sale": _flag(payload.get("allowSale"), 1),
        "manage_stock": _flag(payload.get("manageStock"), 1),
        "join_points": _flag(payload.get("joinPoints"), 1),
        "is_fresh": _flag(payload.get("isFresh"), 1),
        "is_free_price": _flag(payload.get("isFreePrice"), 1),
        "is_weighed": _flag(payload.get("isWeighed"), 1),
        "exclude_coupon": _flag(payload.get("excludeCoupon"), 1),
        "commission_mode": _text(payload, "commissionMode"),
        "tax_in_rate": tax_in, "tax_out_rate": tax_out,
        "promo_price": _num(payload.get("promoPrice"), "促销价"),
        "promo_cost": _num(payload.get("promoCost"), "促销进价"),
        "promo_start": _text(payload, "promoStart"), "promo_end": _text(payload, "promoEnd"),
        "promo_joint_rate": _num(payload.get("promoJointRate"), "促销联营扣率"),
        "join_special_discount": _flag(payload.get("joinSpecialDiscount"), 1),
        "stock_min": _num(payload.get("stockMin"), "库存下限"),
        "stock_max": _num(payload.get("stockMax"), "库存上限"),
        "weight": _num(payload.get("weight"), "重量"),
        "tare_weight": _num(payload.get("tareWeight"), "皮重"),
        "pack_qty": _num(payload.get("packQty"), "包装数量", 1),
        "shelf_life_value": int(_num(payload.get("shelfLifeValue"), "保质期")),
        "shelf_life_unit": _text(payload, "shelfLifeUnit", "DAY") or "DAY",
        "shelf_no": _text(payload, "shelfNo"),
        "pallet_base": _num(payload.get("palletBase"), "托盘底数"),
        "pallet_layer": _num(payload.get("palletLayer"), "托盘层数"),
        "pallet_qty": _num(payload.get("palletQty"), "托盘存数"),
        "wholesale_min_qty": _num(payload.get("wholesaleMinQty"), "批发起订量"),
        "description": _text(payload, "description"),
    }
    return {"main": main, "barcodes": barcodes, "units": units, "specs": specs, "images": images,
            "prices": _norm_prices(payload.get("prices"))}


def _write_product_children(conn, tenant_no, product_id, prepared):
    for item in prepared["barcodes"]:
        conn.execute("INSERT INTO biz_product_barcode(product_id,barcode,remark) VALUES(?,?,?)",
                     (product_id, item["barcode"], item["remark"]))
    for item in prepared["units"]:
        cur = conn.execute("""INSERT INTO biz_product_unit(product_id,unit_name,unit_barcode,factor,
            pack_name,pack_code,cost_price,retail_price) VALUES(?,?,?,?,?,?,?,?)""",
                           (product_id, item["unitName"], item["unitBarcode"], item["factor"],
                            item["packName"], item["packCode"], item["costPrice"], item["retailPrice"]))
        _save_prices(conn, product_id, "PACK", cur.lastrowid, item["prices"])
    for item in prepared["specs"]:
        cur = conn.execute("""INSERT INTO biz_product_spec(product_id,spec_name,spec_barcode,spec_type,
            retail_price,stock_ratio,is_default,status) VALUES(?,?,?,?,?,?,?,?)""",
                           (product_id, item["specName"], item["specBarcode"], item["specType"],
                            item["retailPrice"], item["stockRatio"], item["isDefault"], item["status"]))
        _save_prices(conn, product_id, "SPEC", cur.lastrowid, item["prices"])
    _save_prices(conn, product_id, "PRODUCT", 0, prepared["prices"])


def _write_image_file(tenant_no, product_id, filename, data_url):
    ext = Path(str(filename or "")).suffix.lower().lstrip(".")
    if ext not in ALLOWED_IMAGE_EXTS:
        raise ValueError("仅支持 jpg/jpeg/bmp/png 格式图片")
    raw = str(data_url or "")
    if raw.startswith("data:"):
        raw = raw.split(",", 1)[1] if "," in raw else ""
    try:
        content = base64.b64decode(raw, validate=True)
    except Exception:
        raise ValueError("图片数据不是合法的 base64")
    if not content:
        raise ValueError("图片内容为空")
    if len(content) > 2 * 1024 * 1024:
        raise ValueError("图片大小不能超过 2MB")
    folder = UPLOAD_ROOT / tenant_no / "products" / str(product_id)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"
    (folder / name).write_bytes(content)
    path = f"data/uploads/{tenant_no}/products/{product_id}/{name}"
    url = f"/api/files/products/{tenant_no}/{product_id}/{name}"
    return name, path, url


def _store_image(conn, tenant_no, product_id, item, sort_no):
    item = item or {}
    is_main = _flag(item.get("isMain"), 0)
    data = str(item.get("data") or "")
    url = str(item.get("url") or "")
    path = str(item.get("path") or "")
    source = str(item.get("source") or "LOCAL").upper()
    if data:
        _, path, url = _write_image_file(tenant_no, product_id, str(item.get("filename") or "image.png"), data)
        source = "LOCAL"
    if url and not url.startswith("/"):
        url = "/" + url
    if is_main:
        conn.execute("UPDATE biz_product_image SET is_main=0 WHERE product_id=?", (product_id,))
    cur = conn.execute("""INSERT INTO biz_product_image(product_id,url,path,is_main,source,sort_no,created_at)
        VALUES(?,?,?,?,?,?,?)""",
                       (product_id, url, path, is_main, source, int(sort_no or 0), fmt(now_cn())))
    return cur.lastrowid


def _delete_image_file(path):
    if not path:
        return
    target = (ROOT / path).resolve()
    try:
        if target.is_relative_to(UPLOAD_ROOT.resolve()) and target.is_file():
            target.unlink()
    except OSError:
        pass


def save_product_image(tenant_no, product_id, filename, data_url, is_main=False):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT id FROM biz_product WHERE id=? AND deleted=0", (product_id,)).fetchone()
        if not row:
            raise ValueError("商品不存在")
        count = conn.execute("SELECT COUNT(*) c FROM biz_product_image WHERE product_id=?",
                             (product_id,)).fetchone()["c"]
        if count >= 5:
            raise ValueError("单商品最多上传 5 张图片")
        image_id = _store_image(conn, tenant_no, product_id,
                                {"filename": filename, "data": data_url, "isMain": 1 if is_main else 0}, count)
        conn.commit()
        return dict(conn.execute("SELECT * FROM biz_product_image WHERE id=?", (image_id,)).fetchone())
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_product_image(tenant_no, product_id, image_id):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT * FROM biz_product_image WHERE id=? AND product_id=?",
                           (image_id, product_id)).fetchone()
        if not row:
            raise ValueError("图片不存在")
        conn.execute("DELETE FROM biz_product_image WHERE id=?", (image_id,))
        conn.commit()
        _delete_image_file(row["path"])
        return {"ok": True, "id": image_id}
    finally:
        conn.close()


def product_image_file(tenant_no, product_id, filename):
    name = Path(str(filename or "")).name
    if not name or name != str(filename) or ".." in name:
        raise ValueError("图片不存在")
    folder = (UPLOAD_ROOT / tenant_no / "products" / str(product_id)).resolve()
    target = (folder / name).resolve()
    if not target.is_relative_to(folder) or not target.is_file():
        raise ValueError("图片不存在")
    ext = target.suffix.lower().lstrip(".")
    content_type = IMAGE_MIME.get(ext, mimetypes.guess_type(target.name)[0] or "application/octet-stream")
    return target.read_bytes(), content_type


def create_product(tenant_no, payload, username="", audit_status=0, audit_by="", audit_at=""):
    conn = connect(tenant_db_path(tenant_no))
    try:
        prepared = _prepare_product(conn, payload, exclude_id=0)
        now = fmt(now_cn())
        values = dict(prepared["main"])
        values.update({
            "audit_status": audit_status, "audit_remark": "", "audit_by": audit_by, "audit_at": audit_at,
            "creator": username or "系统", "created_at": now,
            "updater": "", "updated_at": "",
            "source": _text(payload, "source", "手工新增") or "手工新增",
            "version": 1, "deleted": 0,
        })
        cols = ",".join(values.keys())
        placeholders = ",".join("?" * len(values))
        cur = conn.execute(f"INSERT INTO biz_product({cols}) VALUES({placeholders})", list(values.values()))
        product_id = cur.lastrowid
        _write_product_children(conn, tenant_no, product_id, prepared)
        for idx, item in enumerate(prepared["images"]):
            _store_image(conn, tenant_no, product_id, item, idx)
        conn.commit()
        return get_product(tenant_no, product_id)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_product(tenant_no, product_id, payload, username=""):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT * FROM biz_product WHERE id=?", (product_id,)).fetchone()
        if not row or row["deleted"]:
            raise ValueError("商品不存在")
        try:
            version = int(payload.get("version") or 0)
        except (TypeError, ValueError):
            version = 0
        if version != row["version"]:
            raise OptimisticLockError("商品已被他人修改，请刷新后重试")
        prepared = _prepare_product(conn, payload, exclude_id=product_id)
        now = fmt(now_cn())
        values = dict(prepared["main"])
        values.update({
            "audit_status": 0, "audit_remark": "", "audit_by": "", "audit_at": "",
            "version": version + 1, "updater": username or "系统", "updated_at": now,
        })
        sets = ",".join(f"{k}=?" for k in values.keys())
        conn.execute(f"UPDATE biz_product SET {sets} WHERE id=?", [*values.values(), product_id])
        conn.execute("DELETE FROM biz_product_barcode WHERE product_id=?", (product_id,))
        conn.execute("DELETE FROM biz_product_unit WHERE product_id=?", (product_id,))
        conn.execute("DELETE FROM biz_product_spec WHERE product_id=?", (product_id,))
        conn.execute("DELETE FROM biz_product_price WHERE product_id=?", (product_id,))
        _write_product_children(conn, tenant_no, product_id, prepared)
        if "images" in payload:
            keep = set()
            for idx, item in enumerate(prepared["images"]):
                item = item or {}
                try:
                    image_id = int(item.get("id") or 0)
                except (TypeError, ValueError):
                    image_id = 0
                exists = image_id and conn.execute(
                    "SELECT 1 FROM biz_product_image WHERE id=? AND product_id=?",
                    (image_id, product_id)).fetchone()
                if exists:
                    conn.execute("UPDATE biz_product_image SET is_main=?,sort_no=?,source=? WHERE id=?",
                                 (_flag(item.get("isMain"), 0), idx,
                                  str(item.get("source") or "LOCAL").upper(), image_id))
                    keep.add(image_id)
                elif item.get("data") or item.get("url") or item.get("path"):
                    keep.add(_store_image(conn, tenant_no, product_id, item, idx))
            for old in conn.execute("SELECT id,path FROM biz_product_image WHERE product_id=?",
                                    (product_id,)).fetchall():
                if old["id"] not in keep:
                    conn.execute("DELETE FROM biz_product_image WHERE id=?", (old["id"],))
                    _delete_image_file(old["path"])
        conn.commit()
        return get_product(tenant_no, product_id)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def audit_product(tenant_no, product_id, result, remark, username):
    if result not in ("pass", "reject"):
        raise ValueError("审核结果不合法")
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT id,deleted FROM biz_product WHERE id=?", (product_id,)).fetchone()
        if not row or row["deleted"]:
            raise ValueError("商品不存在")
        audit_status = 1 if result == "pass" else 2
        audit_remark = str(remark or "").strip() if result == "reject" else ""
        conn.execute("UPDATE biz_product SET audit_status=?,audit_remark=?,audit_by=?,audit_at=? WHERE id=?",
                     (audit_status, audit_remark, username or "系统", fmt(now_cn()), product_id))
        conn.commit()
        return dict(conn.execute("SELECT * FROM biz_product WHERE id=?", (product_id,)).fetchone())
    finally:
        conn.close()


def set_product_status(tenant_no, product_id, status):
    try:
        status = int(status)
    except (TypeError, ValueError):
        raise ValueError("状态值不合法")
    if status not in (0, 1, 2, 3, 4):
        raise ValueError("状态值不合法")
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT id,deleted FROM biz_product WHERE id=?", (product_id,)).fetchone()
        if not row or row["deleted"]:
            raise ValueError("商品不存在")
        conn.execute("UPDATE biz_product SET status=?,updated_at=? WHERE id=?",
                     (status, fmt(now_cn()), product_id))
        conn.commit()
        return {"ok": True, "id": product_id, "status": status}
    finally:
        conn.close()


def delete_product(tenant_no, product_id, username=""):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT id,deleted FROM biz_product WHERE id=?", (product_id,)).fetchone()
        if not row or row["deleted"]:
            raise ValueError("商品不存在")
        stock = conn.execute("SELECT COALESCE(SUM(qty),0) s FROM biz_inventory WHERE product_id=?",
                             (product_id,)).fetchone()["s"]
        if stock and stock > 0:
            raise ValueError("该商品仍有库存，无法删除")
        if conn.execute("SELECT 1 FROM biz_order_item WHERE product_id=? LIMIT 1", (product_id,)).fetchone():
            raise ValueError("该商品已被订单引用，无法删除")
        conn.execute("UPDATE biz_product SET deleted=1,updater=?,updated_at=? WHERE id=?",
                     (username or "系统", fmt(now_cn()), product_id))
        conn.commit()
        return True
    finally:
        conn.close()


def issue_product(tenant_no, product_id, store_ids, username=""):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT id,audit_status,deleted FROM biz_product WHERE id=?",
                           (product_id,)).fetchone()
        if not row or row["deleted"]:
            raise ValueError("商品不存在")
        if row["audit_status"] != 1:
            raise ValueError("仅审核通过的商品可下发门店")
        issued = 0
        now = fmt(now_cn())
        for store_id in store_ids or []:
            try:
                sid = int(store_id)
            except (TypeError, ValueError):
                continue
            cur = conn.execute("INSERT OR IGNORE INTO biz_product_store(product_id,store_id,created_at) VALUES(?,?,?)",
                               (product_id, sid, now))
            issued += cur.rowcount
        conn.commit()
        return {"issued": issued}
    finally:
        conn.close()


def import_products(tenant_no, text, username=""):
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        raise ValueError("导入内容为空")
    conn = connect(tenant_db_path(tenant_no))
    created = skipped = 0
    errors = []
    status_by_name = {v: k for k, v in PRODUCT_STATUS_LABEL.items()}
    try:
        category_map = {r["category_code"]: dict(r) for r in
                        conn.execute("SELECT id,category_code,category_name FROM sys_category")}
        now = fmt(now_cn())
        for idx, line in enumerate(lines, 1):
            if line.startswith("#"):
                continue
            parts = [p.strip() for p in re.split(r"[,，\t]", line)]
            if parts[0] in ("编码", "商品编码"):
                continue
            while len(parts) < 9:
                parts.append("")
            code, name, cat_code, barcode, unit = parts[0], parts[1], parts[2], parts[3], parts[4]
            if not code or not name:
                errors.append(f"第 {idx} 行：编码或名称为空")
                continue
            if conn.execute("SELECT 1 FROM biz_product WHERE code=?", (code,)).fetchone():
                skipped += 1
                continue
            cat = category_map.get(cat_code.upper()) if cat_code else None
            if not cat:
                errors.append(f"第 {idx} 行：分类编码 {cat_code} 不存在")
                continue
            try:
                _check_product_name(conn, cat["id"], name)
                if barcode:
                    _check_barcode_unique(conn, barcode)
                retail = _num(parts[5], "零售价")
                cost = _num(parts[6], "进价")
                init_stock = _num(parts[8], "期初库存")
            except ValueError as e:
                errors.append(f"第 {idx} 行：{e}")
                continue
            raw_status = parts[7]
            if raw_status in ("", None):
                status = 1
            elif raw_status in status_by_name:
                status = status_by_name[raw_status]
            else:
                try:
                    status = int(raw_status)
                except (TypeError, ValueError):
                    status = 1
                if status not in (0, 1, 2, 3, 4):
                    status = 1
            conn.execute("""INSERT INTO biz_product(code,name,category,price,cost,status,category_id,barcode,unit,
                init_stock,audit_status,source,creator,created_at,version,deleted)
                VALUES(?,?,?,?,?,?,?,?,?,?,0,'后台导入',?,?,1,0)""",
                         (code, name, cat["category_name"], retail, cost, status, cat["id"], barcode,
                          unit or "个", init_stock, username or "系统", now))
            created += 1
        conn.commit()
        return {"created": created, "skipped": skipped, "errors": errors}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def export_products(tenant_no, **filters):
    data = list_products(
        tenant_no,
        keyword=filters.get("keyword", ""),
        category_id=filters.get("category_id", 0) or 0,
        status=filters.get("status"),
        audit_status=filters.get("audit_status"),
        page=1, page_size=100000,
        sort=filters.get("sort", "created_at"), order=filters.get("order", "desc"),
    )
    conn = connect(tenant_db_path(tenant_no))
    try:
        cat_map = {r["id"]: r["category_code"] for r in conn.execute("SELECT id,category_code FROM sys_category")}
    finally:
        conn.close()
    headers = ["商品编码", "商品名称", "分类编码", "分类名称", "条码", "单位", "零售价", "进价",
               "状态", "审核状态", "库存", "创建时间"]
    rows = []
    for item in data["items"]:
        rows.append([
            item["code"], item["name"], cat_map.get(item["categoryId"], ""), item["categoryName"],
            item["barcode"], item["unit"], item["retailPrice"], item["costPrice"],
            PRODUCT_STATUS_LABEL.get(item["status"], ""), AUDIT_STATUS_LABEL.get(item["auditStatus"], ""),
            item["stock"], item["createdAt"],
        ])
    return {"headers": headers, "rows": rows}


# ===== 新品申请 =====
APPLY_STATUS_META = [
    {"v": "draft", "text": "待提交", "color": "#64748b"},
    {"v": "pending", "text": "待审核", "color": "#c2410c"},
    {"v": "approved", "text": "已审核", "color": "#15803d"},
    {"v": "rejected", "text": "已驳回", "color": "#be185d"},
]
APPLY_STATUS_LABEL = {m["v"]: m["text"] for m in APPLY_STATUS_META}
APPLY_LIST_COLUMNS = """id,apply_no,status,store_id,store_name,code,name,barcode,auto_code,pinyin_code,
    category_name,unit,spec_text,brand_name,supplier_name,cost_price,retail_price,member1_price,
    ship_price,wholesale1_price,source,applicant,apply_at,auditor,audit_at,product_id,created_at"""


def _gen_apply_no(conn):
    prefix = "AP" + now_cn().strftime("%Y%m%d")
    row = conn.execute("SELECT apply_no FROM biz_product_apply WHERE apply_no LIKE ? ORDER BY apply_no DESC LIMIT 1",
                       (prefix + "%",)).fetchone()
    seq = 1
    if row and row["apply_no"]:
        try:
            seq = int(str(row["apply_no"])[len(prefix):]) + 1
        except ValueError:
            seq = 1
    return f"{prefix}{seq:04d}"


def _write_apply_image_file(tenant_no, apply_id, filename, data_url):
    ext = Path(str(filename or "")).suffix.lower().lstrip(".")
    if ext not in ALLOWED_IMAGE_EXTS:
        raise ValueError("仅支持 jpg/jpeg/bmp/png 格式图片")
    raw = str(data_url or "")
    if raw.startswith("data:"):
        raw = raw.split(",", 1)[1] if "," in raw else ""
    try:
        content = base64.b64decode(raw, validate=True)
    except Exception:
        raise ValueError("图片数据不是合法的 base64")
    if not content:
        raise ValueError("图片内容为空")
    if len(content) > 2 * 1024 * 1024:
        raise ValueError("图片大小不能超过 2MB")
    folder = UPLOAD_ROOT / tenant_no / "applies" / str(apply_id)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"
    (folder / name).write_bytes(content)
    path = f"data/uploads/{tenant_no}/applies/{apply_id}/{name}"
    url = f"/api/files/applies/{tenant_no}/{apply_id}/{name}"
    return name, path, url


def _persist_apply_images(tenant_no, apply_id, images):
    out = []
    for idx, item in enumerate(images or []):
        item = item or {}
        data = str(item.get("data") or "")
        url = str(item.get("url") or "")
        path = str(item.get("path") or "")
        filename = str(item.get("filename") or "")
        if data:
            filename, path, url = _write_apply_image_file(tenant_no, apply_id, filename or "image.png", data)
        if not url and not path:
            continue
        if url and not url.startswith("/") and not url.startswith("http"):
            url = "/" + url
        out.append({
            "url": url, "path": path,
            "filename": filename or (path.split("/")[-1] if path else ""),
            "isMain": 1 if _flag(item.get("isMain"), 0) else 0,
            "source": str(item.get("source") or "LOCAL"),
            "sortOrder": idx,
        })
    if len(out) > 5:
        raise ValueError("单商品最多上传 5 张图片")
    if out and not any(i["isMain"] for i in out):
        out[0]["isMain"] = 1
    seen_main = False
    for im in out:
        if im["isMain"]:
            if seen_main:
                im["isMain"] = 0
            seen_main = True
    return out


def apply_image_file(tenant_no, apply_id, filename):
    name = Path(str(filename or "")).name
    if not name or name != str(filename) or ".." in name:
        raise ValueError("图片不存在")
    folder = (UPLOAD_ROOT / tenant_no / "applies" / str(apply_id)).resolve()
    target = (folder / name).resolve()
    if not target.is_relative_to(folder) or not target.is_file():
        raise ValueError("图片不存在")
    ext = target.suffix.lower().lstrip(".")
    content_type = IMAGE_MIME.get(ext, mimetypes.guess_type(target.name)[0] or "application/octet-stream")
    return target.read_bytes(), content_type


def _check_apply_barcode_unique(conn, barcode, exclude_apply_id=0):
    barcode = (barcode or "").strip()
    if not barcode:
        return True
    try:
        _check_barcode_unique(conn, barcode, exclude_product_id=0)
    except ValueError:
        return False
    row = conn.execute(
        "SELECT 1 FROM biz_product_apply WHERE deleted=0 AND status<>'rejected' AND id<>? AND barcode=? LIMIT 1",
        (exclude_apply_id, barcode)).fetchone()
    return not row


def _apply_form_to_row_values(conn, prepared, payload):
    main = prepared["main"]
    prices = prepared.get("prices") or {}
    member = prices.get("member") or {}
    wholesale = prices.get("wholesale") or {}
    supplier_name = ""
    if main.get("supplier_id"):
        row = conn.execute("SELECT supplier_name FROM sys_supplier WHERE id=?", (main["supplier_id"],)).fetchone()
        supplier_name = row["supplier_name"] if row else ""
    brand_name = ""
    if main.get("brand_id"):
        row = conn.execute("SELECT brand_name FROM sys_brand WHERE id=?", (main["brand_id"],)).fetchone()
        brand_name = row["brand_name"] if row else ""
    return {
        "code": main["code"], "name": main["name"], "barcode": main.get("barcode", ""),
        "auto_code": main.get("auto_code", ""), "pinyin_code": main.get("pinyin_code", ""),
        "category_id": main["category_id"], "category_name": main.get("category", ""),
        "product_type": main.get("product_type", "NORMAL"), "pricing_mode": main.get("pricing_mode", "NORMAL"),
        "unit": main.get("unit", ""), "spec_text": main.get("spec_text", ""),
        "brand_id": main.get("brand_id", 0), "brand_name": brand_name,
        "supplier_id": main.get("supplier_id", 0), "supplier_name": supplier_name,
        "distribution_mode": main.get("distribution_mode", "SELF"),
        "cost_price": main.get("cost", 0), "retail_price": main.get("price", 0),
        "min_price": main.get("min_price", 0), "ship_price": main.get("ship_price", 0),
        "member1_price": _num(member.get("MEMBER1", 0), "会员价1"),
        "member2_price": _num(member.get("MEMBER2", 0), "会员价2"),
        "member3_price": _num(member.get("MEMBER3", 0), "会员价3"),
        "wholesale1_price": _num(wholesale.get("WHOLESALE1", 0), "批发价1"),
        "wholesale2_price": _num(wholesale.get("WHOLESALE2", 0), "批发价2"),
        "wholesale3_price": _num(wholesale.get("WHOLESALE3", 0), "批发价3"),
        "product_status": main.get("status", 2), "source": _text(payload, "source", "手工新增") or "手工新增",
    }


def create_product_apply(tenant_no, payload, username, store_id=0, store_name="", submit=False):
    if not isinstance(payload, dict):
        raise ValueError("请求参数不合法")
    conn = connect(tenant_db_path(tenant_no))
    try:
        prepared = _prepare_product(conn, payload, 0)
        barcode = prepared["main"].get("barcode", "")
        if submit and not _check_apply_barcode_unique(conn, barcode, 0):
            raise ValueError("商品条码在正式档案或待审核申请中已存在，请修改后提交")
        ts = fmt(now_cn())
        vals = _apply_form_to_row_values(conn, prepared, payload)
        form = dict(payload)
        form["images"] = []
        cols = ["apply_no", "status", "store_id", "store_name", "code", "name", "barcode", "auto_code", "pinyin_code",
                "category_id", "category_name", "product_type", "pricing_mode", "unit", "spec_text", "brand_id", "brand_name",
                "supplier_id", "supplier_name", "distribution_mode", "cost_price", "retail_price", "min_price", "ship_price",
                "member1_price", "member2_price", "member3_price", "wholesale1_price", "wholesale2_price", "wholesale3_price",
                "product_status", "source", "reject_reason", "product_id", "applicant", "apply_at", "auditor", "audit_at",
                "form_data", "version", "deleted", "created_at", "updated_at"]
        row_values = (_gen_apply_no(conn), "pending" if submit else "draft", store_id, store_name,
                      vals["code"], vals["name"], vals["barcode"], vals["auto_code"], vals["pinyin_code"],
                      vals["category_id"], vals["category_name"], vals["product_type"], vals["pricing_mode"],
                      vals["unit"], vals["spec_text"], vals["brand_id"], vals["brand_name"],
                      vals["supplier_id"], vals["supplier_name"], vals["distribution_mode"],
                      vals["cost_price"], vals["retail_price"], vals["min_price"], vals["ship_price"],
                      vals["member1_price"], vals["member2_price"], vals["member3_price"],
                      vals["wholesale1_price"], vals["wholesale2_price"], vals["wholesale3_price"],
                      vals["product_status"], vals["source"], "", 0,
                      username, (ts if submit else ""), "", "", json.dumps(form, ensure_ascii=False), 1, 0, ts, ts)
        assert len(row_values) == len(cols), f"apply insert 列值不匹配 {len(cols)} vs {len(row_values)}"
        cur = conn.execute(f"INSERT INTO biz_product_apply ({','.join(cols)}) VALUES ({','.join(['?'] * len(cols))})",
                           row_values)
        apply_id = cur.lastrowid
        form["images"] = _persist_apply_images(tenant_no, apply_id, payload.get("images", []))
        conn.execute("UPDATE biz_product_apply SET form_data=? WHERE id=?",
                     (json.dumps(form, ensure_ascii=False), apply_id))
        conn.commit()
        log(tenant_no, 0, 0, username, "PRODUCT_APPLY_CREATED",
            f"新建新品申请 {vals['name']}（{'提交' if submit else '暂存'}）", "")
        return get_product_apply(tenant_no, apply_id)
    finally:
        conn.close()


def update_product_apply(tenant_no, apply_id, payload, username, submit=False):
    if not isinstance(payload, dict):
        raise ValueError("请求参数不合法")
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT * FROM biz_product_apply WHERE id=? AND deleted=0", (apply_id,)).fetchone()
        if not row:
            raise ValueError("申请记录不存在")
        if row["status"] not in ("draft", "rejected"):
            raise ValueError("当前状态不允许编辑")
        expect_version = int(payload.get("version") or 0)
        if expect_version and int(row["version"]) != expect_version:
            raise OptimisticLockError("申请已被他人修改，请刷新后重试")
        prepared = _prepare_product(conn, payload, 0)
        barcode = prepared["main"].get("barcode", "")
        if submit and not _check_apply_barcode_unique(conn, barcode, apply_id):
            raise ValueError("商品条码在正式档案或待审核申请中已存在，请修改后提交")
        vals = _apply_form_to_row_values(conn, prepared, payload)
        images = _persist_apply_images(tenant_no, apply_id, payload.get("images", []))
        form = dict(payload)
        form["images"] = images
        ts = fmt(now_cn())
        conn.execute(
            """UPDATE biz_product_apply SET
               code=?,name=?,barcode=?,auto_code=?,pinyin_code=?,category_id=?,category_name=?,
               product_type=?,pricing_mode=?,unit=?,spec_text=?,brand_id=?,brand_name=?,
               supplier_id=?,supplier_name=?,distribution_mode=?,cost_price=?,retail_price=?,min_price=?,ship_price=?,
               member1_price=?,member2_price=?,member3_price=?,wholesale1_price=?,wholesale2_price=?,wholesale3_price=?,
               product_status=?,source=?,form_data=?,version=version+1,updated_at=?,
               status=CASE WHEN ? THEN 'pending' ELSE status END,
               applicant=CASE WHEN ?='' THEN applicant ELSE ? END,
               apply_at=CASE WHEN ? THEN ? ELSE apply_at END,
               reject_reason=CASE WHEN ? THEN '' ELSE reject_reason END
               WHERE id=?""",
            (vals["code"], vals["name"], vals["barcode"], vals["auto_code"], vals["pinyin_code"],
             vals["category_id"], vals["category_name"], vals["product_type"], vals["pricing_mode"],
             vals["unit"], vals["spec_text"], vals["brand_id"], vals["brand_name"],
             vals["supplier_id"], vals["supplier_name"], vals["distribution_mode"],
             vals["cost_price"], vals["retail_price"], vals["min_price"], vals["ship_price"],
             vals["member1_price"], vals["member2_price"], vals["member3_price"],
             vals["wholesale1_price"], vals["wholesale2_price"], vals["wholesale3_price"],
             vals["product_status"], vals["source"], json.dumps(form, ensure_ascii=False), ts,
             1 if submit else 0, username, username, 1 if submit else 0, ts, 1 if submit else 0, apply_id))
        conn.commit()
        log(tenant_no, 0, 0, username, "PRODUCT_APPLY_UPDATED",
            f"编辑新品申请 #{apply_id}（{'提交' if submit else '保存'}）", "")
        return get_product_apply(tenant_no, apply_id)
    finally:
        conn.close()


def get_product_apply(tenant_no, apply_id):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT * FROM biz_product_apply WHERE id=? AND deleted=0", (apply_id,)).fetchone()
        if not row:
            raise ValueError("申请记录不存在")
        form = json.loads(row["form_data"] or "{}")
        form.update({
            "applyId": row["id"], "applyNo": row["apply_no"], "applyStatus": row["status"],
            "rejectReason": row["reject_reason"], "applicant": row["applicant"], "applyAt": row["apply_at"],
            "auditor": row["auditor"], "auditAt": row["audit_at"], "productId": row["product_id"],
            "storeId": row["store_id"], "storeName": row["store_name"],
            "createdAt": row["created_at"], "updatedAt": row["updated_at"], "version": row["version"],
        })
        form.setdefault("prices", _empty_prices())
        form.setdefault("barcodes", [])
        form.setdefault("units", [])
        form.setdefault("specs", [])
        form.setdefault("images", [])
        form.setdefault("extra", {})
        return form
    finally:
        conn.close()


def _apply_camel(row):
    return {
        "id": row["id"], "applyNo": row["apply_no"], "applyStatus": row["status"],
        "storeId": row["store_id"], "storeName": row["store_name"], "code": row["code"], "name": row["name"],
        "barcode": row["barcode"], "autoCode": row["auto_code"], "unit": row["unit"], "specText": row["spec_text"],
        "categoryName": row["category_name"], "brandName": row["brand_name"], "supplierName": row["supplier_name"],
        "costPrice": row["cost_price"], "retailPrice": row["retail_price"], "memberPrice": row["member1_price"],
        "shipPrice": row["ship_price"], "wholesalePrice": row["wholesale1_price"], "source": row["source"],
        "applicant": row["applicant"], "applyAt": row["apply_at"], "auditor": row["auditor"], "auditAt": row["audit_at"],
        "productId": row["product_id"], "createdAt": row["created_at"],
        "statusText": APPLY_STATUS_LABEL.get(row["status"], row["status"]),
        "statusColor": next((m["color"] for m in APPLY_STATUS_META if m["v"] == row["status"]), "#94a3b8"),
    }


def list_product_applies(tenant_no, keyword="", store_ids=None, status=None, start_time=None, end_time=None,
                         page=1, page_size=20, sort="apply_at", order="desc"):
    page = max(1, int(page or 1))
    page_size = max(1, min(200, int(page_size or 20)))
    sort_map = {"barcode": "barcode", "autoCode": "auto_code", "auto_code": "auto_code",
                "auditAt": "audit_at", "audit_at": "audit_at", "applyAt": "apply_at", "apply_at": "apply_at",
                "unit": "unit", "specText": "spec_text", "spec_text": "spec_text", "createdAt": "created_at",
                "created_at": "created_at"}
    col = sort_map.get(sort, "apply_at")
    order = "ASC" if str(order).lower() == "asc" else "DESC"
    where = ["deleted=0"]
    args = []
    if store_ids:
        where.append(f"store_id IN ({','.join('?' * len(store_ids))})")
        args.extend(store_ids)
    elif store_ids is not None:
        where.append("0")
    keyword = (keyword or "").strip()
    if keyword:
        where.append("(barcode LIKE ? OR name LIKE ? OR pinyin_code LIKE ? OR auto_code LIKE ? OR code LIKE ?)")
        args.extend([f"%{keyword}%"] * 5)
    if status:
        where.append("status=?")
        args.append(status)
    if start_time:
        where.append("COALESCE(NULLIF(apply_at,''),created_at)>=?")
        args.append(start_time)
    if end_time:
        where.append("COALESCE(NULLIF(apply_at,''),created_at)<=?")
        args.append(end_time + " 23:59:59" if len(str(end_time)) <= 10 else end_time)
    conn = connect(tenant_db_path(tenant_no))
    try:
        total = conn.execute(f"SELECT COUNT(*) c FROM biz_product_apply WHERE {' AND '.join(where)}", args).fetchone()["c"]
        rows = conn.execute(
            f"SELECT {APPLY_LIST_COLUMNS} FROM biz_product_apply WHERE {' AND '.join(where)} "
            f"ORDER BY {col} {order}, id DESC LIMIT ? OFFSET ?",
            args + [page_size, (page - 1) * page_size]).fetchall()
        return {"items": [_apply_camel(r) for r in rows], "total": total, "page": page, "pageSize": page_size}
    finally:
        conn.close()


def submit_product_applies(tenant_no, ids, username):
    ids = [int(i) for i in (ids or []) if i]
    if not ids:
        raise ValueError("请选择要提交的数据")
    conn = connect(tenant_db_path(tenant_no))
    try:
        updated, failed = 0, []
        for aid in ids:
            row = conn.execute("SELECT id,name,status,barcode FROM biz_product_apply WHERE id=? AND deleted=0",
                               (aid,)).fetchone()
            if not row:
                failed.append({"id": aid, "error": "记录不存在"})
                continue
            if row["status"] not in ("draft", "rejected"):
                failed.append({"id": aid, "error": f"{row['name']} 当前状态不允许提交"})
                continue
            if not _check_apply_barcode_unique(conn, row["barcode"], aid):
                failed.append({"id": aid, "error": f"{row['name']} 条码已存在，无法提交"})
                continue
            ts = fmt(now_cn())
            conn.execute("UPDATE biz_product_apply SET status='pending',applicant=?,apply_at=?,updated_at=? WHERE id=?",
                         (username, ts, ts, aid))
            updated += 1
        conn.commit()
        if updated:
            log(tenant_no, 0, 0, username, "PRODUCT_APPLY_SUBMIT", f"提交 {updated} 条新品申请", "")
        return {"updated": updated, "failed": failed}
    finally:
        conn.close()


def audit_product_applies(tenant_no, ids, username):
    ids = [int(i) for i in (ids or []) if i]
    if not ids:
        raise ValueError("请选择要审核的数据")
    conn = connect(tenant_db_path(tenant_no))
    approved, failed, product_ids = 0, [], []
    try:
        for aid in ids:
            row = conn.execute("SELECT id,name,status,form_data FROM biz_product_apply WHERE id=? AND deleted=0",
                               (aid,)).fetchone()
            if not row:
                failed.append({"id": aid, "error": "记录不存在"})
                continue
            if row["status"] != "pending":
                failed.append({"id": aid, "error": f"{row['name']} 非待审核状态"})
                continue
            try:
                form = json.loads(row["form_data"] or "{}")
                form["status"] = 1
                form["audit_status"] = 1
                form["source"] = "新品申请"
                ts = fmt(now_cn())
                product = create_product(tenant_no, form, username, audit_status=1, audit_by=username, audit_at=ts)
                pid = product["id"]
                product_ids.append(pid)
                conn.execute("UPDATE biz_product_apply SET status='approved',product_id=?,auditor=?,audit_at=?,updated_at=? WHERE id=?",
                             (pid, username, ts, ts, aid))
                conn.commit()
                approved += 1
            except Exception as e:
                conn.rollback()
                failed.append({"id": aid, "error": str(e)})
        if approved:
            log(tenant_no, 0, 0, username, "PRODUCT_APPLY_AUDIT",
                f"审核通过 {approved} 条，生成商品 {product_ids}", "")
        return {"approved": approved, "failed": failed, "productIds": product_ids}
    finally:
        conn.close()


def reject_product_applies(tenant_no, ids, reason, username):
    reason = (reason or "").strip()
    if not reason:
        raise ValueError("请填写驳回原因")
    ids = [int(i) for i in (ids or []) if i]
    if not ids:
        raise ValueError("请选择要驳回的数据")
    conn = connect(tenant_db_path(tenant_no))
    try:
        updated, failed = 0, []
        ts = fmt(now_cn())
        for aid in ids:
            row = conn.execute("SELECT id,name,status FROM biz_product_apply WHERE id=? AND deleted=0", (aid,)).fetchone()
            if not row:
                failed.append({"id": aid, "error": "记录不存在"})
                continue
            if row["status"] != "pending":
                failed.append({"id": aid, "error": f"{row['name']} 非待审核状态"})
                continue
            conn.execute("UPDATE biz_product_apply SET status='rejected',reject_reason=?,auditor=?,audit_at=?,updated_at=? WHERE id=?",
                         (reason, username, ts, ts, aid))
            updated += 1
        conn.commit()
        if updated:
            log(tenant_no, 0, 0, username, "PRODUCT_APPLY_REJECT", f"驳回 {updated} 条新品申请", "")
        return {"updated": updated, "failed": failed}
    finally:
        conn.close()


def delete_product_apply(tenant_no, apply_id, username):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT id,name,status FROM biz_product_apply WHERE id=? AND deleted=0", (apply_id,)).fetchone()
        if not row:
            raise ValueError("申请记录不存在")
        if row["status"] not in ("draft", "rejected"):
            raise ValueError("已提交或已审核的申请不可删除")
        conn.execute("UPDATE biz_product_apply SET deleted=1,updated_at=? WHERE id=?", (fmt(now_cn()), apply_id))
        conn.commit()
        log(tenant_no, 0, 0, username, "PRODUCT_APPLY_DELETED", f"删除新品申请 #{apply_id} {row['name']}", "")
        return {"ok": True}
    finally:
        conn.close()


def clone_product_apply(tenant_no, apply_id, username, store_id=0, store_name=""):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT form_data FROM biz_product_apply WHERE id=? AND deleted=0", (apply_id,)).fetchone()
        if not row:
            raise ValueError("申请记录不存在")
        form = json.loads(row["form_data"] or "{}")
        form["name"] = f"{form.get('name') or ''}（副本）"
        form["barcode"] = ""
        form["autoCode"] = ""
        form["code"] = _auto_code("P")
        form["barcodes"] = []
    finally:
        conn.close()
    return create_product_apply(tenant_no, form, username, store_id, store_name, submit=False)


def check_apply_barcode(tenant_no, barcode, exclude_apply_id=0):
    conn = connect(tenant_db_path(tenant_no))
    try:
        unique = _check_apply_barcode_unique(conn, barcode, exclude_apply_id)
        return {"barcode": barcode, "duplicate": not unique}
    finally:
        conn.close()


def export_product_applies(tenant_no, **filters):
    data = list_product_applies(
        tenant_no, keyword=filters.get("keyword", ""), store_ids=filters.get("store_ids"),
        status=filters.get("status"), start_time=filters.get("start_time"), end_time=filters.get("end_time"),
        page=1, page_size=100000, sort=filters.get("sort", "apply_at"), order=filters.get("order", "desc"))
    headers = ["申请单号", "申请机构", "条码", "自编码", "商品名称", "申请状态", "单位", "规格",
               "商品类别", "供应商", "进价", "零售价", "会员价", "配送价", "批发价",
               "申请人", "申请时间", "审核人", "审核时间", "申请来源"]
    rows = []
    for item in data["items"]:
        rows.append([item["applyNo"], item["storeName"], item["barcode"], item["autoCode"], item["name"],
                     item["statusText"], item["unit"], item["specText"], item["categoryName"], item["supplierName"],
                     item["costPrice"], item["retailPrice"], item["memberPrice"], item["shipPrice"], item["wholesalePrice"],
                     item["applicant"], item["applyAt"], item["auditor"], item["auditAt"], item["source"]])
    return {"headers": headers, "rows": rows}


GROUP_NAME_MAX = 50
GROUP_REMARK_MAX = 200


def _group_count_sql():
    return """(SELECT COUNT(*) FROM biz_product_group_item gi
               JOIN biz_product p ON p.id=gi.product_id AND p.deleted=0
               WHERE gi.group_id=g.id AND gi.deleted=0)"""


def _group_camel(row, count=0):
    return {
        "id": row["id"], "name": row["group_name"], "remark": row["remark"] or "",
        "productCount": int(count or 0),
        "creator": row["creator"] or "", "createdAt": row["created_at"] or "",
        "updatedAt": row["updated_at"] or "",
    }


def _check_group_name(conn, name, exclude_id=0):
    row = conn.execute("SELECT id FROM biz_product_group WHERE deleted=0 AND group_name=? AND id<>?",
                       (name, int(exclude_id or 0))).fetchone()
    if row:
        raise ValueError("模板名称已存在，请更换")


def list_product_groups(tenant_no, keyword="", page=1, page_size=10):
    conn = connect(tenant_db_path(tenant_no))
    try:
        where = ["g.deleted=0"]
        args = []
        kw = (keyword or "").strip()
        if kw:
            where.append("g.group_name LIKE ?")
            args.append(f"%{kw}%")
        where_sql = " AND ".join(where)
        total = conn.execute(f"SELECT COUNT(*) c FROM biz_product_group g WHERE {where_sql}", args).fetchone()["c"]
        page = max(int(page or 1), 1)
        page_size = max(int(page_size or 10), 1)
        rows = conn.execute(f"""SELECT g.*, {_group_count_sql()} AS product_count
            FROM biz_product_group g WHERE {where_sql}
            ORDER BY g.id DESC LIMIT ? OFFSET ?""", [*args, page_size, (page - 1) * page_size]).fetchall()
        items = [_group_camel(r, r["product_count"]) for r in rows]
        return {"items": items, "total": total, "page": page, "pageSize": page_size}
    finally:
        conn.close()


def get_product_group(tenant_no, group_id):
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute(f"""SELECT g.*, {_group_count_sql()} AS product_count
            FROM biz_product_group g WHERE g.id=? AND g.deleted=0""", (int(group_id),)).fetchone()
        if not row:
            raise ValueError("模板不存在或已删除")
        return _group_camel(row, row["product_count"])
    finally:
        conn.close()


def _validate_group_payload(name, remark):
    name = (name or "").strip()
    remark = (remark or "").strip()
    if not name:
        raise ValueError("请填写模板名称")
    if len(name) > GROUP_NAME_MAX:
        raise ValueError(f"模板名称不能超过 {GROUP_NAME_MAX} 个字符")
    if len(remark) > GROUP_REMARK_MAX:
        raise ValueError(f"备注不能超过 {GROUP_REMARK_MAX} 个字符")
    return name, remark


def create_product_group(tenant_no, name, remark, username):
    name, remark = _validate_group_payload(name, remark)
    conn = connect(tenant_db_path(tenant_no))
    try:
        _check_group_name(conn, name)
        ts = fmt(now_cn())
        cur = conn.execute("""INSERT INTO biz_product_group(group_name,remark,creator,created_at,updated_at)
            VALUES(?,?,?,?,?)""", (name, remark, username or "", ts, ts))
        conn.commit()
        return get_product_group(tenant_no, cur.lastrowid)
    finally:
        conn.close()


def update_product_group(tenant_no, group_id, name, remark, username):
    name, remark = _validate_group_payload(name, remark)
    conn = connect(tenant_db_path(tenant_no))
    try:
        row = conn.execute("SELECT id FROM biz_product_group WHERE id=? AND deleted=0",
                           (int(group_id),)).fetchone()
        if not row:
            raise ValueError("模板不存在或已删除")
        _check_group_name(conn, name, exclude_id=group_id)
        conn.execute("UPDATE biz_product_group SET group_name=?,remark=?,updated_at=? WHERE id=?",
                     (name, remark, fmt(now_cn()), int(group_id)))
        conn.commit()
        return get_product_group(tenant_no, group_id)
    finally:
        conn.close()


def delete_product_groups(tenant_no, ids, username=""):
    id_list = sorted({int(i) for i in (ids or []) if str(i).strip().isdigit()})
    if not id_list:
        raise ValueError("请选择要删除的模板")
    conn = connect(tenant_db_path(tenant_no))
    try:
        ph = ",".join("?" * len(id_list))
        ts = fmt(now_cn())
        cur = conn.execute(f"""UPDATE biz_product_group SET deleted=1,updated_at=?
            WHERE id IN ({ph}) AND deleted=0""", [ts, *id_list])
        conn.execute(f"""UPDATE biz_product_group_item SET deleted=1
            WHERE group_id IN ({ph}) AND deleted=0""", id_list)
        conn.commit()
        return {"deleted": cur.rowcount, "ids": id_list}
    finally:
        conn.close()


def list_group_products(tenant_no, group_id, keyword="", page=1, page_size=10):
    conn = connect(tenant_db_path(tenant_no))
    try:
        g = conn.execute("SELECT id FROM biz_product_group WHERE id=? AND deleted=0",
                         (int(group_id),)).fetchone()
        if not g:
            raise ValueError("模板不存在或已删除")
        where = ["gi.group_id=?", "gi.deleted=0", "p.deleted=0"]
        args = [int(group_id)]
        kw = (keyword or "").strip()
        if kw:
            where.append("(p.name LIKE ? OR p.barcode LIKE ? OR p.code LIKE ? OR p.pinyin_code LIKE ?)")
            args.extend([f"%{kw}%"] * 4)
        where_sql = " AND ".join(where)
        total = conn.execute(f"""SELECT COUNT(*) c FROM biz_product_group_item gi
            JOIN biz_product p ON p.id=gi.product_id WHERE {where_sql}""", args).fetchone()["c"]
        page = max(int(page or 1), 1)
        page_size = max(int(page_size or 10), 1)
        rows = conn.execute(f"""SELECT p.id,p.code,p.barcode,p.name,p.unit,p.spec_text,p.auto_code
            FROM biz_product_group_item gi JOIN biz_product p ON p.id=gi.product_id
            WHERE {where_sql} ORDER BY gi.sort_no ASC, gi.id ASC LIMIT ? OFFSET ?""",
                            [*args, page_size, (page - 1) * page_size]).fetchall()
        items = [{
            "id": r["id"], "code": r["code"], "barcode": r["barcode"] or "",
            "name": r["name"], "unit": r["unit"] or "", "specText": r["spec_text"] or "",
            "autoCode": r["auto_code"] or "",
        } for r in rows]
        return {"items": items, "total": total, "page": page, "pageSize": page_size}
    finally:
        conn.close()


def bind_group_products(tenant_no, group_id, product_ids, username=""):
    ids = []
    for i in product_ids or []:
        try:
            ids.append(int(i))
        except (TypeError, ValueError):
            continue
    ids = sorted(set(ids))
    if not ids:
        raise ValueError("请选择要绑定的商品")
    conn = connect(tenant_db_path(tenant_no))
    try:
        g = conn.execute("SELECT id FROM biz_product_group WHERE id=? AND deleted=0",
                         (int(group_id),)).fetchone()
        if not g:
            raise ValueError("模板不存在或已删除")
        ph = ",".join("?" * len(ids))
        valid = {r["id"] for r in conn.execute(
            f"SELECT id FROM biz_product WHERE id IN ({ph}) AND deleted=0", ids)}
        invalid = [i for i in ids if i not in valid]
        exist = {r["product_id"] for r in conn.execute(
            f"""SELECT product_id FROM biz_product_group_item
                WHERE group_id=? AND deleted=0 AND product_id IN ({ph})""", [int(group_id), *ids])}
        to_add = [i for i in ids if i in valid and i not in exist]
        ts = fmt(now_cn())
        base_sort = conn.execute("""SELECT COALESCE(MAX(sort_no),0) m FROM biz_product_group_item
            WHERE group_id=? AND deleted=0""", (int(group_id),)).fetchone()["m"]
        for offset, pid in enumerate(to_add, start=1):
            conn.execute("""INSERT INTO biz_product_group_item(group_id,product_id,sort_no,creator,created_at,deleted)
                VALUES(?,?,?,?,?,0)""", (int(group_id), pid, base_sort + offset, username or "", ts))
        conn.commit()
        group = get_product_group(tenant_no, group_id)
        return {"bound": len(to_add), "skipped": len(exist), "invalid": len(invalid),
                "productCount": group["productCount"]}
    finally:
        conn.close()


def unbind_group_products(tenant_no, group_id, product_ids):
    ids = []
    for i in product_ids or []:
        try:
            ids.append(int(i))
        except (TypeError, ValueError):
            continue
    ids = sorted(set(ids))
    if not ids:
        raise ValueError("请选择要解除绑定的商品")
    conn = connect(tenant_db_path(tenant_no))
    try:
        ph = ",".join("?" * len(ids))
        cur = conn.execute(f"""UPDATE biz_product_group_item SET deleted=1
            WHERE group_id=? AND deleted=0 AND product_id IN ({ph})""", [int(group_id), *ids])
        conn.commit()
        group = get_product_group(tenant_no, group_id)
        return {"removed": cur.rowcount, "productCount": group["productCount"]}
    finally:
        conn.close()


def import_group_products(tenant_no, group_id, barcodes, username=""):
    codes = []
    for b in barcodes or []:
        c = str(b or "").strip()
        if c:
            codes.append(c)
    if not codes:
        raise ValueError("导入文件没有可用的商品条码")
    conn = connect(tenant_db_path(tenant_no))
    try:
        g = conn.execute("SELECT id FROM biz_product_group WHERE id=? AND deleted=0",
                         (int(group_id),)).fetchone()
        if not g:
            raise ValueError("模板不存在或已删除")
        uniq = list(dict.fromkeys(codes))
        ph = ",".join("?" * len(uniq))
        found = {r["barcode"]: r["id"] for r in conn.execute(
            f"SELECT id,barcode FROM biz_product WHERE barcode IN ({ph}) AND deleted=0", uniq)}
        missing = [c for c in uniq if c not in found]
        found_ids = sorted(set(found.values()))
        exist = set()
        if found_ids:
            ph2 = ",".join("?" * len(found_ids))
            exist = {r["product_id"] for r in conn.execute(
                f"""SELECT product_id FROM biz_product_group_item
                    WHERE group_id=? AND deleted=0 AND product_id IN ({ph2})""", [int(group_id), *found_ids])}
        to_add = [i for i in found_ids if i not in exist]
        ts = fmt(now_cn())
        base_sort = conn.execute("""SELECT COALESCE(MAX(sort_no),0) m FROM biz_product_group_item
            WHERE group_id=? AND deleted=0""", (int(group_id),)).fetchone()["m"]
        for offset, pid in enumerate(to_add, start=1):
            conn.execute("""INSERT INTO biz_product_group_item(group_id,product_id,sort_no,creator,created_at,deleted)
                VALUES(?,?,?,?,?,0)""", (int(group_id), pid, base_sort + offset, username or "", ts))
        conn.commit()
        group = get_product_group(tenant_no, group_id)
        skipped = len(codes) - len(missing) - len(to_add)
        return {"bound": len(to_add), "skipped": max(skipped, 0),
                "missing": missing, "productCount": group["productCount"]}
    finally:
        conn.close()


def group_import_template_rows():
    return {"headers": ["商品条码", "商品名称（仅供核对，可留空）"],
            "rows": [["690133821142", "乌苏啤酒"]]}
