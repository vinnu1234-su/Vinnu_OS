const platformNavigation = [
  { path: '/platformadmin/platform-admin', icon: '⌂', label: 'Overview' },
  { path: '/platformadmin/employees', icon: '♙', label: 'Employees' },
  { path: '/platformadmin/roles', icon: '◈', label: 'Roles' },
  { path: '/platformadmin/permissions', icon: '⊞', label: 'Permissions' },
];

function roleLabel(roles = []) {
  if (roles.includes('PlatformSuperAdmin')) return 'Platform Admin';
  return roles[0] || 'User';
}

export default function AppShell({ profile, currentPath, navigate, onLogout, children }) {
  const isPlatformAdmin = profile.roles?.some((role) => ['PlatformSuperAdmin', 'Platform Admin', 'Admin'].includes(role));
  const navigation = isPlatformAdmin ? platformNavigation : [
    { path: currentPath, icon: '⌂', label: 'My dashboard' },
  ];
  const initials = (profile.user?.full_name || 'User').split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase();
  return (
    <div className="app-frame">
      <aside className="sidebar">
        <a className="brand-lockup" href={currentPath} onClick={(event) => { event.preventDefault(); navigate(navigation[0].path); }}>
          <span className="brand-mark">v</span><span><strong>vinnu<span>OS</span></strong><small>CONTROL CENTER</small></span>
        </a>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="side-nav" aria-label="Main navigation">
          {navigation.map((item) => (
            <button key={item.path} className={`nav-item ${currentPath === item.path ? 'active' : ''}`} onClick={() => navigate(item.path)}>
              <span className="nav-icon">{item.icon}</span>{item.label}
              {item.label === 'Employees' && <span className="nav-count">LIVE</span>}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="secure-note"><span className="secure-dot" /><div><b>Secure session</b><small>JWT protected</small></div></div>
          <button className="profile-row" onClick={onLogout} title="Sign out">
            <span className="avatar avatar-small">{initials}</span>
            <span className="profile-meta"><b>{profile.user?.full_name}</b><small>{roleLabel(profile.roles)}</small></span>
            <span className="logout-icon">↗</span>
          </button>
        </div>
      </aside>
      <section className="main-column">
        <header className="topbar">
          <div className="breadcrumbs"><span>VinnuOS</span><i>/</i><b>{roleLabel(profile.roles)}</b></div>
          <div className="topbar-actions"><span className="system-status"><span /> All systems operational</span><span className="avatar">{initials}</span></div>
        </header>
        <main className="content-area">{children}</main>
      </section>
    </div>
  );
}
