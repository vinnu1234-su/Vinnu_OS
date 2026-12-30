import { useState } from 'react';

const platformNavigation = [
  { path: '/platformadmin/platform-admin', icon: 'overview', label: 'Overview' },
  { path: '/platformadmin/employees', icon: 'employees', label: 'Employees' },
  { path: '/platformadmin/roles', icon: 'roles', label: 'Roles' },
  { path: '/platformadmin/permissions', icon: 'permissions', label: 'Permissions' },
  { path: '/platformadmin/revenue', icon: 'revenue', label: 'Revenue' },
  { path: '/platformadmin/profile', icon: 'profile', label: 'Profile' },
  { path: '/platformadmin/settings', icon: 'settings', label: 'Settings' },
];

function NavIcon({ name, className = '' }) {
  const shared = { className, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 1.7, strokeLinecap: 'round', strokeLinejoin: 'round', 'aria-hidden': true };
  const drawings = {
    overview: <><rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/></>,
    employees: <><circle cx="9" cy="8" r="3"/><path d="M3.5 19c.3-3 2.4-5 5.5-5s5.2 2 5.5 5M16 5.5a3 3 0 0 1 0 5.8M17 14c2.2.7 3.4 2.3 3.5 5"/></>,
    roles: <><path d="M12 3.5 20 7.8v8.4l-8 4.3-8-4.3V7.8l8-4.3Z"/><path d="m8.5 12 2.2 2.2 4.8-5"/></>,
    permissions: <><path d="M12 3 19 6v5.5c0 4.5-2.9 7.8-7 9.5-4.1-1.7-7-5-7-9.5V6l7-3Z"/><path d="m9 12 2 2 4-4"/></>,
    revenue: <><path d="M4 19.5h16"/><rect x="5" y="11" width="3.2" height="6.5" rx="1"/><rect x="10.5" y="7" width="3.2" height="10.5" rx="1"/><rect x="16" y="4" width="3.2" height="13.5" rx="1"/></>,
    profile: <><circle cx="12" cy="8" r="3.5"/><path d="M4.5 20c.5-3.8 3.2-6 7.5-6s7 2.2 7.5 6"/></>,
    settings: <><circle cx="12" cy="12" r="3"/><path d="m19.4 13.5 1.1.9-1.6 2.8-1.4-.5a7.8 7.8 0 0 1-1.7 1l-.2 1.5h-3.2l-.3-1.5a7.8 7.8 0 0 1-1.7-1l-1.4.5-1.6-2.8 1.1-.9a7 7 0 0 1 0-2l-1.1-.9 1.6-2.8 1.4.5a7.8 7.8 0 0 1 1.7-1l.3-1.5h3.2l.2 1.5a7.8 7.8 0 0 1 1.7 1l1.4-.5 1.6 2.8-1.1.9a7 7 0 0 1 0 2Z"/></>,
    search: <><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 4.5 4.5"/></>,
    signout: <><path d="M10 4H5.5A1.5 1.5 0 0 0 4 5.5v13A1.5 1.5 0 0 0 5.5 20H10"/><path d="M14 8l4 4-4 4M18 12H9"/></>,
  };
  return <svg {...shared}>{drawings[name]}</svg>;
}

function roleLabel(roles = []) {
  if (roles.includes('PlatformSuperAdmin')) return 'Platform Admin';
  return roles[0] || 'User';
}

export default function AppShell({ profile, currentPath, navigate, onLogout, children }) {
  const [search, setSearch] = useState('');
  const isPlatformAdmin = profile.roles?.some((role) => ['PlatformSuperAdmin', 'Platform Admin', 'Admin'].includes(role));
  const navigation = isPlatformAdmin ? platformNavigation : [{ path: currentPath, icon: 'overview', label: 'My dashboard' }];
  const filteredNavigation = navigation.filter((item) => item.label.toLowerCase().includes(search.toLowerCase()));
  const activeLabel = navigation.find((item) => item.path === currentPath)?.label || roleLabel(profile.roles);
  const initials = (profile.user?.full_name || 'User').split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase();

  return (
    <div className="app-frame">
      <aside className="sidebar">
        <a className="brand-lockup" href={currentPath} onClick={(event) => { event.preventDefault(); navigate(navigation[0].path); }}><span className="brand-mark">v</span><span><strong>vinnu<span>OS</span></strong><small>PLATFORM WORKSPACE</small></span></a>
        <label className="sidebar-search"><NavIcon name="search"/><input aria-label="Search navigation" placeholder="Search menu" value={search} onChange={(event) => setSearch(event.target.value)} /><span className="search-shortcut">/</span></label>
        <div className="workspace-label">MAIN MENU</div>
        <nav className="side-nav" aria-label="Main navigation">
          {filteredNavigation.map((item) => <button key={item.path} className={`nav-item ${currentPath === item.path ? 'active' : ''}`} onClick={() => navigate(item.path)}><NavIcon name={item.icon} className="nav-icon"/>{item.label}{item.label === 'Employees' && <span className="nav-count">TEAM</span>}</button>)}
          {filteredNavigation.length === 0 && <div className="nav-empty">No matching page</div>}
        </nav>
        <div className="sidebar-bottom"><div className="workspace-label settings-label">ACCOUNT</div><div className="sidebar-session"><span className="secure-dot"/><div><b>Secure session</b><small>Role based access</small></div></div>
          <button className="profile-row" onClick={onLogout} title="Sign out"><span className="avatar avatar-small">{initials}</span><span className="profile-meta"><b>{profile.user?.full_name}</b><small>{roleLabel(profile.roles)}</small></span><NavIcon name="signout" className="logout-icon"/></button>
        </div>
      </aside>
      <section className="main-column"><header className="topbar"><div className="breadcrumbs"><span>vinnuOS</span><i>/</i><b>{activeLabel}</b></div><div className="topbar-actions"><span className="system-status"><span/> Platform secure</span><span className="avatar">{initials}</span></div></header><main className="content-area">{children}</main></section>
    </div>
  );
}
