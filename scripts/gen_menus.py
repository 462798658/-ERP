#!/usr/bin/env python3
"""从 docs/04-菜单权限清单.md 解析菜单与按钮权限，生成 server/menu_seed.json。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "04-菜单权限清单.md"
OUT = ROOT / "server" / "menu_seed.json"

ROLE_ORDER = ["PLATFORM_ADMIN", "HQ_OPERATOR", "STORE_MANAGER", "CASHIER"]


def access(cell: str):
    if "✅" in cell:
        return "write"
    if "👁" in cell:
        return "read"
    if "预留" in cell:
        return "read"
    return None


def split_row(line: str):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_sep(cells):
    return all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c)


def main():
    text = DOC.read_text(encoding="utf-8")
    section = None
    menus = []
    buttons = []
    groups = {}
    group_order = 0
    sort_in_group = {}

    for raw in text.splitlines():
        line = raw.strip()
        m = re.match(r"^##\s+(\d+)\.", line)
        if m:
            num = m.group(1)
            section = {"2": "hq", "3": "store", "5": "buttons", "6": "platform"}.get(num)
            continue
        if not line.startswith("|"):
            continue
        cells = split_row(line)
        if not cells or is_sep(cells):
            continue

        if section in ("hq", "store") and len(cells) == 8:
            group, name, code, route, p, h, s, c = cells
            mcode = re.search(r"`([^`]+)`", code)
            if not mcode:
                continue
            code = mcode.group(1)
            route = route.strip("`").strip()
            if section == "hq":
                role_access = {"HQ_OPERATOR": access(h)}
            else:
                role_access = {"STORE_MANAGER": access(s), "CASHIER": access(c)}
            role_access = {k: v for k, v in role_access.items() if v}
            if not role_access:
                continue
            client = "hq" if section == "hq" else "store"
            key = (client, group)
            if key not in groups:
                groups[key] = group_order
                group_order += 1
                sort_in_group[key] = 0
            sort_in_group[key] += 1
            menus.append({
                "client": client,
                "group": group,
                "group_sort": groups[key],
                "name": name,
                "code": code,
                "route": route,
                "sort": sort_in_group[key],
                "roles": role_access,
            })

        elif section == "platform" and len(cells) == 4:
            group, name, code, route = cells
            mcode = re.search(r"`([^`]+)`", code)
            if not mcode:
                continue
            code = mcode.group(1)
            route = route.strip("`").strip()
            key = ("platform", group)
            if key not in groups:
                groups[key] = group_order
                group_order += 1
                sort_in_group[key] = 0
            sort_in_group[key] += 1
            menus.append({
                "client": "platform",
                "group": group,
                "group_sort": groups[key],
                "name": name,
                "code": code,
                "route": route,
                "sort": sort_in_group[key],
                "roles": {"PLATFORM_ADMIN": "write"},
            })

        elif section == "buttons" and len(cells) == 6:
            name, code, p, h, s, c = cells
            mcode = re.search(r"`([^`]+)`", code)
            if not mcode:
                continue
            code = mcode.group(1)
            roles = {}
            if "✅" in p:
                roles["PLATFORM_ADMIN"] = True
            if "✅" in h:
                roles["HQ_OPERATOR"] = True
            if "✅" in s:
                roles["STORE_MANAGER"] = True
            if "✅" in c:
                roles["CASHIER"] = True
            if not roles:
                continue
            buttons.append({
                "name": name,
                "code": code,
                "page_code": code.rsplit(":", 1)[0],
                "roles": list(roles.keys()),
            })

    # 路由 / 编码唯一性检查
    seen = {}
    for m in menus:
        if m["route"] in seen:
            print(f"[warn] duplicated route: {m['route']} ({seen[m['route']]} / {m['code']})", file=sys.stderr)
        seen[m["route"]] = m["code"]

    data = {
        "source": "docs/04-菜单权限清单.md",
        "menus": menus,
        "buttons": buttons,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    from collections import Counter
    print("menus by client:", dict(Counter(m["client"] for m in menus)))
    print("menus by role:", {r: sum(1 for m in menus if r in m["roles"]) for r in ROLE_ORDER})
    print("buttons:", len(buttons))
    print("groups by client:", {c: len({m["group"] for m in menus if m["client"] == c}) for c in ("hq", "store", "platform")})
    print("written:", OUT)


if __name__ == "__main__":
    main()
