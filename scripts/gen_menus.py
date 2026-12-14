#!/usr/bin/env python3
"""构建菜单与按钮权限种子（依据 PRD 功能模块清单）。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "server" / "menu_seed.json"


def item(name, code, route, mgr="write", cash=None):
    return (name, code, route, mgr, cash)


HQ = [
    ("首页", [
        ("经营概况", "dashboard:overview", "/dashboard"),
    ]),
    ("基础资料", [
        ("商品资料", "basedata:product:list", "/basedata/product"),
        ("商品分类", "basedata:product:category", "/basedata/product/category"),
        ("口味做法", "basedata:product:flavor", "/basedata/product/flavor"),
        ("新品申请", "basedata:product:new-apply", "/basedata/product/new-apply"),
        ("商品组模板", "basedata:product:group", "/basedata/product/group-template"),
        ("商品状态管理", "basedata:product:status", "/basedata/product/status"),
        ("门店档案", "basedata:store:list", "/basedata/store"),
        ("区域划分", "basedata:store:area", "/basedata/store/area"),
        ("门店价格管理", "basedata:store:price", "/basedata/store/price"),
        ("门店商品配置", "basedata:store:product-config", "/basedata/store/product-config"),
        ("配置模板", "basedata:store:template", "/basedata/store/template"),
        ("通用资料字典", "basedata:dict", "/basedata/dict"),
        ("O2O外卖平台设置", "basedata:o2o-setting", "/basedata/o2o"),
    ]),
    ("零售管理", [
        ("营业员管理", "retail:config:cashier", "/retail/config/cashier"),
        ("业绩统计", "retail:config:performance", "/retail/config/performance"),
        ("提成方案", "retail:config:commission", "/retail/config/commission"),
        ("支付接口配置", "retail:config:payment", "/retail/config/payment"),
        ("付款币种设置", "retail:config:currency", "/retail/config/currency"),
        ("折扣码方案", "retail:promo:discount-code", "/retail/promo/discount-code"),
        ("促销计划", "retail:promo:plan", "/retail/promo/plan"),
        ("当前促销查询", "retail:promo:current", "/retail/promo/current"),
        ("促销销售查询", "retail:promo:sales", "/retail/promo/sales"),
        ("门店调价单", "retail:promo:price-change", "/retail/promo/price-change"),
        ("调价历史", "retail:promo:price-history", "/retail/promo/price-history"),
        ("折扣码查询", "retail:promo:discount-code-query", "/retail/promo/discount-code-query"),
        ("收银对账", "retail:report:reconcile", "/retail/report/reconcile"),
        ("收银汇总", "retail:report:summary", "/retail/report/summary"),
        ("收银监控", "retail:report:monitor", "/retail/report/monitor"),
        ("收银流水", "retail:report:flow", "/retail/report/flow"),
        ("收银历史查询", "retail:report:history", "/retail/report/history"),
        ("O2O外卖报表", "retail:report:o2o", "/retail/report/o2o"),
        ("团购对账", "retail:report:groupon", "/retail/report/groupon"),
        ("外卖平台配置", "retail:o2o:platform", "/retail/o2o/platform"),
        ("平台门店映射", "retail:o2o:store-mapping", "/retail/o2o/store-mapping"),
        ("外卖订单管理", "retail:o2o:order", "/retail/o2o/order"),
        ("O2O 对账", "retail:o2o:reconcile", "/retail/o2o/reconcile"),
        ("现金日报", "retail:report:cash-daily", "/retail/report/cash-daily"),
        ("上报记录", "retail:report:upload-record", "/retail/report/upload-record"),
    ]),
    ("采购管理", [
        ("采购订货", "purchase:biz:order", "/purchase/order"),
        ("采购入库", "purchase:biz:inbound", "/purchase/inbound"),
        ("补货申请", "purchase:biz:replenish", "/purchase/replenish"),
        ("采购退货", "purchase:biz:return", "/purchase/return"),
        ("退货申请", "purchase:biz:return-apply", "/purchase/return-apply"),
        ("货商分类", "purchase:supplier:category", "/purchase/supplier/category"),
        ("货商档案", "purchase:supplier:list", "/purchase/supplier"),
        ("合同管理", "purchase:supplier:contract", "/purchase/supplier/contract"),
        ("关联设置", "purchase:supplier:relation", "/purchase/supplier/relation"),
        ("订货查询", "purchase:report:order-query", "/purchase/report/order-query"),
        ("采购查询", "purchase:report:purchase-query", "/purchase/report/purchase-query"),
        ("费用查询", "purchase:report:expense-query", "/purchase/report/expense-query"),
    ]),
    ("批发管理", [
        ("客户分类", "wholesale:customer:category", "/wholesale/customer/category"),
        ("客户档案", "wholesale:customer:list", "/wholesale/customer"),
        ("客户价格体系", "wholesale:customer:price", "/wholesale/customer/price"),
        ("销售订货", "wholesale:biz:order", "/wholesale/order"),
        ("批发销售", "wholesale:biz:sale", "/wholesale/sale"),
        ("销售退货", "wholesale:biz:return", "/wholesale/return"),
        ("批发促销", "wholesale:biz:promotion", "/wholesale/promotion"),
        ("订货查询", "wholesale:report:order-query", "/wholesale/report/order-query"),
        ("销售查询", "wholesale:report:sale-query", "/wholesale/report/sale-query"),
        ("订货助手报表", "wholesale:report:assistant", "/wholesale/report/assistant"),
        ("未交易客户报表", "wholesale:report:inactive", "/wholesale/report/inactive"),
    ]),
    ("库存管理", [
        ("库存调整", "inventory:operate:adjust", "/inventory/adjust"),
        ("组装拆分", "inventory:operate:assemble", "/inventory/assemble"),
        ("成本变更", "inventory:operate:cost-change", "/inventory/cost-change"),
        ("盘点计划", "inventory:stocktake:plan", "/inventory/stocktake/plan"),
        ("预盘单", "inventory:stocktake:pre", "/inventory/stocktake/pre"),
        ("盘点单", "inventory:stocktake:order", "/inventory/stocktake/order"),
        ("快速盘点", "inventory:stocktake:quick", "/inventory/stocktake/quick"),
        ("差异查询", "inventory:stocktake:diff", "/inventory/stocktake/diff"),
        ("商品库存查询", "inventory:report:stock-query", "/inventory/report/stock"),
        ("调整查询", "inventory:report:adjust-query", "/inventory/report/adjust"),
        ("盘点报表", "inventory:report:stocktake", "/inventory/report/stocktake"),
        ("进销存报表", "inventory:report:in-out", "/inventory/report/in-out"),
        ("预警报表", "inventory:report:warning", "/inventory/report/warning"),
        ("月结管理", "inventory:report:month-close", "/inventory/report/month-close"),
        ("盘点汇总", "inventory:report:stocktake-summary", "/inventory/report/stocktake-summary"),
    ]),
    ("会员管理", [
        ("会员分类", "member:profile:category", "/member/category"),
        ("会员分群", "member:profile:group", "/member/group"),
        ("会员档案", "member:profile:list", "/member/profile"),
        ("会员设置", "member:profile:setting", "/member/setting"),
        ("次卡设置", "member:profile:times-card", "/member/times-card"),
        ("营销对象", "member:profile:target", "/member/target"),
        ("积分规则", "member:biz:point-rule", "/member/point-rule"),
        ("充值赠送", "member:biz:recharge-gift", "/member/recharge-gift"),
        ("积分兑换", "member:biz:point-exchange", "/member/point-exchange"),
        ("签到有礼", "member:biz:sign-in", "/member/sign-in"),
        ("礼券管理", "member:biz:coupon", "/member/coupon"),
        ("会员充值", "member:biz:recharge", "/member/recharge"),
        ("未消费会员", "member:detail:noconsume", "/member/detail/noconsume"),
        ("消费明细/历史", "member:detail:consume", "/member/detail/consume"),
        ("储卡明细", "member:detail:stored-card", "/member/detail/stored-card"),
        ("积分明细", "member:detail:points", "/member/detail/points"),
        ("零钱明细", "member:detail:change", "/member/detail/change"),
        ("生日提醒", "member:report:birthday", "/member/report/birthday"),
        ("操作明细", "member:report:operation", "/member/report/operation"),
        ("存取货明细", "member:report:stock", "/member/report/stock"),
        ("次卡查询", "member:report:times-card", "/member/report/times-card"),
        ("卡类变更", "member:report:card-change", "/member/report/card-change"),
        ("售卡查询", "member:report:sell-card", "/member/report/sell-card"),
    ]),
    ("财务管理", [
        ("现金银行账户", "finance:account:cash", "/finance/account/cash"),
        ("资金报表", "finance:account:report", "/finance/account/report"),
        ("费用收支单", "finance:account:expense", "/finance/account/expense"),
        ("费用收支查询", "finance:account:expense-query", "/finance/account/expense-query"),
        ("会员结算单", "finance:account:member-settle", "/finance/account/member-settle"),
        ("会员结算查询", "finance:account:member-query", "/finance/account/member-query"),
        ("货商费用单", "finance:supplier:expense", "/finance/supplier/expense"),
        ("货商结算单", "finance:supplier:settle", "/finance/supplier/settle"),
        ("扣补单", "finance:supplier:adjust", "/finance/supplier/adjust"),
        ("预付款", "finance:supplier:prepay", "/finance/supplier/prepay"),
        ("对账单", "finance:supplier:statement", "/finance/supplier/statement"),
        ("联营/代销结算", "finance:supplier:joint", "/finance/supplier/joint"),
        ("结算明细查询", "finance:supplier:detail", "/finance/supplier/detail"),
        ("客户费用单", "finance:customer:expense", "/finance/customer/expense"),
        ("客户预付款", "finance:customer:prepay", "/finance/customer/prepay"),
        ("客户结算单", "finance:customer:settle", "/finance/customer/settle"),
        ("补差单", "finance:customer:adjust", "/finance/customer/adjust"),
        ("客户费用明细", "finance:customer:detail", "/finance/customer/detail"),
        ("客户账单查询", "finance:customer:statement", "/finance/customer/statement"),
        ("门店费用单", "finance:store:expense", "/finance/store/expense"),
        ("门店预付款", "finance:store:prepay", "/finance/store/prepay"),
        ("门店结算单", "finance:store:settle", "/finance/store/settle"),
        ("门店账单查询", "finance:store:statement", "/finance/store/statement"),
        ("收银/商城交款单", "finance:store:deposit", "/finance/store/deposit"),
        ("零售收银统计", "finance:store:retail-report", "/finance/store/retail-report"),
    ]),
    ("连锁管理", [
        ("要货申请", "chain:biz:requisition", "/chain/requisition"),
        ("调拨单", "chain:biz:transfer", "/chain/transfer"),
        ("调拨差异单", "chain:biz:transfer-diff", "/chain/transfer-diff"),
        ("要货申请查询", "chain:report:requisition-query", "/chain/report/requisition"),
        ("调拨查询", "chain:report:transfer-query", "/chain/report/transfer"),
        ("配送毛利", "chain:report:delivery-profit", "/chain/report/profit"),
    ]),
    ("决策分析", [
        ("商品销售汇总", "analysis:product:summary", "/analysis/product/summary"),
        ("商品日报", "analysis:product:daily", "/analysis/product/daily"),
        ("商品排行", "analysis:product:ranking", "/analysis/product/ranking"),
        ("未销售报表", "analysis:product:no-sale", "/analysis/product/no-sale"),
        ("商品对比分析", "analysis:product:compare", "/analysis/product/compare"),
        ("门店销售汇总", "analysis:store:summary", "/analysis/store/summary"),
        ("门店月销售分析", "analysis:store:month", "/analysis/store/month"),
        ("门店日营业报表", "analysis:store:daily", "/analysis/store/daily"),
        ("客流量分析", "analysis:store:traffic", "/analysis/store/traffic"),
        ("门店毛利分析", "analysis:store:profit", "/analysis/store/profit"),
        ("新品销售分析", "analysis:store:new-product", "/analysis/store/new-product"),
    ]),
    ("系统功能", [
        ("操作员管理", "system:user:list", "/system/user"),
        ("黑名单", "system:user:blacklist", "/system/user/blacklist"),
        ("拣货组", "system:user:picking", "/system/user/picking"),
        ("登录限制", "system:user:login-limit", "/system/user/login-limit"),
        ("数据权限", "system:user:data-perm", "/system/user/data-perm"),
        ("操作日志/历史", "system:user:log", "/system/user/log"),
        ("大数据平台", "system:device:bigdata", "/system/device/bigdata"),
        ("价格展示", "system:device:price-display", "/system/device/price-display"),
        ("副屏广告", "system:device:screen-ad", "/system/device/screen-ad"),
        ("自助机", "system:device:self-service", "/system/device/self-service"),
        ("云打印", "system:device:cloud-print", "/system/device/cloud-print"),
        ("标签打印", "system:device:label-print", "/system/device/label-print"),
        ("商户资料", "system:merchant:profile", "/system/merchant/profile"),
        ("商户续费", "system:merchant:renew", "/system/merchant/renew"),
        ("终端管理", "system:merchant:terminal", "/system/merchant/terminal"),
        ("接入授权", "system:merchant:auth", "/system/merchant/auth"),
        ("系统设置", "system:merchant:setting", "/system/merchant/setting"),
        ("小程序/公众号设置", "system:merchant:mini-program", "/system/merchant/mini-program"),
        ("接口配置", "system:merchant:api", "/system/merchant/api"),
        ("短信设置/历史", "system:merchant:sms", "/system/merchant/sms"),
        ("数据清除", "system:merchant:data-clear", "/system/merchant/data-clear", "read"),
    ]),
    ("扩展模块", [
        ("微信商城", "extension:wechat-mall", "/extension/wechat-mall", "read"),
        ("增值服务", "extension:value-added", "/extension/value-added", "read"),
    ]),
]

STORE = [
    ("门店首页", [
        item("本店经营概况", "store:dashboard:overview", "/store/dashboard", "write", None),
    ]),
    ("收银台", [
        item("收银开单", "store:cashier:pos", "/store/pos", "write", "write"),
        item("挂单/取单", "store:cashier:hold", "/store/pos/hold", "write", "write"),
        item("退款办理", "store:cashier:refund", "/store/pos/refund", "write", "write"),
        item("会员识别/充值", "store:cashier:member", "/store/pos/member", "write", "write"),
        item("小票补打", "store:cashier:reprint", "/store/pos/reprint", "write", "write"),
        item("离线订单补传", "store:cashier:offline", "/store/pos/offline", "write", "write"),
        item("我的业绩", "store:cashier:performance", "/store/pos/performance", "write", "read"),
    ]),
    ("商品价格", [
        item("门店价格管理", "store:product:price", "/store/product/price", "write", "read"),
        item("门店调价申请", "store:product:change", "/store/product/price-change", "write", None),
        item("调价历史", "store:product:history", "/store/product/price-history", "read", None),
        item("当前促销", "store:product:promo", "/store/product/promotion", "read", "read"),
        item("折扣码查询", "store:product:discount", "/store/product/discount", "read", None),
    ]),
    ("门店库存", [
        item("商品库存查询", "store:inventory:stock", "/store/inventory/stock", "read", "read"),
        item("库存预警", "store:inventory:warning", "/store/inventory/warning", "read", "read"),
        item("要货申请", "store:inventory:requisition", "/store/inventory/requisition", "write", None),
        item("调拨收货", "store:inventory:transfer", "/store/inventory/transfer", "write", None),
        item("盘点单", "store:inventory:stocktake", "/store/inventory/stocktake", "write", None),
        item("盘点差异", "store:inventory:diff", "/store/inventory/diff", "read", None),
        item("进销存报表", "store:inventory:report", "/store/inventory/report", "read", None),
    ]),
    ("门店会员", [
        item("会员档案", "store:member:profile", "/store/member/profile", "write", "read"),
        item("会员充值", "store:member:recharge", "/store/member/recharge", "write", "write"),
        item("消费明细", "store:member:consume", "/store/member/consume", "write", "read"),
        item("积分明细", "store:member:points", "/store/member/points", "read", "read"),
        item("储卡明细", "store:member:stored", "/store/member/stored", "read", "read"),
    ]),
    ("交班报表", [
        item("交班管理", "store:shift:manage", "/store/shift/manage", "write", "write"),
        item("交班记录", "store:shift:record", "/store/shift/record", "read", "read"),
        item("收银汇总", "store:report:summary", "/store/report/summary", "read", "read"),
        item("收银流水", "store:report:flow", "/store/report/flow", "read", "read"),
        item("退款记录", "store:report:refund", "/store/report/refund", "read", "read"),
        item("现金日报", "store:report:cash-daily", "/store/report/cash-daily", "read", None),
        item("上报记录", "store:report:upload", "/store/report/upload", "read", None),
    ]),
    ("门店设置", [
        item("门店资料", "store:setting:store", "/store/setting/store", "read", None),
        item("员工管理", "store:setting:staff", "/store/setting/staff", "read", None),
        item("支付方式", "store:setting:payment", "/store/setting/payment", "read", "read"),
        item("小票打印", "store:setting:print", "/store/setting/print", "write", "write"),
        item("终端设备", "store:setting:device", "/store/setting/device", "read", None),
    ]),
    ("外卖履约", [
        item("外卖订单", "store:o2o:order", "/store/o2o/order", "write", "read"),
        item("O2O 对账", "store:o2o:reconcile", "/store/o2o/reconcile", "read", None),
        item("门店映射", "store:o2o:mapping", "/store/o2o/mapping", "read", None),
    ]),
]

PLATFORM = [
    ("平台首页", [("全局经营看板", "platform:dashboard", "/platform/dashboard")]),
    ("租户管理", [
        ("租户列表", "platform:tenant:list", "/platform/tenant"),
        ("开通租户", "platform:tenant:create", "/platform/tenant/create"),
        ("套餐管理", "platform:tenant:package", "/platform/tenant/package"),
        ("续费管理", "platform:tenant:renew", "/platform/tenant/renew"),
        ("停用/归档", "platform:tenant:archive", "/platform/tenant/archive"),
    ]),
    ("平台配置", [
        ("平台参数", "platform:config:settings", "/platform/config/settings"),
        ("行业字典", "platform:config:dict", "/platform/config/dict"),
        ("消息模板", "platform:config:message", "/platform/config/message"),
        ("权限模板", "platform:config:permission", "/platform/config/permission"),
    ]),
    ("平台运维", [
        ("操作日志", "platform:ops:log", "/platform/ops/log"),
        ("任务调度", "platform:ops:job", "/platform/ops/job"),
        ("数据备份", "platform:ops:backup", "/platform/ops/backup"),
        ("系统监控", "platform:ops:monitor", "/platform/ops/monitor"),
    ]),
]

BUTTONS = [
    ("新增商品", "basedata:product:list:add", ["HQ_OPERATOR"]),
    ("编辑商品", "basedata:product:list:edit", ["HQ_OPERATOR"]),
    ("商品审核", "basedata:product:list:audit", ["HQ_OPERATOR"]),
    ("下发门店", "basedata:product:list:issue", ["HQ_OPERATOR"]),
    ("删除商品", "basedata:product:list:delete", ["HQ_OPERATOR"]),
    ("批量导入商品", "basedata:product:list:import", ["HQ_OPERATOR"]),
    ("导出商品", "basedata:product:list:export", ["HQ_OPERATOR"]),
    ("复制并新增商品", "basedata:product:list:clone", ["HQ_OPERATOR"]),
    ("批量修改商品", "basedata:product:list:batch", ["HQ_OPERATOR"]),
    ("新增新品申请", "basedata:product:new-apply:add", ["HQ_OPERATOR"]),
    ("提交新品申请", "basedata:product:new-apply:submit", ["HQ_OPERATOR"]),
    ("审核新品申请", "basedata:product:new-apply:audit", ["HQ_OPERATOR"]),
    ("驳回新品申请", "basedata:product:new-apply:reject", ["HQ_OPERATOR"]),
    ("删除新品申请", "basedata:product:new-apply:delete", ["HQ_OPERATOR"]),
    ("导出新品申请", "basedata:product:new-apply:export", ["HQ_OPERATOR"]),
    ("新增分类", "basedata:product:category:add", ["HQ_OPERATOR"]),
    ("编辑分类", "basedata:product:category:edit", ["HQ_OPERATOR"]),
    ("删除分类", "basedata:product:category:delete", ["HQ_OPERATOR"]),
    ("批量导入分类", "basedata:product:category:import", ["HQ_OPERATOR"]),
    ("停用/启用分类", "basedata:product:category:toggle", ["HQ_OPERATOR"]),
    ("新增商品组模板", "basedata:product:group:add", ["HQ_OPERATOR"]),
    ("编辑商品组模板", "basedata:product:group:edit", ["HQ_OPERATOR"]),
    ("删除商品组模板", "basedata:product:group:delete", ["HQ_OPERATOR"]),
    ("导入模板商品", "basedata:product:group:import", ["HQ_OPERATOR"]),
    ("绑定/解绑模板商品", "basedata:product:group:bind", ["HQ_OPERATOR"]),
    ("新增门店", "basedata:store:list:add", ["HQ_OPERATOR"]),
    ("编辑门店", "basedata:store:list:edit", ["HQ_OPERATOR"]),
    ("删除门店", "basedata:store:list:delete", ["HQ_OPERATOR"]),
    ("批量导入门店", "basedata:store:list:import", ["HQ_OPERATOR"]),
    ("门店详情", "basedata:store:list:detail", ["HQ_OPERATOR"]),
    ("门店类型配置", "basedata:store:list:type_config", ["HQ_OPERATOR"]),
    ("新增区域", "basedata:store:area:add", ["HQ_OPERATOR"]),
    ("编辑区域", "basedata:store:area:edit", ["HQ_OPERATOR"]),
    ("删除区域", "basedata:store:area:delete", ["HQ_OPERATOR"]),
    ("批量导入区域", "basedata:store:area:import", ["HQ_OPERATOR"]),
    # 货商档案
    ("新增货商", "basedata:supplier:list:add", ["HQ_OPERATOR"]),
    ("编辑货商", "basedata:supplier:list:edit", ["HQ_OPERATOR"]),
    ("删除货商", "basedata:supplier:list:delete", ["HQ_OPERATOR"]),
    # 品牌档案
    ("新增品牌", "basedata:brand:list:add", ["HQ_OPERATOR"]),
    ("编辑品牌", "basedata:brand:list:edit", ["HQ_OPERATOR"]),
    ("删除品牌", "basedata:brand:list:delete", ["HQ_OPERATOR"]),
    ("编辑门店价格", "basedata:store:price:edit", ["HQ_OPERATOR"]),
    ("新增促销计划", "retail:promo:plan:add", ["HQ_OPERATOR"]),
    ("新增折扣码", "retail:promo:discount-code:add", ["HQ_OPERATOR"]),
    ("审核门店调价", "retail:promo:price-change:approve", ["HQ_OPERATOR"]),
    ("收银对账导出", "retail:report:reconcile:export", ["HQ_OPERATOR"]),
    ("新增采购订单", "purchase:biz:order:add", ["HQ_OPERATOR"]),
    ("采购订单审核", "purchase:biz:order:audit", ["HQ_OPERATOR"]),
    ("采购入库确认", "purchase:biz:inbound:confirm", ["HQ_OPERATOR"]),
    ("新增批发销售", "wholesale:biz:sale:add", ["HQ_OPERATOR"]),
    ("批发销售审核", "wholesale:biz:sale:audit", ["HQ_OPERATOR"]),
    ("新增客户", "wholesale:customer:list:add", ["HQ_OPERATOR"]),
    ("库存调整", "inventory:operate:adjust:add", ["HQ_OPERATOR"]),
    ("盘点单审核", "inventory:stocktake:order:audit", ["HQ_OPERATOR"]),
    ("库存报表导出", "inventory:report:stock-query:export", ["HQ_OPERATOR"]),
    ("新增会员", "member:profile:list:add", ["HQ_OPERATOR"]),
    ("会员充值", "member:biz:recharge:add", ["HQ_OPERATOR", "STORE_MANAGER"]),
    ("新增礼券", "member:biz:coupon:add", ["HQ_OPERATOR"]),
    ("消费明细导出", "member:detail:consume:export", ["HQ_OPERATOR"]),
    ("新增资金账户", "finance:account:cash:add", ["HQ_OPERATOR"]),
    ("货商结算审核", "finance:supplier:settle:audit", ["HQ_OPERATOR"]),
    ("要货申请审核", "chain:biz:requisition:audit", ["HQ_OPERATOR"]),
    ("调拨发货", "chain:biz:transfer:ship", ["HQ_OPERATOR"]),
    ("新增操作员", "system:user:list:add", ["HQ_OPERATOR"]),
    ("编辑数据权限", "system:user:data-perm:edit", ["HQ_OPERATOR"]),
    ("门店调价提交", "store:product:price:submit", ["STORE_MANAGER"]),
    ("撤回调价申请", "store:product:price:revoke", ["STORE_MANAGER"]),
    ("发起要货申请", "store:inventory:requisition:add", ["STORE_MANAGER"]),
    ("门店库存导出", "store:inventory:stock:export", ["STORE_MANAGER"]),
    ("新增门店会员", "store:member:profile:add", ["STORE_MANAGER", "CASHIER"]),
    ("门店会员充值", "store:member:recharge:add", ["STORE_MANAGER", "CASHIER"]),
    ("收银开单", "store:cashier:pos:checkout", ["STORE_MANAGER", "CASHIER"]),
    ("挂单", "store:cashier:pos:hold", ["STORE_MANAGER", "CASHIER"]),
    ("整单退款", "store:cashier:refund:full", ["STORE_MANAGER", "CASHIER"]),
    ("退款审核", "store:cashier:refund:approve", ["STORE_MANAGER"]),
    ("小票补打", "store:cashier:reprint:print", ["STORE_MANAGER", "CASHIER"]),
    ("离线订单补传", "store:cashier:offline:upload", ["STORE_MANAGER", "CASHIER"]),
    ("业绩导出", "store:cashier:performance:export", ["STORE_MANAGER", "CASHIER"]),
    ("开班", "store:shift:manage:open", ["STORE_MANAGER", "CASHIER"]),
    ("交班", "store:shift:manage:close", ["STORE_MANAGER", "CASHIER"]),
    ("收银流水导出", "store:report:flow:export", ["STORE_MANAGER"]),
    ("外卖接单", "store:o2o:order:accept", ["STORE_MANAGER", "CASHIER"]),
    ("小票打印设置", "store:setting:print:edit", ["STORE_MANAGER", "CASHIER"]),
    ("支付方式设置", "store:setting:payment:edit", ["STORE_MANAGER"]),
    ("开通租户", "platform:tenant:create:submit", ["PLATFORM_ADMIN"]),
    ("租户归档", "platform:tenant:list:archive", ["PLATFORM_ADMIN"]),
    ("租户续费", "platform:tenant:renew:submit", ["PLATFORM_ADMIN"]),
    ("套餐配置", "platform:tenant:package:edit", ["PLATFORM_ADMIN"]),
    ("数据清除", "system:merchant:data-clear:execute", ["PLATFORM_ADMIN"]),
]


def build():
    menus = []
    gsort = 0
    for group, rows in HQ:
        sort = 0
        for row in rows:
            name, code, route = row[:3]
            access = row[3] if len(row) > 3 else "write"
            sort += 1
            menus.append({"client": "hq", "group": group, "group_sort": gsort, "name": name,
                          "code": code, "route": route, "sort": sort,
                          "roles": {"HQ_OPERATOR": access}})
        gsort += 1
    for group, rows in STORE:
        sort = 0
        for name, code, route, mgr, cash in rows:
            sort += 1
            roles = {"STORE_MANAGER": mgr}
            if cash:
                roles["CASHIER"] = cash
            menus.append({"client": "store", "group": group, "group_sort": gsort, "name": name,
                          "code": code, "route": route, "sort": sort, "roles": roles})
        gsort += 1
    for group, rows in PLATFORM:
        sort = 0
        for name, code, route in rows:
            sort += 1
            menus.append({"client": "platform", "group": group, "group_sort": gsort, "name": name,
                          "code": code, "route": route, "sort": sort,
                          "roles": {"PLATFORM_ADMIN": "write"}})
        gsort += 1

    buttons = [{"name": n, "code": c, "page_code": c.rsplit(":", 1)[0], "roles": r} for n, c, r in BUTTONS]
    codes = [m["code"] for m in menus]
    routes = [m["route"] for m in menus]
    assert len(codes) == len(set(codes)), "duplicate menu code"
    assert len(routes) == len(set(routes)), "duplicate route"
    data = {"source": "PRD 功能模块清单（Phase 1 重建）", "menus": menus, "buttons": buttons}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    from collections import Counter
    print("menus:", dict(Counter(m["client"] for m in menus)))
    print("roles:", {r: sum(1 for m in menus if r in m["roles"]) for r in ("PLATFORM_ADMIN", "HQ_OPERATOR", "STORE_MANAGER", "CASHIER")})
    print("buttons:", len(buttons))


if __name__ == "__main__":
    build()
