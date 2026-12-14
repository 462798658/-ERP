(() => {
  'use strict';
  const appEl = document.getElementById('app');
  const state = {
    token: localStorage.getItem('ls_token') || '', profile: null, home: '', route: location.pathname,
    range: 'today', storeId: localStorage.getItem('ls_store') || 'all', bizLine: 'all',
    rankDim: 'product', rankMetric: 'amount',
    openGroups: new Set(), search: '',
    groups: [], menuByRoute: new Map(), menuByCode: new Map(), buttonByPage: new Map(), dashboard: null,
    posCart: [], posCat: '全部',
  };
  const ROLE_META = {
    PLATFORM_ADMIN: '平台管理员', HQ_OPERATOR: '总部运营', STORE_MANAGER: '门店店长', CASHIER: '门店收银员',
  };
  const ICONS = {
    logo: '<rect x="3" y="3" width="18" height="18" rx="5"/><path d="M7 9h10M7 13h6M7 17h10"/>',
    home: '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M9 21v-6h6v6"/>',
    box: '<path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z"/><path d="m4 7.5 8 4.5 8-4.5M12 12v9"/>',
    cart: '<circle cx="9" cy="20" r="1.4"/><circle cx="18" cy="20" r="1.4"/><path d="M3 4h2l2.4 11.2a1.5 1.5 0 0 0 1.5 1.2h8.8a1.5 1.5 0 0 0 1.5-1.2L21 8H6"/>',
    truck: '<path d="M3 6h11v11H3z"/><path d="M14 10h4l3 3v4h-7"/><circle cx="7" cy="19" r="1.6"/><circle cx="17" cy="19" r="1.6"/>',
    layers: '<path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 13 9 5 9-5M3 17.5l9 5 9-5"/>',
    archive: '<rect x="3" y="4" width="18" height="5" rx="1.5"/><path d="M5 9v10h14V9M9 13h6"/>',
    users: '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><path d="M16 5.2a3.2 3.2 0 0 1 0 6.1M18 14.2c2 .9 3 2.9 3 5.8"/>',
    wallet: '<rect x="3" y="6" width="18" height="13" rx="2.5"/><path d="M3 10h18M16 14h2"/>',
    link: '<path d="M10 13.5a4 4 0 0 0 5.7 0l2.8-2.8a4 4 0 0 0-5.7-5.7L11.6 6"/><path d="M14 10.5a4 4 0 0 0-5.7 0l-2.8 2.8a4 4 0 0 0 5.7 5.7l1.2-1"/>',
    chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1-2.8 2.8-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.6v.2h-4v-.2a1.7 1.7 0 0 0-1-1.6 1.7 1.7 0 0 0-1.9.3l-.1.1L4.2 17l.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.6-1H2.8v-4H3a1.7 1.7 0 0 0 1.6-1 1.7 1.7 0 0 0-.3-1.9L4.2 7 7 4.2l.1.1A1.7 1.7 0 0 0 9 4.6a1.7 1.7 0 0 0 1-1.6v-.2h4V3a1.7 1.7 0 0 0 1 1.6 1.7 1.7 0 0 0 1.9-.3l.1-.1L19.8 7l-.1.1a1.7 1.7 0 0 0-.3 1.9 1.7 1.7 0 0 0 1.6 1h.2v4H21a1.7 1.7 0 0 0-1.6 1Z"/>',
    puzzle: '<path d="M10 3h4v3a2 2 0 1 0 4 0h3v4h-3a2 2 0 1 0 0 4h3v4h-4a2 2 0 1 1-4 0v3h-4v-3a2 2 0 1 1-4 0H3v-4h3a2 2 0 1 0 0-4H3V6h3a2 2 0 1 1 4 0V3Z"/>',
    calculator: '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 11h2M12 11h2M16 11h.01M8 15h2M12 15h2M16 15h.01M8 19h2M12 19h2"/>',
    tag: '<path d="M20 13 13 20 4 11V4h7l9 9Z"/><circle cx="8" cy="8" r="1.3"/>',
    clipboard: '<rect x="6" y="4" width="12" height="17" rx="2"/><path d="M9 4V3h6v1M9 9h6M9 13h6M9 17h4"/>',
    sliders: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    bike: '<circle cx="5.5" cy="17" r="3"/><circle cx="18.5" cy="17" r="3"/><path d="M8.5 17h7l-2-7h-3M14 7h3l2 5M9 7h4"/>',
    building: '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2M10 21v-2h4v2"/>',
    wrench: '<path d="M14.5 6.5a4 4 0 0 0-5.2 5.2L3 18l3 3 6.3-6.3a4 4 0 0 0 5.2-5.2l-2.4 2.4-2.8-2.8 2.2-2.6Z"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    chevron: '<path d="m9 6 6 6-6 6"/>',
    check: '<path d="m4 12 5 5L20 6"/>',
    alert: '<path d="M12 3 2.5 20h19L12 3Z"/><path d="M12 9v5M12 17h.01"/>',
    lock: '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
    logout: '<path d="M10 4H5v16h5M14 8l4 4-4 4M18 12H9"/>',
    menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
    store: '<path d="M4 9h16v11H4z"/><path d="M3 9 5 4h14l2 5M9 20v-6h6v6M4 9a2.5 2.5 0 0 0 5 0 2.5 2.5 0 0 0 5 0 2.5 2.5 0 0 0 5 0"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    shield: '<path d="M12 3 20 6v5c0 5-3.5 8.5-8 10-4.5-1.5-8-5-8-10V6l8-3Z"/><path d="m9 12 2 2 4-4"/>',
    dots: '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
    folder: '<path d="M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6Z"/>',
    map: '<path d="m9 3-6 2v16l6-2 6 2 6-2V3l-6 2-6-2Z"/><path d="M9 3v16M15 5v16"/>',
    edit: '<path d="M4 20h4l10-10-4-4L4 16v4Z"/><path d="m14 6 4 4"/>',
  };
  const GROUP_ICONS = {
    '首页': 'home', '门店首页': 'home', '平台首页': 'home', '基础资料': 'box', '零售管理': 'cart', '采购管理': 'truck',
    '批发管理': 'layers', '库存管理': 'archive', '门店库存': 'archive', '会员管理': 'users', '门店会员': 'users',
    '财务管理': 'wallet', '连锁管理': 'link', '决策分析': 'chart', '系统功能': 'settings', '扩展模块': 'puzzle',
    '收银台': 'calculator', '商品价格': 'tag', '交班报表': 'clipboard', '门店设置': 'sliders', '外卖履约': 'bike',
    '租户管理': 'building', '平台配置': 'settings', '平台运维': 'wrench',
  };
  const icon = (name, cls = '') => `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICONS[name] || ICONS.dots}</svg>`;
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const money = (n) => '¥' + Number(n || 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const num = (n) => Number(n || 0).toLocaleString('zh-CN');
  const initial = (name) => (name || 'U').slice(-2);

  async function api(path, options = {}) {
    const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
    if (state.token) headers.Authorization = `Bearer ${state.token}`;
    const res = await fetch(path, { ...options, headers });
    let data = {};
    try { data = await res.json(); } catch (e) { data = {}; }
    if (!res.ok) {
      if (res.status === 401) {
        clearSession();
        if (!path.includes('/auth/login')) renderLogin();
      }
      const err = new Error(data.error || `请求失败（${res.status}）`);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  function toast(message, type = 'success') {
    const root = document.getElementById('toast-root');
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.innerHTML = `${icon(type === 'error' ? 'alert' : 'check')}<span>${esc(message)}</span>`;
    root.appendChild(el);
    setTimeout(() => { el.style.opacity = '0'; el.style.transition = '.2s'; }, 2800);
    setTimeout(() => el.remove(), 3100);
  }

  function buildNav(profile) {
    const menus = [...profile.menus].sort((a, b) => (a.group_sort - b.group_sort) || (a.sort_no - b.sort_no));
    const groups = [];
    const map = new Map();
    menus.forEach((m) => {
      if (!map.has(m.group_name)) {
        const g = { name: m.group_name, sort: m.group_sort, items: [] };
        map.set(m.group_name, g);
        groups.push(g);
      }
      map.get(m.group_name).items.push(m);
    });
    state.groups = groups;
    state.menuByRoute = new Map(menus.map((m) => [m.route, m]));
    state.menuByCode = new Map(menus.map((m) => [m.code, m]));
    state.buttonByPage = new Map();
    (profile.buttons || []).forEach((b) => {
      if (!state.buttonByPage.has(b.page_code)) state.buttonByPage.set(b.page_code, []);
      state.buttonByPage.get(b.page_code).push(b);
    });
  }

  function setSession(token, profile, home) {
    state.token = token;
    state.profile = profile;
    state.home = home;
    state.openGroups = new Set();
    state.search = '';
    localStorage.setItem('ls_token', token);
    buildNav(profile);
    if (profile.role.scope === 'STORE') {
      state.storeId = String(profile.user.store_id);
      localStorage.setItem('ls_store', state.storeId);
    } else if (state.storeId !== 'all' && !profile.stores.some((s) => String(s.id) === String(state.storeId))) {
      state.storeId = 'all';
    }
  }

  function clearSession() {
    state.token = '';
    state.profile = null;
    localStorage.removeItem('ls_token');
  }

  function hasButton(code) {
    return (state.profile?.buttons || []).some((b) => b.code === code);
  }

  /* login */
  function renderLogin(mode = 'tenant') {
    document.title = '登录 · 链店云';
    state.profile = null;
    const isPlatform = mode === 'platform';
    appEl.innerHTML = `
      <div class="login-page">
        <section class="login-brand">
          <div class="brand-top"><div class="brand-mark">${icon('logo')}</div><div class="brand-name">链店云 <span>RETAIL SAAS</span></div></div>
          <div class="brand-copy">
            <span class="brand-kicker"><i></i>PHASE 1 · 底座模块预览</span>
            <h1>让每一家门店，<br>都在<em>同一套系统</em>里高效运转</h1>
            <p>面向便利店、超市与专卖零售的连锁 SaaS 收银后台，总部—门店两级管控，多租户数据物理隔离。</p>
            <div class="brand-points">
              <div class="brand-point"><span class="tick">${icon('shield', 'g-icon')}</span><div><strong>独立 Schema 多租户</strong>每个租户独占一套业务库，物理隔离，互不可见</div></div>
              <div class="brand-point"><span class="tick">${icon('users', 'g-icon')}</span><div><strong>菜单 · 按钮 · 数据三层权限</strong>收银员仅可查看本门店数据，跨店访问即时拦截</div></div>
              <div class="brand-point"><span class="tick">${icon('layers', 'g-icon')}</span><div><strong>总部—门店全链路管控</strong>商品下发、调价审核、要货调拨、收银交班全覆盖</div></div>
            </div>
            <div class="brand-stats">
              <div class="brand-stat"><b>4</b><span>预置角色</span></div>
              <div class="brand-stat"><b>3</b><span>业务端</span></div>
              <div class="brand-stat"><b>226</b><span>功能菜单</span></div>
              <div class="brand-stat"><b>100%</b><span>租户隔离</span></div>
            </div>
          </div>
          <div class="brand-foot">链店云 · 中小微连锁零售 SaaS 收银后台系统</div>
        </section>
        <section class="login-panel">
          <div class="auth-card">
            <div class="auth-head"><h2>${isPlatform ? '平台运营端' : '欢迎回来'}</h2><p>${isPlatform ? '平台管理员独立登录入口，不进入租户业务端' : '登录你的企业工作台，开始今天的经营'}</p></div>
            <div class="auth-tabs">
              <button type="button" class="${!isPlatform ? 'active' : ''}" data-mode="tenant">租户登录</button>
              <button type="button" class="${isPlatform ? 'active' : ''}" data-mode="platform">平台登录</button>
            </div>
            <div id="authBody"></div>
            <div class="auth-foot">${isPlatform ? '租户账号请切换至「租户登录」' : '还没有企业账号？<a data-action="register">开通租户 →</a>'}</div>
          </div>
        </section>
      </div>`;
    document.querySelectorAll('[data-mode]').forEach((btn) => btn.addEventListener('click', () => renderLogin(btn.dataset.mode)));
    const reg = document.querySelector('[data-action="register"]');
    if (reg) reg.addEventListener('click', renderRegisterLogin);
    const body = document.getElementById('authBody');
    if (isPlatform) {
      body.innerHTML = `
        <div class="platform-note">平台管理员只管理租户生命周期、套餐与平台配置，不会进入租户业务菜单。</div>
        <form id="loginForm" autocomplete="off">
          <div class="auth-error" id="authError"></div>
          <input type="hidden" name="tenantNo" value="platform">
          <div class="field"><label>平台账号</label><input class="input" name="username" value="platform" required></div>
          <div class="field"><label>登录密码</label><input class="input" name="password" type="password" value="Platform@123" required></div>
          <button class="btn btn-primary btn-block" type="submit">进入平台运营端</button>
        </form>
        <div class="demo-block"><div class="demo-title">平台演示账号</div><div class="demo-grid">
          <button type="button" class="demo-chip" data-demo="platform"><b>平台管理员</b><span>platform / Platform@123</span></button>
        </div></div>`;
    } else {
      body.innerHTML = `
        <form id="loginForm" autocomplete="off">
          <div class="auth-error" id="authError"></div>
          <div class="field"><label>企业编码</label><input class="input" name="tenantNo" value="demo" required><div class="hint">演示租户编码：demo</div></div>
          <div class="field"><label>登录账号</label><input class="input" name="username" value="hq" required></div>
          <div class="field"><label>登录密码</label><input class="input" name="password" type="password" value="Hq@123456" required></div>
          <button class="btn btn-primary btn-block" type="submit">登录工作台</button>
        </form>
        <div class="demo-block"><div class="demo-title"><span>一键体验四种角色</span><span>均为 demo 租户</span></div>
          <div class="demo-grid">
            <button type="button" class="demo-chip" data-demo="hq"><b>总部运营</b><span>hq / Hq@123456</span></button>
            <button type="button" class="demo-chip" data-demo="manager"><b>门店店长</b><span>manager01 / Manager@123</span></button>
            <button type="button" class="demo-chip" data-demo="cashier"><b>门店收银员</b><span>cashier01 / Cashier@123</span></button>
            <button type="button" class="demo-chip" data-demo="platform"><b>平台管理员</b><span>platform / Platform@123</span></button>
          </div></div>`;
    }
    const demos = {
      hq: ['demo', 'hq', 'Hq@123456', 'tenant'], manager: ['demo', 'manager01', 'Manager@123', 'tenant'],
      cashier: ['demo', 'cashier01', 'Cashier@123', 'tenant'], platform: ['platform', 'platform', 'Platform@123', 'platform'],
    };
    body.querySelectorAll('[data-demo]').forEach((chip) => chip.addEventListener('click', () => {
      const d = demos[chip.dataset.demo];
      if ((d[3] === 'platform') !== isPlatform) {
        renderLogin(d[3]);
        setTimeout(() => fillForm(d), 30);
      } else fillForm(d);
    }));
    const form = document.getElementById('loginForm');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const errEl = document.getElementById('authError');
      const btn = form.querySelector('button[type="submit"]');
      const fd = new FormData(form);
      errEl.classList.remove('show');
      btn.disabled = true;
      const old = btn.textContent;
      btn.textContent = '正在登录…';
      try {
        const data = await api('/api/auth/login', { method: 'POST', body: JSON.stringify({
          tenantNo: String(fd.get('tenantNo') || '').trim(), username: String(fd.get('username') || '').trim(),
          password: String(fd.get('password') || '') }) });
        setSession(data.token, data.profile, data.home);
        state.route = data.home;
        history.replaceState({}, '', data.home);
        renderApp();
      } catch (err) {
        errEl.textContent = err.message;
        errEl.classList.add('show');
        btn.disabled = false;
        btn.textContent = old;
      }
    });
  }

  function fillForm(d) {
    const form = document.getElementById('loginForm');
    if (!form) return;
    form.tenantNo.value = d[0];
    form.username.value = d[1];
    form.password.value = d[2];
    form.password.focus();
  }

  /* shell */
  function renderApp() {
    const p = state.profile;
    document.title = '工作台 · 链店云';
    appEl.innerHTML = `
      <div class="app">
        <aside class="sidebar" id="sidebar">
          <div class="sidebar-brand"><div class="brand-mark">${icon('logo')}</div>
            <div class="sb-name"><b>链店云</b><span>${esc(p.tenant.tenant_name)}</span></div></div>
          <div class="nav-search-wrap"><div class="nav-search">${icon('search')}
            <input id="menuSearch" placeholder="搜索菜单 / 权限码" autocomplete="off"></div></div>
          <nav class="nav-scroll" id="navScroll"></nav>
          <div class="sidebar-foot"><div class="sb-role">
            <div class="avatar">${esc(initial(p.user.real_name || p.user.username))}</div>
            <div style="min-width:0"><b>${esc(p.user.real_name || p.user.username)}</b>
              <span>${esc(p.role.name)} · ${esc(p.role.scope_label)}</span></div>
            <button class="sb-logout" title="退出登录" data-logout>${icon('logout', 'g-icon')}</button>
          </div></div>
        </aside>
        <div class="main">
          <header class="topbar">
            <button class="menu-toggle" id="menuToggle" aria-label="打开菜单">${icon('menu', 'g-icon')}</button>
            <div class="crumb" id="crumb"></div>
            <div class="topbar-right" id="topbarRight"></div>
          </header>
          <main class="content" id="content"></main>
        </div>
        <div class="user-menu" id="userMenu">
          <div class="um-head"><b>${esc(p.user.real_name || p.user.username)}</b>
            <span>${esc(p.tenant.tenant_name)} · ${esc(p.role.name)}</span></div>
          <div class="um-row"><span>登录账号</span><b>${esc(p.user.username)}</b></div>
          <div class="um-row"><span>数据范围</span><b>${esc(p.role.scope_label)}</b></div>
          <div class="um-row"><span>租户编码</span><b>${esc(p.tenant.tenant_no)}</b></div>
          <div class="um-row"><span>套餐 / 到期</span><b>${esc(p.tenant.package_code)} · ${esc(p.tenant.expire_at || '长期')}</b></div>
          <button class="um-logout" data-logout>退出登录</button>
        </div>
      </div>`;
    bindShellEvents();
    renderSidebar();
    renderTopbar();
    renderRoute();
  }

  function navItemHTML(m) {
    return `<a class="nav-item ${state.route === m.route ? 'active' : ''}" data-route="${esc(m.route)}">
      <span>${esc(m.name)}</span>${m.access === 'read' ? '<span class="ro">只读</span>' : ''}</a>`;
  }

  function navSingleHTML(g) {
    const m = g.items[0];
    return `<a class="nav-single ${state.route === m.route ? 'active' : ''}" data-route="${esc(m.route)}">
      ${icon(GROUP_ICONS[g.name] || 'dots', 'g-icon')}<span>${esc(g.name)}</span>${m.access === 'read' ? '<span class="ro">只读</span>' : ''}</a>`;
  }

  function renderSidebar() {
    const nav = document.getElementById('navScroll');
    if (!nav) return;
    const q = state.search.trim().toLowerCase();
    if (q) {
      const hits = [];
      state.groups.forEach((g) => g.items.forEach((m) => {
        if (`${g.name}${m.name}${m.code}`.toLowerCase().includes(q)) hits.push({ g, m });
      }));
      if (!hits.length) { nav.innerHTML = '<div class="nav-empty">没有匹配的菜单</div>'; return; }
      const byGroup = new Map();
      hits.forEach(({ g, m }) => {
        if (!byGroup.has(g.name)) byGroup.set(g.name, []);
        byGroup.get(g.name).push(m);
      });
      let html = `<div class="nav-search-label">搜索结果 · ${hits.length} 项</div>`;
      byGroup.forEach((items, name) => {
        const g = state.groups.find((x) => x.name === name);
        if (g && g.items.length === 1) { html += navSingleHTML(g); return; }
        html += `<div class="nav-group open"><div class="nav-group-head" style="cursor:default">${icon(GROUP_ICONS[name] || 'dots', 'g-icon')}<span>${esc(name)}</span></div><div class="nav-items">`;
        items.forEach((m) => { html += navItemHTML(m); });
        html += '</div></div>';
      });
      nav.innerHTML = html;
      return;
    }
    nav.innerHTML = state.groups.map((g) => (g.items.length === 1 ? navSingleHTML(g) : `
      <div class="nav-group ${state.openGroups.has(g.name) ? 'open' : ''}">
        <button class="nav-group-head" data-group="${esc(g.name)}">
          ${icon(GROUP_ICONS[g.name] || 'dots', 'g-icon')}<span>${esc(g.name)}</span>
          <span class="g-count">${g.items.length}</span>${icon('chevron', 'chev')}
        </button>
        <div class="nav-items">${g.items.map(navItemHTML).join('')}</div>
      </div>`)).join('');
  }

  function renderTopbar() {
    const p = state.profile;
    const right = document.getElementById('topbarRight');
    if (!right) return;
    let storePart = '';
    if (p.role.code === 'PLATFORM_ADMIN') {
      storePart = `<span class="store-chip">${icon('building')}平台运营中心</span>`;
    } else if (p.role.scope === 'STORE') {
      const s = p.stores[0];
      storePart = `<span class="store-chip">${icon('store')}${esc(s ? s.store_name : '本门店')} · 仅本店</span>`;
    } else {
      const options = [`<option value="all" ${state.storeId === 'all' ? 'selected' : ''}>全部门店</option>`]
        .concat(p.stores.map((s) => `<option value="${s.id}" ${state.storeId === String(s.id) ? 'selected' : ''}>${esc(s.store_name)}</option>`));
      storePart = `<span class="store-select-wrap">${icon('store')}<select class="store-select" id="storeSelect">${options.join('')}</select></span>`;
    }
    right.innerHTML = `${storePart}<span class="role-badge"><i></i>${esc(p.role.name)}</span>
      <button class="user-btn" id="userBtn"><span class="user-avatar">${esc(initial(p.user.real_name || p.user.username))}</span>
        <span class="u-name">${esc(p.user.real_name || p.user.username)}</span>${icon('chevron', 'chev')}</button>`;
    const crumb = document.getElementById('crumb');
    const menu = state.menuByRoute.get(state.route);
    if (crumb) {
      const group = menu ? state.groups.find((g) => g.name === menu.group_name) : null;
      if (menu && group && group.items.length === 1) crumb.innerHTML = `<b>${esc(menu.group_name)}</b>`;
      else crumb.innerHTML = menu ? `<span>${esc(menu.group_name)}</span><span class="sep">/</span><b>${esc(menu.name)}</b>` : '<span>工作台</span>';
    }
    const select = document.getElementById('storeSelect');
    if (select) select.addEventListener('change', () => {
      state.storeId = select.value;
      localStorage.setItem('ls_store', state.storeId);
      if (state.route === '/dashboard' || state.route === '/store/dashboard') renderRoute();
    });
    const userBtn = document.getElementById('userBtn');
    if (userBtn) userBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      document.getElementById('userMenu').classList.toggle('open');
    });
  }

  function bindShellEvents() {
    document.getElementById('menuToggle')?.addEventListener('click', () => document.getElementById('sidebar').classList.toggle('open'));
    document.getElementById('navScroll')?.addEventListener('click', (e) => {
      const head = e.target.closest('[data-group]');
      if (head) {
        const name = head.dataset.group;
        if (state.openGroups.has(name)) state.openGroups.delete(name);
        else state.openGroups.add(name);
        renderSidebar();
        return;
      }
      const item = e.target.closest('[data-route]');
      if (item) { e.preventDefault(); navigate(item.dataset.route); }
    });
    const search = document.getElementById('menuSearch');
    if (search) {
      search.value = state.search;
      search.addEventListener('input', () => { state.search = search.value; renderSidebar(); });
    }
    document.addEventListener('click', (e) => {
      const menu = document.getElementById('userMenu');
      if (menu && !e.target.closest('#userMenu') && !e.target.closest('#userBtn')) menu.classList.remove('open');
    });
    document.querySelectorAll('[data-logout]').forEach((btn) => btn.addEventListener('click', logout));
    window.onpopstate = () => {
      state.route = location.pathname;
      const m = state.menuByRoute.get(state.route);
      if (m) state.openGroups.add(m.group_name);
      renderSidebar(); renderTopbar(); renderRoute();
    };
  }

  function navigate(path, replace = false) {
    if (path === state.route && location.pathname === path) return;
    state.route = path;
    if (replace) history.replaceState({}, '', path);
    else history.pushState({}, '', path);
    const menu = state.menuByRoute.get(path);
    if (menu) state.openGroups.add(menu.group_name);
    renderSidebar(); renderTopbar(); renderRoute();
    document.getElementById('sidebar')?.classList.remove('open');
    document.getElementById('content')?.scrollTo(0, 0);
  }

  function logout() {
    clearSession();
    state.route = '/';
    history.replaceState({}, '', '/');
    renderLogin();
  }

  function renderRoute() {
    const content = document.getElementById('content');
    if (!content) return;
    let path = location.pathname;
    if (path === '/' || path === '') {
      path = state.home;
      state.route = path;
      history.replaceState({}, '', path);
    }
    state.route = path;
    const productForm = path === '/basedata/product/form';
    if (productForm) state.route = '/basedata/product';
    const applyForm = path === '/basedata/product/new-apply/form';
    if (applyForm) state.route = '/basedata/product/new-apply';
    renderTopbar();
    if (productForm) {
      const pm = state.menuByRoute.get('/basedata/product');
      if (!pm) { renderForbidden(); return; }
      state.openGroups.add(pm.group_name);
      renderSidebar();
      return renderProductFormPage(pm);
    }
    if (applyForm) {
      const am = state.menuByRoute.get('/basedata/product/new-apply');
      if (!am) { renderForbidden(); return; }
      state.openGroups.add(am.group_name);
      renderSidebar();
      return renderApplyFormPage(am);
    }
    let menu = state.menuByRoute.get(path);
    if (!menu) {
      // Try canonical route (e.g. /basedata/store/list → /basedata/store)
      menu = state.menuByRoute.get(path.replace(/\/list$/, ''));
    }
    if (!menu) { renderForbidden(); return; }
    state.openGroups.add(menu.group_name);
    renderSidebar();
    if (path === '/dashboard' || path === '/store/dashboard') return renderDashboard(menu);
    if (path === '/platform/dashboard') return renderPlatformDashboard(menu);
    if (path === '/platform/tenant') return renderTenantList(menu);
    if (path === '/platform/tenant/create') return renderTenantCreate(menu);
    if (path === '/store/pos') return renderPos(menu);
    if (path === '/basedata/store' || path === '/basedata/store/list') return renderStorePage(menu);
    if (path === '/basedata/store/area') return renderAreaPage(menu);
    if (path === '/basedata/product') return renderProductPage(menu);
    if (path === '/basedata/product/group-template') return renderGroupTemplatePage(menu);
    if (path === '/basedata/product/new-apply') return renderApplyPage(menu);
    if (path === '/basedata/product/category') return renderCategoryPage(menu);
    return renderPlaceholder(menu);
  }

  function renderForbidden() {
    const content = document.getElementById('content');
    content.innerHTML = `<div class="error-page"><div>
      <div class="code">403</div><h1>无权访问该页面</h1>
      <p>当前角色「${esc(state.profile?.role.name || '')}」未获得此路由的菜单权限，路由守卫已拦截。<br>可通过左侧菜单访问已授权模块。</p>
      <div class="actions"><button class="btn btn-primary" id="goHome">返回工作台首页</button>
        <button class="btn btn-secondary" data-logout>切换账号</button></div>
    </div></div>`;
    document.getElementById('goHome')?.addEventListener('click', () => navigate(state.home));
    content.querySelectorAll('[data-logout]').forEach((b) => b.addEventListener('click', logout));
  }

  /* dashboard */
  function renderDashboard(menu) {
    const content = document.getElementById('content');
    const p = state.profile;
    const isStore = p.role.scope === 'STORE';
    const storeName = isStore ? (p.stores[0]?.store_name || '本门店') : `${p.stores.length} 家门店`;
    const ranges = [{ k: 'today', t: '今日' }, { k: '7d', t: '近 7 日' }, { k: '30d', t: '近 30 日' }];
    const storeOptions = [`<option value="all" ${state.storeId === 'all' ? 'selected' : ''}>全部门店</option>`]
      .concat(p.stores.map((s) => `<option value="${s.id}" ${state.storeId === String(s.id) ? 'selected' : ''}>${esc(s.store_name)}</option>`)).join('');
    const lineOptions = ['门店零售', 'O2O外卖', '批发']
      .map((l) => `<option value="${l}" ${state.bizLine === l ? 'selected' : ''}>${l}</option>`).join('');
    content.innerHTML = `
      <div class="page">
        <div class="page-head">
          <div><div class="eyebrow">${esc(menu.group_name)}</div>
            <h1>${isStore ? '本店经营概况' : '经营概况'}</h1>
            <p>${isStore ? '仅展示当前门店的经营数据，数据范围由后端强制过滤，无法通过参数访问其他门店。' : '汇总全部门店的实售、客流、会员与退款指标，支持按门店、业务线与时间维度筛选。'}</p></div>
          <div class="head-actions"><span class="badge green">实时看板</span><span class="badge">${esc(p.role.name)}</span></div>
        </div>
        <div class="toolbar">
          <div class="segmented" id="rangeSeg">${ranges.map((r) => `<button type="button" data-range="${r.k}" class="${state.range === r.k ? 'active' : ''}">${r.t}</button>`).join('')}</div>
          ${isStore ? '' : `<span class="store-select-wrap">${icon('store')}<select class="store-select" id="dashStoreSelect">${storeOptions}</select></span>`}
          <span class="store-select-wrap">${icon('layers')}<select class="store-select" id="lineSelect"><option value="all" ${state.bizLine === 'all' ? 'selected' : ''}>全部业务线</option>${lineOptions}</select></span>
          <span class="muted" style="font-size:12px">数据范围：${esc(isStore ? storeName : (state.storeId === 'all' ? '全部门店' : (p.stores.find((s) => String(s.id) === state.storeId)?.store_name || '全部门店')))}</span>
          <span class="muted" style="font-size:12px;margin-left:auto">更新于 ${new Date().toLocaleTimeString('zh-CN', { hour12: false })}</span>
        </div>
        <div class="scope-card">
          <div class="scope-icon">${icon(isStore ? 'lock' : 'shield')}</div>
          <div class="scope-copy"><b>${isStore ? `数据范围：仅本门店 · ${esc(storeName)}` : `数据范围：本租户全部门店 · ${esc(storeName)}`}</b>
            <span>${isStore ? '登录态绑定门店 ID，后端对所有查询追加门店条件；跨店参数将返回 403。' : '总部运营可跨店汇总查看，所有查询均限定在当前租户独立 Schema 内。'}</span></div>
          <div class="scope-actions"><span class="badge green">数据隔离已开启</span>
            ${isStore ? '<button class="btn btn-secondary btn-sm" data-action="scope-check">模拟越权访问其他门店</button>' : ''}</div>
          <div class="scope-result" id="scopeResult"></div>
        </div>
        <div id="dashBody"><div class="panel"><div class="loading-block"><div class="spinner"></div>正在加载经营数据…</div></div></div>
        <div class="footnote"><span>经营指标按订单创建时间统计，退款单独计列；日环比对比上一等长周期。</span><span>链店云 · Phase 1 底座预览</span></div>
      </div>`;
    document.querySelectorAll('#rangeSeg [data-range]').forEach((btn) => btn.addEventListener('click', () => {
      state.range = btn.dataset.range;
      document.querySelectorAll('#rangeSeg [data-range]').forEach((b) => b.classList.toggle('active', b === btn));
      loadDashboard();
    }));
    const dashStore = document.getElementById('dashStoreSelect');
    if (dashStore) dashStore.addEventListener('change', () => {
      state.storeId = dashStore.value;
      localStorage.setItem('ls_store', state.storeId);
      renderTopbar();
      renderDashboard(menu);
    });
    const lineSelect = document.getElementById('lineSelect');
    if (lineSelect) lineSelect.addEventListener('change', () => {
      state.bizLine = lineSelect.value;
      loadDashboard();
    });
    bindScopeCheck();
    loadDashboard();
  }

  async function loadDashboard() {
    const body = document.getElementById('dashBody');
    if (!body) return;
    body.innerHTML = '<div class="panel"><div class="loading-block"><div class="spinner"></div>正在加载经营数据…</div></div>';
    const params = new URLSearchParams({ range: state.range, rankDim: state.rankDim, rankMetric: state.rankMetric });
    if (state.profile.role.scope !== 'STORE' && state.storeId !== 'all') params.set('storeId', state.storeId);
    if (state.bizLine !== 'all') params.set('bizLine', state.bizLine);
    try {
      state.dashboard = await api('/api/dashboard/overview?' + params.toString());
      renderDashboardData(state.dashboard);
    } catch (err) {
      body.innerHTML = `<div class="panel"><div class="loading-block"><div style="color:var(--red);font-weight:600">${esc(err.message)}</div><button class="btn btn-secondary btn-sm" id="retryDash">重新加载</button></div></div>`;
      document.getElementById('retryDash')?.addEventListener('click', loadDashboard);
    }
  }

  function kpiCard(k) {
    const moneyKeys = ['sales', 'revenue', 'refund', 'recharge', 'stored_pay', 'avg'];
    const value = moneyKeys.includes(k.key) ? money(k.value) : num(k.value);
    const d = k.delta;
    const cls = d == null || d === 0 ? 'flat' : d > 0 ? 'up' : 'down';
    const txt = d == null ? '—' : `${d > 0 ? '+' : ''}${d}%`;
    return `<div class="kpi-card"><div class="kpi-label"><i></i>${esc(k.label)}</div>
      <div class="kpi-value">${value}<small>${esc(k.unit)}</small></div>
      <div class="kpi-foot"><span class="delta ${cls}">${txt}</span><span>${state.range === 'today' ? '日环比' : '较上期'}</span></div></div>`;
  }

  function compact(v) {
    if (v >= 10000) return (v / 10000).toFixed(1).replace(/\.0$/, '') + '万';
    if (v >= 1000) return (v / 1000).toFixed(1).replace(/\.0$/, '') + 'k';
    return String(Math.round(v));
  }

  function lineChart(labels, values) {
    const w = 760, h = 252, pl = 52, pr = 16, pt = 16, pb = 32;
    const rawMax = Math.max(...values, 1);
    const step = Math.max(1, Math.pow(10, Math.floor(Math.log10(rawMax))) / 2);
    const maxY = Math.ceil(rawMax / step) * step || 1;
    const n = Math.max(labels.length, 2);
    const x = (i) => pl + (i * (w - pl - pr)) / (n - 1);
    const y = (v) => h - pb - (v / maxY) * (h - pt - pb);
    let grid = '';
    for (let i = 0; i <= 4; i += 1) {
      const gy = pt + ((h - pt - pb) * i) / 4;
      grid += `<line x1="${pl}" y1="${gy}" x2="${w - pr}" y2="${gy}" stroke="#eef1f6" stroke-width="1"/>`;
      grid += `<text x="${pl - 9}" y="${gy + 3.5}" text-anchor="end" fill="#98a2b3" font-size="10">${compact(maxY * (1 - i / 4))}</text>`;
    }
    const pts = values.map((v, i) => [x(i), y(v)]);
    const poly = pts.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
    const area = `M ${pl},${h - pb} L ${poly.replace(/ /g, ' L ')} L ${x(values.length - 1)},${h - pb} Z`;
    const labelStep = Math.max(1, Math.ceil(labels.length / 8));
    const xLabels = labels.map((l, i) => (i % labelStep === 0 || i === labels.length - 1)
      ? `<text x="${x(i)}" y="${h - 10}" text-anchor="middle" fill="#98a2b3" font-size="10">${esc(l)}</text>` : '').join('');
    const dots = pts.map((p, i) => `<circle cx="${p[0]}" cy="${p[1]}" r="3" fill="#fff" stroke="#4f46e5" stroke-width="2"><title>${esc(labels[i])}：${money(values[i])}</title></circle>`).join('');
    return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="营业趋势">
      <defs><linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#6366f1" stop-opacity=".26"/><stop offset="100%" stop-color="#6366f1" stop-opacity="0"/>
      </linearGradient></defs>${grid}
      <path d="${area}" fill="url(#areaGrad)"/>
      <polyline points="${poly}" fill="none" stroke="#4f46e5" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>
      ${dots}${xLabels}</svg>`;
  }

  function trafficChart(labels, orders, avg) {
    const w = 760, h = 250, pl = 44, pr = 54, pt = 16, pb = 32;
    const maxO = Math.max(...orders, 1);
    const maxA = Math.max(...avg, 1);
    const n = Math.max(labels.length, 2);
    const x = (i) => pl + (i * (w - pl - pr)) / (n - 1);
    const yO = (v) => h - pb - (v / maxO) * (h - pt - pb);
    const yA = (v) => h - pb - (v / maxA) * (h - pt - pb);
    let grid = '';
    for (let i = 0; i <= 4; i += 1) {
      const gy = pt + ((h - pt - pb) * i) / 4;
      grid += `<line x1="${pl}" y1="${gy}" x2="${w - pr}" y2="${gy}" stroke="#eef1f6" stroke-width="1"/>`;
      grid += `<text x="${pl - 8}" y="${gy + 3.5}" text-anchor="end" fill="#98a2b3" font-size="10">${Math.round(maxO * (1 - i / 4))}</text>`;
      grid += `<text x="${w - pr + 8}" y="${gy + 3.5}" fill="#98a2b3" font-size="10">${compact(maxA * (1 - i / 4))}</text>`;
    }
    const slot = (w - pl - pr) / Math.max(n - 1, 1);
    const bw = Math.max(5, Math.min(30, slot * 0.46));
    const bars = orders.map((v, i) => {
      const bx = x(i) - bw / 2;
      const by = yO(v);
      return `<rect x="${bx.toFixed(1)}" y="${by.toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(1, h - pb - by).toFixed(1)}" rx="3" fill="#c7d2fe"><title>${esc(labels[i])} 客流量：${v} 单</title></rect>`;
    }).join('');
    const pts = avg.map((v, i) => [x(i), yA(v)]);
    const poly = pts.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
    const dots = pts.map((p, i) => `<circle cx="${p[0]}" cy="${p[1]}" r="3" fill="#fff" stroke="#f59e0b" stroke-width="2"><title>${esc(labels[i])} 客单价：${money(avg[i])}</title></circle>`).join('');
    const labelStep = Math.max(1, Math.ceil(labels.length / 8));
    const xLabels = labels.map((l, i) => (i % labelStep === 0 || i === labels.length - 1)
      ? `<text x="${x(i)}" y="${h - 10}" text-anchor="middle" fill="#98a2b3" font-size="10">${esc(l)}</text>` : '').join('');
    return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="客单价与客流量趋势">${grid}${bars}
      <polyline points="${poly}" fill="none" stroke="#f59e0b" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>${dots}${xLabels}</svg>`;
  }

  const PAY_COLORS = ['#4f46e5', '#06b6d4', '#f59e0b', '#10b981', '#94a3b8', '#ec4899'];

  function donutChart(payments) {
    const total = payments.reduce((s, p) => s + p.value, 0) || 1;
    const r = 54, cx = 80, cy = 80, c = 2 * Math.PI * r;
    let offset = 0;
    const arcs = payments.map((p, i) => {
      const len = (p.value / total) * c;
      const seg = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${PAY_COLORS[i % PAY_COLORS.length]}" stroke-width="15" stroke-dasharray="${Math.max(0, len - 2)} ${c - len + 2}" stroke-dashoffset="${-offset}" transform="rotate(-90 ${cx} ${cy})"><title>${esc(p.name)}：${money(p.value)}</title></circle>`;
      offset += len;
      return seg;
    }).join('');
    return `<svg viewBox="0 0 160 160" role="img" aria-label="付款方式占比">
      <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="#f2f4f7" stroke-width="15"/>${arcs}
      <text x="${cx}" y="${cy - 2}" text-anchor="middle" fill="#101828" font-size="15" font-weight="700">${compact(total)}</text>
      <text x="${cx}" y="${cy + 15}" text-anchor="middle" fill="#98a2b3" font-size="9.5">实收金额</text></svg>`;
  }

  function paymentLegend(payments) {
    const total = payments.reduce((s, p) => s + p.value, 0) || 1;
    return `<div class="chart-legend" style="flex-direction:column;align-items:stretch;gap:8px">${payments.map((p, i) => `
      <div class="legend-item" style="justify-content:space-between;flex-wrap:nowrap">
        <span style="display:flex;align-items:center;gap:7px;white-space:nowrap"><i style="background:${PAY_COLORS[i % PAY_COLORS.length]}"></i>${esc(p.name)}</span>
        <span style="white-space:nowrap"><b>${money(p.value)}</b><span style="margin-left:6px;color:var(--soft)">${(p.value / total * 100).toFixed(1)}%</span></span>
      </div>`).join('')}</div>`;
  }

  function renderDashboardData(data) {
    const body = document.getElementById('dashBody');
    const payments = data.payments || [];
    const ranking = data.ranking || { title: '排行', items: [], metric: 'amount' };
    const traffic = data.traffic || { labels: [], orders: [], avg: [] };
    const metric = ranking.metric || 'amount';
    const valOf = (it) => (metric === 'qty' ? it.qty : it.amount);
    const maxRank = Math.max(...ranking.items.map(valOf), 1);
    const dimBtn = (dim, label) => `<button type="button" data-dim="${dim}" class="${state.rankDim === dim ? 'active' : ''}">${label}</button>`;
    const metricBtn = (m, label) => `<button type="button" data-metric="${m}" class="${state.rankMetric === m ? 'active' : ''}">${label}</button>`;
    body.innerHTML = `
      <div class="kpi-grid">${data.kpis.map(kpiCard).join('')}</div>
      <div class="chart-grid">
        <div class="panel"><div class="panel-head"><h3>${esc(data.trend.title)}</h3><span class="sub">单位：元</span></div>
          <div class="chart-wrap">${lineChart(data.trend.labels, data.trend.values)}</div></div>
        <div class="panel"><div class="panel-head"><h3>付款币种占比</h3><span class="sub">按实收金额</span></div>
          <div class="panel-body" style="padding:14px 16px">
            ${payments.length ? `<div style="display:flex;flex-direction:column;align-items:center;gap:12px">
              <div style="width:148px">${donutChart(payments)}</div><div style="width:100%">${paymentLegend(payments)}</div></div>`
              : '<div class="pos-cart-empty">所选周期暂无支付数据</div>'}</div></div>
      </div>
      <div class="panel chart-full">
        <div class="panel-head"><h3>客单价 / 客流量趋势</h3>
          <span class="sub"><i class="legend-dot" style="background:#c7d2fe"></i>客流量（单）<i class="legend-dot" style="background:#f59e0b"></i>客单价（元）</span></div>
        <div class="chart-wrap">${trafficChart(traffic.labels, traffic.orders, traffic.avg)}</div>
      </div>
      <div class="two-col">
        <div class="panel"><div class="panel-head"><h3>${esc(ranking.title)}</h3>
            <div class="rank-tools"><div class="mini-seg" data-rank-dim>${dimBtn('category', '分类')}${dimBtn('product', '商品')}</div>
              <div class="mini-seg" data-rank-metric>${metricBtn('amount', '金额')}${metricBtn('qty', '数量')}</div></div></div>
          <div class="rank-list">${ranking.items.length ? ranking.items.map((it, i) => `
            <div class="rank-row"><span class="rank-no">${i + 1}</span>
              <span class="rank-name">${esc(it.name)}<span class="rank-sub">${metric === 'qty' ? money(it.amount) : `${num(it.qty)} 件`}</span></span>
              <span class="rank-bar"><i style="width:${Math.max(6, Math.round(valOf(it) / maxRank * 100))}%"></i></span>
              <span class="rank-val">${metric === 'qty' ? `${num(it.qty)} 件` : money(it.amount)}</span></div>`).join('') : '<div class="pos-cart-empty">暂无销售排行数据</div>'}</div></div>
        <div class="panel"><div class="panel-head"><h3>异常 / 待办提醒</h3><span class="sub">${data.todos.length} 项</span></div>
          <div class="todo-list">${data.todos.map((t) => `<div class="todo-row"><span class="todo-dot ${esc(t.level)}"></span>
            <div><div class="todo-title">${esc(t.title)}</div><div class="todo-tag">${esc(t.tag)}</div></div></div>`).join('')}</div></div>
      </div>`;
    body.querySelectorAll('.rank-tools [data-dim]').forEach((b) => b.addEventListener('click', () => {
      state.rankDim = b.dataset.dim;
      loadDashboard();
    }));
    body.querySelectorAll('.rank-tools [data-metric]').forEach((b) => b.addEventListener('click', () => {
      state.rankMetric = b.dataset.metric;
      loadDashboard();
    }));
  }

  function bindScopeCheck() {
    const btn = document.querySelector('[data-action="scope-check"]');
    if (!btn) return;
    btn.addEventListener('click', async () => {
      const own = Number(state.profile.user.store_id);
      const foreign = [1, 2, 3].find((id) => id !== own) || own + 1;
      const box = document.getElementById('scopeResult');
      if (!box) return;
      box.classList.add('show');
      box.innerHTML = '<div class="scope-line ok"><code>RUN</code><span>正在校验门店数据边界…</span></div>';
      const lines = [];
      try {
        const r = await api(`/api/sales/orders?storeId=${own}&limit=1`);
        lines.push({ ok: true, text: `本店 #${own} 请求 200，返回 ${r.orders.length} 条收银流水` });
      } catch (err) { lines.push({ ok: false, text: `本店请求失败：${err.message}` }); }
      try {
        await api(`/api/sales/orders?storeId=${foreign}&limit=1`);
        lines.push({ ok: false, text: `门店 #${foreign} 访问未被拦截，存在数据越权风险` });
      } catch (err) {
        lines.push({ ok: true, text: `跨店访问门店 #${foreign} 被拦截：HTTP ${err.status} · ${err.message}` });
      }
      box.innerHTML = lines.map((l) => `<div class="scope-line ${l.ok ? 'ok' : 'deny'}"><code>${l.ok ? 'PASS' : 'FAIL'}</code><span>${esc(l.text)}</span></div>`).join('');
    });
  }

  /* 门店类型常量 */
  const STORE_TYPES = [
    { n: 0, code: 'HQ', label: '总部' },
    { n: 1, code: 'SELF', label: '自营店' },
    { n: 2, code: 'FRANCHISE', label: '加盟店' },
    { n: 3, code: 'REGION', label: '区域中心' },
    { n: 4, code: 'DC', label: '配送中心' },
    { n: 5, code: 'WH', label: '仓库' },
  ];
  const STORE_CREATE_RULES = {
    HQ: ['SELF', 'FRANCHISE', 'REGION', 'DC', 'WH'],
    SELF: ['WH'],
    FRANCHISE: ['WH'],
    REGION: ['SELF', 'FRANCHISE', 'DC', 'WH'],
    DC: ['SELF', 'WH'],
    WH: [],
  };
  const MEMBER_MODES = [
    { v: 'HQ', label: '使用总部会员' }, { v: 'INDEPENDENT', label: '独立会员' },
  ];
  const CUSTOMER_MODES = [
    { v: 'SHARED', label: '共享客户' }, { v: 'ISOLATED', label: '独立客户' },
  ];
  const SETTLE_MODES = [
    { v: 'HQ', label: '总部统一结算' }, { v: 'SELF', label: '独立结算' }, { v: 'AGENT', label: '总部代结算' },
  ];
  const PRODUCT_MODES = [
    { v: 'HQ', label: '统一管理模式' }, { v: 'MIXED', label: '混合管理模式' },
  ];

  /* 共享状态 */
  const storeView = {
    view: 'store', selected: 0, sortKey: 'code', sortDir: 'asc', collapsed: new Set(),
    stores: [], areas: [], keyword: '', loading: false,
  };
  const areaView = {
    selected: 0, sortKey: 'code', sortDir: 'asc', collapsed: new Set(), areas: [],
  };
  const categoryView = {
    selected: 0, sortKey: 'code', sortDir: 'asc', collapsed: new Set(), categories: [], selectedIds: new Set(),
  };

  function storeTypeOf(n) { return STORE_TYPES.find((t) => t.n === Number(n)) || { label: '未知', code: '?' }; }
  function storeTypeBadge(n) {
    const t = storeTypeOf(n);
    const cls = ({ HQ: 'purple', SELF: 'blue', FRANCHISE: 'green', REGION: 'orange', DC: 'pink', WH: 'gray' })[t.code] || '';
    return `<span class="type-badge ${cls}">${esc(t.label)}</span>`;
  }
  function modeLabel(modes, v) { return (modes.find((m) => m.v === v) || { label: v }).label; }

  /* 通用弹窗 */
  function openModal(innerHTML) {
    const mask = document.createElement('div');
    mask.className = 'modal-mask';
    mask.innerHTML = `<div class="modal">${innerHTML}</div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener('click', (e) => { if (e.target === mask) close(); });
    mask.querySelectorAll('[data-close]').forEach((b) => b.addEventListener('click', close));
    return { mask, close };
  }

  /* === 门店档案 === */
  function storeBtn(pageCode, btnSuffix) {
    return (state.buttonByPage.get(pageCode) || []).some((b) => b.code === `${pageCode}:${btnSuffix}`);
  }

  function storeChildren(parentId, list = storeView.stores) {
    return list.filter((a) => Number(a.parent_id) === Number(parentId))
      .sort((a, b) => String(a.store_no).localeCompare(String(b.store_no)));
  }
  function storeSubtree(selectedId, list = storeView.stores) {
    if (!selectedId) return list.slice();
    const out = [];
    const walk = (id) => {
      const node = list.find((a) => a.id === id);
      if (node) out.push(node);
      storeChildren(id, list).forEach((c) => walk(c.id));
    };
    walk(selectedId);
    return out;
  }
  function areaChildren(parentId, list = storeView.areas) {
    return list.filter((a) => Number(a.parent_id) === Number(parentId))
      .sort((a, b) => String(a.area_code).localeCompare(String(b.area_code)));
  }
  function areaSubtree(selectedId, list = storeView.areas) {
    if (!selectedId) return list.slice();
    const out = [];
    const walk = (id) => {
      const node = list.find((a) => a.id === id);
      if (node) out.push(node);
      areaChildren(id, list).forEach((c) => walk(c.id));
    };
    walk(selectedId);
    return out;
  }

  async function renderStorePage(menu) {
    const content = document.getElementById('content');
    content.innerHTML = `
      <div class="page">
        <div class="page-head">
          <div><div class="eyebrow">${esc(menu.group_name)}</div><h1>门店档案</h1>
            <p>管理本租户全部门店（支持无限多级），左侧可按门店树 / 区域树浏览。双击门店进入详情。</p></div>
          <div class="head-actions">
            ${storeBtn('basedata:store:list', 'import') ? `<button class="btn btn-secondary" id="storeImport">${icon('archive')}批量导入</button>` : ''}
            ${storeBtn('basedata:store:list', 'add') ? `<button class="btn btn-primary" id="storeAdd">${icon('plus')}新增门店</button>` : ''}
          </div>
        </div>
        <div class="store-layout">
          <aside class="panel store-tree">
            <div class="panel-head view-switch">
              <button class="tab ${storeView.view === 'store' ? 'on' : ''}" data-view="store">${icon('folder')}门店树</button>
              <button class="tab ${storeView.view === 'area' ? 'on' : ''}" data-view="area">${icon('map')}区域树</button>
              <span class="sub" id="storeTreeCount"></span>
            </div>
            <div class="store-tree-body" id="storeTree"><div class="loading-block"><div class="spinner"></div>正在加载…</div></div>
          </aside>
          <section class="panel store-list">
            <div class="panel-head">
              <h3 id="storeListTitle">全部门店</h3>
              <div class="list-tools">
                <input class="input search" id="storeKeyword" placeholder="搜索门店名称 / 编码">
                <span class="sub" id="storeListSub"></span>
              </div>
            </div>
            <div id="storeTableWrap"><div class="loading-block"><div class="spinner"></div>正在加载门店…</div></div>
          </section>
        </div>
      </div>`;
    document.getElementById('storeAdd')?.addEventListener('click', () => openStoreForm(null));
    document.getElementById('storeImport')?.addEventListener('click', openStoreImport);
    document.querySelectorAll('[data-view]').forEach((b) => b.addEventListener('click', () => {
      storeView.view = b.dataset.view; storeView.selected = 0; renderStoreTree(); renderStoreTable();
      document.querySelectorAll('[data-view]').forEach((x) => x.classList.toggle('on', x === b));
    }));
    let keywordTimer;
    document.getElementById('storeKeyword')?.addEventListener('input', (e) => {
      clearTimeout(keywordTimer);
      keywordTimer = setTimeout(() => { storeView.keyword = e.target.value.trim(); renderStoreTable(); }, 200);
    });
    await loadStores();
  }

  async function loadStores() {
    storeView.loading = true;
    const tree = document.getElementById('storeTree');
    try {
      const [sd, ad] = await Promise.all([
        api('/api/basedata/stores'),
        api('/api/basedata/areas').catch(() => ({ areas: [] })),
      ]);
      storeView.stores = sd.stores || [];
      storeView.areas = ad.areas || [];
      if (storeView.selected && !storeView.stores.some((s) => s.id === storeView.selected)) storeView.selected = 0;
      if (!storeView.areas.length) storeView.areas = [{ id: 0, parent_id: 0, area_code: 'DEFAULT', area_name: '默认区域', remark: '' }];
      renderStoreTree();
      renderStoreTable();
    } catch (err) {
      if (tree) tree.innerHTML = `<div class="area-empty">${esc(err.message)}</div>`;
      const wrap = document.getElementById('storeTableWrap');
      if (wrap) wrap.innerHTML = `<div class="area-empty">${esc(err.message)}</div>`;
    } finally { storeView.loading = false; }
  }

  function storeNodeHTML(s, depth) {
    const kids = storeChildren(s.id);
    const collapsed = storeView.collapsed.has(s.id);
    return `<div class="area-node">
      <div class="area-node-row ${storeView.selected === s.id ? 'active' : ''}" data-store-id="${s.id}" style="padding-left:${10 + depth * 16}px">
        ${kids.length ? `<button type="button" class="tree-caret ${collapsed ? '' : 'open'}" data-toggle="${s.id}">${icon('chevron')}</button>` : '<span class="tree-caret placeholder"></span>'}
        <span class="tree-label">[${esc(s.store_no)}]${esc(s.store_name)}</span>
        <span class="tree-count">${esc(s.store_type_label)}</span>
      </div>
      ${kids.length && !collapsed ? `<div class="area-node-children">${kids.map((k) => storeNodeHTML(k, depth + 1)).join('')}</div>` : ''}
    </div>`;
  }

  function areaNodeHTML(a, depth) {
    const kids = areaChildren(a.id);
    const collapsed = storeView.collapsed.has(a.id);
    const count = storeView.stores.filter((s) => {
      let ok = false;
      const walk = (id) => { if (id === a.id) ok = true; areaChildren(id).forEach((c) => walk(c.id)); };
      walk(a.id);
      let aid = s.area_id || 0;
      const arow = storeView.areas.find((x) => x.id === aid);
      return arow && areaSubtree(a.id).some((t) => t.id === arow.id);
    }).length;
    return `<div class="area-node">
      <div class="area-node-row ${storeView.selected === a.id ? 'active' : ''}" data-area-id="${a.id}" style="padding-left:${10 + depth * 16}px">
        ${kids.length ? `<button type="button" class="tree-caret ${collapsed ? '' : 'open'}" data-toggle="${a.id}">${icon('chevron')}</button>` : '<span class="tree-caret placeholder"></span>'}
        <span class="tree-label">[${esc(a.area_code)}]${esc(a.area_name)}</span>
        <span class="tree-count">${count}</span>
      </div>
      ${kids.length && !collapsed ? `<div class="area-node-children">${kids.map((k) => areaNodeHTML(k, depth + 1)).join('')}</div>` : ''}
    </div>`;
  }

  function renderStoreTree() {
    const tree = document.getElementById('storeTree');
    if (!tree) return;
    const count = document.getElementById('storeTreeCount');
    if (storeView.view === 'store') {
      const total = storeView.stores.length;
      if (count) count.textContent = `共 ${total} 家门店`;
      tree.innerHTML = `<div class="area-node">
        <div class="area-node-row ${storeView.selected === 0 ? 'active' : ''}" data-store-id="0" style="padding-left:10px">
          <span class="tree-caret placeholder"></span><span class="tree-label">全部门店</span><span class="tree-count">${total}</span>
        </div>
        <div class="area-node-children">${storeChildren(0).map((k) => storeNodeHTML(k, 1)).join('')}</div>
      </div>`;
      tree.onclick = (e) => {
        const caret = e.target.closest('[data-toggle]');
        if (caret) { const id = Number(caret.dataset.toggle); storeView.collapsed.has(id) ? storeView.collapsed.delete(id) : storeView.collapsed.add(id); renderStoreTree(); return; }
        const row = e.target.closest('[data-store-id]');
        if (row) { storeView.selected = Number(row.dataset.storeId); renderStoreTree(); renderStoreTable(); }
      };
    } else {
      const total = storeView.areas.length;
      if (count) count.textContent = `共 ${total} 个区域`;
      tree.innerHTML = `<div class="area-node">
        <div class="area-node-row ${storeView.selected === 0 ? 'active' : ''}" data-area-id="0" style="padding-left:10px">
          <span class="tree-caret placeholder"></span><span class="tree-label">全部区域</span><span class="tree-count">${storeView.stores.length}</span>
        </div>
        <div class="area-node-children">${areaChildren(0).map((k) => areaNodeHTML(k, 1)).join('')}</div>
      </div>`;
      tree.onclick = (e) => {
        const caret = e.target.closest('[data-toggle]');
        if (caret) { const id = Number(caret.dataset.toggle); storeView.collapsed.has(id) ? storeView.collapsed.delete(id) : storeView.collapsed.add(id); renderStoreTree(); return; }
        const row = e.target.closest('[data-area-id]');
        if (row) { storeView.selected = Number(row.dataset.areaId); renderStoreTree(); renderStoreTable(); }
      };
    }
  }

  function renderStoreTable() {
    const wrap = document.getElementById('storeTableWrap');
    if (!wrap) return;
    let rows;
    if (storeView.view === 'store') {
      rows = storeSubtree(storeView.selected || 0);
    } else {
      let aid = storeView.selected || 0;
      const ids = new Set([...areaSubtree(aid).map((a) => a.id)]);
      rows = storeView.stores.filter((s) => ids.has(s.area_id || 0));
    }
    const kw = storeView.keyword;
    if (kw) rows = rows.filter((s) => s.store_no.includes(kw) || s.store_name.includes(kw));
    const key = storeView.sortKey;
    const dir = storeView.sortDir === 'asc' ? 1 : -1;
    rows.sort((a, b) => {
      if (key === 'code') return String(a.store_no).localeCompare(String(b.store_no)) * dir;
      if (key === 'name') return String(a.store_name).localeCompare(String(b.store_name), 'zh-CN') * dir;
      return String(a.store_type_label).localeCompare(String(b.store_type_label)) * dir;
    });
    const title = document.getElementById('storeListTitle');
    const sub = document.getElementById('storeListSub');
    if (storeView.view === 'store') {
      const node = storeView.stores.find((s) => s.id === storeView.selected);
      title.textContent = node ? `[${node.store_no}]${node.store_name}` : '全部门店';
    } else {
      const node = storeView.areas.find((a) => a.id === storeView.selected);
      title.textContent = node ? `[${node.area_code}]${node.area_name}` : '全部区域';
    }
    if (sub) sub.textContent = `共 ${rows.length} 条 · 按${key === 'code' ? '门店编码' : key === 'name' ? '门店名称' : '门店类型'}${dir === 1 ? '正序' : '倒序'}`;
    const arrow = (k) => (storeView.sortKey === k ? (storeView.sortDir === 'asc' ? ' ↑' : ' ↓') : '');
    const canEdit = storeBtn('basedata:store:list', 'edit');
    const canDel = storeBtn('basedata:store:list', 'delete');
    wrap.innerHTML = `<div class="table-wrap"><table class="data store-table">
      <thead><tr>
        <th style="width:56px">序号</th>
        <th class="sortable" data-sort="code">门店编码${arrow('code')}</th>
        <th class="sortable" data-sort="name">门店名称${arrow('name')}</th>
        <th class="sortable" data-sort="type">门店类型${arrow('type')}</th>
        <th>联系人</th><th>手机</th><th>区域</th><th>上级机构</th><th>创建人</th><th>创建时间</th><th>状态</th>
        ${canEdit || canDel ? '<th class="t-right">操作</th>' : ''}
      </tr></thead>
      <tbody>${rows.length ? rows.map((s, i) => `<tr data-row="${s.id}">
        <td class="t-num">${i + 1}</td>
        <td class="t-strong">${esc(s.store_no)}</td>
        <td class="t-link">${esc(s.store_name)}</td>
        <td>${storeTypeBadge(s.store_type)}</td>
        <td>${esc(s.contact_name || '-')}</td>
        <td>${esc(s.contact_phone || '-')}</td>
        <td>${esc(s.area_label || '-')}</td>
        <td>${esc(s.parent_label || '-')}</td>
        <td>${esc(s.creator || '-')}</td>
        <td class="mono">${esc(s.created_at || '-')}</td>
        <td>${s.status ? '<span class="type-badge green">启用</span>' : '<span class="type-badge gray">停用</span>'}</td>
        ${canEdit || canDel ? `<td class="t-right">${canEdit ? `<button class="link-btn" data-edit="${s.id}">编辑</button>` : ''}${canDel ? `<button class="link-btn danger" data-del="${s.id}">删除</button>` : ''}</td>` : ''}
      </tr>`).join('') : `<tr><td colspan="${canEdit || canDel ? 12 : 11}"><div class="pos-cart-empty">当前范围暂无门店</div></td></tr>`}</tbody>
    </table></div>`;
    wrap.querySelectorAll('[data-sort]').forEach((th) => th.addEventListener('click', () => {
      const k = th.dataset.sort;
      if (storeView.sortKey === k) storeView.sortDir = storeView.sortDir === 'asc' ? 'desc' : 'asc';
      else { storeView.sortKey = k; storeView.sortDir = 'asc'; }
      renderStoreTable();
    }));
    wrap.querySelectorAll('[data-edit]').forEach((b) => b.addEventListener('click', (e) => { e.stopPropagation(); openStoreForm(Number(b.dataset.edit)); }));
    wrap.querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', (e) => { e.stopPropagation(); deleteStore(Number(b.dataset.del)); }));
    wrap.querySelectorAll('[data-row]').forEach((tr) => tr.addEventListener('dblclick', () => navigateStoreDetail(Number(tr.dataset.row))));
  }

  function openStoreForm(storeId) {
    const s = storeId ? storeView.stores.find((x) => x.id === storeId) : null;
    const isHq = s && s.store_type === 0 && s.parent_id === 0;
    const storeType = s ? Number(s.store_type) : 1;
    const parentId = s ? s.parent_id : (storeView.view === 'store' ? storeView.selected || 0 : 0);
    const parentCodeOf = (pid) => {
      const p = storeView.stores.find((x) => x.id === Number(pid));
      return p ? storeTypeOf(p.store_type).code : 'HQ';
    };
    const typeOptionsFor = (pcode, selected) => {
      const allowedCodes = STORE_CREATE_RULES[pcode] || [];
      const allowedTypes = STORE_TYPES.filter((t) => allowedCodes.includes(t.code));
      return allowedTypes.length
        ? allowedTypes.map((t) => `<option value="${t.n}" ${selected === t.n ? 'selected' : ''}>${t.label}</option>`).join('')
        : '<option value="">无可创建类型</option>';
    };
    const typeOpts = isHq
      ? `<option value="0">总部（根节点，仅展示）</option>`
      : typeOptionsFor(parentCodeOf(parentId), storeType);
    const areaOpts = ['<option value="0">默认区域</option>']
      .concat(storeView.areas.filter((a) => a.id !== (s ? s.id : -1)).map((a) => `<option value="${a.id}" ${s && Number(s.area_id) === a.id ? 'selected' : ''}>${esc(a.area_name)}</option>`)).join('');
    const parentOpts = ['<option value="0">根节点（总部）</option>']
      .concat(storeView.stores.filter((x) => x.id !== (s ? s.id : -1) && !(s && storeSubtree(s.id).some((t) => t.id === x.id)))
        .map((x) => `<option value="${x.id}" ${parentId === x.id ? 'selected' : ''}>${esc(x.store_name)}</option>`)).join('');
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>${s ? '编辑门店' : '新增门店'}</h3><button type="button" class="modal-x" data-close>×</button></div>
      <form id="storeForm" autocomplete="off">
        <div class="modal-body">
          <div class="form-error" id="storeFormError"></div>
          <div class="form-grid-2">
            <div class="field"><label>门店编码</label><input class="input" name="storeNo" placeholder="如 S001" required value="${s ? esc(s.store_no) : ''}" ${isHq ? 'readonly' : ''}></div>
            <div class="field"><label>门店名称</label><input class="input" name="storeName" required value="${s ? esc(s.store_name) : ''}"></div>
            <div class="field"><label>门店类型</label><select class="input" name="storeType" ${isHq ? 'disabled' : ''}>${typeOpts}</select></div>
            <div class="field"><label>上级门店</label><select class="input" name="parentId" ${isHq ? 'disabled' : ''}>${isHq ? '<option value="0">根节点</option>' : parentOpts}</select></div>
            <div class="field"><label>所属区域</label><select class="input" name="areaId">${areaOpts}</select></div>
            <div class="field"><label>配送发货门店</label><select class="input" name="shipStoreId"><option value="0">无（默认本店发货）</option>${storeView.stores.filter((x) => x.id !== (s ? s.id : -1)).map((x) => `<option value="${x.id}" ${s && Number(s.ship_store_id) === x.id ? 'selected' : ''}>${esc(x.store_name)}</option>`).join('')}</select></div>
            <div class="field"><label>联系人</label><input class="input" name="contactName" value="${s ? esc(s.contact_name || '') : ''}"></div>
            <div class="field"><label>手机</label><input class="input" name="contactPhone" value="${s ? esc(s.contact_phone || '') : ''}"></div>
          </div>
          <div class="field"><label>门店地址</label><input class="input" name="address" value="${s ? esc(s.address || '') : ''}"></div>
          <div class="form-grid-2">
            <div class="field"><label>纬度</label><input class="input" name="latitude" value="${s ? (s.latitude || 0) : 0}"></div>
            <div class="field"><label>经度</label><input class="input" name="longitude" value="${s ? (s.longitude || 0) : 0}"></div>
          </div>
          <h4 style="margin:16px 0 8px;font-size:13px;color:#1e293b;font-weight:600">业务管控</h4>
          <div class="form-grid-2">
            <div class="field"><label>门店会员</label><select class="input" name="memberMode">${MEMBER_MODES.map((o) => `<option value="${o.v}" ${s && s.member_mode === o.v ? 'selected' : ''}>${o.label}</option>`).join('')}</select></div>
            <div class="field"><label>门店客户</label><select class="input" name="customerMode">${CUSTOMER_MODES.map((o) => `<option value="${o.v}" ${s && s.customer_mode === o.v ? 'selected' : ''}>${o.label}</option>`).join('')}</select></div>
            <div class="field"><label>门店供应商</label><select class="input" name="supplierMode">${CUSTOMER_MODES.map((o) => `<option value="${o.v}" ${s && s.supplier_mode === o.v ? 'selected' : ''}>${o.label}</option>`).join('')}</select></div>
            <div class="field"><label>客户结算（批发）</label><select class="input" name="customerSettleMode">${SETTLE_MODES.map((o) => `<option value="${o.v}" ${s && s.customer_settle_mode === o.v ? 'selected' : ''}>${o.label}</option>`).join('')}</select></div>
            <div class="field"><label>供应商结算（采购配送）</label><select class="input" name="supplierSettleMode">${SETTLE_MODES.map((o) => `<option value="${o.v}" ${s && s.supplier_settle_mode === o.v ? 'selected' : ''}>${o.label}</option>`).join('')}</select></div>
            <div class="field"><label>商品管理模式</label><select class="input" name="productMode">${PRODUCT_MODES.map((o) => `<option value="${o.v}" ${s && s.product_mode === o.v ? 'selected' : ''}>${o.label}</option>`).join('')}</select></div>
          </div>
        </div>
        <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button>
          <button type="submit" class="btn btn-primary">${s ? '保存' : '创建'}</button></div>
      </form>`);
    const form = mask.querySelector('#storeForm');
    if (!isHq) {
      const parentSel = form.querySelector('[name="parentId"]');
      const typeSel = form.querySelector('[name="storeType"]');
      parentSel?.addEventListener('change', () => {
        typeSel.innerHTML = typeOptionsFor(parentCodeOf(parentSel.value), Number(typeSel.value));
      });
    }
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      const payload = {
        parentId: Number(fd.get('parentId') || 0),
        areaId: Number(fd.get('areaId') || 0),
        shipStoreId: Number(fd.get('shipStoreId') || 0),
        storeNo: fd.get('storeNo').toUpperCase(),
        storeName: fd.get('storeName'),
        storeType: Number(fd.get('storeType')),
        contactName: fd.get('contactName'),
        contactPhone: fd.get('contactPhone'),
        address: fd.get('address'),
        latitude: Number(fd.get('latitude') || 0),
        longitude: Number(fd.get('longitude') || 0),
        memberMode: fd.get('memberMode'),
        customerMode: fd.get('customerMode'),
        supplierMode: fd.get('supplierMode'),
        customerSettleMode: fd.get('customerSettleMode'),
        supplierSettleMode: fd.get('supplierSettleMode'),
        productMode: fd.get('productMode'),
      };
      const errBox = mask.querySelector('#storeFormError');
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true; errBox.classList.remove('show');
      try {
        if (s) await api(`/api/basedata/stores/${s.id}`, { method: 'PUT', body: JSON.stringify(payload) });
        else await api('/api/basedata/stores', { method: 'POST', body: JSON.stringify(payload) });
        close(); toast(s ? '门店已更新' : '门店已创建'); await loadStores();
      } catch (err) {
        errBox.textContent = err.message; errBox.classList.add('show'); btn.disabled = false;
      }
    });
  }

  function openStoreImport() {
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>批量导入门店</h3><button type="button" class="modal-x" data-close>×</button></div>
      <form id="storeImportForm" autocomplete="off">
        <div class="modal-body">
          <div class="form-error" id="storeImportError"></div>
          <div class="field">
            <label>导入内容（每行一条，逗号 / 制表符分隔）</label>
            <textarea class="input" name="text" rows="8" placeholder="门店编码,门店名称,门店类型(数字或中文名),区域编码,上级门店编码,联系人,手机,地址&#10;例如：S005,浦东旗舰店,自营店,DEFAULT,HQ000,王经理,13900000005,上海浦东新区浦电路88号"></textarea>
            <div class="hint">支持门店类型中文名（总部 / 自营店 / 加盟店 / 区域中心 / 配送中心 / 仓库），上级门店编码不存在时挂到根节点。</div>
          </div>
        </div>
        <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button>
          <button type="submit" class="btn btn-primary">开始导入</button></div>
      </form>`);
    const form = mask.querySelector('#storeImportForm');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      const errBox = mask.querySelector('#storeImportError');
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true; errBox.classList.remove('show');
      try {
        const result = await api('/api/basedata/stores/import', { method: 'POST', body: JSON.stringify({ text: fd.get('text') }) });
        close(); toast(`导入完成：新增 ${result.created} 条，跳过 ${result.skipped} 条`);
        if (result.errors && result.errors.length) result.errors.slice(0, 3).forEach((err) => toast(err, 'error'));
        await loadStores();
      } catch (err) {
        errBox.textContent = err.message; errBox.classList.add('show'); btn.disabled = false;
      }
    });
  }

  async function deleteStore(id) {
    const s = storeView.stores.find((x) => x.id === id);
    if (!s) return;
    if (!window.confirm(`确认删除门店「[${s.store_no}]${s.store_name}」？存在下级门店、关联员工或历史订单时无法删除。`)) return;
    try {
      await api(`/api/basedata/stores/${id}`, { method: 'DELETE' });
      toast('门店已删除');
      if (storeView.selected === id) storeView.selected = 0;
      await loadStores();
    } catch (err) { toast(err.message, 'error'); }
  }

  async function navigateStoreDetail(id) {
    const content = document.getElementById('content');
    const row = storeView.stores.find((x) => x.id === id);
    if (!row) return;
    content.innerHTML = `<div class="page"><div class="page-head">
      <div><button class="btn btn-link" id="storeBack">${icon('chevron', 'chev-l')} 返回列表</button>
        <div class="eyebrow" style="margin-top:8px">门店档案 / 门店详情</div>
        <h1>${esc(row.store_name)} <span style="font-weight:400;color:var(--soft);font-size:16px">[${esc(row.store_no)}]</span> ${storeTypeBadge(row.store_type)}</h1>
        <p>创建人：${esc(row.creator || '-')} · 创建时间：<span class="mono">${esc(row.created_at || '-')}</span></p></div>
      <div class="head-actions">${storeBtn('basedata:store:list', 'edit') ? `<button class="btn btn-primary" id="storeEditTop">${icon('edit')}编辑门店</button>` : ''}</div>
    </div>
    <div class="store-detail-wrap" id="storeDetailBody"><div class="panel"><div class="loading-block"><div class="spinner"></div>正在加载详情…</div></div></div></div>`;
    document.getElementById('storeBack')?.addEventListener('click', () => navigate('/basedata/store'));
    document.getElementById('storeEditTop')?.addEventListener('click', () => openStoreForm(row.id));
    try {
      const d = await api(`/api/basedata/stores/${id}`);
      const s = d.store;
      const body = document.getElementById('storeDetailBody');
      const group = (title, rows) => `<div class="panel"><div class="panel-head"><h3>${title}</h3></div>
        <div class="detail-grid">${rows.map(([k, v]) => `<div class="detail-row"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join('')}</div></div>`;
      body.innerHTML = `<div class="detail-grid-2">
        ${group('基础信息', [
          ['门店编码', s.store_no], ['门店名称', s.store_name], ['门店类型', s.store_type_label],
          ['联系人', s.contact_name || '-'], ['手机', s.contact_phone || '-'],
          ['所属区域', s.area_label || '-'], ['上级机构', s.parent_label || '-'],
          ['创建人', s.creator || '-'], ['创建时间', s.created_at || '-'],
          ['状态', s.status ? '启用' : '停用'],
        ])}
        ${group('地址 / 坐标', [
          ['门店地址', s.address || '-'],
          ['纬度', s.latitude ? String(s.latitude) : '-'], ['经度', s.longitude ? String(s.longitude) : '-'],
          ['配送发货门店', s.ship_label || '无'],
        ])}
        ${group('业务管控', [
          ['门店会员', modeLabel(MEMBER_MODES, s.member_mode)],
          ['门店客户', modeLabel(CUSTOMER_MODES, s.customer_mode)],
          ['门店供应商', modeLabel(CUSTOMER_MODES, s.supplier_mode)],
          ['客户结算（批发）', modeLabel(SETTLE_MODES, s.customer_settle_mode)],
          ['供应商结算（采购配送）', modeLabel(SETTLE_MODES, s.supplier_settle_mode)],
          ['商品管理模式', modeLabel(PRODUCT_MODES, s.product_mode)],
        ])}
      </div>`;
    } catch (err) {
      document.getElementById('storeDetailBody').innerHTML = `<div class="panel"><div class="loading-block" style="color:var(--red)">${esc(err.message)}</div></div>`;
    }
  }

  /* === 门店区域 === */
  function areaBtn(suffix) {
    return (state.buttonByPage.get('basedata:store:area') || []).some((b) => b.code === `basedata:store:area:${suffix}`);
  }

  async function renderAreaPage(menu) {
    const content = document.getElementById('content');
    content.innerHTML = `
      <div class="page">
        <div class="page-head">
          <div><div class="eyebrow">${esc(menu.group_name)}</div><h1>区域划分</h1>
            <p>维护门店所属区域，支持无限多级；左侧按区域树浏览，点击节点筛选右侧数据。</p></div>
          <div class="head-actions">
            ${areaBtn('import') ? `<button class="btn btn-secondary" id="areaImport">${icon('archive')}批量导入</button>` : ''}
            ${areaBtn('add') ? `<button class="btn btn-primary" id="areaAdd">${icon('plus')}新增区域</button>` : ''}
          </div>
        </div>
        <div class="store-layout">
          <aside class="panel store-tree">
            <div class="panel-head"><h3>区域树</h3><span class="sub" id="areaTreeCount"></span></div>
            <div class="store-tree-body" id="areaTree"><div class="loading-block"><div class="spinner"></div>正在加载…</div></div>
          </aside>
          <section class="panel store-list">
            <div class="panel-head"><h3 id="areaListTitle">全部区域</h3><span class="sub" id="areaListSub"></span></div>
            <div id="areaTableWrap"><div class="loading-block"><div class="spinner"></div>正在加载区域…</div></div>
          </section>
        </div>
      </div>`;
    document.getElementById('areaAdd')?.addEventListener('click', () => openAreaForm(null));
    document.getElementById('areaImport')?.addEventListener('click', openAreaImport);
    await loadAreas();
  }

  async function loadAreas() {
    try {
      const d = await api('/api/basedata/areas');
      areaView.areas = d.areas || [];
      if (areaView.selected && !areaView.areas.some((a) => a.id === areaView.selected)) areaView.selected = 0;
      renderAreaTree();
      renderAreaTable();
    } catch (err) {
      const tree = document.getElementById('areaTree');
      if (tree) tree.innerHTML = `<div class="loading-block" style="color:var(--red)">${esc(err.message)}</div>`;
    }
  }

  function areaTreeNodeHTML(a, depth) {
    const kids = areaChildren(a.id, areaView.areas);
    const collapsed = areaView.collapsed.has(a.id);
    return `<div class="area-node">
      <div class="area-node-row ${areaView.selected === a.id ? 'active' : ''}" data-area-id="${a.id}" style="padding-left:${10 + depth * 16}px">
        ${kids.length ? `<button type="button" class="tree-caret ${collapsed ? '' : 'open'}" data-toggle="${a.id}">${icon('chevron')}</button>` : '<span class="tree-caret placeholder"></span>'}
        <span class="tree-label">[${esc(a.area_code)}]${esc(a.area_name)}</span>
        <span class="tree-count">${areaSubtree(a.id, areaView.areas).length}</span>
      </div>
      ${kids.length && !collapsed ? `<div class="area-node-children">${kids.map((k) => areaTreeNodeHTML(k, depth + 1)).join('')}</div>` : ''}
    </div>`;
  }

  function renderAreaTree() {
    const tree = document.getElementById('areaTree');
    if (!tree) return;
    const count = document.getElementById('areaTreeCount');
    if (count) count.textContent = `共 ${areaView.areas.length} 个区域`;
    tree.innerHTML = `<div class="area-node">
      <div class="area-node-row ${areaView.selected === 0 ? 'active' : ''}" data-area-id="0" style="padding-left:10px">
        <span class="tree-caret placeholder"></span><span class="tree-label">全部区域</span><span class="tree-count">${areaView.areas.length}</span>
      </div>
      <div class="area-node-children">${areaChildren(0, areaView.areas).map((k) => areaTreeNodeHTML(k, 1)).join('')}</div>
    </div>`;
    tree.onclick = (e) => {
      const caret = e.target.closest('[data-toggle]');
      if (caret) { const id = Number(caret.dataset.toggle); areaView.collapsed.has(id) ? areaView.collapsed.delete(id) : areaView.collapsed.add(id); renderAreaTree(); return; }
      const row = e.target.closest('[data-area-id]');
      if (row) { areaView.selected = Number(row.dataset.areaId); renderAreaTree(); renderAreaTable(); }
    };
  }

  function renderAreaTable() {
    const wrap = document.getElementById('areaTableWrap');
    if (!wrap) return;
    const rows = areaView.selected ? areaSubtree(areaView.selected, areaView.areas).slice() : areaView.areas.slice();
    const dir = areaView.sortDir === 'asc' ? 1 : -1;
    const key = areaView.sortKey;
    rows.sort((a, b) => (key === 'name'
      ? String(a.area_name).localeCompare(String(b.area_name), 'zh-CN')
      : String(a.area_code).localeCompare(String(b.area_code))) * dir);
    const node = areaView.areas.find((a) => a.id === areaView.selected);
    const title = document.getElementById('areaListTitle');
    const sub = document.getElementById('areaListSub');
    if (title) title.textContent = node ? `[${node.area_code}]${node.area_name}` : '全部区域';
    if (sub) sub.textContent = `共 ${rows.length} 条 · 按${key === 'name' ? '区域名称' : '区域编码'}${dir === 1 ? '正序' : '倒序'}`;
    const arrow = (k) => (areaView.sortKey === k ? (areaView.sortDir === 'asc' ? ' ↑' : ' ↓') : '');
    const canAdd = areaBtn('add');
    const canEdit = areaBtn('edit');
    const canDel = areaBtn('delete');
    const showOps = canAdd || canEdit || canDel;
    wrap.innerHTML = `<div class="table-wrap"><table class="data">
      <thead><tr><th style="width:56px">序号</th>
        <th class="sortable" data-sort="code">区域编码${arrow('code')}</th>
        <th class="sortable" data-sort="name">区域名称${arrow('name')}</th>
        <th>备注</th>${showOps ? '<th class="t-right">操作</th>' : ''}</tr></thead>
      <tbody>${rows.length ? rows.map((a, i) => `<tr>
        <td class="t-num">${i + 1}</td>
        <td class="t-strong">${esc(a.area_code)}</td>
        <td class="t-link">${esc(a.area_name)}</td>
        <td>${esc(a.remark || '-')}</td>
        ${showOps ? `<td class="t-right row-ops">${canAdd ? `<button class="btn-link" data-add="${a.id}">新增子区域</button>` : ''}${canEdit ? `<button class="btn-link" data-edit="${a.id}">编辑</button>` : ''}${canDel && a.area_code !== 'DEFAULT' ? `<button class="btn-link danger" data-del="${a.id}">删除</button>` : ''}</td>` : ''}
      </tr>`).join('') : `<tr><td colspan="${showOps ? 5 : 4}"><div class="pos-cart-empty">当前范围暂无区域</div></td></tr>`}</tbody>
    </table></div>`;
    wrap.querySelectorAll('[data-sort]').forEach((th) => th.addEventListener('click', () => {
      const k = th.dataset.sort;
      if (areaView.sortKey === k) areaView.sortDir = areaView.sortDir === 'asc' ? 'desc' : 'asc';
      else { areaView.sortKey = k; areaView.sortDir = 'asc'; }
      renderAreaTable();
    }));
    wrap.querySelectorAll('[data-add]').forEach((b) => b.addEventListener('click', () => openAreaForm(null, Number(b.dataset.add))));
    wrap.querySelectorAll('[data-edit]').forEach((b) => b.addEventListener('click', () => openAreaForm(Number(b.dataset.edit))));
    wrap.querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', () => deleteArea(Number(b.dataset.del))));
  }

  function openAreaForm(areaId, presetParentId) {
    const s = areaId ? areaView.areas.find((x) => x.id === areaId) : null;
    const parentId = s ? s.parent_id : (presetParentId != null ? presetParentId : (areaView.selected || 0));
    const blocked = s ? new Set(areaSubtree(s.id, areaView.areas).map((a) => a.id)) : new Set();
    const parentOpts = ['<option value="0">全部区域（顶级）</option>']
      .concat(areaView.areas.filter((a) => !blocked.has(a.id))
        .map((a) => `<option value="${a.id}" ${Number(parentId) === a.id ? 'selected' : ''}>[${esc(a.area_code)}]${esc(a.area_name)}</option>`)).join('');
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>${s ? '编辑区域' : '新增区域'}</h3><button type="button" class="modal-x" data-close>×</button></div>
      <form id="areaForm" autocomplete="off">
        <div class="modal-body">
          <div class="form-error" id="areaFormError"></div>
          <div class="field"><label>上级区域</label><select class="input" name="parentId">${parentOpts}</select></div>
          <div class="form-grid-2">
            <div class="field"><label>区域编码</label><input class="input" name="areaCode" placeholder="如 EAST" required value="${s ? esc(s.area_code) : ''}"></div>
            <div class="field"><label>区域名称</label><input class="input" name="areaName" required value="${s ? esc(s.area_name) : ''}"></div>
          </div>
          <div class="field"><label>备注</label><input class="input" name="remark" value="${s ? esc(s.remark || '') : ''}"></div>
        </div>
        <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button>
          <button type="submit" class="btn btn-primary">${s ? '保存' : '创建'}</button></div>
      </form>`);
    const form = mask.querySelector('#areaForm');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      const payload = {
        parentId: Number(fd.get('parentId') || 0),
        areaCode: String(fd.get('areaCode') || '').trim(),
        areaName: String(fd.get('areaName') || '').trim(),
        remark: String(fd.get('remark') || '').trim(),
      };
      const errBox = mask.querySelector('#areaFormError');
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true; errBox.classList.remove('show');
      try {
        if (s) await api(`/api/basedata/areas/${s.id}`, { method: 'PUT', body: JSON.stringify(payload) });
        else await api('/api/basedata/areas', { method: 'POST', body: JSON.stringify(payload) });
        close(); toast(s ? '区域已更新' : '区域已创建'); await loadAreas();
      } catch (err) {
        errBox.textContent = err.message; errBox.classList.add('show'); btn.disabled = false;
      }
    });
  }

  async function deleteArea(id) {
    const a = areaView.areas.find((x) => x.id === id);
    if (!a) return;
    if (a.area_code === 'DEFAULT') { toast('默认区域不可删除', 'error'); return; }
    if (!window.confirm(`确认删除区域「[${a.area_code}]${a.area_name}」？存在下级区域或区域下有门店时无法删除。`)) return;
    try {
      await api(`/api/basedata/areas/${id}`, { method: 'DELETE' });
      toast('区域已删除');
      if (areaView.selected === id) areaView.selected = a.parent_id || 0;
      await loadAreas();
    } catch (err) { toast(err.message, 'error'); }
  }

  function downloadAreaTemplate() {
    const csv = '\uFEFF区域编码,区域名称,备注\nEAST,华东区,华东大区\nEAST_SH,上海,上海市\n';
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = '区域导入模板.csv';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  function openAreaImport() {
    const parent = areaView.areas.find((a) => a.id === areaView.selected);
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>批量导入区域</h3><button type="button" class="modal-x" data-close>×</button></div>
      <form id="areaImportForm" autocomplete="off">
        <div class="modal-body">
          <div class="form-error" id="areaImportError"></div>
          <div class="field"><label>导入到：${parent ? `[${esc(parent.area_code)}]${esc(parent.area_name)}` : '全部区域（顶级）'}</label>
            <textarea class="input" name="text" rows="8" placeholder="区域编码,区域名称,备注&#10;例如：EAST,华东区,华东大区&#10;EAST_SH,上海,上海市"></textarea>
            <div class="hint">每行一条；支持逗号 / 中文逗号 / 制表符；备注可省略；重复编码自动跳过。</div>
            <div class="hint"><button type="button" class="btn-link" id="areaTplDownload">下载 CSV 模板</button></div>
          </div>
        </div>
        <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button>
          <button type="submit" class="btn btn-primary">开始导入</button></div>
      </form>`);
    mask.querySelector('#areaTplDownload')?.addEventListener('click', downloadAreaTemplate);
    const form = mask.querySelector('#areaImportForm');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      const errBox = mask.querySelector('#areaImportError');
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true; errBox.classList.remove('show');
      try {
        const result = await api('/api/basedata/areas/import', {
          method: 'POST',
          body: JSON.stringify({ parentId: areaView.selected || 0, text: fd.get('text') }),
        });
        close(); toast(`导入完成：新增 ${result.created} 条，跳过 ${result.skipped} 条`);
        if (result.errors && result.errors.length) result.errors.slice(0, 3).forEach((err) => toast(err, 'error'));
        await loadAreas();
      } catch (err) {
        errBox.textContent = err.message; errBox.classList.add('show'); btn.disabled = false;
      }
    });
  }

  /* === 商品分类 === */
  function categoryBtn(suffix) {
    return (state.buttonByPage.get('basedata:product:category') || []).some((b) => b.code === `basedata:product:category:${suffix}`);
  }

  function categoryChildren(parentId, list = categoryView.categories) {
    return list.filter((a) => Number(a.parent_id) === Number(parentId))
      .sort((a, b) => String(a.category_code).localeCompare(String(b.category_code)));
  }
  function categorySubtree(selectedId, list = categoryView.categories) {
    if (!selectedId) return list.slice();
    const out = [];
    const walk = (id) => {
      const node = list.find((a) => a.id === id);
      if (node) out.push(node);
      categoryChildren(id, list).forEach((c) => walk(c.id));
    };
    walk(selectedId);
    return out;
  }
  function categoryDescendants(id, list = categoryView.categories) {
    const out = [];
    const walk = (pid) => categoryChildren(pid, list).forEach((c) => { out.push(c); walk(c.id); });
    walk(id);
    return out;
  }
  function categoryHasChildren(id) {
    return categoryView.categories.some((a) => Number(a.parent_id) === Number(id));
  }

  async function renderCategoryPage(menu) {
    const content = document.getElementById('content');
    const canDel = categoryBtn('delete');
    content.innerHTML = `
      <div class="page">
        <div class="page-head">
          <div><div class="eyebrow">${esc(menu.group_name)}</div><h1>商品分类</h1>
            <p>维护商品分类层级，支持无限多级；左侧分类树浏览，点击节点筛选右侧数据。</p></div>
          <div class="head-actions">
            ${canDel ? `<button class="btn btn-secondary" id="categoryBatchDelete" disabled>批量删除(0)</button>` : ''}
            ${categoryBtn('import') ? `<button class="btn btn-secondary" id="categoryImport">${icon('archive')}批量导入</button>` : ''}
            ${categoryBtn('add') ? `<button class="btn btn-primary" id="categoryAdd">${icon('plus')}新增分类</button>` : ''}
          </div>
        </div>
        <div class="store-layout">
          <aside class="panel store-tree">
            <div class="panel-head"><h3>分类树</h3><span class="sub" id="categoryTreeCount"></span></div>
            <div class="store-tree-body" id="categoryTree"><div class="loading-block"><div class="spinner"></div>正在加载…</div></div>
          </aside>
          <section class="panel store-list">
            <div class="panel-head"><h3 id="categoryListTitle">全部分类</h3><span class="sub" id="categoryListSub"></span></div>
            <div id="categoryTableWrap"><div class="loading-block"><div class="spinner"></div>正在加载分类…</div></div>
          </section>
        </div>
      </div>`;
    document.getElementById('categoryAdd')?.addEventListener('click', () => openCategoryForm(null));
    document.getElementById('categoryImport')?.addEventListener('click', openCategoryImport);
    document.getElementById('categoryBatchDelete')?.addEventListener('click', batchDeleteCategories);
    await loadCategories();
  }

  async function loadCategories() {
    try {
      const d = await api('/api/basedata/categories');
      categoryView.categories = d.categories || [];
      const ids = new Set(categoryView.categories.map((c) => c.id));
      if (categoryView.selected && !ids.has(categoryView.selected)) categoryView.selected = 0;
      categoryView.selectedIds.clear();
      renderCategoryTree();
      renderCategoryTable();
    } catch (err) {
      const tree = document.getElementById('categoryTree');
      if (tree) tree.innerHTML = `<div class="loading-block" style="color:var(--red)">${esc(err.message)}</div>`;
    }
  }

  function categoryTreeNodeHTML(c, depth) {
    const kids = categoryChildren(c.id);
    const collapsed = categoryView.collapsed.has(c.id);
    const isOff = Number(c.status) === 0;
    return `<div class="area-node">
      <div class="area-node-row ${categoryView.selected === c.id ? 'active' : ''} ${isOff ? 'is-off' : ''}" data-category-id="${c.id}" style="padding-left:${10 + depth * 16}px">
        ${kids.length ? `<button type="button" class="tree-caret ${collapsed ? '' : 'open'}" data-toggle="${c.id}">${icon('chevron')}</button>` : '<span class="tree-caret placeholder"></span>'}
        <span class="tree-label">[${esc(c.category_code)}]${esc(c.category_name)}${isOff ? '<span class="tree-tag">已停用</span>' : ''}</span>
        <span class="tree-count">${categorySubtree(c.id).length}</span>
      </div>
      ${kids.length && !collapsed ? `<div class="area-node-children">${kids.map((k) => categoryTreeNodeHTML(k, depth + 1)).join('')}</div>` : ''}
    </div>`;
  }

  function renderCategoryTree() {
    const tree = document.getElementById('categoryTree');
    if (!tree) return;
    const count = document.getElementById('categoryTreeCount');
    if (count) count.textContent = `共 ${categoryView.categories.length} 个分类`;
    tree.innerHTML = `<div class="area-node">
      <div class="area-node-row ${categoryView.selected === 0 ? 'active' : ''}" data-category-id="0" style="padding-left:10px">
        <span class="tree-caret placeholder"></span><span class="tree-label">全部分类</span><span class="tree-count">${categoryView.categories.length}</span>
      </div>
      <div class="area-node-children">${categoryChildren(0).map((k) => categoryTreeNodeHTML(k, 1)).join('')}</div>
    </div>`;
    tree.onclick = (e) => {
      const caret = e.target.closest('[data-toggle]');
      if (caret) {
        const id = Number(caret.dataset.toggle);
        categoryView.collapsed.has(id) ? categoryView.collapsed.delete(id) : categoryView.collapsed.add(id);
        renderCategoryTree();
        return;
      }
      const row = e.target.closest('[data-category-id]');
      if (row) {
        categoryView.selected = Number(row.dataset.categoryId);
        categoryView.selectedIds.clear();
        renderCategoryTree();
        renderCategoryTable();
      }
    };
  }

  function syncCategorySelection() {
    const btn = document.getElementById('categoryBatchDelete');
    if (btn) {
      const n = categoryView.selectedIds.size;
      btn.textContent = `批量删除(${n})`;
      btn.disabled = n === 0;
    }
    const wrap = document.getElementById('categoryTableWrap');
    const all = wrap?.querySelector('#categoryPickAll');
    if (all) {
      const boxes = [...wrap.querySelectorAll('[data-pick]')].filter((b) => !b.disabled);
      const checked = boxes.filter((b) => b.checked).length;
      all.checked = boxes.length > 0 && checked === boxes.length;
      all.indeterminate = checked > 0 && checked < boxes.length;
      all.disabled = boxes.length === 0;
    }
  }

  function renderCategoryTable() {
    const wrap = document.getElementById('categoryTableWrap');
    if (!wrap) return;
    const rows = categoryView.selected
      ? categorySubtree(categoryView.selected).slice()
      : categoryView.categories.slice();
    const dir = categoryView.sortDir === 'asc' ? 1 : -1;
    const key = categoryView.sortKey;
    rows.sort((a, b) => {
      if (key === 'name') return String(a.category_name).localeCompare(String(b.category_name), 'zh-CN') * dir;
      if (key === 'status') return (Number(a.status) - Number(b.status)) * dir;
      return String(a.category_code).localeCompare(String(b.category_code), 'zh-CN') * dir;
    });
    const node = categoryView.categories.find((c) => c.id === categoryView.selected);
    const title = document.getElementById('categoryListTitle');
    const sub = document.getElementById('categoryListSub');
    if (title) title.textContent = node ? `[${node.category_code}]${node.category_name}` : '全部分类';
    if (sub) sub.textContent = `共 ${rows.length} 条 · 按${key === 'name' ? '分类名称' : key === 'status' ? '状态' : '分类编码'}${dir === 1 ? '正序' : '倒序'}`;
    const arrow = (k) => (categoryView.sortKey === k ? (categoryView.sortDir === 'asc' ? ' ↑' : ' ↓') : '');
    const canEdit = categoryBtn('edit');
    const canToggle = categoryBtn('toggle');
    const canDel = categoryBtn('delete');
    const showOps = canEdit || canToggle || canDel;
    wrap.innerHTML = `<div class="table-wrap"><table class="data">
      <thead><tr><th class="col-pick"><input type="checkbox" id="categoryPickAll"></th>
        <th style="width:56px">序号</th>
        <th class="sortable" data-sort="code">分类编码${arrow('code')}</th>
        <th class="sortable" data-sort="name">分类名称${arrow('name')}</th>
        <th class="sortable" data-sort="status">状态${arrow('status')}</th>
        <th>备注</th>${showOps ? '<th class="t-right">操作</th>' : ''}</tr></thead>
      <tbody>${rows.length ? rows.map((c, i) => {
        const isDefault = c.category_code === 'DEFAULT';
        const hasKids = categoryHasChildren(c.id);
        const disabled = isDefault || hasKids;
        const ops = [
          canEdit ? `<button class="btn-link" data-cat-edit="${c.id}">编辑</button>` : '',
          canToggle ? `<button class="btn-link" data-cat-toggle="${c.id}">${Number(c.status) === 0 ? '启用' : '停用'}</button>` : '',
          canDel && !isDefault ? `<button class="btn-link danger" data-cat-del="${c.id}">删除</button>` : '',
        ].filter(Boolean).join('');
        return `<tr>
          <td class="col-pick"><input type="checkbox" data-pick="${c.id}" ${categoryView.selectedIds.has(c.id) ? 'checked' : ''} ${disabled ? 'disabled' : ''}${disabled ? ` title="${isDefault ? '默认分类不可删除' : '存在下级分类，不可批量删除'}"` : ''}></td>
          <td class="t-num">${i + 1}</td>
          <td class="t-strong">${esc(c.category_code)}</td>
          <td class="t-link">${esc(c.category_name)}</td>
          <td>${Number(c.status) === 0 ? '<span class="type-badge gray">停用</span>' : '<span class="type-badge green">启用</span>'}</td>
          <td>${esc(c.remark || '-')}</td>
          ${showOps ? `<td class="t-right row-ops">${ops}</td>` : ''}
        </tr>`;
      }).join('') : `<tr><td colspan="${showOps ? 7 : 6}"><div class="pos-cart-empty">当前范围暂无分类</div></td></tr>`}</tbody>
    </table></div>`;
    wrap.querySelectorAll('[data-sort]').forEach((th) => th.addEventListener('click', () => {
      const k = th.dataset.sort;
      if (categoryView.sortKey === k) categoryView.sortDir = categoryView.sortDir === 'asc' ? 'desc' : 'asc';
      else { categoryView.sortKey = k; categoryView.sortDir = 'asc'; }
      renderCategoryTable();
    }));
    wrap.querySelectorAll('[data-pick]').forEach((box) => box.addEventListener('change', () => {
      const id = Number(box.dataset.pick);
      if (box.checked) categoryView.selectedIds.add(id); else categoryView.selectedIds.delete(id);
      syncCategorySelection();
    }));
    const all = wrap.querySelector('#categoryPickAll');
    all?.addEventListener('change', () => {
      const boxes = [...wrap.querySelectorAll('[data-pick]')].filter((b) => !b.disabled);
      boxes.forEach((b) => {
        b.checked = all.checked;
        const id = Number(b.dataset.pick);
        if (all.checked) categoryView.selectedIds.add(id); else categoryView.selectedIds.delete(id);
      });
      syncCategorySelection();
    });
    wrap.querySelectorAll('[data-cat-edit]').forEach((b) => b.addEventListener('click', () => openCategoryForm(Number(b.dataset.catEdit))));
    wrap.querySelectorAll('[data-cat-toggle]').forEach((b) => b.addEventListener('click', () => toggleCategory(Number(b.dataset.catToggle))));
    wrap.querySelectorAll('[data-cat-del]').forEach((b) => b.addEventListener('click', () => deleteCategory(Number(b.dataset.catDel))));
    syncCategorySelection();
  }

  function openCategoryForm(categoryId, presetParentId) {
    const s = categoryId ? categoryView.categories.find((x) => x.id === categoryId) : null;
    const parentId = s ? s.parent_id : (presetParentId != null ? presetParentId : (categoryView.selected || 0));
    const blocked = s ? new Set([s.id, ...categoryDescendants(s.id).map((x) => x.id)]) : new Set();
    const opts = ['<option value="0">全部分类（顶级）</option>'];
    const walk = (pid, depth) => categoryChildren(pid).forEach((c) => {
      if (blocked.has(c.id)) return;
      opts.push(`<option value="${c.id}" ${Number(parentId) === c.id ? 'selected' : ''}>${'　'.repeat(depth)}[${esc(c.category_code)}]${esc(c.category_name)}</option>`);
      walk(c.id, depth + 1);
    });
    walk(0, 0);
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>${s ? '编辑分类' : '新增分类'}</h3><button type="button" class="modal-x" data-close>×</button></div>
      <form id="categoryForm" autocomplete="off">
        <div class="modal-body">
          <div class="form-error" id="categoryFormError"></div>
          <div class="field"><label>上级分类</label><select class="input" name="parentId">${opts.join('')}</select></div>
          <div class="form-grid-2">
            <div class="field"><label>分类编码</label><input class="input" name="categoryCode" placeholder="如 FOOD" required value="${s ? esc(s.category_code) : ''}"></div>
            <div class="field"><label>分类名称</label><input class="input" name="categoryName" required value="${s ? esc(s.category_name) : ''}"></div>
          </div>
          <div class="field"><label>状态</label><select class="input" name="status">
            <option value="1" ${!s || Number(s.status) === 1 ? 'selected' : ''}>启用</option>
            <option value="0" ${s && Number(s.status) === 0 ? 'selected' : ''}>停用</option>
          </select></div>
          <div class="field"><label>备注</label><input class="input" name="remark" value="${s ? esc(s.remark || '') : ''}"></div>
        </div>
        <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button>
          <button type="submit" class="btn btn-primary">${s ? '保存' : '创建'}</button></div>
      </form>`);
    const form = mask.querySelector('#categoryForm');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      const payload = {
        parentId: Number(fd.get('parentId') || 0),
        categoryCode: String(fd.get('categoryCode') || '').trim(),
        categoryName: String(fd.get('categoryName') || '').trim(),
        status: Number(fd.get('status') || 1),
        remark: String(fd.get('remark') || '').trim(),
      };
      const errBox = mask.querySelector('#categoryFormError');
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true; errBox.classList.remove('show');
      try {
        if (s) await api(`/api/basedata/categories/${s.id}`, { method: 'PUT', body: JSON.stringify(payload) });
        else await api('/api/basedata/categories', { method: 'POST', body: JSON.stringify(payload) });
        close(); toast(s ? '分类已更新' : '分类已创建'); await loadCategories();
      } catch (err) {
        errBox.textContent = err.message; errBox.classList.add('show'); btn.disabled = false;
      }
    });
  }

  async function deleteCategory(id) {
    const c = categoryView.categories.find((x) => x.id === id);
    if (!c) return;
    if (c.category_code === 'DEFAULT') { toast('默认分类不可删除', 'error'); return; }
    if (!window.confirm(`确认删除分类「[${c.category_code}]${c.category_name}」？存在下级分类或分类下有商品时无法删除。`)) return;
    try {
      await api(`/api/basedata/categories/${id}`, { method: 'DELETE' });
      toast('分类已删除');
      if (categoryView.selected === id) categoryView.selected = c.parent_id || 0;
      await loadCategories();
    } catch (err) { toast(err.message, 'error'); }
  }

  async function toggleCategory(id) {
    const c = categoryView.categories.find((x) => x.id === id);
    if (!c) return;
    const next = Number(c.status) === 0 ? 1 : 0;
    if (next === 0 && !window.confirm(`停用后其全部下级分类将一并停用，确认停用「[${c.category_code}]${c.category_name}」？`)) return;
    try {
      const result = await api(`/api/basedata/categories/${id}/status`, { method: 'PUT', body: JSON.stringify({ status: next }) });
      toast(next === 0 ? `已停用 ${Number(result.updated) || 1} 个分类` : '已启用');
      await loadCategories();
    } catch (err) { toast(err.message, 'error'); }
  }

  async function batchDeleteCategories() {
    const ids = [...categoryView.selectedIds];
    if (!ids.length) return;
    if (!window.confirm(`确认删除选中的 ${ids.length} 个分类？任一项不可删除时本次将整体不执行。`)) return;
    try {
      await api('/api/basedata/categories/batch-delete', { method: 'POST', body: JSON.stringify({ ids }) });
      toast(`已删除 ${ids.length} 条`);
      categoryView.selectedIds.clear();
      await loadCategories();
    } catch (err) { toast(err.message, 'error'); }
  }

  function downloadCategoryTemplate() {
    const csv = '\uFEFF分类编码,分类名称,备注\nFOOD,食品,常温食品\nDRINK,饮料,\n';
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = '分类导入模板.csv';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  function openCategoryImport() {
    const parent = categoryView.categories.find((c) => c.id === categoryView.selected);
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>批量导入分类</h3><button type="button" class="modal-x" data-close>×</button></div>
      <form id="categoryImportForm" autocomplete="off">
        <div class="modal-body">
          <div class="form-error" id="categoryImportError"></div>
          <div class="field"><label>导入到：${parent ? `[${esc(parent.category_code)}]${esc(parent.category_name)}` : '全部分类（顶级）'}</label>
            <textarea class="input" name="text" rows="8" placeholder="分类编码,分类名称,备注&#10;例如：FOOD,食品,常温食品&#10;DRINK,饮料,"></textarea>
            <div class="hint">每行一条；支持逗号 / 中文逗号 / 制表符；备注可省略；重复编码自动跳过。</div>
            <div class="hint"><button type="button" class="btn-link" id="categoryTplDownload">下载 CSV 模板</button></div>
          </div>
        </div>
        <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button>
          <button type="submit" class="btn btn-primary">开始导入</button></div>
      </form>`);
    mask.querySelector('#categoryTplDownload')?.addEventListener('click', downloadCategoryTemplate);
    const form = mask.querySelector('#categoryImportForm');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      const errBox = mask.querySelector('#categoryImportError');
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true; errBox.classList.remove('show');
      try {
        const result = await api('/api/basedata/categories/import', {
          method: 'POST',
          body: JSON.stringify({ parentId: categoryView.selected || 0, text: fd.get('text') }),
        });
        close(); toast(`导入完成：新增 ${result.created} 条，跳过 ${result.skipped} 条`);
        if (result.errors && result.errors.length) result.errors.slice(0, 3).forEach((err) => toast(err, 'error'));
        await loadCategories();
      } catch (err) {
        errBox.textContent = err.message; errBox.classList.add('show'); btn.disabled = false;
      }
    });
  }

  /* === 商品资料 · 列表 === */
  const MEMBER_LEVELS = [
    { code: 'LV1', name: '普通会员' }, { code: 'LV2', name: '银卡' },
    { code: 'LV3', name: '金卡' }, { code: 'LV4', name: '钻石' },
  ];
  const PRODUCT_STATUS_META = [
    { v: 1, text: '正常', cls: 'green' }, { v: 2, text: '新品', cls: 'blue' },
    { v: 3, text: '冻结', cls: 'orange' }, { v: 4, text: '停购', cls: 'yellow' },
    { v: 0, text: '停用', cls: 'gray' },
  ];
  const PRODUCT_AUDIT_META = [
    { v: 0, text: '待审核', cls: 'orange' }, { v: 1, text: '通过', cls: 'green' }, { v: 2, text: '驳回', cls: 'red' },
  ];
  const PRODUCT_SWITCHES = [
    ['allowPromotion', '可促销'], ['allowPriceChange', '单品改价/打折'], ['allowOrderDiscount', '整单打折'],
    ['allowGift', '可赠送'], ['allowSale', '可销售'], ['manageStock', '管理库存'],
    ['joinPoints', '参与积分'], ['isFresh', '生鲜商品'], ['isFreePrice', '不定价商品'],
    ['isWeighed', '零售销售称重'], ['excludeCoupon', '不参与优惠券'],
  ];
  const PRODUCT_TABS = ['基础信息', '一品多码', '包装单位', '规格商品', '商品图片', '更多信息'];
  const productView = {
    selectedCategoryId: 0, keyword: '', status: '', auditStatus: '', page: 1, pageSize: 20,
    sort: 'created_at', order: 'desc', items: [], total: 0, collapsed: new Set(), categories: [],
    tableSize: localStorage.getItem('productTableSize') || 'medium',
    // v1.2 新增
    viewDim: 'category',
    filters: {
      supplierId: 0, brandId: 0, productType: '', pricingMode: '', logisticsMode: '',
      idsText: '', createBy: '', moreOpen: false,
    },
  };

  function productBtn(suffix) {
    return (state.buttonByPage.get('basedata:product:list') || []).some((b) => b.code === `basedata:product:list:${suffix}`);
  }
  function productStatusBadge(v) {
    const m = PRODUCT_STATUS_META.find((x) => x.v === Number(v)) || { text: '未知', cls: 'gray' };
    return `<span class="type-badge ${m.cls}">${esc(m.text)}</span>`;
  }
  function productAuditBadge(v) {
    const m = PRODUCT_AUDIT_META.find((x) => x.v === Number(v)) || { text: '未知', cls: 'gray' };
    return `<span class="type-badge ${m.cls}">${esc(m.text)}</span>`;
  }
  function productFilterParams(includePage = true) {
    const params = new URLSearchParams();
    if (productView.keyword.trim()) params.set('keyword', productView.keyword.trim());
    if (productView.selectedCategoryId) params.set('categoryId', String(productView.selectedCategoryId));
    if (productView.status !== '') params.set('status', String(productView.status));
    if (productView.auditStatus !== '') params.set('auditStatus', String(productView.auditStatus));
    const f = productView.filters;
    if (f.supplierId) params.set('supplierId', String(f.supplierId));
    if (f.brandId) params.set('brandId', String(f.brandId));
    if (f.productType) params.set('productType', f.productType);
    if (f.pricingMode) params.set('pricingMode', f.pricingMode);
    if (f.logisticsMode) params.set('logisticsMode', f.logisticsMode);
    if (f.idsText) params.set('idsText', f.idsText.trim());
    if (f.createBy) params.set('createBy', f.createBy.trim());
    if (includePage) {
      params.set('page', String(productView.page));
      params.set('pageSize', String(productView.pageSize));
    }
    params.set('sort', productView.sort);
    params.set('order', productView.order);
    return params;
  }

  async function renderProductPage(menu) {
    const content = document.getElementById('content');
    content.innerHTML = `
      <div class="page">
        <div class="page-head">
          <div><div class="eyebrow">${esc(menu.group_name)}</div><h1>商品资料</h1>
            <p>维护商品基础档案、一品多码、包装单位、规格与图片，支持审核流转、下发门店与批量导入导出。</p></div>
          <div class="head-actions">
            <select class="input table-size-select" id="productTableSize">
              <option value="compact" ${productView.tableSize === 'compact' ? 'selected' : ''}>紧凑</option>
              <option value="medium" ${productView.tableSize === 'medium' ? 'selected' : ''}>适中</option>
              <option value="loose" ${productView.tableSize === 'loose' ? 'selected' : ''}>宽松</option>
            </select>
            ${productBtn('export') ? `<button class="btn btn-secondary" id="productExport">${icon('archive')}导出</button>` : ''}
            ${productBtn('import') ? `<button class="btn btn-secondary" id="productImport">${icon('archive')}导入</button>` : ''}
            ${productBtn('add') ? `<button class="btn btn-primary" id="productAdd">${icon('plus')}新增商品</button>` : ''}
          </div>
        </div>
        <div class="store-layout">
          <aside class="panel store-tree">
            <div class="panel-head"><h3>商品分类</h3><span class="sub" id="productTreeCount"></span></div>
            <div class="store-tree-body" id="productTree"><div class="loading-block"><div class="spinner"></div>正在加载…</div></div>
          </aside>
          <section class="panel store-list">
            <div class="product-filters">
              <input class="input" id="productKeyword" placeholder="搜索商品名称 / 编码 / 条码" value="${esc(productView.keyword)}">
              <select class="input" id="productStatusFilter">
                <option value="">全部状态</option>
                <option value="1" ${productView.status === '1' ? 'selected' : ''}>正常</option>
                <option value="2" ${productView.status === '2' ? 'selected' : ''}>新品</option>
                <option value="3" ${productView.status === '3' ? 'selected' : ''}>冻结</option>
                <option value="4" ${productView.status === '4' ? 'selected' : ''}>停购</option>
                <option value="0" ${productView.status === '0' ? 'selected' : ''}>停用</option>
              </select>
              <select class="input" id="productAuditFilter">
                <option value="">全部审核</option>
                <option value="0" ${productView.auditStatus === '0' ? 'selected' : ''}>待审核</option>
                <option value="1" ${productView.auditStatus === '1' ? 'selected' : ''}>通过</option>
                <option value="2" ${productView.auditStatus === '2' ? 'selected' : ''}>驳回</option>
              </select>
              <button class="btn btn-primary btn-sm" id="productSearchBtn">查询</button>
              <button class="btn btn-secondary btn-sm" id="productResetBtn">重置</button>
            </div>
            <div id="productTableWrap" class="table-size-${productView.tableSize}"><div class="loading-block"><div class="spinner"></div>正在加载商品…</div></div>
          </section>
        </div>
      </div>`;
    document.getElementById('productAdd')?.addEventListener('click', () => openProductFormPage(0));
    document.getElementById('productImport')?.addEventListener('click', openProductImport);
    document.getElementById('productExport')?.addEventListener('click', exportProducts);
    const sizeSel = document.getElementById('productTableSize');
    sizeSel?.addEventListener('change', () => {
      productView.tableSize = sizeSel.value;
      localStorage.setItem('productTableSize', productView.tableSize);
      const wrap = document.getElementById('productTableWrap');
      if (wrap) wrap.className = `table-size-${productView.tableSize}`;
    });
    const kw = document.getElementById('productKeyword');
    let timer;
    kw?.addEventListener('input', () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        productView.keyword = kw.value;
        productView.page = 1;
        loadProducts();
      }, 200);
    });
    kw?.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        clearTimeout(timer);
        productView.keyword = kw.value;
        productView.page = 1;
        loadProducts();
      }
    });
    document.getElementById('productSearchBtn')?.addEventListener('click', () => {
      productView.keyword = kw?.value || '';
      productView.status = document.getElementById('productStatusFilter')?.value ?? '';
      productView.auditStatus = document.getElementById('productAuditFilter')?.value ?? '';
      productView.page = 1;
      loadProducts();
    });
    document.getElementById('productResetBtn')?.addEventListener('click', () => {
      productView.keyword = '';
      productView.status = '';
      productView.auditStatus = '';
      productView.selectedCategoryId = 0;
      productView.page = 1;
      if (kw) kw.value = '';
      const sf = document.getElementById('productStatusFilter');
      const af = document.getElementById('productAuditFilter');
      if (sf) sf.value = '';
      if (af) af.value = '';
      renderProductTree();
      loadProducts();
    });
    await loadProductCategories();
  }

  async function loadProductCategories() {
    try {
      const d = await api('/api/basedata/categories');
      productView.categories = d.categories || [];
      if (productView.selectedCategoryId && !productView.categories.some((c) => c.id === productView.selectedCategoryId)) {
        productView.selectedCategoryId = 0;
      }
      renderProductTree();
      await loadProducts();
    } catch (err) {
      const tree = document.getElementById('productTree');
      if (tree) tree.innerHTML = `<div class="loading-block" style="color:var(--red)">${esc(err.message)}</div>`;
      const wrap = document.getElementById('productTableWrap');
      if (wrap) wrap.innerHTML = `<div class="area-empty">${esc(err.message)}</div>`;
    }
  }

  function productCategoryNodeHTML(c, depth) {
    const kids = categoryChildren(c.id, productView.categories);
    const collapsed = productView.collapsed.has(c.id);
    return `<div class="area-node">
      <div class="area-node-row ${productView.selectedCategoryId === c.id ? 'active' : ''}" data-pcat="${c.id}" style="padding-left:${10 + depth * 16}px">
        ${kids.length ? `<button type="button" class="tree-caret ${collapsed ? '' : 'open'}" data-ptoggle="${c.id}">${icon('chevron')}</button>` : '<span class="tree-caret placeholder"></span>'}
        <span class="tree-label">[${esc(c.category_code)}]${esc(c.category_name)}</span>
        <span class="tree-count">${categorySubtree(c.id, productView.categories).length}</span>
      </div>
      ${kids.length && !collapsed ? `<div class="area-node-children">${kids.map((k) => productCategoryNodeHTML(k, depth + 1)).join('')}</div>` : ''}
    </div>`;
  }

  function renderProductTree() {
    const tree = document.getElementById('productTree');
    if (!tree) return;
    const count = document.getElementById('productTreeCount');
    if (count) count.textContent = `共 ${productView.categories.length} 个分类`;
    tree.innerHTML = `<div class="area-node">
      <div class="area-node-row ${productView.selectedCategoryId === 0 ? 'active' : ''}" data-pcat="0" style="padding-left:10px">
        <span class="tree-caret placeholder"></span><span class="tree-label">全部分类</span><span class="tree-count">${productView.categories.length}</span>
      </div>
      <div class="area-node-children">${categoryChildren(0, productView.categories).map((k) => productCategoryNodeHTML(k, 1)).join('')}</div>
    </div>`;
    tree.onclick = (e) => {
      const caret = e.target.closest('[data-ptoggle]');
      if (caret) {
        const id = Number(caret.dataset.ptoggle);
        if (productView.collapsed.has(id)) productView.collapsed.delete(id);
        else productView.collapsed.add(id);
        renderProductTree();
        return;
      }
      const row = e.target.closest('[data-pcat]');
      if (row) {
        productView.selectedCategoryId = Number(row.dataset.pcat);
        productView.page = 1;
        renderProductTree();
        loadProducts();
      }
    };
  }

  async function loadProducts() {
    const wrap = document.getElementById('productTableWrap');
    if (!wrap) return;
    wrap.innerHTML = '<div class="loading-block"><div class="spinner"></div>正在加载商品…</div>';
    try {
      const d = await api(`/api/basedata/products?${productFilterParams().toString()}`);
      productView.items = d.items || [];
      productView.total = Number(d.total || 0);
      if (Number(d.page)) productView.page = Number(d.page);
      if (Number(d.pageSize)) productView.pageSize = Number(d.pageSize);
      if (!productView.items.length && productView.page > 1) {
        productView.page -= 1;
        return loadProducts();
      }
      renderProductTable();
    } catch (err) {
      wrap.innerHTML = `<div class="area-empty" style="padding:36px;text-align:center;color:var(--red)">${esc(err.message)}</div>`;
    }
  }

  function productPagerHTML() {
    const totalPages = Math.max(1, Math.ceil(productView.total / productView.pageSize));
    const cur = productView.page;
    let start = Math.max(1, cur - 2);
    const end = Math.min(totalPages, start + 4);
    start = Math.max(1, end - 4);
    let btns = `<button type="button" class="pager-btn" data-page="${cur - 1}" ${cur <= 1 ? 'disabled' : ''}>上一页</button>`;
    for (let i = start; i <= end; i += 1) {
      btns += `<button type="button" class="pager-btn ${i === cur ? 'active' : ''}" data-page="${i}">${i}</button>`;
    }
    btns += `<button type="button" class="pager-btn" data-page="${cur + 1}" ${cur >= totalPages ? 'disabled' : ''}>下一页</button>`;
    return `<div class="pager">
      <span class="pager-info">共 ${num(productView.total)} 条</span>
      <div class="pager-btns">${btns}</div>
      <span class="pager-info" style="margin-left:auto">每页
        <select id="productPageSize">${[20, 50, 100].map((n) => `<option value="${n}" ${productView.pageSize === n ? 'selected' : ''}>${n}</option>`).join('')}</select> 条
      </span>
    </div>`;
  }

  function renderProductTable() {
    const wrap = document.getElementById('productTableWrap');
    if (!wrap) return;
    wrap.className = `table-size-${productView.tableSize}`;
    const arrow = (k) => (productView.sort === k ? (productView.order === 'asc' ? ' ↑' : ' ↓') : '');
    const canEdit = productBtn('edit');
    const canAudit = productBtn('audit');
    const canIssue = productBtn('issue');
    const canDel = productBtn('delete');
    const canClone = productBtn('clone');
    const canBatch = productBtn('batch');
    const showOps = canEdit || canAudit || canIssue || canDel || canClone;
    const rows = productView.items;
    const tdOps = canBatch ? `<th><input type="checkbox" id="productSelectAll"></th>` : '';
    const colCount = 15 + (canBatch ? 1 : 0) + (showOps ? 1 : 0);
    wrap.innerHTML = `<div class="table-wrap" style="overflow-x:auto"><table class="data" style="min-width:1600px">
      <thead><tr>
        ${tdOps}
        <th class="sortable" data-psort="code">自编码${arrow('code')}</th>
        <th class="sortable" data-psort="name">商品名称${arrow('name')}</th>
        <th>条码</th>
        <th>拼音简码</th>
        <th>分类</th>
        <th>主供应商</th>
        <th>品牌</th>
        <th>单位</th>
        <th>规格</th>
        <th>商品类型</th>
        <th class="sortable" data-psort="retailPrice">零售价${arrow('retailPrice')}</th>
        <th>进价</th>
        <th>毛利率%</th>
        <th>配送价</th>
        <th>状态</th>
        <th class="sortable" data-psort="created_at">建档日期${arrow('created_at')}</th>
        <th>创建人</th>
        ${showOps ? '<th class="t-right">操作</th>' : ''}
      </tr></thead>
      <tbody>${rows.length ? rows.map((it) => {
        const audit = Number(it.audit_status ?? it.auditStatus ?? 0);
        const ops = [
          canClone ? `<button class="btn-link" data-pclone="${it.id}">复制</button>` : '',
          canEdit ? `<button class="btn-link" data-pedit="${it.id}">编辑</button>` : '',
          canAudit && audit === 0 ? `<button class="btn-link" data-paudit="${it.id}">审核</button>` : '',
          canIssue && audit === 1 ? `<button class="btn-link" data-pissue="${it.id}">下发</button>` : '',
          canDel ? `<button class="btn-link danger" data-pdel="${it.id}">删除</button>` : '',
        ].filter(Boolean).join('');
        const typeLabel = ({NORMAL:'普通',SPLIT:'拆分',ASSEMBLE:'组装',AUTO_SPLIT:'自动拆分',AUTO_ASSEMBLE:'自动组装',PROMO_PACK:'特价打包'})[it.productType] || '-';
        return `<tr>
          ${canBatch ? `<td><input type="checkbox" class="product-select" data-id="${it.id}"></td>` : ''}
          <td class="mono">${esc(it.autoCode || it.code || '-')}</td>
          <td class="t-link">${esc(it.name || '-')}</td>
          <td class="mono">${esc(it.barcode || '-')}</td>
          <td class="mono">${esc(it.pinyinCode || '-')}</td>
          <td>${esc(it.categoryName || '-')}</td>
          <td>${esc(it.supplierName || '-')}</td>
          <td>${esc(it.brandName || '-')}</td>
          <td>${esc(it.unit || '-')}</td>
          <td>${esc(it.specText || '-')}</td>
          <td>${esc(typeLabel)}</td>
          <td class="t-num">${money(it.retailPrice)}</td>
          <td class="t-num">${money(it.costPrice)}</td>
          <td class="t-num">${(it.costRate ?? 0).toFixed(1)}</td>
          <td class="t-num">${money(it.shipPrice)}</td>
          <td>${productStatusBadge(it.status)}</td>
          <td class="mono">${esc(it.createdAt || '-')}</td>
          <td>${esc(it.creator || '-')}</td>
          ${showOps ? `<td class="t-right row-ops">${ops}</td>` : ''}
        </tr>`;
      }).join('') : `<tr><td colspan="${colCount}"><div class="pos-cart-empty">当前筛选条件下暂无商品</div></td></tr>`}</tbody>
    </table></div>${productPagerHTML()}`;
    wrap.querySelectorAll('[data-psort]').forEach((th) => th.addEventListener('click', () => {
      const k = th.dataset.psort;
      if (productView.sort === k) productView.order = productView.order === 'asc' ? 'desc' : 'asc';
      else { productView.sort = k; productView.order = 'asc'; }
      productView.page = 1;
      loadProducts();
    }));
    wrap.querySelectorAll('[data-page]').forEach((b) => b.addEventListener('click', () => {
      const p = Number(b.dataset.page);
      if (!p || p === productView.page) return;
      productView.page = p;
      loadProducts();
    }));
    wrap.querySelector('#productPageSize')?.addEventListener('change', (e) => {
      productView.pageSize = Number(e.target.value) || 20;
      productView.page = 1;
      loadProducts();
    });
    wrap.querySelectorAll('[data-pedit]').forEach((b) => b.addEventListener('click', () => openProductFormPage(Number(b.dataset.pedit))));
    wrap.querySelectorAll('[data-pclone]').forEach((b) => b.addEventListener('click', () => cloneProductUI(Number(b.dataset.pclone))));
    wrap.querySelectorAll('[data-paudit]').forEach((b) => b.addEventListener('click', () => openProductAudit(Number(b.dataset.paudit))));
    wrap.querySelectorAll('[data-pissue]').forEach((b) => b.addEventListener('click', () => openProductIssue(Number(b.dataset.pissue))));
    wrap.querySelectorAll('[data-pdel]').forEach((b) => b.addEventListener('click', () => deleteProduct(Number(b.dataset.pdel))));
    // 全选 / 单选
    wrap.querySelector('#productSelectAll')?.addEventListener('change', (e) => {
      wrap.querySelectorAll('.product-select').forEach((cb) => cb.checked = e.target.checked);
    });
  }

  async function cloneProductUI(id) {
    if (!window.confirm('确认复制该商品？复制后将生成一个新的商品（名称带"副本"）。')) return;
    try {
      const r = await api(`/api/basedata/products/${id}/clone`, { method: 'POST' });
      toast(`已复制生成商品 ${r.product.code}，即将跳转编辑页`);
      setTimeout(() => openProductFormPage(r.product.id), 600);
    } catch (e) { toast(e.message || '复制失败'); }
  }

  async function deleteProduct(id) {
    const item = productView.items.find((x) => Number(x.id) === id);
    const label = item ? `「${item.code || item.product_code || ''} ${item.name || item.product_name || ''}」` : '';
    if (!window.confirm(`确认删除商品${label}？存在库存或被单据引用时无法删除。`)) return;
    try {
      await api(`/api/basedata/products/${id}`, { method: 'DELETE' });
      toast('商品已删除');
      await loadProducts();
    } catch (err) { toast(err.message, 'error'); }
  }

  function openProductAudit(id) {
    const item = productView.items.find((x) => Number(x.id) === id) || {};
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>商品审核</h3><button type="button" class="modal-x" data-close>×</button></div>
      <form id="productAuditForm" autocomplete="off">
        <div class="modal-body">
          <div class="form-error" id="productAuditError"></div>
          <div class="field"><label>商品</label>
            <div class="input" style="display:flex;align-items:center;background:#f8fafc">${esc(item.code || '')} · ${esc(item.name || '')}</div></div>
          <div class="field"><label>审核结果</label>
            <div style="display:flex;gap:18px;padding:6px 2px">
              <label class="switch-item" style="flex:0 0 auto"><input type="radio" name="result" value="pass" checked><span>通过</span></label>
              <label class="switch-item" style="flex:0 0 auto"><input type="radio" name="result" value="reject"><span>驳回</span></label>
            </div></div>
          <div class="field"><label>审批意见</label>
            <textarea class="input" name="remark" rows="3" style="height:auto;padding:10px 12px" placeholder="填写审核意见或驳回原因"></textarea></div>
        </div>
        <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button>
          <button type="submit" class="btn btn-primary">提交审核</button></div>
      </form>`);
    const form = mask.querySelector('#productAuditForm');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      const errBox = mask.querySelector('#productAuditError');
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true; errBox.classList.remove('show');
      try {
        await api(`/api/basedata/products/${id}/audit`, {
          method: 'POST',
          body: JSON.stringify({ result: fd.get('result'), remark: String(fd.get('remark') || '') }),
        });
        close();
        toast(fd.get('result') === 'pass' ? '审核已通过' : '已驳回');
        await loadProducts();
      } catch (err) {
        errBox.textContent = err.message; errBox.classList.add('show'); btn.disabled = false;
      }
    });
  }

  async function openProductIssue(id) {
    const item = productView.items.find((x) => Number(x.id) === id) || {};
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>下发门店</h3><button type="button" class="modal-x" data-close>×</button></div>
      <form id="productIssueForm" autocomplete="off">
        <div class="modal-body">
          <div class="form-error" id="productIssueError"></div>
          <div class="field"><label>商品</label>
            <div class="input" style="display:flex;align-items:center;background:#f8fafc">${esc(item.code || '')} · ${esc(item.name || '')}</div></div>
          <div class="field"><label>选择门店</label>
            <label class="switch-item" style="margin-bottom:8px"><input type="checkbox" id="productIssueAll"><span>全选门店</span></label>
            <div id="productIssueStores" style="max-height:260px;overflow:auto;border:1px solid var(--line);border-radius:10px;padding:8px">
              <div class="loading-block" style="padding:20px"><div class="spinner"></div>正在加载门店…</div>
            </div></div>
        </div>
        <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button>
          <button type="submit" class="btn btn-primary">确认下发</button></div>
      </form>`);
    const list = mask.querySelector('#productIssueStores');
    try {
      const d = await api('/api/basedata/stores');
      const stores = d.stores || [];
      list.innerHTML = stores.length ? stores.map((s) => `<label class="switch-item" style="margin:4px 0"><input type="checkbox" data-store="${s.id}"><span>[${esc(s.store_no)}]${esc(s.store_name)}</span></label>`).join('')
        : '<div class="pos-cart-empty">暂无可下发门店</div>';
      const all = mask.querySelector('#productIssueAll');
      all?.addEventListener('change', () => {
        list.querySelectorAll('[data-store]').forEach((box) => { box.checked = all.checked; });
      });
      list.addEventListener('change', () => {
        const boxes = [...list.querySelectorAll('[data-store]')];
        if (all) all.checked = boxes.length > 0 && boxes.every((b) => b.checked);
      });
    } catch (err) {
      list.innerHTML = `<div class="pos-cart-empty" style="color:var(--red)">${esc(err.message)}</div>`;
    }
    const form = mask.querySelector('#productIssueForm');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const storeIds = [...mask.querySelectorAll('[data-store]')].filter((b) => b.checked).map((b) => Number(b.dataset.store));
      const errBox = mask.querySelector('#productIssueError');
      if (!storeIds.length) {
        errBox.textContent = '请至少选择一家门店'; errBox.classList.add('show'); return;
      }
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true; errBox.classList.remove('show');
      try {
        await api(`/api/basedata/products/${id}/issue`, { method: 'POST', body: JSON.stringify({ storeIds }) });
        close();
        toast(`已下发 ${storeIds.length} 家门店`);
        await loadProducts();
      } catch (err) {
        errBox.textContent = err.message; errBox.classList.add('show'); btn.disabled = false;
      }
    });
  }

  function downloadProductTemplate() {
    const csv = '\uFEFF商品编码,商品名称,分类编码,条码,单位,零售价,进价,状态,期初库存\nP0001,农夫山泉 550ml,DRINK,6901234567890,瓶,2.00,1.20,正常,100\n';
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = '商品导入模板.csv';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  function openProductImport() {
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>批量导入商品</h3><button type="button" class="modal-x" data-close>×</button></div>
      <form id="productImportForm" autocomplete="off">
        <div class="modal-body">
          <div class="form-error" id="productImportError"></div>
          <div class="field"><label>选择文件（.csv / .txt）</label>
            <input class="input" type="file" id="productImportFile" accept=".csv,.txt">
            <div class="hint">选择文件后将自动读取文本内容到下方输入框。</div></div>
          <div class="field"><label>导入内容</label>
            <textarea class="input" name="text" rows="8" style="height:auto;padding:10px 12px" placeholder="商品编码,商品名称,分类编码,条码,单位,零售价,进价,状态,期初库存&#10;P0001,农夫山泉 550ml,DRINK,6901234567890,瓶,2.00,1.20,正常,100"></textarea>
            <div class="hint">每行一条；按商品编码判重，重复自动跳过；导入商品默认待审核。</div>
            <div class="hint"><button type="button" class="btn-link" id="productTplDownload">下载 CSV 模板</button></div>
          </div>
        </div>
        <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button>
          <button type="submit" class="btn btn-primary">开始导入</button></div>
      </form>`);
    mask.querySelector('#productTplDownload')?.addEventListener('click', downloadProductTemplate);
    const fileInput = mask.querySelector('#productImportFile');
    fileInput?.addEventListener('change', () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => { mask.querySelector('[name="text"]').value = String(reader.result || ''); };
      reader.readAsText(file, 'utf-8');
    });
    const form = mask.querySelector('#productImportForm');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      const errBox = mask.querySelector('#productImportError');
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true; errBox.classList.remove('show');
      try {
        const result = await api('/api/basedata/products/import', { method: 'POST', body: JSON.stringify({ text: fd.get('text') }) });
        close();
        toast(`新增 ${Number(result.created) || 0} 条，跳过 ${Number(result.skipped) || 0} 条`);
        (result.errors || []).slice(0, 3).forEach((err) => toast(err, 'error'));
        await loadProducts();
      } catch (err) {
        errBox.textContent = err.message; errBox.classList.add('show'); btn.disabled = false;
      }
    });
  }

  async function exportProducts() {
    try {
      const res = await fetch(`/api/basedata/products/export?${productFilterParams(false).toString()}`, {
        headers: state.token ? { Authorization: `Bearer ${state.token}` } : {},
      });
      if (!res.ok) {
        let msg = `导出失败（${res.status}）`;
        try { const d = await res.json(); if (d.error) msg = d.error; } catch (e) { /* ignore */ }
        throw new Error(msg);
      }
      const blob = await res.blob();
      const now = new Date();
      const stamp = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, '0')}${String(now.getDate()).padStart(2, '0')}`;
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `商品导出_${stamp}.csv`;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      toast('导出已开始');
    } catch (err) { toast(err.message, 'error'); }
  }

  /* === 商品资料 · 表单 === */
  function pfField(label, inner, opt = {}) {
    return `<div class="field${opt.full ? ' full' : ''}"><label>${label}${opt.req ? ' <span class="required">*</span>' : ''}</label>${inner}${opt.hint ? `<div class="hint">${esc(opt.hint)}</div>` : ''}<div class="field-error"></div></div>`;
  }
  function pfText(name, value, opt = {}) {
    const attrs = ['class="input"', `name="${name}"`, `value="${esc(value ?? '')}"`];
    if (opt.req) attrs.push('data-required="1"');
    if (opt.num) attrs.push('data-num="1"');
    if (opt.placeholder) attrs.push(`placeholder="${esc(opt.placeholder)}"`);
    return `<input ${attrs.join(' ')}>`;
  }
  function pfSelect(name, options, value, opt = {}) {
    const opts = options.map((o) => `<option value="${esc(o.v)}" ${String(o.v) === String(value ?? '') ? 'selected' : ''}>${esc(o.t)}</option>`).join('');
    return `<select class="input" name="${name}"${opt.req ? ' data-required="1"' : ''}>${opts}</select>`;
  }
  function pfPriceGrid(member, wholesale, prefix = 'price') {
    const ml = [
      { code: 'MEMBER1', name: '会员价1' },
      { code: 'MEMBER2', name: '会员价2' },
      { code: 'MEMBER3', name: '会员价3' },
    ];
    const wl = [
      { code: 'WHOLESALE1', name: '批发价1' },
      { code: 'WHOLESALE2', name: '批发价2' },
      { code: 'WHOLESALE3', name: '批发价3' },
    ];
    const mc = ml.map((l) => {
      const v = member ? member[l.code] : '';
      return `<div class="price-cell"><label>${esc(l.name)}</label><input class="input" data-num="1" name="${prefix}_member_${l.code}" value="${esc(v ?? '')}"></div>`;
    }).join('');
    const wc = wl.map((l) => {
      const v = wholesale ? wholesale[l.code] : '';
      return `<div class="price-cell"><label>${esc(l.name)}</label><input class="input" data-num="1" name="${prefix}_wholesale_${l.code}" value="${esc(v ?? '')}"></div>`;
    }).join('');
    return `<div class="price-grid"><div class="price-group-title">会员价</div>${mc}<div class="price-group-title">批发价</div>${wc}</div>`;
  }
  function pfSwitchGrid(values) {
    return `<div class="switch-grid">${PRODUCT_SWITCHES.map(([k, label]) => `<label class="switch-item"><input type="checkbox" name="${k}" ${values[k] ? 'checked' : ''}><span>${esc(label)}</span></label>`).join('')}</div>`;
  }
  function productBarcodeRow(d = {}) {
    return `<tr>
      <td><input class="input" data-f="barcode" value="${esc(d.barcode || '')}" placeholder="辅助条码"></td>
      <td><input class="input" data-f="remark" value="${esc(d.remark || '')}" placeholder="备注"></td>
      <td class="t-right"><button type="button" class="btn-link danger" data-remove>删除</button></td>
    </tr>`;
  }
  function productUnitRow(d = {}) {
    const val = (a, b) => esc(d[a] ?? d[b] ?? '');
    const pr = d.prices || {};
    const member = pr.member || {};
    const priceInput = (code, v) => `<input class="input sm" data-num="1" data-price="${code}" value="${esc(v ?? '')}">`;
    return `<tr>
      <td><input class="input" data-f="unitName" value="${val('unitName', 'unit_name')}" placeholder="箱"></td>
      <td><input class="input" data-f="unitBarcode" value="${val('unitBarcode', 'unit_barcode')}" placeholder="条码"></td>
      <td><input class="input xs" data-num="1" data-f="factor" value="${val('factor', 'factor')}" placeholder="10"></td>
      <td><input class="input sm" data-f="packName" value="${val('packName', 'pack_name')}"></td>
      <td><input class="input sm" data-f="packCode" value="${val('packCode', 'pack_code')}"></td>
      <td><input class="input sm" data-num="1" data-f="costPrice" value="${val('costPrice', 'cost_price')}"></td>
      <td><input class="input sm" data-num="1" data-f="retailPrice" value="${val('retailPrice', 'retail_price')}"></td>
      ${MEMBER_LEVELS.map((l) => `<td>${priceInput(l.code, member[l.code])}</td>`).join('')}
      <td>${priceInput('wholesale', pr.wholesale)}</td>
      <td class="t-right"><button type="button" class="btn-link danger" data-remove>删除</button></td>
    </tr>`;
  }
  function productSpecRow(d = {}) {
    const val = (a, b) => esc(d[a] ?? d[b] ?? '');
    const pr = d.prices || {};
    const member = pr.member || {};
    const priceInput = (code, v) => `<input class="input sm" data-num="1" data-price="${code}" value="${esc(v ?? '')}">`;
    return `<tr>
      <td><input class="input" data-f="specName" value="${val('specName', 'spec_name')}" placeholder="红色 / XL"></td>
      <td><input class="input" data-f="specBarcode" value="${val('specBarcode', 'spec_barcode')}"></td>
      <td><input class="input sm" data-f="specType" value="${val('specType', 'spec_type')}" placeholder="颜色"></td>
      <td><input class="input sm" data-num="1" data-f="retailPrice" value="${val('retailPrice', 'retail_price')}"></td>
      ${MEMBER_LEVELS.map((l) => `<td>${priceInput(l.code, member[l.code])}</td>`).join('')}
      <td>${priceInput('wholesale', pr.wholesale)}</td>
      <td><input class="input xs" data-num="1" data-f="stockRatio" value="${esc(d.stockRatio ?? d.stock_ratio ?? 100)}"></td>
      <td style="text-align:center"><input type="radio" name="specDefault" data-f="isDefault" ${d.isDefault ? 'checked' : ''}></td>
      <td><select class="input sm" data-f="status"><option value="1" ${Number(d.status ?? 1) === 1 ? 'selected' : ''}>启用</option><option value="0" ${Number(d.status) === 0 ? 'selected' : ''}>停用</option></select></td>
      <td class="t-right"><button type="button" class="btn-link danger" data-remove>删除</button></td>
    </tr>`;
  }
  function productImageSrc(img, productId) {
    if (img.data) return img.data;
    const withToken = (u) => `${u}${u.includes('?') ? '&' : '?'}token=${encodeURIComponent(state.token)}`;
    if (img.url) {
      if (/^https?:\/\//.test(img.url)) return img.url;
      if (img.url.startsWith('/api/')) return withToken(img.url);
      if (img.url.startsWith('/')) return img.url;
    }
    const tenant = state.profile?.tenant?.tenant_no || 'demo';
    const fname = img.filename || (img.path ? String(img.path).split('/').pop() : '') || String(img.url || '').split('/').pop();
    return withToken(`/api/files/products/${encodeURIComponent(tenant)}/${Number(productId) || 0}/${encodeURIComponent(fname)}`);
  }
  function goProductList() {
    history.pushState({}, '', '/basedata/product');
    state.route = '/basedata/product';
    renderSidebar(); renderTopbar(); renderRoute();
  }

  async function openProductFormPage(productId) {
    history.pushState({}, '', `/basedata/product/form${productId ? `?id=${productId}` : ''}`);
    state.route = '/basedata/product';
    renderSidebar(); renderTopbar(); renderRoute();
  }

  async function renderProductFormPage(menu) {
    const content = document.getElementById('content');
    const productId = Number(new URLSearchParams(location.search).get('id') || 0);
    content.innerHTML = `<div class="page"><div class="panel"><div class="loading-block"><div class="spinner"></div>正在加载商品表单…</div></div></div>`;
    let categories = [];
    let detail = null;
    let detailResp = {};
    try {
      const cd = await api('/api/basedata/categories');
      categories = cd.categories || [];
      if (productId) {
        const resp = await api(`/api/basedata/products/${productId}`);
        detailResp = resp || {};
        detail = resp.product || resp;
      }
    } catch (err) {
      content.innerHTML = `<div class="page"><div class="panel"><div class="loading-block" style="color:var(--red)">${esc(err.message)}</div></div></div>`;
      return;
    }
    const p = detail || {};
    const gv = (...keys) => {
      for (const k of keys) {
        if (p[k] !== undefined && p[k] !== null && p[k] !== '') return p[k];
      }
      return '';
    };
    const snake = (k) => k.replace(/[A-Z]/g, (m) => `_${m.toLowerCase()}`);
    const V = (key, def = '') => { const v = gv(key, snake(key)); return v === '' ? def : v; };
    const prices = (detail && detail.prices) || detailResp.prices || {};
    const member = prices.member || {};
    const sw = {};
    PRODUCT_SWITCHES.forEach(([k]) => {
      sw[k] = detail ? Number(gv(k, snake(k))) === 1
        : (['allowPromotion', 'allowPriceChange', 'allowOrderDiscount', 'allowGift', 'allowSale', 'manageStock', 'joinPoints'].includes(k) ? 1 : 0);
    });
    const barcodes = (detail && detail.barcodes) || detailResp.barcodes || [];
    const units = (detail && detail.units) || detailResp.units || [];
    const specs = (detail && detail.specs) || detailResp.specs || [];
    let formImages = (((detail && detail.images) || detailResp.images || [])).map((im) => ({
      id: im.id, url: im.url || '', filename: im.filename || (im.path ? String(im.path).split('/').pop() : '') || '',
      isMain: !!(im.isMain ?? im.is_main), isNew: false,
    }));
    if (formImages.length && !formImages.some((im) => im.isMain)) formImages[0].isMain = true;
    const dt = (v) => String(v || '').replace(' ', 'T').slice(0, 16);
    const catOptions = [];
    const walk = (pid, depth) => categoryChildren(pid, categories).forEach((c) => {
      catOptions.push({ v: c.id, t: `${'　'.repeat(depth)}[${c.category_code}]${c.category_name}` });
      walk(c.id, depth + 1);
    });
    walk(0, 0);
    const categorySelect = `<option value="0">请选择分类</option>${catOptions.map((o) => `<option value="${o.v}" ${Number(V('categoryId', 0)) === o.v ? 'selected' : ''}>${esc(o.t)}</option>`).join('')}`;
    const isFree = !!sw.isFreePrice;
    const readonlyHTML = detail ? `<div class="form-section-title">维护信息</div>
      <div class="readonly-grid">
        <div><span>创建人</span><b>${esc(V('creator', '-'))}</b></div>
        <div><span>创建时间</span><b>${esc(V('createdAt', '-'))}</b></div>
        <div><span>修改人</span><b>${esc(V('updater', '-'))}</b></div>
        <div><span>修改时间</span><b>${esc(V('updatedAt', '-'))}</b></div>
        <div><span>商品来源</span><b>${esc(V('source', '手工新增'))}</b></div>
        <div><span>审核人</span><b>${esc(V('auditBy', '-'))}</b></div>
        <div><span>审核时间</span><b>${esc(V('auditAt', '-'))}</b></div>
        <div><span>审核意见</span><b>${esc(V('auditRemark', '-'))}</b></div>
      </div>` : '';
    const tab1 = `<div class="tab-pane active" data-pane="0">
      <div class="form-section-title">基础信息</div>
      <div class="form-grid-2">
        ${pfField('商品编码', pfText('code', V('code'), { req: true, placeholder: '如 P0001' }), { req: true })}
        ${pfField('商品名称', pfText('name', V('name'), { req: true }), { req: true })}
        ${pfField('主条码', pfText('barcode', V('barcode')))}
        ${pfField('品牌', pfText('brand', V('brand')))}
        ${pfField('基本单位', pfText('unit', V('unit'), { req: true, placeholder: '个 / 盒 / 瓶' }), { req: true })}
        ${pfField('规格描述', pfText('specText', V('specText'), { placeholder: '如 500ml' }))}
        ${pfField('商品状态', pfSelect('status', PRODUCT_STATUS_META.map((m) => ({ v: m.v, t: m.text })), V('status', 1)))}
        ${pfField('期初库存', pfText('initStock', V('initStock', 0), { num: true }))}
      </div>
      <div class="field"><label>分类 <span class="required">*</span></label>
        <input class="input" id="pfCategoryFilter" placeholder="输入关键字过滤分类" autocomplete="off">
        <select class="input" name="categoryId" data-required="1" style="margin-top:8px">${categorySelect}</select>
        <div class="field-error"></div>
      </div>
      <div class="form-grid-2">
        ${pfField('零售价', pfText('retailPrice', V('retailPrice'), { req: !isFree, num: true, placeholder: '0.00' }), { req: !isFree })}
        ${pfField('进价', pfText('costPrice', V('costPrice'), { num: true, placeholder: '0.00' }))}
        ${pfField('积分方式', pfSelect('pointsMode', [{ v: 'AMOUNT', t: '按金额' }, { v: 'QTY', t: '按数量' }], V('pointsMode', 'AMOUNT')))}
        ${pfField('每单位积分值', pfText('pointsRate', V('pointsRate'), { num: true }))}
      </div>
      ${pfField('积分规则说明', pfText('pointsRemark', V('pointsRemark'), { placeholder: '如：每消费 1 元积 1 分' }))}
      <div class="form-grid-2">
        ${pfField('物流模式', pfSelect('logisticsMode', [{ v: 'CENTRAL', t: '统配' }, { v: 'DIRECT', t: '直配' }, { v: 'SELF', t: '自采' }, { v: 'CROSS', t: '越库' }], V('logisticsMode', 'CENTRAL')))}
        ${pfField('存储方式', pfSelect('storageMode', [{ v: 'NORMAL', t: '常温' }, { v: 'COLD', t: '冷藏' }, { v: 'FROZEN', t: '冷冻' }], V('storageMode', 'NORMAL')))}
      </div>
      <div class="form-section-title">零售控制</div>
      ${pfSwitchGrid(sw)}
      <div class="form-section-title">价格体系</div>
      ${pfPriceGrid(member, prices.wholesale)}
    </div>`;
    const tab2 = `<div class="tab-pane" data-pane="1">
      <div class="form-section-title">一品多码</div>
      <p class="muted" style="font-size:12px;margin:0 0 10px">辅助条码用于同一商品的多条码识别，需全局唯一。</p>
      <div class="dyn-scroll"><table class="data dyn-table">
        <thead><tr><th>辅助条码 <span class="required">*</span></th><th>备注</th><th class="t-right">操作</th></tr></thead>
        <tbody id="pfBarcodeRows">${barcodes.map((b) => productBarcodeRow(b)).join('')}</tbody>
      </table></div>
      <button type="button" class="btn btn-secondary btn-sm" id="pfAddBarcode">${icon('plus')}添加条码</button>
    </div>`;
    const tab3 = `<div class="tab-pane" data-pane="2">
      <div class="form-section-title">包装单位</div>
      <p class="muted" style="font-size:12px;margin:0 0 10px">换算率相对基本单位，需大于 0；同一商品包装单位不可重复。</p>
      <div class="dyn-scroll"><table class="data dyn-table">
        <thead><tr><th>包装单位 <span class="required">*</span></th><th>包装条码</th><th>换算率 <span class="required">*</span></th><th>包装名称</th><th>包装自编码</th>
          <th>包装进价</th><th>包装售价</th>${MEMBER_LEVELS.map((l) => `<th>${esc(l.name)}</th>`).join('')}<th>批发价</th><th class="t-right">操作</th></tr></thead>
        <tbody id="pfUnitRows">${units.map((u) => productUnitRow(u)).join('')}</tbody>
      </table></div>
      <button type="button" class="btn btn-secondary btn-sm" id="pfAddUnit">${icon('plus')}添加包装单位</button>
    </div>`;
    const tab4 = `<div class="tab-pane" data-pane="3">
      <div class="form-section-title">规格商品</div>
      <p class="muted" style="font-size:12px;margin:0 0 10px">规格不绑定辅助条码与包装单位；默认规格有且仅有一条。</p>
      <div class="dyn-scroll"><table class="data dyn-table">
        <thead><tr><th>规格名称 <span class="required">*</span></th><th>规格条码</th><th>规格类型</th><th>零售价</th>
          ${MEMBER_LEVELS.map((l) => `<th>${esc(l.name)}</th>`).join('')}<th>批发价</th><th>扣减比例</th><th>默认</th><th>状态</th><th class="t-right">操作</th></tr></thead>
        <tbody id="pfSpecRows">${specs.map((s) => productSpecRow(s)).join('')}</tbody>
      </table></div>
      <button type="button" class="btn btn-secondary btn-sm" id="pfAddSpec">${icon('plus')}添加规格</button>
    </div>`;
    const tab5 = `<div class="tab-pane" data-pane="4">
      <div class="form-section-title">商品图片</div>
      <p class="muted" style="font-size:12px;margin:0 0 12px">单商品最多 5 张，单张 ≤2MB，支持 jpg / jpeg / bmp / png，建议尺寸 600–1024px。</p>
      <div class="image-grid" id="pfImageGrid"></div>
      <input type="file" id="pfImageInput" accept=".jpg,.jpeg,.bmp,.png,image/jpeg,image/png,image/bmp" multiple style="display:none">
      <button type="button" class="btn btn-secondary btn-sm" id="pfAddImage">${icon('plus')}上传图片</button>
    </div>`;
    const tab6 = `<div class="tab-pane" data-pane="5">
      <div class="form-section-title">营业设置</div>
      <div class="form-grid-2">
        ${pfField('提成方式', pfText('commissionMode', V('commissionMode')))}
        ${pfField('进项税率（%）', pfText('taxInRate', V('taxInRate'), { num: true }))}
        ${pfField('销项税率（%）', pfText('taxOutRate', V('taxOutRate'), { num: true }))}
        ${pfField('促销联营扣率（%）', pfText('promoJointRate', V('promoJointRate'), { num: true }))}
      </div>
      <div class="form-section-title">促销信息</div>
      <div class="form-grid-2">
        ${pfField('促销价', pfText('promoPrice', V('promoPrice'), { num: true }))}
        ${pfField('促销进价', pfText('promoCost', V('promoCost'), { num: true }))}
        ${pfField('促销开始时间', `<input class="input" type="datetime-local" name="promoStart" value="${esc(dt(V('promoStart')))}">`)}
        ${pfField('促销结束时间', `<input class="input" type="datetime-local" name="promoEnd" value="${esc(dt(V('promoEnd')))}">`)}
      </div>
      <label class="switch-item" style="margin-bottom:6px"><input type="checkbox" name="joinSpecialDiscount" ${Number(V('joinSpecialDiscount', 1)) === 1 ? 'checked' : ''}><span>参与特价折扣</span></label>
      <div class="form-section-title">仓储与物理属性</div>
      <div class="form-grid-2">
        ${pfField('库存下限', pfText('stockMin', V('stockMin'), { num: true }))}
        ${pfField('库存上限', pfText('stockMax', V('stockMax'), { num: true }))}
        ${pfField('重量', pfText('weight', V('weight'), { num: true }))}
        ${pfField('皮重', pfText('tareWeight', V('tareWeight'), { num: true }))}
        ${pfField('包装数量', pfText('packQty', V('packQty'), { num: true }))}
        ${pfField('保质期数值', pfText('shelfLifeValue', V('shelfLifeValue'), { num: true }))}
        ${pfField('保质期单位', pfSelect('shelfLifeUnit', [{ v: 'DAY', t: '天' }, { v: 'MONTH', t: '月' }], V('shelfLifeUnit', 'DAY')))}
        ${pfField('货架号', pfText('shelfNo', V('shelfNo')))}
        ${pfField('托盘底数', pfText('palletBase', V('palletBase'), { num: true }))}
        ${pfField('托盘层数', pfText('palletLayer', V('palletLayer'), { num: true }))}
        ${pfField('托盘存数', pfText('palletQty', V('palletQty'), { num: true }))}
        ${pfField('批发起订量', pfText('wholesaleMinQty', V('wholesaleMinQty'), { num: true }))}
      </div>
      ${pfField('产品说明', `<textarea class="input" name="description" rows="4" style="height:auto;padding:10px 12px">${esc(V('description'))}</textarea>`)}
      ${readonlyHTML}
    </div>`;
    const tabsHTML = PRODUCT_TABS.map((t, i) => `<button type="button" data-tab="${i}" class="${i === 0 ? 'active' : ''}">${esc(t)}</button>`).join('');
    const canSave = productBtn(productId ? 'edit' : 'add');
    content.innerHTML = `<div class="page">
      <div class="page-head">
        <div><button class="btn btn-link" id="pfBack">${icon('chevron', 'chev-l')}返回列表</button>
          <div class="eyebrow" style="margin-top:8px">${esc(menu.group_name)} / 商品资料</div>
          <h1>${productId ? '编辑商品' : '新增商品'}</h1>
          <p>${productId ? `商品编码：${esc(V('code', '-'))} · 维护 6 个 Tab 的完整商品档案。` : '填写商品基础信息与价格体系，业务规则由后端二次校验。'}</p></div>
        <div class="head-actions">
          <button class="btn btn-secondary" id="pfCancel">取消</button>
          ${canSave ? `<button class="btn btn-primary" id="pfSave">${icon('check')}保存</button>` : ''}
        </div>
      </div>
      <div class="panel" id="productFormRoot">
        <div class="product-tabs" id="pfTabs">${tabsHTML}</div>
        ${tab1}${tab2}${tab3}${tab4}${tab5}${tab6}
      </div>
    </div>`;
    const root = document.getElementById('productFormRoot');
    let dirty = false;
    const tabBtns = [...root.querySelectorAll('#pfTabs [data-tab]')];
    const panes = [...root.querySelectorAll('[data-pane]')];
    const activateTab = (i) => {
      tabBtns.forEach((b) => b.classList.toggle('active', Number(b.dataset.tab) === i));
      panes.forEach((pn) => pn.classList.toggle('active', Number(pn.dataset.pane) === i));
    };
    tabBtns.forEach((b) => b.addEventListener('click', () => activateTab(Number(b.dataset.tab))));
    root.addEventListener('input', (e) => {
      dirty = true;
      const t = e.target;
      if (t.matches('[data-num]')) {
        const cleaned = t.value.replace(/[^\d.]/g, '').replace(/^(\d*\.?\d*).*$/, '$1');
        if (cleaned !== t.value) t.value = cleaned;
      }
    });
    root.addEventListener('change', () => { dirty = true; });
    root.addEventListener('click', (e) => {
      const rm = e.target.closest('[data-remove]');
      if (rm) {
        rm.closest('tr')?.remove();
        dirty = true;
      }
    });
    root.querySelector('#pfAddBarcode')?.addEventListener('click', () => {
      root.querySelector('#pfBarcodeRows').insertAdjacentHTML('beforeend', productBarcodeRow({}));
      dirty = true;
    });
    root.querySelector('#pfAddUnit')?.addEventListener('click', () => {
      root.querySelector('#pfUnitRows').insertAdjacentHTML('beforeend', productUnitRow({}));
      dirty = true;
    });
    root.querySelector('#pfAddSpec')?.addEventListener('click', () => {
      root.querySelector('#pfSpecRows').insertAdjacentHTML('beforeend', productSpecRow({}));
      dirty = true;
    });
    const catFilter = root.querySelector('#pfCategoryFilter');
    const catSel = root.querySelector('[name="categoryId"]');
    catFilter?.addEventListener('input', () => {
      const q = catFilter.value.trim().toLowerCase();
      [...catSel.options].forEach((o, i) => { if (i > 0) o.hidden = !!q && !o.textContent.toLowerCase().includes(q); });
    });
    const freeBox = root.querySelector('[name="isFreePrice"]');
    const retailInput = root.querySelector('[name="retailPrice"]');
    const syncFree = () => {
      if (!retailInput) return;
      if (freeBox && freeBox.checked) retailInput.removeAttribute('data-required');
      else retailInput.setAttribute('data-required', '1');
    };
    freeBox?.addEventListener('change', syncFree);
    const manageBox = root.querySelector('[name="manageStock"]');
    const syncStock = () => {
      const on = manageBox ? manageBox.checked : true;
      ['stockMin', 'stockMax'].forEach((n) => {
        const el = root.querySelector(`[name="${n}"]`);
        if (el) el.disabled = !on;
      });
    };
    manageBox?.addEventListener('change', syncStock);
    syncStock();
    const imageGrid = root.querySelector('#pfImageGrid');
    const ensureMain = () => {
      if (formImages.length && !formImages.some((im) => im.isMain)) formImages[0].isMain = true;
    };
    const renderImages = () => {
      imageGrid.innerHTML = formImages.length ? formImages.map((im, i) => `
        <div class="image-item">
          <img src="${esc(productImageSrc(im, productId))}" alt="${esc(im.filename || '商品图片')}">
          <button type="button" class="image-remove" data-img-remove="${i}" title="删除">×</button>
          <label class="image-main"><input type="radio" name="imgMain" data-img-main="${i}" ${im.isMain ? 'checked' : ''}>主图</label>
        </div>`).join('') : '<div class="pos-cart-empty" style="grid-column:1/-1;border:1px dashed var(--line-strong);border-radius:10px">暂未上传图片</div>';
    };
    renderImages();
    imageGrid.addEventListener('click', (e) => {
      const rm = e.target.closest('[data-img-remove]');
      if (!rm) return;
      formImages.splice(Number(rm.dataset.imgRemove), 1);
      ensureMain();
      renderImages();
      dirty = true;
    });
    imageGrid.addEventListener('change', (e) => {
      if (!e.target.matches('[data-img-main]')) return;
      const idx = Number(e.target.dataset.imgMain);
      formImages.forEach((im, i) => { im.isMain = i === idx; });
      renderImages();
      dirty = true;
    });
    const imageInput = root.querySelector('#pfImageInput');
    root.querySelector('#pfAddImage')?.addEventListener('click', () => imageInput.click());
    imageInput?.addEventListener('change', async () => {
      const files = [...imageInput.files];
      imageInput.value = '';
      for (const file of files) {
        if (formImages.length >= 5) { toast('单商品最多上传 5 张图片', 'error'); break; }
        const ext = (file.name.split('.').pop() || '').toLowerCase();
        if (!['jpg', 'jpeg', 'bmp', 'png'].includes(ext)) { toast(`${file.name} 格式不支持`, 'error'); continue; }
        if (file.size > 2 * 1024 * 1024) { toast(`${file.name} 超过 2MB`, 'error'); continue; }
        const data = await new Promise((resolve) => {
          const reader = new FileReader();
          reader.onload = () => resolve(String(reader.result || ''));
          reader.readAsDataURL(file);
        });
        formImages.push({ filename: file.name, data, isMain: formImages.length === 0, isNew: true });
      }
      dirty = true;
      renderImages();
    });
    const leave = () => {
      if (dirty && !window.confirm('有未保存的内容，确认离开？')) return;
      goProductList();
    };
    document.getElementById('pfBack')?.addEventListener('click', leave);
    document.getElementById('pfCancel')?.addEventListener('click', leave);
    document.getElementById('pfSave')?.addEventListener('click', () => { saveProductForm(root, productId, detail, formImages, panes); });
  }

  function saveProductForm(root, productId, detail, formImages, panes) {
    const q = (n) => root.querySelector(`[name="${n}"]`);
    const sval = (n) => String(q(n)?.value ?? '').trim();
    const n0 = (n) => { const v = sval(n); return v === '' ? 0 : Number(v); };
    const rowVal = (tr, f) => String(tr.querySelector(`[data-f="${f}"]`)?.value ?? '').trim();
    const rowPrice = (tr, code) => { const v = tr.querySelector(`[data-price="${code}"]`)?.value ?? ''; return v === '' ? 0 : Number(v); };
    let firstBad = null;
    let firstMsg = '';
    const markBad = (el, msg) => {
      if (!el) return;
      el.classList.add('invalid');
      const field = el.closest('.field');
      if (field) {
        field.classList.add('invalid');
        const fe = field.querySelector('.field-error');
        if (fe) fe.textContent = msg;
      }
      if (!firstBad) { firstBad = el; firstMsg = msg; }
    };
    root.querySelectorAll('.invalid').forEach((el) => el.classList.remove('invalid'));
    root.querySelectorAll('.field.invalid').forEach((el) => el.classList.remove('invalid'));
    root.querySelectorAll('.field-error').forEach((el) => { el.textContent = ''; });
    const free = !!q('isFreePrice')?.checked;
    root.querySelectorAll('[data-required]').forEach((el) => {
      if (el.name === 'retailPrice' && free) return;
      const v = String(el.value ?? '').trim();
      if (!v || (el.name === 'categoryId' && v === '0')) markBad(el, '请填写该项');
    });
    root.querySelectorAll('#pfBarcodeRows tr').forEach((tr) => {
      const inp = tr.querySelector('[data-f="barcode"]');
      if (inp && !inp.value.trim()) markBad(inp, '辅助条码必填');
    });
    root.querySelectorAll('#pfUnitRows tr').forEach((tr) => {
      const name = tr.querySelector('[data-f="unitName"]');
      const factor = tr.querySelector('[data-f="factor"]');
      if (name && !name.value.trim()) markBad(name, '包装单位必填');
      if (factor && !(Number(factor.value) > 0)) markBad(factor, '换算率需大于 0');
    });
    root.querySelectorAll('#pfSpecRows tr').forEach((tr) => {
      const name = tr.querySelector('[data-f="specName"]');
      const ratio = tr.querySelector('[data-f="stockRatio"]');
      if (name && !name.value.trim()) markBad(name, '规格名称必填');
      if (ratio && (Number(ratio.value) < 0 || Number(ratio.value) > 100)) markBad(ratio, '扣减比例需在 0-100 之间');
    });
    if (firstBad) {
      const pane = firstBad.closest('[data-pane]');
      if (pane) {
        const idx = Number(pane.dataset.pane);
        panes.forEach((pn) => pn.classList.toggle('active', Number(pn.dataset.pane) === idx));
        const tabBtn = root.querySelector(`#pfTabs [data-tab="${idx}"]`);
        root.querySelectorAll('#pfTabs [data-tab]').forEach((b) => b.classList.toggle('active', b === tabBtn));
      }
      firstBad.scrollIntoView({ block: 'center', behavior: 'smooth' });
      toast(firstMsg || '请完善必填项', 'error');
      return;
    }
    const switchPayload = {};
    PRODUCT_SWITCHES.forEach(([k]) => { switchPayload[k] = q(k)?.checked ? 1 : 0; });
    const priceLevels = [
      { code: 'MEMBER1', name: '会员价1' }, { code: 'MEMBER2', name: '会员价2' }, { code: 'MEMBER3', name: '会员价3' },
    ];
    const member = {};
    priceLevels.forEach((l) => { member[l.code] = n0(`price_member_${l.code}`); });
    const wholesale = {};
    [{ code: 'WHOLESALE1' }, { code: 'WHOLESALE2' }, { code: 'WHOLESALE3' }].forEach((l) => {
      wholesale[l.code] = n0(`price_wholesale_${l.code}`);
    });
    const loadRowMember = (tr) => {
      const rm = {};
      [{ code: 'MEMBER1' }, { code: 'MEMBER2' }, { code: 'MEMBER3' }].forEach((l) => { rm[l.code] = rowPrice(tr, l.code); });
      return rm;
    };
    const loadRowWholesale = (tr) => {
      const rw = {};
      [{ code: 'WHOLESALE1' }, { code: 'WHOLESALE2' }, { code: 'WHOLESALE3' }].forEach((l) => { rw[l.code] = rowPrice(tr, l.code); });
      return rw;
    };
    const barcodes = [...root.querySelectorAll('#pfBarcodeRows tr')].map((tr) => ({
      barcode: rowVal(tr, 'barcode'), remark: rowVal(tr, 'remark'),
    }));
    const units = [...root.querySelectorAll('#pfUnitRows tr')].map((tr) => ({
      unitName: rowVal(tr, 'unitName'), unitBarcode: rowVal(tr, 'unitBarcode'),
      factor: Number(rowVal(tr, 'factor') || 0), packName: rowVal(tr, 'packName'), packCode: rowVal(tr, 'packCode'),
      costPrice: Number(rowVal(tr, 'costPrice') || 0), retailPrice: Number(rowVal(tr, 'retailPrice') || 0),
      prices: { member: loadRowMember(tr), wholesale: loadRowWholesale(tr) },
    }));
    const specs = [...root.querySelectorAll('#pfSpecRows tr')].map((tr) => ({
      specName: rowVal(tr, 'specName'), specBarcode: rowVal(tr, 'specBarcode'), specType: rowVal(tr, 'specType'),
      retailPrice: Number(rowVal(tr, 'retailPrice') || 0), stockRatio: Number(rowVal(tr, 'stockRatio') || 0),
      isDefault: !!tr.querySelector('[data-f="isDefault"]')?.checked,
      status: Number(rowVal(tr, 'status') || 1),
      prices: { member: loadRowMember(tr), wholesale: loadRowWholesale(tr) },
    }));
    const payload = {
      code: sval('code'), name: sval('name'), categoryId: Number(sval('categoryId') || 0),
      barcode: sval('barcode'), brand: sval('brand'), unit: sval('unit'), specText: sval('specText'),
      status: Number(sval('status') || 1), initStock: n0('initStock'),
      pointsMode: sval('pointsMode'), pointsRate: n0('pointsRate'), pointsRemark: sval('pointsRemark'),
      logisticsMode: sval('logisticsMode'), storageMode: sval('storageMode'),
      retailPrice: n0('retailPrice'), costPrice: n0('costPrice'),
      // v1.2 新字段
      productType: sval('productType') || 'NORMAL',
      pricingMode: sval('pricingMode') || 'NORMAL',
      supplierId: Number(sval('supplierId') || 0),
      brandId: Number(sval('brandId') || 0),
      distributionMode: sval('distributionMode') || '',
      pinyinCode: sval('pinyinCode'), autoCode: sval('autoCode'),
      origin: sval('origin'),
      purchaseUnit: sval('purchaseUnit'), wholesaleUnit: sval('wholesaleUnit'), shipUnit: sval('shipUnit'),
      minPrice: n0('minPrice'), shipPrice: n0('shipPrice'),
      ...switchPayload,
      commissionMode: sval('commissionMode'), taxInRate: n0('taxInRate'), taxOutRate: n0('taxOutRate'),
      promoPrice: n0('promoPrice'), promoCost: n0('promoCost'), promoStart: sval('promoStart'), promoEnd: sval('promoEnd'),
      promoJointRate: n0('promoJointRate'), joinSpecialDiscount: q('joinSpecialDiscount')?.checked ? 1 : 0,
      stockMin: n0('stockMin'), stockMax: n0('stockMax'), weight: n0('weight'), tareWeight: n0('tareWeight'),
      packQty: n0('packQty'), shelfLifeValue: n0('shelfLifeValue'), shelfLifeUnit: sval('shelfLifeUnit'),
      shelfNo: sval('shelfNo'), palletBase: n0('palletBase'), palletLayer: n0('palletLayer'), palletQty: n0('palletQty'),
      wholesaleMinQty: n0('wholesaleMinQty'), description: sval('description'),
      source: detail ? (detail.source || '手工新增') : '手工新增',
      prices: { member, wholesale, ship: n0('shipPrice') },
      barcodes, units, specs,
      images: formImages.map((im) => (im.id ? { id: im.id, url: im.url, isMain: !!im.isMain } : { filename: im.filename, data: im.data, isMain: !!im.isMain })),
    };
    if (detail) payload.version = Number(detail.version) || 1;
    const btn = document.getElementById('pfSave');
    if (btn) btn.disabled = true;
    api(productId ? `/api/basedata/products/${productId}` : '/api/basedata/products', {
      method: productId ? 'PUT' : 'POST',
      body: JSON.stringify(payload),
    }).then(() => {
      toast('商品已保存');
      goProductList();
    }).catch((err) => {
      toast(err.message, 'error');
      if (btn) btn.disabled = false;
    });
  }


  /* === 新品申请 === */
  const APPLY_STATUS_META = [
    { v: 'draft', text: '待提交', cls: 'gray' },
    { v: 'pending', text: '待审核', cls: 'orange' },
    { v: 'approved', text: '已审核', cls: 'green' },
    { v: 'rejected', text: '已驳回', cls: 'pink' },
  ];
  function applyDefaultRange() {
    const end = new Date();
    const start = new Date();
    start.setDate(start.getDate() - 30);
    const f = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    return { start: f(start), end: f(end) };
  }
  function applyBtn(suffix) {
    return (state.buttonByPage.get('basedata:product:new-apply') || []).some((b) => b.code === `basedata:product:new-apply:${suffix}`);
  }
  function applyStatusBadge(v) {
    const m = APPLY_STATUS_META.find((x) => x.v === v) || { text: v || '未知', cls: 'gray' };
    return `<span class="type-badge ${m.cls}">${esc(m.text)}</span>`;
  }
  const _applyRange = applyDefaultRange();
  const applyView = {
    keyword: '', status: '', storeId: '', storeName: '',
    startTime: _applyRange.start, endTime: _applyRange.end,
    page: 1, pageSize: 20, sort: 'applyAt', order: 'desc',
    tableSize: localStorage.getItem('applyTableSize') || 'medium',
    items: [], total: 0, stores: [],
  };

  function goApplyList() {
    history.pushState({}, '', '/basedata/product/new-apply');
    state.route = '/basedata/product/new-apply';
    renderSidebar(); renderTopbar(); renderRoute();
  }
  function openApplyFormPage(applyId, readonly) {
    const qs = new URLSearchParams();
    if (applyId) qs.set('id', String(applyId));
    if (readonly) qs.set('readonly', '1');
    const q = qs.toString();
    history.pushState({}, '', `/basedata/product/new-apply/form${q ? `?${q}` : ''}`);
    state.route = '/basedata/product/new-apply';
    renderSidebar(); renderTopbar(); renderRoute();
  }

  async function renderApplyPage(menu) {
    const content = document.getElementById('content');
    content.innerHTML = `
      <div class="page">
        <div class="page-head">
          <div><div class="eyebrow">${esc(menu.group_name)}</div><h1>新品申请</h1>
            <p>发起新品建档申请，审核通过后自动生成正式商品档案，形成申请→审核→驳回→建档闭环。</p></div>
          <div class="head-actions">
            <select class="input table-size-select" id="applyTableSize">
              <option value="compact" ${applyView.tableSize === 'compact' ? 'selected' : ''}>紧凑</option>
              <option value="medium" ${applyView.tableSize === 'medium' ? 'selected' : ''}>适中</option>
              <option value="loose" ${applyView.tableSize === 'loose' ? 'selected' : ''}>宽松</option>
            </select>
            ${applyBtn('export') ? `<button class="btn btn-secondary" id="applyExport">${icon('archive')}导出</button>` : ''}
            ${applyBtn('delete') ? `<button class="btn btn-secondary" id="applyDelete">删除</button>` : ''}
            ${applyBtn('reject') ? `<button class="btn btn-secondary" id="applyReject">驳回</button>` : ''}
            ${applyBtn('audit') ? `<button class="btn btn-secondary" id="applyAudit">${icon('check')}审核通过</button>` : ''}
            ${applyBtn('submit') ? `<button class="btn btn-secondary" id="applySubmit">提交</button>` : ''}
            ${applyBtn('add') ? `<button class="btn btn-primary" id="applyAdd">${icon('plus')}新品申请</button>` : ''}
          </div>
        </div>
        <div class="panel">
          <div class="product-filters">
            <input class="input" id="applyKeyword" placeholder="搜索条码 / 名称 / 拼音码 / 自编码" value="${esc(applyView.keyword)}">
            <button class="btn btn-secondary btn-sm" id="applyStoreBtn">${icon('store')}申请机构：${esc(applyView.storeName || '全部门店')}</button>
            <input class="input" type="date" id="applyStartTime" value="${esc(applyView.startTime)}" style="max-width:150px">
            <span class="muted" style="font-size:12px">至</span>
            <input class="input" type="date" id="applyEndTime" value="${esc(applyView.endTime)}" style="max-width:150px">
            <select class="input" id="applyStatusFilter">
              <option value="">全部状态</option>
              ${APPLY_STATUS_META.map((m) => `<option value="${m.v}" ${applyView.status === m.v ? 'selected' : ''}>${m.text}</option>`).join('')}
            </select>
            <button class="btn btn-primary btn-sm" id="applySearchBtn">查询</button>
            <button class="btn btn-secondary btn-sm" id="applyResetBtn">重置</button>
          </div>
          <div id="applyTableWrap" class="table-size-${applyView.tableSize}"><div class="loading-block"><div class="spinner"></div>正在加载申请…</div></div>
        </div>
      </div>`;
    document.getElementById('applyAdd')?.addEventListener('click', () => openApplyFormPage(0));
    document.getElementById('applyExport')?.addEventListener('click', exportApplies);
    document.getElementById('applySubmit')?.addEventListener('click', submitApplies);
    document.getElementById('applyAudit')?.addEventListener('click', auditApplies);
    document.getElementById('applyReject')?.addEventListener('click', openApplyReject);
    document.getElementById('applyDelete')?.addEventListener('click', deleteApplies);
    document.getElementById('applyStoreBtn')?.addEventListener('click', openApplyStorePicker);
    const sizeSel = document.getElementById('applyTableSize');
    sizeSel?.addEventListener('change', () => {
      applyView.tableSize = sizeSel.value;
      localStorage.setItem('applyTableSize', applyView.tableSize);
      const wrap = document.getElementById('applyTableWrap');
      if (wrap) wrap.className = `table-size-${applyView.tableSize}`;
    });
    const kw = document.getElementById('applyKeyword');
    let timer;
    kw?.addEventListener('input', () => {
      clearTimeout(timer);
      timer = setTimeout(() => { applyView.keyword = kw.value; applyView.page = 1; loadApplies(); }, 200);
    });
    kw?.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') { clearTimeout(timer); applyView.keyword = kw.value; applyView.page = 1; loadApplies(); }
    });
    document.getElementById('applySearchBtn')?.addEventListener('click', () => {
      applyView.keyword = kw?.value || '';
      applyView.status = document.getElementById('applyStatusFilter')?.value ?? '';
      applyView.startTime = document.getElementById('applyStartTime')?.value ?? '';
      applyView.endTime = document.getElementById('applyEndTime')?.value ?? '';
      applyView.page = 1;
      loadApplies();
    });
    document.getElementById('applyResetBtn')?.addEventListener('click', () => {
      applyView.keyword = ''; applyView.status = ''; applyView.storeId = ''; applyView.storeName = '';
      const r = applyDefaultRange();
      applyView.startTime = r.start; applyView.endTime = r.end;
      applyView.page = 1;
      if (kw) kw.value = '';
      const sf = document.getElementById('applyStatusFilter'); if (sf) sf.value = '';
      const st = document.getElementById('applyStartTime'); if (st) st.value = applyView.startTime;
      const et = document.getElementById('applyEndTime'); if (et) et.value = applyView.endTime;
      const sb = document.getElementById('applyStoreBtn');
      if (sb) sb.innerHTML = `${icon('store')}申请机构：全部门店`;
      loadApplies();
    });
    try {
      const sd = await api('/api/basedata/stores');
      applyView.stores = sd.stores || [];
    } catch (e) {
      applyView.stores = (state.profile && state.profile.stores) || [];
    }
    await loadApplies();
  }

  function openApplyStorePicker() {
    const stores = applyView.stores || [];
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>选择申请机构（门店）</h3><button type="button" class="modal-x" data-close>×</button></div>
      <div class="modal-body">
        <div class="field"><label>关键字过滤</label><input class="input" id="applyStoreKw" placeholder="输入门店名称 / 编码"></div>
        <div id="applyStoreList" style="max-height:360px;overflow:auto;border:1px solid var(--line);border-radius:8px;padding:6px">
          <label class="store-pick-item" style="display:block;padding:6px 8px;cursor:pointer">
            <input type="radio" name="applyStorePick" value="" ${!applyView.storeId ? 'checked' : ''}> 全部门店</label>
          ${stores.map((s) => `<label class="store-pick-item" style="display:block;padding:6px 8px;cursor:pointer">
            <input type="radio" name="applyStorePick" value="${s.id}" data-name="${esc(s.store_name || '')}" ${String(applyView.storeId) === String(s.id) ? 'checked' : ''}> [${esc(s.store_no || s.id)}] ${esc(s.store_name || '')}</label>`).join('')}
        </div>
      </div>
      <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button><button type="button" class="btn btn-primary" id="applyStoreConfirm">确定</button></div>
    `);
    const kwEl = mask.querySelector('#applyStoreKw');
    kwEl?.addEventListener('input', () => {
      const q = kwEl.value.trim().toLowerCase();
      mask.querySelectorAll('#applyStoreList .store-pick-item').forEach((el) => {
        el.style.display = !q || el.textContent.toLowerCase().includes(q) ? '' : 'none';
      });
    });
    mask.querySelector('#applyStoreConfirm')?.addEventListener('click', () => {
      const checked = mask.querySelector('input[name="applyStorePick"]:checked');
      if (checked) {
        applyView.storeId = checked.value || '';
        applyView.storeName = checked.dataset.name || '';
        applyView.page = 1;
        const btn = document.getElementById('applyStoreBtn');
        if (btn) btn.innerHTML = `${icon('store')}申请机构：${esc(applyView.storeName || '全部门店')}`;
        loadApplies();
      }
      close();
    });
  }

  function applyFilterParams(includePage = true) {
    const p = new URLSearchParams();
    if (applyView.keyword.trim()) p.set('keyword', applyView.keyword.trim());
    if (applyView.storeId) p.set('storeId', applyView.storeId);
    if (applyView.status) p.set('status', applyView.status);
    if (applyView.startTime) p.set('startTime', applyView.startTime);
    if (applyView.endTime) p.set('endTime', applyView.endTime);
    p.set('sort', applyView.sort);
    p.set('order', applyView.order);
    if (includePage) { p.set('page', String(applyView.page)); p.set('pageSize', String(applyView.pageSize)); }
    return p;
  }

  async function loadApplies() {
    const wrap = document.getElementById('applyTableWrap');
    if (!wrap) return;
    wrap.innerHTML = '<div class="loading-block"><div class="spinner"></div>正在加载申请…</div>';
    try {
      const d = await api(`/api/basedata/product-apply/list?${applyFilterParams().toString()}`);
      applyView.items = d.items || [];
      applyView.total = Number(d.total || 0);
      if (Number(d.page)) applyView.page = Number(d.page);
      if (Number(d.pageSize)) applyView.pageSize = Number(d.pageSize);
      if (!applyView.items.length && applyView.page > 1) { applyView.page -= 1; return loadApplies(); }
      renderApplyTable();
    } catch (err) {
      wrap.innerHTML = `<div class="area-empty" style="padding:36px;text-align:center;color:var(--red)">${esc(err.message)}</div>`;
    }
  }

  function applyPagerHTML() {
    const totalPages = Math.max(1, Math.ceil(applyView.total / applyView.pageSize));
    const cur = applyView.page;
    let start = Math.max(1, cur - 2);
    const end = Math.min(totalPages, start + 4);
    start = Math.max(1, end - 4);
    let btns = `<button type="button" class="pager-btn" data-apage="${cur - 1}" ${cur <= 1 ? 'disabled' : ''}>上一页</button>`;
    for (let i = start; i <= end; i += 1) btns += `<button type="button" class="pager-btn ${i === cur ? 'active' : ''}" data-apage="${i}">${i}</button>`;
    btns += `<button type="button" class="pager-btn" data-apage="${cur + 1}" ${cur >= totalPages ? 'disabled' : ''}>下一页</button>`;
    return `<div class="pager">
      <span class="pager-info">共 ${num(applyView.total)} 条</span>
      <div class="pager-btns">${btns}</div>
      <span class="pager-info" style="margin-left:auto">每页
        <select id="applyPageSize">${[20, 50, 100].map((n) => `<option value="${n}" ${applyView.pageSize === n ? 'selected' : ''}>${n}</option>`).join('')}</select> 条
      </span>
    </div>`;
  }

  function renderApplyTable() {
    const wrap = document.getElementById('applyTableWrap');
    if (!wrap) return;
    wrap.className = `table-size-${applyView.tableSize}`;
    const arrow = (k) => (applyView.sort === k ? (applyView.order === 'asc' ? ' ↑' : ' ↓') : '');
    const rows = applyView.items;
    const canEdit = applyBtn('add');
    const hasBatch = applyBtn('submit') || applyBtn('audit') || applyBtn('reject') || applyBtn('delete');
    const colCount = 20 + (hasBatch ? 1 : 0);
    const th = (label, key) => (key ? `<th class="sortable" data-asort="${key}">${label}${arrow(key)}</th>` : `<th>${label}</th>`);
    wrap.innerHTML = `<div class="table-wrap" style="overflow-x:auto"><table class="data" style="min-width:2000px">
      <thead><tr>
        ${hasBatch ? '<th><input type="checkbox" id="applySelectAll"></th>' : ''}
        <th>序号</th>${th('申请机构')}${th('条码', 'barcode')}${th('自编码', 'autoCode')}${th('商品名称')}${th('申请状态')}${th('审核人')}${th('审核时间', 'auditAt')}${th('申请时间', 'applyAt')}${th('单位', 'unit')}${th('规格', 'specText')}${th('商品类别')}${th('供应商')}${th('进价')}${th('零售价')}${th('会员价')}${th('配送价')}${th('批发价')}${th('申请来源')}${th('操作')}
      </tr></thead>
      <tbody>${rows.length ? rows.map((it, idx) => {
        const editable = ['draft', 'rejected'].includes(it.applyStatus);
        const ops = [
          canEdit && editable ? `<button class="btn-link" data-aedit="${it.id}">编辑</button>` : '',
          !editable ? `<button class="btn-link" data-aview="${it.id}">查看</button>` : '',
          it.applyStatus === 'approved' && it.productId ? `<button class="btn-link" data-agopro="${it.productId}">商品档案</button>` : '',
        ].filter(Boolean).join('') || '-';
        return `<tr>
          ${hasBatch ? `<td><input type="checkbox" class="apply-select" data-id="${it.id}" data-status="${esc(it.applyStatus)}"></td>` : ''}
          <td>${(applyView.page - 1) * applyView.pageSize + idx + 1}</td>
          <td>${esc(it.storeName || '-')}</td>
          <td class="mono">${esc(it.barcode || '-')}</td>
          <td class="mono">${esc(it.autoCode || '-')}</td>
          <td class="t-link">${esc(it.name || '-')}</td>
          <td>${applyStatusBadge(it.applyStatus)}</td>
          <td>${esc(it.auditor || '-')}</td>
          <td class="mono">${esc(it.auditAt || '-')}</td>
          <td class="mono">${esc(it.applyAt || '-')}</td>
          <td>${esc(it.unit || '-')}</td>
          <td>${esc(it.specText || '-')}</td>
          <td>${esc(it.categoryName || '-')}</td>
          <td>${esc(it.supplierName || '-')}</td>
          <td class="t-num">${money(it.costPrice)}</td>
          <td class="t-num">${money(it.retailPrice)}</td>
          <td class="t-num">${money(it.memberPrice)}</td>
          <td class="t-num">${money(it.shipPrice)}</td>
          <td class="t-num">${money(it.wholesalePrice)}</td>
          <td>${esc(it.source || '-')}</td>
          <td class="t-right row-ops">${ops}</td>
        </tr>`;
      }).join('') : `<tr><td colspan="${colCount}"><div class="pos-cart-empty">当前筛选条件下暂无申请记录</div></td></tr>`}</tbody>
    </table></div>${applyPagerHTML()}`;
    wrap.querySelectorAll('[data-asort]').forEach((thEl) => thEl.addEventListener('click', () => {
      const k = thEl.dataset.asort;
      if (applyView.sort === k) applyView.order = applyView.order === 'asc' ? 'desc' : 'asc';
      else { applyView.sort = k; applyView.order = 'asc'; }
      applyView.page = 1;
      loadApplies();
    }));
    wrap.querySelectorAll('[data-apage]').forEach((b) => b.addEventListener('click', () => {
      const p = Number(b.dataset.apage);
      if (!p || p === applyView.page) return;
      applyView.page = p;
      loadApplies();
    }));
    wrap.querySelector('#applyPageSize')?.addEventListener('change', (e) => {
      applyView.pageSize = Number(e.target.value) || 20;
      applyView.page = 1;
      loadApplies();
    });
    wrap.querySelector('#applySelectAll')?.addEventListener('change', (e) => {
      wrap.querySelectorAll('.apply-select').forEach((cb) => { cb.checked = e.target.checked; });
    });
    wrap.querySelectorAll('[data-aedit]').forEach((b) => b.addEventListener('click', () => openApplyFormPage(Number(b.dataset.aedit), false)));
    wrap.querySelectorAll('[data-aview]').forEach((b) => b.addEventListener('click', () => openApplyFormPage(Number(b.dataset.aview), true)));
    wrap.querySelectorAll('[data-agopro]').forEach((b) => b.addEventListener('click', () => openProductFormPage(Number(b.dataset.agopro))));
  }

  function applySelectedIds(statuses) {
    return [...document.querySelectorAll('.apply-select:checked')]
      .filter((cb) => statuses.includes(cb.dataset.status))
      .map((cb) => Number(cb.dataset.id));
  }
  async function submitApplies() {
    const ids = applySelectedIds(['draft', 'rejected']);
    if (!ids.length) { toast('请选择待提交或已驳回的申请', 'error'); return; }
    try {
      const r = await api('/api/basedata/product-apply/submit', { method: 'POST', body: JSON.stringify({ ids }) });
      toast(`已提交 ${r.updated || 0} 条${(r.failed || []).length ? `，${r.failed.length} 条失败` : ''}`);
      (r.failed || []).forEach((f) => toast(f.error, 'error'));
      loadApplies();
    } catch (e) { toast(e.message, 'error'); }
  }
  async function auditApplies() {
    const ids = applySelectedIds(['pending']);
    if (!ids.length) { toast('请选择待审核的申请', 'error'); return; }
    if (!window.confirm(`确认审核通过 ${ids.length} 条申请？通过后将自动生成正式商品档案。`)) return;
    try {
      const r = await api('/api/basedata/product-apply/audit', { method: 'POST', body: JSON.stringify({ ids }) });
      toast(`已通过 ${r.approved || 0} 条，生成商品 ${(r.productIds || []).length} 个${(r.failed || []).length ? `，${r.failed.length} 条失败` : ''}`);
      (r.failed || []).forEach((f) => toast(f.error, 'error'));
      loadApplies();
    } catch (e) { toast(e.message, 'error'); }
  }
  function openApplyReject() {
    const ids = applySelectedIds(['pending']);
    if (!ids.length) { toast('请选择待审核的申请', 'error'); return; }
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>驳回申请</h3><button type="button" class="modal-x" data-close>×</button></div>
      <div class="modal-body">
        <div class="field"><label>驳回原因 <span class="required">*</span></label>
          <textarea class="input" id="applyRejectReason" rows="4" placeholder="请填写驳回原因，将反馈给申请人"></textarea>
          <div class="field-error"></div></div>
      </div>
      <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button><button type="button" class="btn btn-primary" id="applyRejectConfirm">确认驳回</button></div>
    `);
    mask.querySelector('#applyRejectConfirm')?.addEventListener('click', async () => {
      const ta = mask.querySelector('#applyRejectReason');
      const reason = ta.value.trim();
      const field = ta.closest('.field');
      const fe = field?.querySelector('.field-error');
      field?.classList.remove('invalid');
      if (fe) fe.textContent = '';
      if (!reason) { field?.classList.add('invalid'); if (fe) fe.textContent = '请填写驳回原因'; return; }
      const btn = mask.querySelector('#applyRejectConfirm');
      btn.disabled = true;
      try {
        const r = await api('/api/basedata/product-apply/reject', { method: 'POST', body: JSON.stringify({ ids, reason }) });
        toast(`已驳回 ${r.updated || 0} 条${(r.failed || []).length ? `，${r.failed.length} 条失败` : ''}`);
        (r.failed || []).forEach((f) => toast(f.error, 'error'));
        close(); loadApplies();
      } catch (e) { toast(e.message, 'error'); btn.disabled = false; }
    });
  }
  async function deleteApplies() {
    const ids = applySelectedIds(['draft', 'rejected']);
    if (!ids.length) { toast('请选择待提交或已驳回的申请', 'error'); return; }
    if (!window.confirm(`确认删除 ${ids.length} 条申请？删除后不可恢复。`)) return;
    let ok = 0; let fail = 0;
    for (const id of ids) {
      try { await api(`/api/basedata/product-apply/${id}`, { method: 'DELETE' }); ok += 1; }
      catch (e) { fail += 1; toast(e.message, 'error'); }
    }
    toast(`已删除 ${ok} 条${fail ? `，${fail} 条失败` : ''}`);
    loadApplies();
  }
  async function exportApplies() {
    try {
      const res = await fetch(`/api/basedata/product-apply/export?${applyFilterParams(false).toString()}`, {
        headers: state.token ? { Authorization: `Bearer ${state.token}` } : {},
      });
      if (!res.ok) {
        let msg = `导出失败（${res.status}）`;
        try { const d = await res.json(); if (d.error) msg = d.error; } catch (e) { /* ignore */ }
        throw new Error(msg);
      }
      const blob = await res.blob();
      const now = new Date();
      const stamp = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, '0')}${String(now.getDate()).padStart(2, '0')}`;
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `新品申请导出_${stamp}.csv`;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      toast('导出已开始');
    } catch (e) { toast(e.message, 'error'); }
  }


  /* === 新品申请 · 表单 === */
  function collectApplyPayload(root, detail, formImages, panes) {
    const q = (n) => root.querySelector(`[name="${n}"]`);
    const sval = (n) => String(q(n)?.value ?? '').trim();
    const n0 = (n) => { const v = sval(n); return v === '' ? 0 : Number(v); };
    const rowVal = (tr, f) => String(tr.querySelector(`[data-f="${f}"]`)?.value ?? '').trim();
    const rowPrice = (tr, code) => { const v = tr.querySelector(`[data-price="${code}"]`)?.value ?? ''; return v === '' ? 0 : Number(v); };
    let firstBad = null;
    let firstMsg = '';
    const markBad = (el, msg) => {
      if (!el) return;
      el.classList.add('invalid');
      const field = el.closest('.field');
      if (field) {
        field.classList.add('invalid');
        const fe = field.querySelector('.field-error');
        if (fe) fe.textContent = msg;
      }
      if (!firstBad) { firstBad = el; firstMsg = msg; }
    };
    root.querySelectorAll('.invalid').forEach((el) => el.classList.remove('invalid'));
    root.querySelectorAll('.field.invalid').forEach((el) => el.classList.remove('invalid'));
    root.querySelectorAll('.field-error').forEach((el) => { el.textContent = ''; });
    const free = !!q('isFreePrice')?.checked;
    root.querySelectorAll('[data-required]').forEach((el) => {
      if (el.name === 'retailPrice' && free) return;
      if (el.disabled) return;
      const v = String(el.value ?? '').trim();
      if (!v || (el.name === 'categoryId' && v === '0')) markBad(el, '请填写该项');
    });
    root.querySelectorAll('#pfBarcodeRows tr').forEach((tr) => {
      const inp = tr.querySelector('[data-f="barcode"]');
      if (inp && !inp.disabled && !inp.value.trim()) markBad(inp, '辅助条码必填');
    });
    root.querySelectorAll('#pfUnitRows tr').forEach((tr) => {
      const name = tr.querySelector('[data-f="unitName"]');
      const factor = tr.querySelector('[data-f="factor"]');
      if (name && !name.disabled && !name.value.trim()) markBad(name, '包装单位必填');
      if (factor && !factor.disabled && !(Number(factor.value) > 0)) markBad(factor, '换算率需大于 0');
    });
    root.querySelectorAll('#pfSpecRows tr').forEach((tr) => {
      const name = tr.querySelector('[data-f="specName"]');
      const ratio = tr.querySelector('[data-f="stockRatio"]');
      if (name && !name.disabled && !name.value.trim()) markBad(name, '规格名称必填');
      if (ratio && !ratio.disabled && (Number(ratio.value) < 0 || Number(ratio.value) > 100)) markBad(ratio, '扣减比例需在 0-100 之间');
    });
    if (firstBad) {
      const pane = firstBad.closest('[data-pane]');
      if (pane) {
        const idx = Number(pane.dataset.pane);
        panes.forEach((pn) => pn.classList.toggle('active', Number(pn.dataset.pane) === idx));
        const tabBtns = [...root.querySelectorAll('#pfTabs [data-tab]')];
        const activeBtn = tabBtns.find((b) => Number(b.dataset.tab) === idx);
        tabBtns.forEach((b) => b.classList.toggle('active', b === activeBtn));
      }
      firstBad.scrollIntoView({ block: 'center', behavior: 'smooth' });
      toast(firstMsg || '请完善必填项', 'error');
      return null;
    }
    const switchPayload = {};
    PRODUCT_SWITCHES.forEach(([k]) => { switchPayload[k] = q(k)?.checked ? 1 : 0; });
    const member = {};
    [{ code: 'MEMBER1' }, { code: 'MEMBER2' }, { code: 'MEMBER3' }].forEach((l) => { member[l.code] = n0(`price_member_${l.code}`); });
    const wholesale = {};
    [{ code: 'WHOLESALE1' }, { code: 'WHOLESALE2' }, { code: 'WHOLESALE3' }].forEach((l) => { wholesale[l.code] = n0(`price_wholesale_${l.code}`); });
    const loadRowMember = (tr) => {
      const rm = {};
      [{ code: 'MEMBER1' }, { code: 'MEMBER2' }, { code: 'MEMBER3' }].forEach((l) => { rm[l.code] = rowPrice(tr, l.code); });
      return rm;
    };
    const loadRowWholesale = (tr) => {
      const rw = {};
      [{ code: 'WHOLESALE1' }, { code: 'WHOLESALE2' }, { code: 'WHOLESALE3' }].forEach((l) => { rw[l.code] = rowPrice(tr, l.code); });
      return rw;
    };
    const barcodes = [...root.querySelectorAll('#pfBarcodeRows tr')].map((tr) => ({ barcode: rowVal(tr, 'barcode'), remark: rowVal(tr, 'remark') }));
    const units = [...root.querySelectorAll('#pfUnitRows tr')].map((tr) => ({
      unitName: rowVal(tr, 'unitName'), unitBarcode: rowVal(tr, 'unitBarcode'),
      factor: Number(rowVal(tr, 'factor') || 0), packName: rowVal(tr, 'packName'), packCode: rowVal(tr, 'packCode'),
      costPrice: Number(rowVal(tr, 'costPrice') || 0), retailPrice: Number(rowVal(tr, 'retailPrice') || 0),
      prices: { member: loadRowMember(tr), wholesale: loadRowWholesale(tr) },
    }));
    const specs = [...root.querySelectorAll('#pfSpecRows tr')].map((tr) => ({
      specName: rowVal(tr, 'specName'), specBarcode: rowVal(tr, 'specBarcode'), specType: rowVal(tr, 'specType'),
      retailPrice: Number(rowVal(tr, 'retailPrice') || 0), stockRatio: Number(rowVal(tr, 'stockRatio') || 0),
      isDefault: !!tr.querySelector('[data-f="isDefault"]')?.checked,
      status: Number(rowVal(tr, 'status') || 1),
      prices: { member: loadRowMember(tr), wholesale: loadRowWholesale(tr) },
    }));
    const payload = {
      code: sval('code'), name: sval('name'), categoryId: Number(sval('categoryId') || 0),
      barcode: sval('barcode'), brand: sval('brand'), unit: sval('unit'), specText: sval('specText'),
      status: Number(sval('status') || 2), initStock: n0('initStock'),
      pointsMode: sval('pointsMode'), pointsRate: n0('pointsRate'), pointsRemark: sval('pointsRemark'),
      logisticsMode: sval('logisticsMode'), storageMode: sval('storageMode'),
      retailPrice: n0('retailPrice'), costPrice: n0('costPrice'),
      productType: sval('productType') || 'NORMAL', pricingMode: sval('pricingMode') || 'NORMAL',
      supplierId: Number(sval('supplierId') || 0), brandId: Number(sval('brandId') || 0),
      distributionMode: sval('distributionMode') || '', pinyinCode: sval('pinyinCode'), autoCode: sval('autoCode'),
      origin: sval('origin'), purchaseUnit: sval('purchaseUnit'), wholesaleUnit: sval('wholesaleUnit'), shipUnit: sval('shipUnit'),
      minPrice: n0('minPrice'), shipPrice: n0('shipPrice'),
      ...switchPayload,
      commissionMode: sval('commissionMode'), taxInRate: n0('taxInRate'), taxOutRate: n0('taxOutRate'),
      promoPrice: n0('promoPrice'), promoCost: n0('promoCost'), promoStart: sval('promoStart'), promoEnd: sval('promoEnd'),
      promoJointRate: n0('promoJointRate'), joinSpecialDiscount: q('joinSpecialDiscount')?.checked ? 1 : 0,
      stockMin: n0('stockMin'), stockMax: n0('stockMax'), weight: n0('weight'), tareWeight: n0('tareWeight'),
      packQty: n0('packQty'), shelfLifeValue: n0('shelfLifeValue'), shelfLifeUnit: sval('shelfLifeUnit'),
      shelfNo: sval('shelfNo'), palletBase: n0('palletBase'), palletLayer: n0('palletLayer'), palletQty: n0('palletQty'),
      wholesaleMinQty: n0('wholesaleMinQty'), description: sval('description'),
      source: detail ? (detail.source || '手工新增') : '手工新增',
      prices: { member, wholesale, ship: n0('shipPrice') },
      barcodes, units, specs,
      images: formImages.map((im) => (im.isNew
        ? { filename: im.filename, data: im.data, isMain: !!im.isMain }
        : { url: im.url || '', path: im.path || '', isMain: !!im.isMain, source: im.source || 'LOCAL', sortOrder: im.sortOrder })),
    };
    if (detail && detail.version) payload.version = Number(detail.version) || 1;
    return payload;
  }

  async function renderApplyFormPage(menu) {
    const content = document.getElementById('content');
    const qp = new URLSearchParams(location.search);
    const applyId = Number(qp.get('id') || 0);
    const forcedReadonly = qp.get('readonly') === '1';
    content.innerHTML = `<div class="page"><div class="panel"><div class="loading-block"><div class="spinner"></div>正在加载申请表单…</div></div></div>`;
    let categories = [];
    let detail = null;
    try {
      const cd = await api('/api/basedata/categories');
      categories = cd.categories || [];
      if (applyId) detail = await api(`/api/basedata/product-apply/${applyId}`);
    } catch (err) {
      content.innerHTML = `<div class="page"><div class="panel"><div class="loading-block" style="color:var(--red)">${esc(err.message)}</div></div></div>`;
      return;
    }
    const p = detail || {};
    const gv = (...keys) => {
      for (const k of keys) {
        if (p[k] !== undefined && p[k] !== null && p[k] !== '') return p[k];
      }
      return '';
    };
    const snake = (k) => k.replace(/[A-Z]/g, (m) => `_${m.toLowerCase()}`);
    const V = (key, def = '') => { const v = gv(key, snake(key)); return v === '' ? def : v; };
    const prices = (detail && detail.prices) || {};
    const member = prices.member || {};
    const sw = {};
    PRODUCT_SWITCHES.forEach(([k]) => {
      sw[k] = detail ? Number(gv(k, snake(k))) === 1
        : (['allowPromotion', 'allowPriceChange', 'allowOrderDiscount', 'allowGift', 'allowSale', 'manageStock', 'joinPoints'].includes(k) ? 1 : 0);
    });
    const barcodes = (detail && detail.barcodes) || [];
    const units = (detail && detail.units) || [];
    const specs = (detail && detail.specs) || [];
    let formImages = ((detail && detail.images) || []).map((im) => ({
      url: im.url || '', path: im.path || '',
      filename: im.filename || (im.path ? String(im.path).split('/').pop() : '') || '',
      isMain: !!(im.isMain ?? im.is_main), isNew: false,
      source: im.source || 'LOCAL', sortOrder: im.sortOrder,
    }));
    if (formImages.length && !formImages.some((im) => im.isMain)) formImages[0].isMain = true;
    const dt = (v) => String(v || '').replace(' ', 'T').slice(0, 16);
    const catOptions = [];
    const walk = (pid, depth) => categoryChildren(pid, categories).forEach((c) => {
      catOptions.push({ v: c.id, t: `${'　'.repeat(depth)}[${c.category_code}]${c.category_name}` });
      walk(c.id, depth + 1);
    });
    walk(0, 0);
    const categorySelect = `<option value="0">请选择分类</option>${catOptions.map((o) => `<option value="${o.v}" ${Number(V('categoryId', 0)) === o.v ? 'selected' : ''}>${esc(o.t)}</option>`).join('')}`;
    const isFree = !!sw.isFreePrice;
    const applyStatus = detail ? detail.applyStatus : 'draft';
    const readonly = forcedReadonly || !['draft', 'rejected'].includes(applyStatus);
    const applyInfoHTML = detail ? `<div class="form-section-title">申请信息</div>
      <div class="readonly-grid">
        <div><span>申请单号</span><b>${esc(V('applyNo', '-'))}</b></div>
        <div><span>申请状态</span><b>${applyStatusBadge(applyStatus)}</b></div>
        <div><span>申请机构</span><b>${esc(V('storeName', '-'))}</b></div>
        <div><span>申请人</span><b>${esc(V('applicant', '-'))}</b></div>
        <div><span>申请时间</span><b>${esc(V('applyAt', '-'))}</b></div>
        <div><span>审核人</span><b>${esc(V('auditor', '-'))}</b></div>
        <div><span>审核时间</span><b>${esc(V('auditAt', '-'))}</b></div>
        <div><span>生成商品</span><b>${V('productId') ? `#${V('productId')}` : '-'}</b></div>
        ${V('rejectReason') ? `<div style="grid-column:1/-1"><span>驳回原因</span><b style="color:var(--red)">${esc(V('rejectReason'))}</b></div>` : ''}
      </div>` : '';
    const tab1 = `<div class="tab-pane active" data-pane="0">
      ${applyInfoHTML}
      <div class="form-section-title">基础信息</div>
      <div class="form-grid-2">
        ${pfField('商品编码', pfText('code', V('code'), { req: true, placeholder: '如 P0001' }), { req: true })}
        ${pfField('商品名称', pfText('name', V('name'), { req: true }), { req: true })}
        ${pfField('主条码', pfText('barcode', V('barcode')))}
        ${pfField('品牌', pfText('brand', V('brand')))}
        ${pfField('基本单位', pfText('unit', V('unit'), { req: true, placeholder: '个 / 盒 / 瓶' }), { req: true })}
        ${pfField('规格描述', pfText('specText', V('specText'), { placeholder: '如 500ml' }))}
        ${pfField('商品状态', pfSelect('status', PRODUCT_STATUS_META.map((m) => ({ v: m.v, t: m.text })), V('status', 2)))}
        ${pfField('期初库存', pfText('initStock', V('initStock', 0), { num: true }))}
      </div>
      <div class="field"><label>分类 <span class="required">*</span></label>
        <input class="input" id="pfCategoryFilter" placeholder="输入关键字过滤分类" autocomplete="off">
        <select class="input" name="categoryId" data-required="1" style="margin-top:8px">${categorySelect}</select>
        <div class="field-error"></div>
      </div>
      <div class="form-grid-2">
        ${pfField('零售价', pfText('retailPrice', V('retailPrice'), { req: !isFree, num: true, placeholder: '0.00' }), { req: !isFree })}
        ${pfField('进价', pfText('costPrice', V('costPrice'), { num: true, placeholder: '0.00' }))}
        ${pfField('积分方式', pfSelect('pointsMode', [{ v: 'AMOUNT', t: '按金额' }, { v: 'QTY', t: '按数量' }], V('pointsMode', 'AMOUNT')))}
        ${pfField('每单位积分值', pfText('pointsRate', V('pointsRate'), { num: true }))}
      </div>
      ${pfField('积分规则说明', pfText('pointsRemark', V('pointsRemark'), { placeholder: '如：每消费 1 元积 1 分' }))}
      <div class="form-grid-2">
        ${pfField('物流模式', pfSelect('logisticsMode', [{ v: 'CENTRAL', t: '统配' }, { v: 'DIRECT', t: '直配' }, { v: 'SELF', t: '自采' }, { v: 'CROSS', t: '越库' }], V('logisticsMode', 'CENTRAL')))}
        ${pfField('存储方式', pfSelect('storageMode', [{ v: 'NORMAL', t: '常温' }, { v: 'COLD', t: '冷藏' }, { v: 'FROZEN', t: '冷冻' }], V('storageMode', 'NORMAL')))}
      </div>
      <div class="form-section-title">零售控制</div>
      ${pfSwitchGrid(sw)}
      <div class="form-section-title">价格体系</div>
      ${pfPriceGrid(member, prices.wholesale)}
    </div>`;
    const tab2 = `<div class="tab-pane" data-pane="1">
      <div class="form-section-title">一品多码</div>
      <p class="muted" style="font-size:12px;margin:0 0 10px">辅助条码用于同一商品的多条码识别，需全局唯一。</p>
      <div class="dyn-scroll"><table class="data dyn-table">
        <thead><tr><th>辅助条码 <span class="required">*</span></th><th>备注</th><th class="t-right">操作</th></tr></thead>
        <tbody id="pfBarcodeRows">${barcodes.map((b) => productBarcodeRow(b)).join('')}</tbody>
      </table></div>
      <button type="button" class="btn btn-secondary btn-sm" id="pfAddBarcode">${icon('plus')}添加条码</button>
    </div>`;
    const tab3 = `<div class="tab-pane" data-pane="2">
      <div class="form-section-title">包装单位</div>
      <p class="muted" style="font-size:12px;margin:0 0 10px">换算率相对基本单位，需大于 0；同一商品包装单位不可重复。</p>
      <div class="dyn-scroll"><table class="data dyn-table">
        <thead><tr><th>包装单位 <span class="required">*</span></th><th>包装条码</th><th>换算率 <span class="required">*</span></th><th>包装名称</th><th>包装自编码</th>
          <th>包装进价</th><th>包装售价</th>${MEMBER_LEVELS.map((l) => `<th>${esc(l.name)}</th>`).join('')}<th>批发价</th><th class="t-right">操作</th></tr></thead>
        <tbody id="pfUnitRows">${units.map((u) => productUnitRow(u)).join('')}</tbody>
      </table></div>
      <button type="button" class="btn btn-secondary btn-sm" id="pfAddUnit">${icon('plus')}添加包装单位</button>
    </div>`;
    const tab4 = `<div class="tab-pane" data-pane="3">
      <div class="form-section-title">规格商品</div>
      <p class="muted" style="font-size:12px;margin:0 0 10px">规格不绑定辅助条码与包装单位；默认规格有且仅有一条。</p>
      <div class="dyn-scroll"><table class="data dyn-table">
        <thead><tr><th>规格名称 <span class="required">*</span></th><th>规格条码</th><th>规格类型</th><th>零售价</th>
          ${MEMBER_LEVELS.map((l) => `<th>${esc(l.name)}</th>`).join('')}<th>批发价</th><th>扣减比例</th><th>默认</th><th>状态</th><th class="t-right">操作</th></tr></thead>
        <tbody id="pfSpecRows">${specs.map((s) => productSpecRow(s)).join('')}</tbody>
      </table></div>
      <button type="button" class="btn btn-secondary btn-sm" id="pfAddSpec">${icon('plus')}添加规格</button>
    </div>`;
    const tab5 = `<div class="tab-pane" data-pane="4">
      <div class="form-section-title">商品图片</div>
      <p class="muted" style="font-size:12px;margin:0 0 12px">最多 5 张，单张 ≤2MB，支持 jpg / jpeg / bmp / png。</p>
      <div class="image-grid" id="pfImageGrid"></div>
      <input type="file" id="pfImageInput" accept=".jpg,.jpeg,.bmp,.png,image/jpeg,image/png,image/bmp" multiple style="display:none">
      <button type="button" class="btn btn-secondary btn-sm" id="pfAddImage">${icon('plus')}上传图片</button>
    </div>`;
    const tab6 = `<div class="tab-pane" data-pane="5">
      <div class="form-section-title">营业设置</div>
      <div class="form-grid-2">
        ${pfField('提成方式', pfText('commissionMode', V('commissionMode')))}
        ${pfField('进项税率（%）', pfText('taxInRate', V('taxInRate'), { num: true }))}
        ${pfField('销项税率（%）', pfText('taxOutRate', V('taxOutRate'), { num: true }))}
        ${pfField('促销联营扣率（%）', pfText('promoJointRate', V('promoJointRate'), { num: true }))}
      </div>
      <div class="form-section-title">促销信息</div>
      <div class="form-grid-2">
        ${pfField('促销价', pfText('promoPrice', V('promoPrice'), { num: true }))}
        ${pfField('促销进价', pfText('promoCost', V('promoCost'), { num: true }))}
        ${pfField('促销开始时间', `<input class="input" type="datetime-local" name="promoStart" value="${esc(dt(V('promoStart')))}">`)}
        ${pfField('促销结束时间', `<input class="input" type="datetime-local" name="promoEnd" value="${esc(dt(V('promoEnd')))}">`)}
      </div>
      <label class="switch-item" style="margin-bottom:6px"><input type="checkbox" name="joinSpecialDiscount" ${Number(V('joinSpecialDiscount', 1)) === 1 ? 'checked' : ''}><span>参与特价折扣</span></label>
      <div class="form-section-title">仓储与物理属性</div>
      <div class="form-grid-2">
        ${pfField('库存下限', pfText('stockMin', V('stockMin'), { num: true }))}
        ${pfField('库存上限', pfText('stockMax', V('stockMax'), { num: true }))}
        ${pfField('重量', pfText('weight', V('weight'), { num: true }))}
        ${pfField('皮重', pfText('tareWeight', V('tareWeight'), { num: true }))}
        ${pfField('包装数量', pfText('packQty', V('packQty'), { num: true }))}
        ${pfField('保质期数值', pfText('shelfLifeValue', V('shelfLifeValue'), { num: true }))}
        ${pfField('保质期单位', pfSelect('shelfLifeUnit', [{ v: 'DAY', t: '天' }, { v: 'MONTH', t: '月' }], V('shelfLifeUnit', 'DAY')))}
        ${pfField('货架号', pfText('shelfNo', V('shelfNo')))}
        ${pfField('托盘底数', pfText('palletBase', V('palletBase'), { num: true }))}
        ${pfField('托盘层数', pfText('palletLayer', V('palletLayer'), { num: true }))}
        ${pfField('托盘存数', pfText('palletQty', V('palletQty'), { num: true }))}
        ${pfField('批发起订量', pfText('wholesaleMinQty', V('wholesaleMinQty'), { num: true }))}
      </div>
      ${pfField('产品说明', `<textarea class="input" name="description" rows="4" style="height:auto;padding:10px 12px">${esc(V('description'))}</textarea>`)}
    </div>`;
    const tabsHTML = PRODUCT_TABS.map((t, i) => `<button type="button" data-tab="${i}" class="${i === 0 ? 'active' : ''}">${esc(t)}</button>`).join('');
    const canEdit = applyBtn('add') && !readonly;
    content.innerHTML = `<div class="page">
      <div class="page-head">
        <div><button class="btn btn-link" id="pfBack">${icon('chevron', 'chev-l')}返回列表</button>
          <div class="eyebrow" style="margin-top:8px">${esc(menu.group_name)} / 新品申请</div>
          <h1>${readonly ? '查看申请' : (applyId ? '编辑申请' : '新增申请')}</h1>
          <p>${applyId ? `申请单号：${esc(V('applyNo', '-'))} · ${readonly ? '只读查看，返回列表可执行审核/驳回' : '修改后保存为草稿，在列表批量提交审核'}` : '填写商品信息后保存为草稿，可在列表批量提交审核。'}</p></div>
        <div class="head-actions">
          ${canEdit && applyId ? `<button class="btn btn-secondary" id="pfClone">复制并新增</button>` : ''}
          ${canEdit ? `<button class="btn btn-secondary" id="pfSaveContinue">保存并继续</button>` : ''}
          ${canEdit ? `<button class="btn btn-primary" id="pfSave">${icon('check')}保存</button>` : ''}
        </div>
      </div>
      <div class="panel" id="productFormRoot">
        <div class="product-tabs" id="pfTabs">${tabsHTML}</div>
        ${tab1}${tab2}${tab3}${tab4}${tab5}${tab6}
      </div>
    </div>`;
    const root = document.getElementById('productFormRoot');
    root._applyId = applyId;
    root._detail = detail;
    root._formImages = formImages;
    root._panes = [...root.querySelectorAll('[data-pane]')];
    root._dirty = false;
    const tabBtns = [...root.querySelectorAll('#pfTabs [data-tab]')];
    const panes = root._panes;
    const activateTab = (i) => {
      tabBtns.forEach((b) => b.classList.toggle('active', Number(b.dataset.tab) === i));
      panes.forEach((pn) => pn.classList.toggle('active', Number(pn.dataset.pane) === i));
    };
    tabBtns.forEach((b) => b.addEventListener('click', () => activateTab(Number(b.dataset.tab))));
    root.addEventListener('input', (e) => {
      root._dirty = true;
      const t = e.target;
      if (t.matches('[data-num]')) {
        const cleaned = t.value.replace(/[^\d.]/g, '').replace(/^(\d*\.?\d*).*$/, '$1');
        if (cleaned !== t.value) t.value = cleaned;
      }
    });
    root.addEventListener('change', () => { root._dirty = true; });
    root.addEventListener('click', (e) => {
      const rm = e.target.closest('[data-remove]');
      if (rm) { rm.closest('tr')?.remove(); root._dirty = true; }
    });
    root.querySelector('#pfAddBarcode')?.addEventListener('click', () => {
      root.querySelector('#pfBarcodeRows').insertAdjacentHTML('beforeend', productBarcodeRow({}));
      root._dirty = true;
    });
    root.querySelector('#pfAddUnit')?.addEventListener('click', () => {
      root.querySelector('#pfUnitRows').insertAdjacentHTML('beforeend', productUnitRow({}));
      root._dirty = true;
    });
    root.querySelector('#pfAddSpec')?.addEventListener('click', () => {
      root.querySelector('#pfSpecRows').insertAdjacentHTML('beforeend', productSpecRow({}));
      root._dirty = true;
    });
    const catFilter = root.querySelector('#pfCategoryFilter');
    const catSel = root.querySelector('[name="categoryId"]');
    catFilter?.addEventListener('input', () => {
      const qv = catFilter.value.trim().toLowerCase();
      [...catSel.options].forEach((o, i) => { if (i > 0) o.hidden = !!qv && !o.textContent.toLowerCase().includes(qv); });
    });
    const freeBox = root.querySelector('[name="isFreePrice"]');
    const retailInput = root.querySelector('[name="retailPrice"]');
    const syncFree = () => {
      if (!retailInput) return;
      if (freeBox && freeBox.checked) retailInput.removeAttribute('data-required');
      else retailInput.setAttribute('data-required', '1');
    };
    freeBox?.addEventListener('change', syncFree);
    const manageBox = root.querySelector('[name="manageStock"]');
    const syncStock = () => {
      const on = manageBox ? manageBox.checked : true;
      ['stockMin', 'stockMax'].forEach((n) => {
        const el = root.querySelector(`[name="${n}"]`);
        if (el) el.disabled = !on || readonly;
      });
    };
    manageBox?.addEventListener('change', syncStock);
    const barcodeInput = root.querySelector('[name="barcode"]');
    let bcTimer;
    barcodeInput?.addEventListener('blur', () => {
      const val = barcodeInput.value.trim();
      if (!val) return;
      clearTimeout(bcTimer);
      bcTimer = setTimeout(async () => {
        try {
          const r = await api(`/api/basedata/product-apply/barcode-check?barcode=${encodeURIComponent(val)}&excludeApplyId=${root._applyId || 0}`);
          if (r.duplicate) toast('该条码在正式档案或待审核申请中已存在', 'error');
        } catch (e) { /* ignore precheck error */ }
      }, 200);
    });
    const imageGrid = root.querySelector('#pfImageGrid');
    const ensureMain = () => { if (formImages.length && !formImages.some((im) => im.isMain)) formImages[0].isMain = true; };
    const renderImages = () => {
      imageGrid.innerHTML = formImages.length ? formImages.map((im, i) => `
        <div class="image-item">
          <img src="${esc(productImageSrc(im, root._applyId))}" alt="${esc(im.filename || '商品图片')}">
          <button type="button" class="image-remove" data-img-remove="${i}" title="删除">×</button>
          <label class="image-main"><input type="radio" name="imgMain" data-img-main="${i}" ${im.isMain ? 'checked' : ''}>主图</label>
        </div>`).join('') : '<div class="pos-cart-empty" style="grid-column:1/-1;border:1px dashed var(--line-strong);border-radius:10px">暂未上传图片</div>';
    };
    renderImages();
    imageGrid.addEventListener('click', (e) => {
      const rm = e.target.closest('[data-img-remove]');
      if (!rm) return;
      formImages.splice(Number(rm.dataset.imgRemove), 1);
      ensureMain();
      renderImages();
      root._dirty = true;
    });
    imageGrid.addEventListener('change', (e) => {
      if (!e.target.matches('[data-img-main]')) return;
      const idx = Number(e.target.dataset.imgMain);
      formImages.forEach((im, i) => { im.isMain = i === idx; });
      renderImages();
      root._dirty = true;
    });
    const imageInput = root.querySelector('#pfImageInput');
    root.querySelector('#pfAddImage')?.addEventListener('click', () => imageInput.click());
    imageInput?.addEventListener('change', async () => {
      const files = [...imageInput.files];
      imageInput.value = '';
      for (const file of files) {
        if (formImages.length >= 5) { toast('最多上传 5 张图片', 'error'); break; }
        const ext = (file.name.split('.').pop() || '').toLowerCase();
        if (!['jpg', 'jpeg', 'bmp', 'png'].includes(ext)) { toast(`${file.name} 格式不支持`, 'error'); continue; }
        if (file.size > 2 * 1024 * 1024) { toast(`${file.name} 超过 2MB`, 'error'); continue; }
        const data = await new Promise((resolve) => {
          const reader = new FileReader();
          reader.onload = () => resolve(String(reader.result || ''));
          reader.readAsDataURL(file);
        });
        formImages.push({ filename: file.name, data, isMain: formImages.length === 0, isNew: true });
      }
      root._dirty = true;
      renderImages();
    });
    if (readonly) {
      root.querySelectorAll('input, select, textarea').forEach((el) => { el.disabled = true; });
      ['#pfAddBarcode', '#pfAddUnit', '#pfAddSpec', '#pfAddImage'].forEach((sel) => {
        const b = root.querySelector(sel); if (b) b.style.display = 'none';
      });
      root.querySelectorAll('[data-remove]').forEach((b) => { b.style.display = 'none'; });
      root.querySelectorAll('.image-remove').forEach((b) => { b.style.display = 'none'; });
    } else {
      syncStock();
    }
    const leave = () => {
      if (root._dirty && !window.confirm('有未保存的内容，确认离开？')) return;
      goApplyList();
    };
    document.getElementById('pfBack')?.addEventListener('click', leave);
    document.getElementById('pfSave')?.addEventListener('click', () => saveApplyForm(root, 'save'));
    document.getElementById('pfSaveContinue')?.addEventListener('click', () => saveApplyForm(root, 'continue'));
    document.getElementById('pfClone')?.addEventListener('click', () => saveApplyForm(root, 'clone'));
  }

  async function saveApplyForm(root, mode) {
    const payload = collectApplyPayload(root, root._detail, root._formImages, root._panes);
    if (!payload) return;
    payload.submit = false;
    const applyId = root._applyId;
    const isNew = !applyId;
    const url = isNew ? '/api/basedata/product-apply' : `/api/basedata/product-apply/${applyId}`;
    const method = isNew ? 'POST' : 'PUT';
    const btnId = mode === 'continue' ? 'pfSaveContinue' : mode === 'clone' ? 'pfClone' : 'pfSave';
    const btn = document.getElementById(btnId);
    if (btn) btn.disabled = true;
    try {
      const resp = await api(url, { method, body: JSON.stringify(payload) });
      if (mode === 'clone') {
        const cloned = await api(`/api/basedata/product-apply/${resp.applyId}/clone`, { method: 'POST' });
        toast('已复制为新申请草稿');
        openApplyFormPage(cloned.applyId);
        return;
      }
      if (mode === 'continue') {
        const q = (n) => root.querySelector(`[name="${n}"]`);
        ['code', 'name', 'barcode', 'specText', 'retailPrice', 'costPrice', 'autoCode', 'pinyinCode', 'initStock'].forEach((n) => {
          const el = q(n); if (el) el.value = n === 'initStock' ? '0' : '';
        });
        root.querySelectorAll('#pfBarcodeRows, #pfUnitRows, #pfSpecRows').forEach((tb) => { tb.innerHTML = ''; });
        root._formImages.length = 0;
        root.querySelector('#pfImageGrid').innerHTML = '<div class="pos-cart-empty" style="grid-column:1/-1;border:1px dashed var(--line-strong);border-radius:10px">暂未上传图片</div>';
        root._applyId = 0;
        root._detail = null;
        root._dirty = false;
        history.replaceState({}, '', '/basedata/product/new-apply/form');
        toast('已保存为草稿，可继续录入下一条');
        if (btn) btn.disabled = false;
        return;
      }
      root._applyId = resp.applyId;
      root._detail = resp;
      root._dirty = false;
      if (isNew) history.replaceState({}, '', `/basedata/product/new-apply/form?id=${resp.applyId}`);
      toast('已保存为草稿');
      if (btn) btn.disabled = false;
    } catch (e) {
      toast(e.message, 'error');
      if (btn) btn.disabled = false;
    }
  }


  /* 语法提示：本文件使用原生 JS SPA 架构，无 TypeScript */
  function clientLabel() {
    const c = state.profile?.role.client;
    return c === 0 ? '平台运营端' : c === 1 ? '总部端' : '门店端';
  }

  function renderPlaceholder(menu) {
    const content = document.getElementById('content');
    const group = state.groups.find((g) => g.name === menu.group_name);
    const siblings = group ? group.items : [];
    const buttons = state.buttonByPage.get(menu.code) || [];
    const readOnly = menu.access === 'read';
    const desc = `「${menu.name}」属于${menu.group_name}模块。本期交付聚焦导航、角色与权限底座，页面结构已就位，业务表单、列表与流程将在后续迭代接入。`;
    content.innerHTML = `
      <div class="page">
        <div class="page-head">
          <div><div class="eyebrow">${esc(menu.group_name)} / ${esc(menu.name)}</div><h1>${esc(menu.name)}</h1><p>${esc(desc)}</p></div>
          <div class="head-actions">${readOnly ? '<span class="badge amber">只读菜单</span>' : '<span class="badge green">可管理</span>'}<span class="badge">${clientLabel()}</span></div>
        </div>
        <div class="fact-grid">
          <div class="fact-card"><span>菜单权限码</span><code>${esc(menu.code)}</code></div>
          <div class="fact-card"><span>页面路由</span><b class="mono">${esc(menu.route)}</b></div>
          <div class="fact-card"><span>数据范围</span><b>${esc(state.profile.role.scope_label)}</b></div>
          <div class="fact-card"><span>当前角色</span><b>${esc(state.profile.role.name)}</b></div>
        </div>
        <div class="section-stack">
          <div class="panel"><div class="empty-panel">
            <div class="empty-icon">${icon(GROUP_ICONS[menu.group_name] || 'layers')}</div>
            <h2>页面框架与权限校验已就绪</h2>
            <p>本页已注册动态路由、菜单可见性与数据范围规则。按要求，本期不开发具体业务功能，仅展示页面结构与权限效果。</p>
            <div class="empty-hint">${icon('shield', 'g-icon')} 路由守卫已生效 · ${readOnly ? '当前角色仅可查看' : '当前角色具备管理权限'}</div>
          </div></div>
          <div class="panel"><div class="panel-head"><h3>按钮级权限演示</h3>
            <span class="sub">${buttons.length ? `${buttons.length} 个可用按钮 · 后端二次校验` : '本页未配置按钮权限'}</span></div>
            <div class="panel-body">
              ${buttons.length ? `<div class="perm-grid">${buttons.map((b) => `
                <button class="perm-btn" data-perm="${esc(b.code)}"><span class="pb-icon">${icon('check')}</span>
                  <span><b>${esc(b.name)}</b><small>${esc(b.code)}</small></span></button>`).join('')}</div>
                <div class="muted" style="font-size:11.5px;margin-top:10px">点击按钮将调用后端 <code class="mono-code">/api/demo/action</code>，由服务端校验按钮权限码后返回结果。</div>`
                : `<div class="perm-empty">${readOnly ? '当前角色对本页仅具备查看权限，未授权任何按钮级操作。' : '本页仅配置菜单级权限，暂无按钮级操作定义。'}</div>`}
              <div class="perm-log" id="permLog"></div>
            </div></div>
          ${siblings.length > 1 ? `<div class="panel"><div class="panel-head"><h3>${esc(menu.group_name)} · 同模块功能</h3>
            <span class="sub">${siblings.length} 个页面</span></div><div class="panel-body"><div class="sibling-chips">
              ${siblings.map((s) => `<a class="sibling-chip ${s.code === menu.code ? 'active' : ''}" data-route="${esc(s.route)}">${esc(s.name)}${s.access === 'read' ? ' · 只读' : ''}</a>`).join('')}
            </div></div></div>` : ''}
        </div>
        <div class="footnote"><span>菜单编码：${esc(menu.code)} · 权限来源 PRD 菜单权限设计</span><span>链店云 · Phase 1</span></div>
      </div>`;
    content.querySelectorAll('[data-route]').forEach((a) => a.addEventListener('click', (e) => { e.preventDefault(); navigate(a.dataset.route); }));
    const log = document.getElementById('permLog');
    content.querySelectorAll('[data-perm]').forEach((btn) => btn.addEventListener('click', async () => {
      btn.disabled = true;
      try {
        const r = await api('/api/demo/action', { method: 'POST', body: JSON.stringify({ permissionCode: btn.dataset.perm }) });
        log.insertAdjacentHTML('afterbegin', `<div class="perm-log-row"><b>PASS</b><span>${esc(r.message)}</span><code class="mono-code">${esc(btn.dataset.perm)}</code></div>`);
        toast(r.message);
      } catch (err) {
        log.insertAdjacentHTML('afterbegin', `<div class="perm-log-row" style="color:#b42318"><b style="color:#b42318">拒绝</b><span>${esc(err.message)}</span><code class="mono-code">${esc(btn.dataset.perm)}</code></div>`);
        toast(err.message, 'error');
      } finally { btn.disabled = false; }
    }));
  }

  /* POS */
  const POS_PRODUCTS = [
    { name: '农夫山泉 550ml', cat: '饮料', price: 2.0 }, { name: '可口可乐 500ml', cat: '饮料', price: 3.5 },
    { name: '东方树叶 500ml', cat: '饮料', price: 5.0 }, { name: '伊利纯牛奶 250ml', cat: '乳品', price: 3.8 },
    { name: '光明酸奶 100g', cat: '乳品', price: 4.0 }, { name: '乐事薯片 原味', cat: '零食', price: 6.5 },
    { name: '奥利奥夹心饼干', cat: '零食', price: 9.9 }, { name: '卫龙大面筋', cat: '零食', price: 4.5 },
    { name: '红富士苹果 500g', cat: '生鲜', price: 8.8 }, { name: '本地鸡蛋 10枚', cat: '生鲜', price: 12.9 },
    { name: '心相印抽纸 3包', cat: '日化', price: 12.9 }, { name: '海飞丝洗发水 400ml', cat: '日化', price: 45.9 },
  ];

  function renderPos(menu) {
    const content = document.getElementById('content');
    const p = state.profile;
    const store = p.stores[0];
    state.posCart = [];
    content.innerHTML = `
      <div class="page">
        <div class="page-head">
          <div><div class="eyebrow">${esc(menu.group_name)} / ${esc(menu.name)}</div><h1>收银台</h1>
            <p>${esc(store ? store.store_name : '本门店')} · 收银界面演示，不产生真实交易。按钮操作会经过后端按钮权限校验。</p></div>
          <div class="head-actions"><span class="badge primary">本店收银</span><span class="badge green">数据范围：仅本店</span></div>
        </div>
        <div class="scope-card">
          <div class="scope-icon">${icon('lock')}</div>
          <div class="scope-copy"><b>收银员数据边界：仅本门店 · ${esc(store ? store.store_name : '')}</b>
            <span>登录态绑定门店 ID，收银、退款、交班及流水查询均由后端强制过滤本店数据。</span></div>
          <div class="scope-actions"><span class="badge green">403 跨店拦截</span>
            <button class="btn btn-secondary btn-sm" data-action="scope-check">模拟越权访问其他门店</button></div>
          <div class="scope-result" id="scopeResult"></div>
        </div>
        <div class="pos-grid">
          <div>
            <div class="pos-toolbar"><div class="pos-cats" id="posCats">
              ${['全部', '饮料', '乳品', '零食', '生鲜', '日化'].map((c) => `<button class="pos-cat ${state.posCat === c ? 'active' : ''}" data-cat="${c}">${c}</button>`).join('')}
            </div><span class="muted" style="font-size:11.5px;margin-left:auto">点击商品加入演示购物车</span></div>
            <div class="pos-products" id="posProducts"></div>
          </div>
          <div class="pos-cart">
            <div class="pos-cart-head"><b>当前订单</b><span class="badge">演示</span></div>
            <div class="pos-cart-items" id="cartItems"></div>
            <div class="pos-summary">
              <div class="pos-sum-line"><span>商品件数</span><span id="cartQty">0 件</span></div>
              <div class="pos-sum-line"><span>优惠</span><span>¥0.00</span></div>
              <div class="pos-sum-line total"><span>应收合计</span><span id="cartTotal">¥0.00</span></div>
              <div class="pos-actions">
                <button class="btn btn-primary" data-perm="store:cashier:pos:checkout">收银开单</button>
                <button class="btn btn-secondary" ${hasButton('store:cashier:refund:full') ? 'data-perm="store:cashier:refund:full"' : 'disabled'}>整单退款</button>
                <button class="btn btn-secondary" disabled title="挂单按钮未在本期权限清单中配置">挂单 / 取单</button>
                <button class="btn btn-secondary" ${hasButton('store:shift:manage:close') ? 'data-perm="store:shift:manage:close"' : 'disabled'}>交班</button>
              </div>
              <div class="pos-note">演示界面 · 收银开单、退款、交班均为权限校验演示</div>
            </div>
          </div>
        </div>
        <div class="footnote"><span>收银台菜单：${esc(menu.code)} · 数据范围：${esc(p.role.scope_label)}</span><span>链店云 · POS 演示</span></div>
      </div>`;
    content.querySelectorAll('#posCats [data-cat]').forEach((btn) => btn.addEventListener('click', () => {
      state.posCat = btn.dataset.cat;
      content.querySelectorAll('#posCats [data-cat]').forEach((b) => b.classList.toggle('active', b === btn));
      renderPosProducts();
    }));
    renderPosProducts();
    renderCart();
    content.querySelectorAll('[data-perm]').forEach((btn) => btn.addEventListener('click', async () => {
      btn.disabled = true;
      try {
        const r = await api('/api/demo/action', { method: 'POST', body: JSON.stringify({ permissionCode: btn.dataset.perm }) });
        toast(r.message);
      } catch (err) { toast(err.message, 'error'); }
      finally { btn.disabled = false; }
    }));
    bindScopeCheck();
  }

  function renderPosProducts() {
    const wrap = document.getElementById('posProducts');
    if (!wrap) return;
    const list = POS_PRODUCTS.filter((p) => state.posCat === '全部' || p.cat === state.posCat);
    wrap.innerHTML = list.map((p, i) => `
      <div class="pos-product" data-pos="${esc(p.name)}">
        <div class="pos-thumb">${icon(['tag', 'box', 'archive', 'layers'][i % 4])}</div>
        <b>${esc(p.name)}</b><span>${esc(p.cat)}</span>
        <div class="pos-price"><b>${money(p.price)}</b><small class="muted">库存 24</small></div>
      </div>`).join('');
    wrap.querySelectorAll('[data-pos]').forEach((el) => el.addEventListener('click', () => {
      const product = POS_PRODUCTS.find((x) => x.name === el.dataset.pos);
      const row = state.posCart.find((x) => x.name === product.name);
      if (row) row.qty += 1;
      else state.posCart.push({ ...product, qty: 1 });
      renderCart();
    }));
  }

  function renderCart() {
    const items = document.getElementById('cartItems');
    if (!items) return;
    items.innerHTML = state.posCart.length ? state.posCart.map((x) => `
      <div class="pos-cart-item"><span class="p-name">${esc(x.name)}</span>
        <span class="p-qty">x${x.qty}</span><span class="p-amt">${money(x.price * x.qty)}</span></div>`).join('')
      : '<div class="pos-cart-empty">购物车为空<br>点击左侧商品加入演示订单</div>';
    const qty = state.posCart.reduce((s, x) => s + x.qty, 0);
    const total = state.posCart.reduce((s, x) => s + x.price * x.qty, 0);
    const q = document.getElementById('cartQty');
    const t = document.getElementById('cartTotal');
    if (q) q.textContent = `${qty} 件`;
    if (t) t.textContent = money(total);
  }

  /* platform */
  function statusBadge(s) {
    return {
      0: '<span class="badge gray">待开通</span>', 1: '<span class="badge green">正常运营</span>',
      2: '<span class="badge amber">宽限期</span>', 3: '<span class="badge red">已停用</span>',
      4: '<span class="badge gray">已归档</span>',
    }[s] || '<span class="badge gray">未知</span>';
  }

  function tenantTableHTML(tenants) {
    if (!tenants.length) return '<div class="pos-cart-empty">暂无租户，点击右上角「开通租户」创建第一家。</div>';
    return `<div class="table-wrap"><table class="data">
      <thead><tr><th>租户</th><th>套餐</th><th>门店</th><th>账号</th><th>到期日</th><th>状态</th><th class="t-right">今日 GMV</th></tr></thead>
      <tbody>${tenants.map((t) => `<tr>
        <td><div class="t-strong">${esc(t.tenant_name)}</div><div class="t-sub">${esc(t.tenant_no)} · ${esc(t.industry || '零售')}</div></td>
        <td><span class="badge">${esc(t.package_code)}</span></td><td class="t-num">${t.store_count}</td>
        <td class="t-num">${t.user_count}</td><td>${esc(t.expire_at || '-')}</td><td>${statusBadge(t.status)}</td>
        <td class="t-right t-num t-strong">${money(t.today_sales)}</td></tr>`).join('')}</tbody>
    </table></div>`;
  }

  async function renderPlatformDashboard(menu) {
    const content = document.getElementById('content');
    content.innerHTML = `
      <div class="page">
        <div class="page-head"><div><div class="eyebrow">${esc(menu.group_name)} / ${esc(menu.name)}</div>
          <h1>平台运营看板</h1><p>全局租户生命周期、门店规模与今日交易概览。平台管理员不进入租户业务菜单，只做平台级管控。</p></div>
          <div class="head-actions"><button class="btn btn-secondary" id="goTenants">租户列表</button>
            <button class="btn btn-primary" id="createTenant">${icon('plus')}开通租户</button></div></div>
        <div id="platformBody"><div class="panel"><div class="loading-block"><div class="spinner"></div>正在汇总平台数据…</div></div></div>
      </div>`;
    document.getElementById('goTenants')?.addEventListener('click', () => navigate('/platform/tenant'));
    document.getElementById('createTenant')?.addEventListener('click', () => navigate('/platform/tenant/create'));
    try {
      const data = await api('/api/platform/summary');
      document.getElementById('platformBody').innerHTML = `
        <div class="kpi-grid" style="grid-template-columns:repeat(3,minmax(0,1fr))">
          ${data.kpis.map((k) => `<div class="kpi-card"><div class="kpi-label"><i></i>${esc(k.label)}</div>
            <div class="kpi-value">${k.unit === '元' ? money(k.value) : num(k.value)}<small>${esc(k.unit)}</small></div>
            <div class="kpi-foot"><span class="delta up">平台实时</span></div></div>`).join('')}
        </div>
        <div class="panel"><div class="panel-head"><h3>租户列表</h3><span class="sub">共 ${data.tenants.length} 家</span></div>
          ${tenantTableHTML(data.tenants)}</div>
        <div class="footnote"><span>独立 Schema 策略：每个租户独占一套业务库文件，平台库仅保存租户与平台账号。</span><span>链店云 · 平台端</span></div>`;
    } catch (err) {
      document.getElementById('platformBody').innerHTML = `<div class="panel"><div class="loading-block"><div style="color:var(--red)">${esc(err.message)}</div></div></div>`;
    }
  }

  async function renderTenantList(menu) {
    const content = document.getElementById('content');
    content.innerHTML = `
      <div class="page">
        <div class="page-head"><div><div class="eyebrow">${esc(menu.group_name)} / ${esc(menu.name)}</div>
          <h1>租户管理</h1><p>查看全部租户的套餐、门店规模、账号数量与到期状态。</p></div>
          <div class="head-actions"><button class="btn btn-primary" id="createTenant">${icon('plus')}开通租户</button></div></div>
        <div class="panel" id="tenantPanel"><div class="loading-block"><div class="spinner"></div>正在加载租户…</div></div>
      </div>`;
    document.getElementById('createTenant')?.addEventListener('click', () => navigate('/platform/tenant/create'));
    try {
      const data = await api('/api/platform/tenants');
      document.getElementById('tenantPanel').innerHTML = `<div class="panel-head"><h3>租户列表</h3>
        <span class="sub">共 ${data.tenants.length} 家 · 独立 Schema</span></div>${tenantTableHTML(data.tenants)}`;
    } catch (err) {
      document.getElementById('tenantPanel').innerHTML = `<div class="loading-block"><div style="color:var(--red)">${esc(err.message)}</div></div>`;
    }
  }

  function tenantFormHTML() {
    return `<form id="tenantForm" autocomplete="off">
      <div class="form-error" id="tenantError"></div>
      <div class="form-grid">
        <div class="field"><label>企业名称</label><input class="input" name="tenantName" placeholder="例如 悦邻便利" required></div>
        <div class="field"><label>企业编码</label><input class="input" name="tenantNo" placeholder="字母/数字，如 meihao" required><div class="hint">登录时使用，创建后不可修改</div></div>
        <div class="field"><label>联系人</label><input class="input" name="contactName" placeholder="联系人姓名"></div>
        <div class="field"><label>联系电话</label><input class="input" name="contactPhone" placeholder="手机号"></div>
        <div class="field"><label>所属行业</label><select class="input" name="industry">
          <option>便利店</option><option>超市</option><option>专卖店</option><option>其他零售</option></select></div>
        <div class="field"><label>套餐</label><select class="input" name="packageCode">
          <option value="BASIC">基础版 · 10 门店 / 50 账号</option>
          <option value="PRO" selected>专业版 · 30 门店 / 200 账号</option>
          <option value="FLAGSHIP">旗舰版 · 100 门店 / 1000 账号</option></select></div>
        <div class="field"><label>总部管理员账号</label><input class="input" name="adminUsername" value="admin" required></div>
        <div class="field"><label>登录密码</label><input class="input" name="adminPassword" type="password" value="Admin@123456" required></div>
        <div class="field full"><label>首家门店名称</label><input class="input" name="storeName" placeholder="例如 人民路店"></div>
      </div>
      <div class="form-actions"><button class="btn btn-primary" type="submit">创建租户并初始化</button>
        <button class="btn btn-secondary" type="button" id="cancelTenant">取消</button></div>
    </form>`;
  }

  async function submitTenantForm(form, onSuccess) {
    const errEl = form.querySelector('.form-error');
    const btn = form.querySelector('button[type="submit"]');
    errEl.classList.remove('show');
    btn.disabled = true;
    const old = btn.textContent;
    btn.textContent = '正在初始化独立 Schema…';
    try {
      const payload = Object.fromEntries(new FormData(form).entries());
      onSuccess(await api('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }));
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.add('show');
      btn.disabled = false;
      btn.textContent = old;
    }
  }

  function registerSuccessHTML(data, showActions) {
    return `<div class="success-box"><h3>租户开通成功</h3>
      <p>${esc(data.tenantName)} · 企业编码 <b>${esc(data.tenantNo)}</b>，独立 Schema 与演示数据已初始化。</p>
      <div class="account-list">${data.accounts.map((a) => `<div class="account-row"><span>${esc(a.role)}</span>
        <span><b>${esc(a.username)}</b> / <code>${esc(a.password)}</code></span></div>`).join('')}</div>
      <div class="alert info" style="margin-top:12px">已自动创建 3 家门店与近 7 天经营数据。使用总部账号登录后可查看全部门店，店长/收银员账号仅能看到第一家门店。</div>
    </div>
    ${showActions ? '<div class="form-actions"><button class="btn btn-primary" id="viewTenants">查看租户列表</button><button class="btn btn-secondary" id="createAgain">继续开通</button></div>' : ''}`;
  }

  function renderTenantCreate(menu) {
    const content = document.getElementById('content');
    content.innerHTML = `
      <div class="page">
        <div class="page-head"><div><div class="eyebrow">${esc(menu.group_name)} / ${esc(menu.name)}</div>
          <h1>开通租户</h1><p>创建租户时系统自动初始化独立业务库、预置角色权限、3 家演示门店与总部/店长/收银员账号。</p></div>
          <div class="head-actions"><button class="btn btn-secondary" id="backTenants">返回租户列表</button></div></div>
        <div class="panel form-panel"><div class="panel-body" id="tenantFormWrap">${tenantFormHTML()}</div></div>
      </div>`;
    document.getElementById('backTenants')?.addEventListener('click', () => navigate('/platform/tenant'));
    document.getElementById('cancelTenant')?.addEventListener('click', () => navigate('/platform/tenant'));
    const form = document.getElementById('tenantForm');
    form?.addEventListener('submit', (e) => {
      e.preventDefault();
      submitTenantForm(form, (data) => {
        document.getElementById('tenantFormWrap').innerHTML = registerSuccessHTML(data, true);
        document.getElementById('viewTenants')?.addEventListener('click', () => navigate('/platform/tenant'));
        document.getElementById('createAgain')?.addEventListener('click', () => renderTenantCreate(menu));
        toast('租户开通成功，独立 Schema 已初始化');
      });
    });
  }

  /* login register */
  function renderRegisterLogin() {
    document.title = '开通租户 · 链店云';
    appEl.innerHTML = `
      <div class="login-page">
        <section class="login-brand">
          <div class="brand-top"><div class="brand-mark">${icon('logo')}</div><div class="brand-name">链店云 <span>RETAIL SAAS</span></div></div>
          <div class="brand-copy">
            <span class="brand-kicker"><i></i>SAAS 多租户 · 免费开通</span>
            <h1>三天上线一家<br><em>数字化连锁品牌</em></h1>
            <p>创建企业租户后，系统自动初始化独立业务库、角色权限、门店档案与演示经营数据，开箱即用。</p>
            <div class="brand-points">
              <div class="brand-point"><span class="tick">${icon('shield', 'g-icon')}</span><div><strong>独立 Schema</strong>租户数据物理隔离，业务库互不可见</div></div>
              <div class="brand-point"><span class="tick">${icon('users', 'g-icon')}</span><div><strong>预置四种角色</strong>平台管理员、总部运营、店长、收银员</div></div>
              <div class="brand-point"><span class="tick">${icon('store', 'g-icon')}</span><div><strong>自动建店</strong>首家门店 + 两家演示门店，立即体验数据范围</div></div>
            </div>
            <div class="brand-stats"><div class="brand-stat"><b>1</b><span>分钟开通</span></div>
              <div class="brand-stat"><b>3</b><span>演示门店</span></div><div class="brand-stat"><b>50+</b><span>预置数据表</span></div></div>
          </div>
          <div class="brand-foot">链店云 · 中小微连锁零售 SaaS 收银后台系统</div>
        </section>
        <section class="login-panel"><div class="auth-card">
          <div class="auth-head"><h2>开通企业租户</h2><p>填写企业信息，系统将自动完成初始化</p></div>
          <div id="registerWrap">${tenantFormHTML()}</div>
          <div class="auth-foot">已有企业账号？<a id="backLogin">返回登录 →</a></div>
        </div></section>
      </div>`;
    const back = () => renderLogin('tenant');
    document.getElementById('backLogin')?.addEventListener('click', back);
    document.getElementById('cancelTenant')?.addEventListener('click', back);
    const form = document.getElementById('tenantForm');
    form?.addEventListener('submit', (e) => {
      e.preventDefault();
      submitTenantForm(form, (data) => {
        document.getElementById('registerWrap').innerHTML = `${registerSuccessHTML(data, false)}
          <button class="btn btn-primary btn-block" id="goLogin">去登录</button>`;
        document.getElementById('goLogin')?.addEventListener('click', () => {
          renderLogin('tenant');
          setTimeout(() => {
            const f = document.getElementById('loginForm');
            if (f) {
              f.tenantNo.value = data.tenantNo;
              f.username.value = data.accounts[0].username;
              f.password.value = data.accounts[0].password;
              f.username.focus();
            }
          }, 30);
        });
        toast('租户开通成功，请使用总部账号登录');
      });
    });
  }

  /* === 商品组模板 === */
  const GROUP_PAGE = 'basedata:product:group';
  const groupView = {
    keyword: '', page: 1, pageSize: 10, items: [], total: 0,
    selectedId: 0, selectedName: '', checked: new Set(),
    prod: { keyword: '', page: 1, pageSize: 10, items: [], total: 0, checked: new Set() },
  };

  function groupBtn(suffix) {
    return (state.buttonByPage.get(GROUP_PAGE) || []).some((b) => b.code === `${GROUP_PAGE}:${suffix}`);
  }

  function pagerMarkup(cur, total, pageSize, attr) {
    const totalPages = Math.max(1, Math.ceil((total || 0) / pageSize));
    const c = Math.min(Math.max(1, cur), totalPages);
    let start = Math.max(1, c - 2);
    const end = Math.min(totalPages, start + 4);
    start = Math.max(1, end - 4);
    let btns = `<button type="button" class="pager-btn" data-${attr}="${c - 1}" ${c <= 1 ? 'disabled' : ''}>上一页</button>`;
    for (let i = start; i <= end; i += 1) {
      btns += `<button type="button" class="pager-btn ${i === c ? 'active' : ''}" data-${attr}="${i}">${i}</button>`;
    }
    btns += `<button type="button" class="pager-btn" data-${attr}="${c + 1}" ${c >= totalPages ? 'disabled' : ''}>下一页</button>`;
    return `<div class="pager">
      <span class="pager-info">共 ${num(total || 0)} 条</span>
      <span class="pager-info">每页 <select data-${attr}-size>${[10, 20, 50].map((n) => `<option value="${n}" ${pageSize === n ? 'selected' : ''}>${n}</option>`).join('')}</select> 条</span>
      <span class="pager-info">前往 <input class="input" style="width:54px;height:30px;text-align:center" data-${attr}-jump value="${c}"> 页</span>
      <div class="pager-btns">${btns}</div>
    </div>`;
  }

  function wirePager(scope, attr, view, reload) {
    scope.querySelectorAll(`[data-${attr}]`).forEach((b) => b.addEventListener('click', () => {
      const p = Number(b.dataset[attr]);
      if (!p || p === view.page) return;
      view.page = p;
      reload();
    }));
    scope.querySelector(`[data-${attr}-size]`)?.addEventListener('change', (e) => {
      view.pageSize = Number(e.target.value) || 10;
      view.page = 1;
      reload();
    });
    const jump = scope.querySelector(`[data-${attr}-jump]`);
    jump?.addEventListener('keydown', (e) => {
      if (e.key !== 'Enter') return;
      const p = Number(jump.value) || 1;
      view.page = p;
      reload();
    });
  }

  async function renderGroupTemplatePage(menu) {
    const content = document.getElementById('content');
    content.innerHTML = `<div class="page">
      <div class="page-head">
        <div><div class="eyebrow">${esc(menu.group_name)}</div><h1>商品组模板</h1>
          <p>维护商品组合模板，左侧选择模板，右侧维护绑定商品；模板后续可供机构商品配置快速引用。</p></div>
      </div>
      <div class="group-layout">
        <section class="panel">
          <div class="panel-head">
            <h3>模板列表</h3>
            ${groupBtn('add') ? `<button class="btn btn-primary btn-sm" id="groupAdd">${icon('plus')}新增</button>` : ''}
            ${groupBtn('delete') ? `<button class="btn btn-secondary btn-sm" id="groupBatchDelete">删除</button>` : ''}
          </div>
          <div class="product-filters" style="padding:12px 14px;border-bottom:1px solid var(--line)">
            <input class="input" id="groupKeyword" placeholder="请输入模板名称" value="${esc(groupView.keyword)}" style="width:150px">
            <button class="btn btn-primary btn-sm" id="groupSearchBtn">查询</button>
          </div>
          <div id="groupTableWrap" class="group-list-scroll table-size-medium">
            <div class="loading-block"><div class="spinner"></div>正在加载模板…</div>
          </div>
        </section>
        <section class="panel">
          <div class="panel-head">
            <h3>绑定商品</h3><span class="sub" id="groupProdTitle">未选择模板</span>
            <div class="spacer"></div>
            ${groupBtn('bind') ? `<button class="btn btn-primary btn-sm" id="groupAddProduct" disabled>添加商品</button>` : ''}
            ${groupBtn('import') ? `<button class="btn btn-secondary btn-sm" id="groupImport" disabled>导入</button>` : ''}
            ${groupBtn('bind') ? `<button class="btn btn-secondary btn-sm" id="groupUnbind" disabled>删除</button>` : ''}
            <input type="file" id="groupImportFile" accept=".csv,text/csv" style="display:none">
          </div>
          <div class="product-filters" style="padding:12px 14px;border-bottom:1px solid var(--line)">
            <input class="input" id="groupProdKeyword" placeholder="请输入名称/条码" style="width:200px">
            <button class="btn btn-primary btn-sm" id="groupProdSearchBtn">查询</button>
          </div>
          <div id="groupProdBody" class="table-size-medium">
            <div class="group-empty-hint"><b>请先选择左侧模板</b>选中模板后，可查看并维护其绑定的商品</div>
          </div>
        </section>
      </div>
    </div>`;

    document.getElementById('groupAdd')?.addEventListener('click', () => openGroupModal(0));
    document.getElementById('groupBatchDelete')?.addEventListener('click', deleteCheckedGroups);
    const kw = document.getElementById('groupKeyword');
    const doSearch = () => { groupView.keyword = kw?.value.trim() || ''; groupView.page = 1; loadGroups(); };
    document.getElementById('groupSearchBtn')?.addEventListener('click', doSearch);
    kw?.addEventListener('keydown', (e) => { if (e.key === 'Enter') doSearch(); });
    document.getElementById('groupProdSearchBtn')?.addEventListener('click', () => {
      groupView.prod.keyword = document.getElementById('groupProdKeyword')?.value.trim() || '';
      groupView.prod.page = 1;
      loadGroupProducts();
    });
    document.getElementById('groupProdKeyword')?.addEventListener('keydown', (e) => {
      if (e.key !== 'Enter') return;
      groupView.prod.keyword = e.target.value.trim();
      groupView.prod.page = 1;
      loadGroupProducts();
    });
    document.getElementById('groupAddProduct')?.addEventListener('click', openProductPicker);
    document.getElementById('groupImport')?.addEventListener('click', openGroupImportModal);
    document.getElementById('groupUnbind')?.addEventListener('click', unbindCheckedProducts);
    document.getElementById('groupImportFile')?.addEventListener('change', importGroupFile);
    await loadGroups();
  }

  async function loadGroups() {
    const wrap = document.getElementById('groupTableWrap');
    if (!wrap) return;
    try {
      const qs = new URLSearchParams({ keyword: groupView.keyword, page: String(groupView.page), pageSize: String(groupView.pageSize) });
      const d = await api(`/api/basedata/product-groups?${qs.toString()}`);
      groupView.items = d.items || [];
      groupView.total = Number(d.total || 0);
      if (!groupView.items.length && groupView.page > 1) { groupView.page -= 1; return loadGroups(); }
      if (groupView.selectedId && !groupView.items.some((it) => it.id === groupView.selectedId)) {
        groupView.selectedId = 0; groupView.selectedName = '';
      }
      renderGroupTable();
      if (groupView.selectedId) { renderGroupProdShell(); await loadGroupProducts(); }
      else { renderGroupProdShell(); }
    } catch (err) {
      wrap.innerHTML = `<div class="area-empty" style="padding:30px;text-align:center;color:var(--red)">${esc(err.message)}</div>`;
    }
  }

  function renderGroupTable() {
    const wrap = document.getElementById('groupTableWrap');
    if (!wrap) return;
    wrap.className = `group-list-scroll table-size-${localStorage.getItem('groupTableSize') || 'medium'}`;
    const rows = groupView.items;
    wrap.innerHTML = `<table class="data">
      <thead><tr><th style="width:36px"><input type="checkbox" id="groupCheckAll"></th><th style="width:56px">序号</th>
        <th>模板名称</th><th style="width:96px">绑定商品数</th><th>备注</th><th style="width:110px" class="t-right">操作</th></tr></thead>
      <tbody>${rows.length ? rows.map((it, idx) => `
        <tr data-gid="${it.id}" class="${it.id === groupView.selectedId ? 'picked' : ''}">
          <td><input type="checkbox" class="group-check" data-id="${it.id}"></td>
          <td>${(groupView.page - 1) * groupView.pageSize + idx + 1}</td>
          <td class="t-link" data-gname="${it.id}">${esc(it.name)}</td>
          <td class="t-num">${num(it.productCount || 0)}</td>
          <td>${esc(it.remark || '-')}</td>
          <td class="t-right row-ops">
            ${groupBtn('edit') ? `<button class="btn-link" data-gedit="${it.id}">编辑</button>` : ''}
            ${groupBtn('delete') ? `<button class="btn-link" data-gdel="${it.id}">删除</button>` : ''}
          </td>
        </tr>`).join('') : `<tr><td colspan="6"><div class="pos-cart-empty">暂无模板，点击「新增」创建</div></td></tr>`}</tbody>
    </table>${pagerMarkup(groupView.page, groupView.total, groupView.pageSize, 'gpage')}`;

    wirePager(wrap, 'gpage', groupView, loadGroups);
    wrap.querySelectorAll('tr[data-gid]').forEach((tr) => tr.addEventListener('click', (e) => {
      if (e.target.closest('input,button')) return;
      selectGroup(Number(tr.dataset.gid));
    }));
    wrap.querySelectorAll('[data-gedit]').forEach((b) => b.addEventListener('click', (e) => {
      e.stopPropagation();
      openGroupModal(Number(b.dataset.gedit));
    }));
    wrap.querySelectorAll('[data-gdel]').forEach((b) => b.addEventListener('click', async (e) => {
      e.stopPropagation();
      if (!window.confirm('删除模板后，模板内的商品绑定关系将解除，确定删除？')) return;
      try {
        await api(`/api/basedata/product-groups/${b.dataset.gdel}`, { method: 'DELETE' });
        toast('模板已删除');
        if (groupView.selectedId === Number(b.dataset.gdel)) {
          groupView.selectedId = 0; groupView.selectedName = '';
        }
        loadGroups();
      } catch (err) { toast(err.message, 'error'); }
    }));
    wrap.querySelectorAll('.group-check').forEach((cb) => cb.addEventListener('change', () => {
      const id = Number(cb.dataset.id);
      if (cb.checked) groupView.checked.add(id); else groupView.checked.delete(id);
    }));
    wrap.querySelector('#groupCheckAll')?.addEventListener('change', (e) => {
      wrap.querySelectorAll('.group-check').forEach((cb) => {
        cb.checked = e.target.checked;
        const id = Number(cb.dataset.id);
        if (cb.checked) groupView.checked.add(id); else groupView.checked.delete(id);
      });
    });
  }

  function selectGroup(id) {
    const item = groupView.items.find((it) => it.id === id);
    if (!item) return;
    groupView.selectedId = id;
    groupView.selectedName = item.name;
    groupView.prod.page = 1;
    groupView.prod.keyword = '';
    groupView.prod.checked.clear();
    const kEl = document.getElementById('groupProdKeyword');
    if (kEl) kEl.value = '';
    document.querySelectorAll('#groupTableWrap tr[data-gid]').forEach((tr) => {
      tr.classList.toggle('picked', Number(tr.dataset.gid) === id);
    });
    renderGroupProdShell();
    loadGroupProducts();
  }

  function renderGroupProdShell() {
    const title = document.getElementById('groupProdTitle');
    if (title) title.textContent = groupView.selectedId ? `当前模板：${groupView.selectedName}` : '未选择模板';
    const on = !!groupView.selectedId;
    ['groupAddProduct', 'groupImport', 'groupUnbind'].forEach((id) => {
      const b = document.getElementById(id);
      if (b) b.disabled = !on;
    });
    if (!on) {
      const body = document.getElementById('groupProdBody');
      if (body) body.innerHTML = `<div class="group-empty-hint"><b>请先选择左侧模板</b>选中模板后，可查看并维护其绑定的商品</div>`;
    }
  }

  async function loadGroupProducts() {
    const body = document.getElementById('groupProdBody');
    if (!body) return;
    if (!groupView.selectedId) { renderGroupProdShell(); return; }
    body.innerHTML = '<div class="loading-block"><div class="spinner"></div>正在加载商品…</div>';
    try {
      const qs = new URLSearchParams({
        keyword: groupView.prod.keyword, page: String(groupView.prod.page), pageSize: String(groupView.prod.pageSize),
      });
      const d = await api(`/api/basedata/product-groups/${groupView.selectedId}/products?${qs.toString()}`);
      groupView.prod.items = d.items || [];
      groupView.prod.total = Number(d.total || 0);
      if (!groupView.prod.items.length && groupView.prod.page > 1) { groupView.prod.page -= 1; return loadGroupProducts(); }
      renderGroupProdTable();
    } catch (err) {
      body.innerHTML = `<div class="area-empty" style="padding:30px;text-align:center;color:var(--red)">${esc(err.message)}</div>`;
    }
  }

  function renderGroupProdTable() {
    const body = document.getElementById('groupProdBody');
    if (!body) return;
    const rows = groupView.prod.items;
    body.innerHTML = `<div style="overflow-x:auto"><table class="data" style="min-width:620px">
      <thead><tr><th style="width:36px"><input type="checkbox" id="gpCheckAll"></th><th style="width:56px">序号</th>
        <th>商品条码</th><th>商品名称</th><th>商品单位</th><th>商品规格</th><th style="width:80px" class="t-right">操作</th></tr></thead>
      <tbody>${rows.length ? rows.map((it, idx) => `
        <tr><td><input type="checkbox" class="gp-check" data-id="${it.id}"></td>
          <td>${(groupView.prod.page - 1) * groupView.prod.pageSize + idx + 1}</td>
          <td class="mono">${esc(it.barcode || '-')}</td>
          <td class="t-link">${esc(it.name)}</td>
          <td>${esc(it.unit || '-')}</td>
          <td>${esc(it.specText || '-')}</td>
          <td class="t-right row-ops">${groupBtn('bind') ? `<button class="btn-link" data-gpun="${it.id}">删除</button>` : ''}</td>
        </tr>`).join('') : `<tr><td colspan="7"><div class="pos-cart-empty">该模板还没有绑定商品</div></td></tr>`}</tbody>
    </table></div>${pagerMarkup(groupView.prod.page, groupView.prod.total, groupView.prod.pageSize, 'ppage')}`;

    wirePager(body, 'ppage', groupView.prod, loadGroupProducts);
    body.querySelectorAll('.gp-check').forEach((cb) => cb.addEventListener('change', () => {
      const id = Number(cb.dataset.id);
      if (cb.checked) groupView.prod.checked.add(id); else groupView.prod.checked.delete(id);
    }));
    body.querySelector('#gpCheckAll')?.addEventListener('change', (e) => {
      body.querySelectorAll('.gp-check').forEach((cb) => {
        cb.checked = e.target.checked;
        const id = Number(cb.dataset.id);
        if (cb.checked) groupView.prod.checked.add(id); else groupView.prod.checked.delete(id);
      });
    });
    body.querySelectorAll('[data-gpun]').forEach((b) => b.addEventListener('click', () => {
      unbindProducts([Number(b.dataset.gpun)]);
    }));
  }

  function checkedGroupIds() {
    const boxIds = [...document.querySelectorAll('.group-check:checked')].map((cb) => Number(cb.dataset.id));
    return [...new Set([...groupView.checked, ...boxIds])];
  }

  async function deleteCheckedGroups() {
    const ids = checkedGroupIds();
    if (!ids.length) { toast('请先勾选要删除的模板', 'error'); return; }
    if (!window.confirm(`删除模板后，模板内的商品绑定关系将解除，确定删除这 ${ids.length} 个模板？`)) return;
    try {
      const r = await api('/api/basedata/product-groups/batch-delete', { method: 'POST', body: JSON.stringify({ ids }) });
      toast(`已删除 ${r.deleted || 0} 个模板`);
      groupView.checked.clear();
      if (ids.includes(groupView.selectedId)) { groupView.selectedId = 0; groupView.selectedName = ''; }
      loadGroups();
    } catch (err) { toast(err.message, 'error'); }
  }

  async function unbindProducts(ids) {
    if (!groupView.selectedId) return;
    if (!ids.length) { toast('请先勾选要删除的商品', 'error'); return; }
    if (!window.confirm(`确定从当前模板移除这 ${ids.length} 个商品？商品档案本身不受影响。`)) return;
    try {
      const r = await api(`/api/basedata/product-groups/${groupView.selectedId}/products/remove`,
        { method: 'POST', body: JSON.stringify({ productIds: ids }) });
      toast(`已解除绑定 ${r.removed || 0} 个商品`);
      groupView.prod.checked.clear();
      await loadGroups();
    } catch (err) { toast(err.message, 'error'); }
  }

  function unbindCheckedProducts() {
    const ids = [...new Set([
      ...groupView.prod.checked,
      ...[...document.querySelectorAll('.gp-check:checked')].map((cb) => Number(cb.dataset.id)),
    ])];
    unbindProducts(ids);
  }

  function openGroupModal(groupId) {
    const editing = groupView.items.find((it) => it.id === groupId) || null;
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>商品组模板${editing ? '编辑' : '新增'}</h3><button type="button" class="modal-x" data-close>×</button></div>
      <div class="modal-body">
        <div class="field"><label><span class="required">*</span> 模板名称</label>
          <input class="input" id="groupName" maxlength="50" value="${esc(editing?.name || '')}" placeholder="请输入模板名称，最多 50 字">
          <div class="field-error"></div></div>
        <div class="field" style="margin-top:14px"><label>备注</label>
          <textarea class="input" id="groupRemark" rows="3" maxlength="200" placeholder="选填，最多 200 字">${esc(editing?.remark || '')}</textarea></div>
      </div>
      <div class="modal-foot">
        ${editing ? '' : '<button type="button" class="btn btn-secondary" id="groupSaveNext">保存继续</button>'}
        <button type="button" class="btn btn-primary" id="groupSave">保存</button>
        <button type="button" class="btn btn-secondary" data-close>取消</button>
      </div>`);
    const nameEl = mask.querySelector('#groupName');
    const remarkEl = mask.querySelector('#groupRemark');
    const submit = async (stayOpen) => {
      const name = nameEl.value.trim();
      const field = nameEl.closest('.field');
      const fe = field.querySelector('.field-error');
      field.classList.remove('invalid');
      if (fe) fe.textContent = '';
      if (!name) {
        field.classList.add('invalid');
        if (fe) fe.textContent = '请填写模板名称';
        nameEl.focus();
        return;
      }
      const btn = mask.querySelector(stayOpen ? '#groupSaveNext' : '#groupSave');
      if (btn) btn.disabled = true;
      try {
        const body = JSON.stringify({ name, remark: remarkEl.value.trim() });
        const saved = editing
          ? await api(`/api/basedata/product-groups/${editing.id}`, { method: 'PUT', body })
          : await api('/api/basedata/product-groups', { method: 'POST', body });
        toast(editing ? '模板已保存' : '模板创建成功');
        groupView.selectedId = saved.id;
        groupView.selectedName = saved.name;
        groupView.keyword = '';
        const kwEl = document.getElementById('groupKeyword');
        if (kwEl) kwEl.value = '';
        await loadGroups();
        if (stayOpen) {
          nameEl.value = '';
          remarkEl.value = '';
          nameEl.focus();
        } else {
          close();
        }
        await loadGroupProducts();
      } catch (err) {
        toast(err.message, 'error');
        field.classList.add('invalid');
        if (fe) fe.textContent = err.message;
      } finally {
        if (btn) btn.disabled = false;
      }
    };
    mask.querySelector('#groupSave')?.addEventListener('click', () => submit(false));
    mask.querySelector('#groupSaveNext')?.addEventListener('click', () => submit(true));
    nameEl?.focus();
  }

  function openGroupImportModal() {
    if (!groupView.selectedId) return;
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>导入商品到「${esc(groupView.selectedName)}」</h3><button type="button" class="modal-x" data-close>×</button></div>
      <div class="modal-body">
        <p class="muted" style="font-size:12.5px;line-height:1.9;margin:0 0 12px">
          1. 下载导入模板（CSV，可用 Excel 打开编辑）；<br>
          2. 在「商品条码」列填写需要绑定的商品条码，可多行；<br>
          3. 保存后上传文件，系统按条码自动匹配商品并绑定，重复条码自动忽略。
        </p>
        <div style="display:flex;gap:8px">
          <button class="btn btn-secondary btn-sm" id="groupTplDownload">${icon('archive')}下载导入模板</button>
          <button class="btn btn-primary btn-sm" id="groupTplUpload">选择文件并导入</button>
        </div>
        <div id="groupImportResult" style="margin-top:12px;font-size:12.5px;color:var(--muted)"></div>
      </div>
      <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>关闭</button></div>`);
    mask.querySelector('#groupTplDownload')?.addEventListener('click', downloadGroupTemplate);
    mask.querySelector('#groupTplUpload')?.addEventListener('click', () => {
      close();
      document.getElementById('groupImportFile')?.click();
    });
  }

  async function downloadGroupTemplate() {
    try {
      const res = await fetch('/api/basedata/product-groups/import-template', {
        headers: state.token ? { Authorization: `Bearer ${state.token}` } : {},
      });
      if (!res.ok) throw new Error(`下载失败（${res.status}）`);
      const blob = await res.blob();
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'product_group_import_template.csv';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    } catch (err) { toast(err.message, 'error'); }
  }

  async function importGroupFile(e) {
    const input = e.target;
    const file = input.files && input.files[0];
    input.value = '';
    if (!file) return;
    if (!groupView.selectedId) { toast('请先选择左侧模板', 'error'); return; }
    try {
      const text = await file.text();
      const lines = text.replace(/^\ufeff/, '').split(/\r?\n/).filter((l) => l.trim());
      if (!lines.length) { toast('文件内容为空', 'error'); return; }
      const header = lines[0].split(',').map((s) => s.trim().replace(/^"|"$/g, ''));
      const col = header.findIndex((h) => h.includes('条码'));
      if (col < 0) { toast('文件表头缺少「商品条码」列', 'error'); return; }
      const barcodes = [];
      for (let i = 1; i < lines.length; i += 1) {
        const cells = lines[i].split(',');
        const val = (cells[col] || '').trim().replace(/^"|"$/g, '');
        if (val) barcodes.push(val);
      }
      if (!barcodes.length) { toast('未解析到有效商品条码', 'error'); return; }
      const r = await api(`/api/basedata/product-groups/${groupView.selectedId}/import`,
        { method: 'POST', body: JSON.stringify({ barcodes }) });
      const missing = r.missing || [];
      toast(`导入完成：绑定 ${r.bound} 条，忽略重复 ${r.skipped} 条${missing.length ? `，${missing.length} 个条码未匹配` : ''}`,
        missing.length ? 'error' : 'success');
      if (missing.length) toast(`未匹配条码：${missing.slice(0, 5).join('、')}${missing.length > 5 ? ' 等' : ''}`, 'error');
      await loadGroups();
      await loadGroupProducts();
    } catch (err) { toast(err.message, 'error'); }
  }

  async function openProductPicker() {
    if (!groupView.selectedId) { toast('请先选择左侧模板', 'error'); return; }
    let masters;
    try {
      const [cats, sups, brands] = await Promise.all([
        api('/api/basedata/categories'), api('/api/basedata/suppliers'), api('/api/basedata/brands'),
      ]);
      masters = { categories: cats.categories || [], suppliers: sups.suppliers || [], brands: brands.brands || [] };
    } catch (err) { toast(err.message, 'error'); return; }
    const st = {
      dim: 'category', nodeId: 0, keyword: '', page: 1, pageSize: 10, items: [], total: 0,
      checked: new Map(), cols: { autoCode: true, unit: true }, collapsed: new Set(), active: -1,
    };
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>选择商品</h3><button type="button" class="modal-x" data-close>×</button></div>
      <div class="modal-body">
        <div class="picker-layout">
          <div class="picker-tree">
            <div class="picker-tree-head">
              <select class="input" id="pkDim" style="height:32px">
                <option value="category">分类展示</option>
                <option value="supplier">货商展示</option>
                <option value="brand">品牌展示</option>
              </select>
              <input class="input" id="pkTreeKw" placeholder="请输入查询信息" style="height:32px">
            </div>
            <div class="picker-tree-body" id="pkTree"></div>
          </div>
          <div class="picker-right">
            <div style="display:flex;gap:8px;align-items:center;margin-bottom:10px">
              <input class="input" id="pkKeyword" placeholder="商品条码/名称" style="flex:1;height:34px">
              <button class="btn btn-primary btn-sm" id="pkSearch">查询</button>
              <div class="col-setting">
                <button type="button" id="pkColBtn" title="列设置">${icon('settings')}</button>
                <div class="col-setting-pop" id="pkColPop">
                  <label><input type="checkbox" data-col="autoCode" checked> 显示自编码</label>
                  <label><input type="checkbox" data-col="unit" checked> 显示单位</label>
                </div>
              </div>
            </div>
            <div class="picker-table" id="pkTable" tabindex="0"></div>
            <div class="pager" style="border-top:0;padding:10px 0 0">
              <span class="picker-selected">已选择 <b id="pkCount">0</b> 个商品</span>
            </div>
          </div>
        </div>
      </div>
      <div class="modal-foot" style="justify-content:space-between">
        <span class="picker-tips">Tab 键定位和取消定位输入框，空格键勾选当前行，回车键确认</span>
        <span style="display:flex;gap:8px">
          <button type="button" class="btn btn-primary" id="pkConfirm">确定</button>
          <button type="button" class="btn btn-secondary" data-close>取消</button>
        </span>
      </div>`);
    mask.querySelector('.modal')?.classList.add('modal-wide');
    const $ = (sel) => mask.querySelector(sel);

    const treeData = () => {
      if (st.dim === 'category') {
        const nodes = [{ id: 0, label: '全部分类', children: buildCategoryNodes(0, masters.categories) }];
        return nodes;
      }
      const list = st.dim === 'supplier'
        ? masters.suppliers.map((s) => ({ id: s.id, label: s.supplier_name || s.supplier_code, children: [] }))
        : masters.brands.map((b) => ({ id: b.id, label: b.brand_name || b.brand_code, children: [] }));
      return [{ id: 0, label: st.dim === 'supplier' ? '全部供应商' : '全部品牌', children: list }];
    };
    const buildCategoryNodes = (pid, list) => list
      .filter((c) => Number(c.parent_id) === Number(pid))
      .sort((a, b) => String(a.category_code).localeCompare(String(b.category_code)))
      .map((c) => ({ id: c.id, label: `[${c.category_code}]${c.category_name}`, children: buildCategoryNodes(c.id, list) }));

    const renderTree = () => {
      const kw = ($('#pkTreeKw')?.value || '').trim().toLowerCase();
      const html = [];
      const walk = (nodes, depth) => nodes.forEach((n) => {
        const kids = n.children || [];
        const open = !st.collapsed.has(`${st.dim}:${n.id}`);
        const hit = !kw || String(n.label).toLowerCase().includes(kw);
        const childHit = !!kw && JSON.stringify(kids).toLowerCase().includes(kw);
        if (!hit && !childHit) return;
        html.push(`<div class="picker-node ${n.id === st.nodeId ? 'active' : ''}" data-node="${n.id}" style="padding-left:${7 + depth * 14}px">
          ${kids.length ? `<span class="tree-caret ${open ? 'open' : ''}" data-toggle="${n.id}">${icon('chevron')}</span>` : '<span class="tree-caret placeholder"></span>'}
          <span class="tree-label">${esc(n.label)}</span></div>`);
        if (kids.length && (open || kw)) walk(kids, depth + 1);
      });
      walk(treeData(), 0);
      $('#pkTree').innerHTML = html.join('') || '<div class="muted" style="padding:12px;font-size:12px">无匹配节点</div>';
      $('#pkTree').querySelectorAll('[data-toggle]').forEach((el) => el.addEventListener('click', (e) => {
        e.stopPropagation();
        const key = `${st.dim}:${el.dataset.toggle}`;
        if (st.collapsed.has(key)) st.collapsed.delete(key); else st.collapsed.add(key);
        renderTree();
      }));
      $('#pkTree').querySelectorAll('[data-node]').forEach((el) => el.addEventListener('click', () => {
        st.nodeId = Number(el.dataset.node);
        st.page = 1;
        renderTree();
        loadPickerProducts();
      }));
    };

    const renderPickerTable = () => {
      const cols = st.cols;
      const head = ['<th style="width:36px"><input type="checkbox" id="pkAll"></th>', '<th style="width:52px">序号</th>',
        '<th>商品条码</th>', cols.autoCode ? '<th>自编码</th>' : '', '<th>商品名称</th>', '<th>规格</th>', cols.unit ? '<th>单位</th>' : ''].join('');
      const colspan = 5 + (cols.autoCode ? 1 : 0) + (cols.unit ? 1 : 0) + 1;
      const rows = st.items.map((it, idx) => `<tr data-row="${idx}" tabindex="0" class="${st.checked.has(it.id) ? 'active-row' : ''}">
        <td><input type="checkbox" class="pk-check" data-id="${it.id}" ${st.checked.has(it.id) ? 'checked' : ''}></td>
        <td>${(st.page - 1) * st.pageSize + idx + 1}</td>
        <td class="mono">${esc(it.barcode || '-')}</td>
        ${cols.autoCode ? `<td class="mono">${esc(it.autoCode || '-')}</td>` : ''}
        <td>${esc(it.name)}</td>
        <td>${esc(it.specText || '-')}</td>
        ${cols.unit ? `<td>${esc(it.unit || '-')}</td>` : ''}
      </tr>`).join('');
      $('#pkTable').innerHTML = `<table class="data" style="min-width:0"><thead><tr>${head}</tr></thead>
        <tbody>${st.items.length ? rows : `<tr><td colspan="${colspan}"><div class="pos-cart-empty">没有符合条件的商品</div></td></tr>`}</tbody></table>
        ${pagerMarkup(st.page, st.total, st.pageSize, 'kpage')}`;
      wirePager($('#pkTable'), 'kpage', st, loadPickerProducts);
      $('#pkCount').textContent = String(st.checked.size);
      $('#pkTable').querySelectorAll('tr[data-row]').forEach((tr) => {
        tr.addEventListener('click', (e) => {
          if (e.target.closest('input')) return;
          togglePick(st.items[Number(tr.dataset.row)]);
        });
      });
      $('#pkTable').querySelectorAll('.pk-check').forEach((cb) => cb.addEventListener('change', () => {
        const it = st.items.find((x) => x.id === Number(cb.dataset.id));
        if (cb.checked) { if (it) st.checked.set(it.id, it); } else st.checked.delete(Number(cb.dataset.id));
        $('#pkCount').textContent = String(st.checked.size);
        cb.closest('tr').classList.toggle('active-row', cb.checked);
      }));
      $('#pkAll')?.addEventListener('change', (e) => {
        st.items.forEach((it) => { if (e.target.checked) st.checked.set(it.id, it); else st.checked.delete(it.id); });
        renderPickerTable();
      });
    };

    const togglePick = (it) => {
      if (!it) return;
      if (st.checked.has(it.id)) st.checked.delete(it.id); else st.checked.set(it.id, it);
      renderPickerTable();
    };

    const loadPickerProducts = async () => {
      $('#pkTable').innerHTML = '<div class="loading-block"><div class="spinner"></div>正在加载商品…</div>';
      const qs = new URLSearchParams({
        keyword: st.keyword, page: String(st.page), pageSize: String(st.pageSize),
      });
      if (st.nodeId) {
        if (st.dim === 'category') qs.set('categoryId', String(st.nodeId));
        if (st.dim === 'supplier') qs.set('supplierId', String(st.nodeId));
        if (st.dim === 'brand') qs.set('brandId', String(st.nodeId));
      }
      try {
        const d = await api(`/api/basedata/products?${qs.toString()}`);
        st.items = d.items || [];
        st.total = Number(d.total || 0);
        renderPickerTable();
      } catch (err) {
        $('#pkTable').innerHTML = `<div class="area-empty" style="padding:24px;text-align:center;color:var(--red)">${esc(err.message)}</div>`;
      }
    };

    const confirmPick = async () => {
      const ids = [...st.checked.keys()];
      if (!ids.length) { toast('请至少选择一个商品', 'error'); return; }
      const btn = $('#pkConfirm');
      btn.disabled = true;
      try {
        const r = await api(`/api/basedata/product-groups/${groupView.selectedId}/products`,
          { method: 'POST', body: JSON.stringify({ productIds: ids }) });
        let msg = `已绑定 ${r.bound} 个商品`;
        if (r.skipped) msg += `，已过滤 ${r.skipped} 个重复绑定的商品`;
        if (r.invalid) msg += `，${r.invalid} 个商品无效`;
        toast(msg);
        close();
        await loadGroups();
        await loadGroupProducts();
      } catch (err) {
        toast(err.message, 'error');
        btn.disabled = false;
      }
    };

    $('#pkDim')?.addEventListener('change', (e) => {
      st.dim = e.target.value;
      st.nodeId = 0;
      st.page = 1;
      st.collapsed.clear();
      renderTree();
      loadPickerProducts();
    });
    $('#pkTreeKw')?.addEventListener('input', renderTree);
    $('#pkKeyword')?.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        st.keyword = e.target.value.trim();
        st.page = 1;
        loadPickerProducts();
      }
    });
    $('#pkSearch')?.addEventListener('click', () => {
      st.keyword = ($('#pkKeyword')?.value || '').trim();
      st.page = 1;
      loadPickerProducts();
    });
    const colBtn = $('#pkColBtn');
    const colPop = $('#pkColPop');
    colBtn?.addEventListener('click', (e) => { e.stopPropagation(); colPop.classList.toggle('open'); });
    colPop?.querySelectorAll('[data-col]').forEach((cb) => cb.addEventListener('change', () => {
      st.cols[cb.dataset.col] = cb.checked;
      renderPickerTable();
    }));
    $('#pkConfirm')?.addEventListener('click', confirmPick);

    mask.addEventListener('keydown', (e) => {
      const rowEl = document.activeElement?.closest?.('tr[data-row]');
      if (e.key === 'Tab') {
        e.preventDefault();
        if (!rowEl) {
          const first = $('#pkTable')?.querySelector('tr[data-row]');
          if (first) first.focus();
        } else {
          const idx = Number(rowEl.dataset.row);
          const next = $('#pkTable')?.querySelector(`tr[data-row="${idx + 1}"]`);
          if (next) next.focus(); else $('#pkKeyword')?.focus();
        }
        return;
      }
      if (!rowEl) return;
      if (e.key === ' ') {
        e.preventDefault();
        togglePick(st.items[Number(rowEl.dataset.row)]);
      } else if (e.key === 'Enter') {
        e.preventDefault();
        confirmPick();
      }
    });

    renderTree();
    await loadPickerProducts();
  }


  /* boot */
  async function boot() {
    if (state.token) {
      try {
        const data = await api('/api/auth/profile');
        setSession(state.token, data.profile, data.home);
        let route = location.pathname;
        if (!route || route === '/') route = data.home;
        state.route = route;
        history.replaceState({}, '', route);
        renderApp();
        return;
      } catch (err) { clearSession(); }
    }
    renderLogin();
  }

  boot();
})();
