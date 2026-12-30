import { useEffect, useState } from 'react';
import { api } from '../api/client.js';
import PageHeading from '../components/PageHeading.jsx';
import StateMessage from '../components/StateMessage.jsx';

const routes = [
  { path: '/platformadmin/employees', title: 'Employees', detail: 'Manage team accounts and assigned roles', code: 'PE', tone: 'lavender' },
  { path: '/platformadmin/roles', title: 'Roles', detail: 'Group permissions by responsibility', code: 'RO', tone: 'violet' },
  { path: '/platformadmin/permissions', title: 'Permissions', detail: 'Review platform access rules', code: 'AC', tone: 'lilac' },
];

function MiniIcon({ children, tone = '' }) { return <span className={`mini-icon ${tone}`}>{children}</span>; }

export default function PlatformAdminDashboardPage({ profile, token, navigate }) {
  const [data, setData] = useState({ employees: 0, roles: 0, permissions: 0, access: false });
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let alive = true;
    Promise.allSettled([api.employees(token, 0, 100), api.roles(token), api.permissions(token), api.accessCheck(token)])
      .then(([employees, roles, permissions, access]) => {
        if (!alive) return;
        setData({
          employees: employees.status === 'fulfilled' ? (employees.value.items?.length ?? 0) : 0,
          roles: roles.status === 'fulfilled' ? roles.value.length : 0,
          permissions: permissions.status === 'fulfilled' ? permissions.value.length : 0,
          access: access.status === 'fulfilled' && access.value.status === 'authorized',
        });
        const failed = [employees, roles, permissions, access].find((result) => result.status === 'rejected');
        if (failed) setError(failed.reason.message);
      })
      .finally(() => { if (alive) setBusy(false); });
    return () => { alive = false; };
  }, [token]);

  const firstName = profile.user?.full_name?.split(' ')[0] || 'there';
  const metrics = [
    { title: 'Platform employees', value: busy ? '—' : data.employees, note: 'People in your workspace', icon: 'PE' },
    { title: 'Active roles', value: busy ? '—' : data.roles, note: 'Role definitions', icon: 'RO' },
    { title: 'Permissions', value: busy ? '—' : data.permissions, note: 'Available access rules', icon: 'AC' },
    { title: 'Access status', value: busy ? 'Checking' : data.access ? 'Protected' : 'Review', note: data.access ? 'Your role is authorized' : 'Check assigned access', icon: 'SE' },
  ];

  return (
    <div className="reference-dashboard">
      <PageHeading eyebrow="PLATFORM ADMINISTRATION" title={`Good morning, ${firstName}`} description="Manage your people, roles, and access from a single workspace." />
      {error && <StateMessage>{error}</StateMessage>}

      <section className="reference-metrics" aria-label="Platform summary">
        {metrics.map((item, index) => <article className="reference-metric" key={item.title}><div className="reference-metric-head"><MiniIcon tone={`metric-tone-${index}`}>{item.icon}</MiniIcon><span>{item.title}</span></div><div className="reference-metric-bottom"><strong>{item.value}</strong><small>{item.note}</small></div></article>)}
      </section>

      <section className="reference-main-grid">
        <article className="reference-panel overview-panel">
          <header className="reference-panel-head"><div><h2>Platform overview</h2><p>Your administration workspace at a glance</p></div><span className="panel-period">CURRENT</span></header>
          <div className="overview-visual">
            <div className="overview-y-labels"><span>ACCESS</span><span>ROLES</span><span>PEOPLE</span><span>TEAM</span></div>
            <div className="overview-chart"><div className="chart-grid-lines"><i /><i /><i /><i /></div><svg viewBox="0 0 620 210" preserveAspectRatio="none" aria-label="Decorative overview illustration"><defs><linearGradient id="overviewFill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#b7a8ed" stopOpacity=".35"/><stop offset="1" stopColor="#b7a8ed" stopOpacity=".02"/></linearGradient></defs><path d="M0 160 C60 152 72 104 128 120 S205 173 260 142 S335 65 384 96 S444 155 492 111 S556 65 620 86 L620 210 L0 210Z" fill="url(#overviewFill)"/><path d="M0 160 C60 152 72 104 128 120 S205 173 260 142 S335 65 384 96 S444 155 492 111 S556 65 620 86" fill="none" stroke="#8873d2" strokeWidth="4" strokeLinecap="round"/><circle cx="335" cy="82" r="7" fill="#8873d2" stroke="#fff" strokeWidth="4"/></svg><div className="overview-x-labels"><span>Employees</span><span>Roles</span><span>Permissions</span><span>Platform</span></div></div>
          </div>
          <div className="overview-foot"><span><i className="legend-dot" />Platform administration</span><small>Live values appear in the summary cards above.</small></div>
        </article>

        <article className="reference-panel quick-panel">
          <header className="reference-panel-head"><div><h2>Quick access</h2><p>Go to a workspace</p></div><span className="quick-count">03</span></header>
          <div className="reference-route-list">{routes.map((route) => <button className="reference-route" key={route.path} onClick={() => navigate(route.path)}><MiniIcon tone={route.tone}>{route.code}</MiniIcon><span className="route-copy"><b>{route.title}</b><small>{route.detail}</small></span><span className="route-chevron">›</span></button>)}</div>
          <button className="all-workspaces" onClick={() => navigate('/platformadmin/employees')}>Open employee management <span>→</span></button>
        </article>
      </section>

      <section className="reference-lower-grid">
        <article className="reference-panel access-panel"><header className="reference-panel-head"><div><h2>Access control</h2><p>Current sign-in and authorization</p></div><MiniIcon tone="metric-tone-3">OK</MiniIcon></header><div className="access-status"><span className="access-status-mark">{data.access ? '✓' : '!'}</span><div><b>{busy ? 'Checking your access' : data.access ? 'Your account is authorized' : 'Review account access'}</b><small>{data.access ? 'Role permissions were verified successfully.' : 'Your account access could not be confirmed.'}</small></div></div><div className="access-details"><span>Signed in as</span><b>{profile.user?.email || profile.user?.phone_number}</b><span>Assigned role</span><b>{profile.roles?.join(', ') || 'User'}</b></div></article>
        <article className="reference-panel identity-panel-new"><div className="identity-topline"><span>ACCOUNT PROFILE</span><span className="identity-live"><i /> ACTIVE</span></div><div className="identity-user"><span className="identity-avatar">{(profile.user?.full_name || 'U').split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase()}</span><div><h2>{profile.user?.full_name || 'Platform user'}</h2><p>{profile.user?.email || profile.user?.phone_number}</p></div></div><div className="identity-quote">Your platform workspace is protected with role based access.</div><button className="identity-action" onClick={() => navigate('/platformadmin/employees')}>Manage team <span>→</span></button></article>
        <article className="reference-panel resource-panel"><div className="resource-art" aria-hidden="true"><span>v</span><i /><i /><i /></div><h2>Platform resources</h2><p>Keep your team and access model organized as your platform grows.</p><button onClick={() => navigate('/platformadmin/roles')}>Review roles <span>→</span></button></article>
      </section>
    </div>
  );
}
