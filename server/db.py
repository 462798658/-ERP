"""数据层：平台库 + 每租户独立 SQLite（模拟独立 Schema）。"""
import json
import random
import re
import sqlite3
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
        _ensure_store_columns(conn)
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
    _ensure_store_columns(conn)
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
