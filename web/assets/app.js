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
  const areaView = { selected: 0, sortKey: 'code', sortDir: 'asc', collapsed: new Set(), areas: [] };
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
    if (path === state.route) return;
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
    renderTopbar();
    const menu = state.menuByRoute.get(path);
    if (!menu) { renderForbidden(); return; }
    state.openGroups.add(menu.group_name);
    renderSidebar();
    if (path === '/dashboard' || path === '/store/dashboard') return renderDashboard(menu);
    if (path === '/platform/dashboard') return renderPlatformDashboard(menu);
    if (path === '/platform/tenant') return renderTenantList(menu);
    if (path === '/platform/tenant/create') return renderTenantCreate(menu);
    if (path === '/store/pos') return renderPos(menu);
    if (path === '/basedata/store/area') return renderAreaPage(menu);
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

  /* 门店区域 */
  const areaHasBtn = (code) => (state.buttonByPage.get('basedata:store:area') || []).some((b) => b.code === code);

  function areaChildren(parentId) {
    return areaView.areas.filter((a) => Number(a.parent_id) === Number(parentId))
      .sort((a, b) => String(a.area_code).localeCompare(String(b.area_code)));
  }

  function areaSubtree(selectedId) {
    if (!selectedId) return areaView.areas.slice();
    const out = [];
    const walk = (id) => {
      const node = areaView.areas.find((a) => a.id === id);
      if (node) out.push(node);
      areaChildren(id).forEach((c) => walk(c.id));
    };
    walk(selectedId);
    return out;
  }

  function areaLabel(area) {
    return `[${esc(area.area_code)}]${esc(area.area_name)}`;
  }

  async function renderAreaPage(menu) {
    const content = document.getElementById('content');
    content.innerHTML = `
      <div class="page">
        <div class="page-head">
          <div><div class="eyebrow">${esc(menu.group_name)}</div><h1>区域划分</h1>
            <p>维护门店所属区域；支持无限多级子区域，区域编码全局唯一，删除前需先清空下级区域。</p></div>
          <div class="head-actions">
            ${areaHasBtn('basedata:store:area:import') ? `<button class="btn btn-secondary" id="areaImport">${icon('archive')}批量导入</button>` : ''}
            ${areaHasBtn('basedata:store:area:add') ? `<button class="btn btn-primary" id="areaAdd">${icon('plus')}新增区域</button>` : ''}
          </div>
        </div>
        <div class="area-layout">
          <aside class="panel area-tree">
            <div class="panel-head"><h3>区域树</h3><span class="sub" id="areaTreeCount">加载中…</span></div>
            <div class="area-tree-body" id="areaTree"><div class="loading-block"><div class="spinner"></div></div></div>
          </aside>
          <section class="panel area-list">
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
    const tree = document.getElementById('areaTree');
    try {
      const data = await api('/api/basedata/areas');
      areaView.areas = data.areas || [];
      if (areaView.selected && !areaView.areas.some((a) => a.id === areaView.selected)) areaView.selected = 0;
      renderAreaTree();
      renderAreaTable();
    } catch (err) {
      if (tree) tree.innerHTML = `<div class="area-empty">${esc(err.message)}</div>`;
      const wrap = document.getElementById('areaTableWrap');
      if (wrap) wrap.innerHTML = `<div class="area-empty">${esc(err.message)}</div>`;
    }
  }

  function renderAreaTree() {
    const tree = document.getElementById('areaTree');
    if (!tree) return;
    const count = document.getElementById('areaTreeCount');
    if (count) count.textContent = `${areaView.areas.length} 个区域`;
    const countOf = (id) => {
      let n = 0;
      const walk = (pid) => { areaChildren(pid).forEach((c) => { n += 1; walk(c.id); }); };
      walk(id);
      return n;
    };
    const node = (a, depth) => {
      const kids = areaChildren(a.id);
      const collapsed = areaView.collapsed.has(a.id);
      return `<div class="area-node">
        <div class="area-node-row ${areaView.selected === a.id ? 'active' : ''}" data-area-id="${a.id}" style="padding-left:${10 + depth * 16}px">
          ${kids.length ? `<button type="button" class="tree-caret ${collapsed ? '' : 'open'}" data-toggle="${a.id}">${icon('chevron')}</button>` : '<span class="tree-caret placeholder"></span>'}
          <span class="tree-label">${areaLabel(a)}</span>
          ${kids.length ? `<span class="tree-count">${countOf(a.id)}</span>` : ''}
        </div>
        ${kids.length && !collapsed ? `<div class="area-node-children">${kids.map((k) => node(k, depth + 1)).join('')}</div>` : ''}
      </div>`;
    };
    tree.innerHTML = `<div class="area-node">
      <div class="area-node-row ${areaView.selected === 0 ? 'active' : ''}" data-area-id="0" style="padding-left:10px">
        <span class="tree-caret placeholder"></span><span class="tree-label">全部区域</span>
        <span class="tree-count">${areaView.areas.length}</span>
      </div>
      <div class="area-node-children">${areaChildren(0).map((k) => node(k, 1)).join('')}</div>
    </div>`;
    tree.onclick = (e) => {
      const caret = e.target.closest('[data-toggle]');
      if (caret) {
        e.stopPropagation();
        const id = Number(caret.dataset.toggle);
        if (areaView.collapsed.has(id)) areaView.collapsed.delete(id);
        else areaView.collapsed.add(id);
        renderAreaTree();
        return;
      }
      const row = e.target.closest('[data-area-id]');
      if (row) {
        areaView.selected = Number(row.dataset.areaId);
        renderAreaTree();
        renderAreaTable();
      }
    };
  }

  function renderAreaTable() {
    const wrap = document.getElementById('areaTableWrap');
    if (!wrap) return;
    const rows = areaSubtree(areaView.selected);
    const key = areaView.sortKey;
    const dir = areaView.sortDir === 'asc' ? 1 : -1;
    rows.sort((a, b) => (key === 'code'
      ? String(a.area_code).localeCompare(String(b.area_code))
      : String(a.area_name).localeCompare(String(b.area_name), 'zh-CN')) * dir);
    const current = areaView.areas.find((a) => a.id === areaView.selected);
    const title = document.getElementById('areaListTitle');
    if (title) title.textContent = current ? `[${current.area_code}]${current.area_name}` : '全部区域';
    const sub = document.getElementById('areaListSub');
    if (sub) sub.textContent = `共 ${rows.length} 条 · 按${key === 'code' ? '区域编码' : '区域名称'}${dir === 1 ? '正序' : '倒序'}`;
    const arrow = (k) => (areaView.sortKey === k ? (areaView.sortDir === 'asc' ? ' ↑' : ' ↓') : '');
    const canEdit = areaHasBtn('basedata:store:area:edit');
    const canDelete = areaHasBtn('basedata:store:area:delete');
    wrap.innerHTML = `<div class="table-wrap"><table class="data area-table">
      <thead><tr><th style="width:64px">序号</th>
        <th class="sortable" data-sort="code">区域编码${arrow('code')}</th>
        <th class="sortable" data-sort="name">区域名称${arrow('name')}</th>
        <th>备注</th>${canEdit || canDelete ? '<th class="t-right">操作</th>' : ''}</tr></thead>
      <tbody>${rows.length ? rows.map((a, i) => `<tr>
        <td class="t-num">${i + 1}</td><td class="t-strong">${esc(a.area_code)}</td>
        <td>${esc(a.area_name)}</td><td>${esc(a.remark || '-')}</td>
        ${canEdit || canDelete ? `<td class="t-right">${canEdit ? `<button class="link-btn" data-edit="${a.id}">编辑</button>` : ''}${canDelete ? `<button class="link-btn danger" data-del="${a.id}">删除</button>` : ''}</td>` : ''}
      </tr>`).join('') : `<tr><td colspan="${canEdit || canDelete ? 5 : 4}"><div class="pos-cart-empty">该区域下暂无数据</div></td></tr>`}</tbody>
    </table></div>`;
    wrap.querySelectorAll('[data-sort]').forEach((th) => th.addEventListener('click', () => {
      const k = th.dataset.sort;
      if (areaView.sortKey === k) areaView.sortDir = areaView.sortDir === 'asc' ? 'desc' : 'asc';
      else { areaView.sortKey = k; areaView.sortDir = 'asc'; }
      renderAreaTable();
    }));
    wrap.querySelectorAll('[data-edit]').forEach((b) => b.addEventListener('click', () => openAreaForm(Number(b.dataset.edit))));
    wrap.querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', () => deleteArea(Number(b.dataset.del))));
  }

  function areaParentOptions(excludeId = 0) {
    const blocked = new Set();
    if (excludeId) {
      const walk = (id) => {
        blocked.add(id);
        areaChildren(id).forEach((c) => walk(c.id));
      };
      walk(excludeId);
    }
    const depthOf = (a) => {
      let d = 0, cur = a;
      while (cur && cur.parent_id && d < 20) {
        cur = areaView.areas.find((x) => x.id === Number(cur.parent_id));
        d += 1;
      }
      return d;
    };
    const opts = ['<option value="0">全部区域（根节点）</option>'];
    areaView.areas.filter((a) => !blocked.has(a.id))
      .slice().sort((a, b) => String(a.area_code).localeCompare(String(b.area_code)))
      .forEach((a) => { opts.push(`<option value="${a.id}">${'　'.repeat(depthOf(a))}${areaLabel(a)}</option>`); });
    return opts.join('');
  }

  function openModal(inner) {
    const mask = document.createElement('div');
    mask.className = 'modal-mask';
    mask.innerHTML = `<div class="modal">${inner}</div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener('click', (e) => { if (e.target === mask) close(); });
    mask.querySelectorAll('[data-close]').forEach((b) => b.addEventListener('click', close));
    return { mask, close };
  }

  function openAreaForm(areaId) {
    const area = areaId ? areaView.areas.find((a) => a.id === areaId) : null;
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>${area ? '编辑区域' : '新增区域'}</h3><button type="button" class="modal-x" data-close>×</button></div>
      <form id="areaForm" autocomplete="off">
        <div class="modal-body">
          <div class="form-error" id="areaFormError"></div>
          <div class="field"><label>上级区域</label><select class="input" name="parentId">${areaParentOptions(area ? area.id : 0)}</select></div>
          <div class="field"><label>区域编码</label><input class="input" name="areaCode" placeholder="如 A01，全局唯一" value="${area ? esc(area.area_code) : ''}" required></div>
          <div class="field"><label>区域名称</label><input class="input" name="areaName" placeholder="如 华东一区" value="${area ? esc(area.area_name) : ''}" required></div>
          <div class="field"><label>备注</label><textarea class="input" name="remark" rows="3" placeholder="选填">${area ? esc(area.remark || '') : ''}</textarea></div>
        </div>
        <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button>
          <button type="submit" class="btn btn-primary">${area ? '保存' : '创建'}</button></div>
      </form>`);
    const form = mask.querySelector('#areaForm');
    const parentSel = form.querySelector('[name="parentId"]');
    parentSel.value = String(area ? area.parent_id : areaView.selected || 0);
    if (![...parentSel.options].some((o) => o.value === parentSel.value)) parentSel.value = '0';
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      const payload = { parentId: Number(fd.get('parentId')), areaCode: fd.get('areaCode'), areaName: fd.get('areaName'), remark: fd.get('remark') };
      const errBox = mask.querySelector('#areaFormError');
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true;
      errBox.classList.remove('show');
      try {
        if (area) await api(`/api/basedata/areas/${area.id}`, { method: 'PUT', body: JSON.stringify(payload) });
        else await api('/api/basedata/areas', { method: 'POST', body: JSON.stringify(payload) });
        close();
        toast(area ? '区域已更新' : '区域已创建');
        await loadAreas();
      } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.add('show');
        btn.disabled = false;
      }
    });
  }

  function openAreaImport() {
    const { mask, close } = openModal(`
      <div class="modal-head"><h3>批量导入区域</h3><button type="button" class="modal-x" data-close>×</button></div>
      <form id="areaImportForm" autocomplete="off">
        <div class="modal-body">
          <div class="form-error" id="areaImportError"></div>
          <div class="field"><label>上级区域</label><select class="input" name="parentId">${areaParentOptions(0)}</select></div>
          <div class="field"><label>导入内容</label>
            <textarea class="input" name="text" rows="7" placeholder="每行一条：区域编码,区域名称,备注&#10;例如：A01,华东一区,负责上海与江苏"></textarea>
            <div class="hint">支持逗号或制表符分隔；编码重复的行会自动跳过。</div></div>
        </div>
        <div class="modal-foot"><button type="button" class="btn btn-secondary" data-close>取消</button>
          <button type="submit" class="btn btn-primary">开始导入</button></div>
      </form>`);
    const form = mask.querySelector('#areaImportForm');
    form.querySelector('[name="parentId"]').value = String(areaView.selected || 0);
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      const errBox = mask.querySelector('#areaImportError');
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true;
      errBox.classList.remove('show');
      try {
        const result = await api('/api/basedata/areas/import', {
          method: 'POST',
          body: JSON.stringify({ parentId: Number(fd.get('parentId')), text: fd.get('text') }),
        });
        close();
        toast(`导入完成：新增 ${result.created} 条，跳过 ${result.skipped} 条`);
        if (result.errors && result.errors.length) toast(`${result.errors.length} 行存在异常：${result.errors[0]}`, 'error');
        await loadAreas();
      } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.add('show');
        btn.disabled = false;
      }
    });
  }

  async function deleteArea(id) {
    const area = areaView.areas.find((a) => a.id === id);
    if (!area) return;
    if (!window.confirm(`确认删除区域「[${area.area_code}]${area.area_name}」？存在下级区域时无法删除。`)) return;
    try {
      await api(`/api/basedata/areas/${id}`, { method: 'DELETE' });
      toast('区域已删除');
      if (areaView.selected === id) areaView.selected = 0;
      await loadAreas();
    } catch (err) {
      toast(err.message, 'error');
    }
  }

  /* placeholder */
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
