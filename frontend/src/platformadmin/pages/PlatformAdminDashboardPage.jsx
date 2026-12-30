import { useEffect, useState } from 'react';
import { api } from '../api/client.js';
import PageHeading from '../components/PageHeading.jsx';
import StatCard from '../components/StatCard.jsx';
import StateMessage from '../components/StateMessage.jsx';

export default function PlatformAdminDashboardPage({ profile, token, navigate }) {
  const [data, setData] = useState({ employees: 0, roles: 0, permissions: 0, access: false });
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState('');
  useEffect(() => {
    let alive = true;
    Promise.allSettled([api.employees(token, 0, 100), api.roles(token), api.permissions(token), api.accessCheck(token)])
      .then(([employees, roles, permissions, access]) => {
        if (!alive) return;
        if (employees.status === 'fulfilled') setData((current) => ({ ...current, employees: employees.value.items?.length ?? 0 }));
        if (roles.status === 'fulfilled') setData((current) => ({ ...current, roles: roles.value.length }));
        if (permissions.status === 'fulfilled') setData((current) => ({ ...current, permissions: permissions.value.length }));
        if (access.status === 'fulfilled') setData((current) => ({ ...current, access: access.value.status === 'authorized' }));
        const failed = [employees, roles, permissions, access].find((result) => result.status === 'rejected');
        if (failed) setError(failed.reason.message);
      })
      .finally(() => { if (alive) setBusy(false); });
    return () => { alive = false; };
  }, [token]);

  return (
    <div className="page-stack">
      <PageHeading eyebrow="PLATFORM OVERVIEW" title={`Good morning, ${profile.user?.full_name?.split(' ')[0] || 'there'}`} description="Here’s what’s happening across your platform today." />
      <section className="hero-banner">
        <div className="hero-copy"><div className="hero-kicker"><span /> PLATFORM ADMINISTRATION</div><h2>Your platform,<br /><em>at a glance.</em></h2><p>Manage people, roles, and access from a single secure workspace.</p><button className="hero-button" onClick={() => navigate('/platformadmin/employees')}>Manage employees <span>↗</span></button></div>
        <div className="hero-art" aria-hidden="true"><div className="hero-ring ring-a" /><div className="hero-ring ring-b" /><div className="hero-ring ring-c" /><div className="hero-center">v</div><span className="hero-orbit orbit-a">U</span><span className="hero-orbit orbit-b">R</span><span className="hero-orbit orbit-c">A</span><span className="hero-orbit orbit-d">P</span></div>
        <div className="hero-side-note"><span>01 / 04</span><i /></div>
      </section>
      {error && <StateMessage>{error}</StateMessage>}
      <div className="stats-grid">
        <StatCard label="PLATFORM EMPLOYEES" value={busy ? '—' : data.employees} detail="Accounts with an active platform role" icon="♙" tone="violet" />
        <StatCard label="ACTIVE ROLES" value={busy ? '—' : data.roles} detail="Role definitions available" icon="◈" tone="blue" />
        <StatCard label="PERMISSIONS" value={busy ? '—' : data.permissions} detail="Access rules in your platform" icon="⊞" tone="orange" />
        <StatCard label="ACCESS STATUS" value={busy ? 'Checking' : data.access ? 'Protected' : 'Limited'} detail={data.access ? 'Your role is authorized' : 'Review your assigned permissions'} icon="⌑" tone="green" />
      </div>
      <div className="dashboard-lower">
        <section className="panel activity-panel"><div className="panel-heading"><div><div className="eyebrow">QUICK ACCESS</div><h3>Workspace tools</h3></div><span className="panel-more">↗</span></div><div className="quick-links"><button onClick={() => navigate('/platformadmin/employees')}><span className="quick-icon purple">♙</span><span><b>People & employees</b><small>View and manage platform users</small></span><i>→</i></button><button onClick={() => navigate('/platformadmin/roles')}><span className="quick-icon blue">◈</span><span><b>Roles & access</b><small>Set role permissions and access</small></span><i>→</i></button><button onClick={() => navigate('/platformadmin/permissions')}><span className="quick-icon amber">⊞</span><span><b>Permission catalog</b><small>Review platform access codes</small></span><i>→</i></button></div></section>
        <section className="panel identity-panel"><div className="identity-orb">✳</div><div className="eyebrow">SIGNED IN AS</div><h3>{profile.user?.full_name}</h3><p>{profile.user?.email || profile.user?.phone_number}</p><div className="identity-divider" /><div className="identity-row"><span>Assigned role</span><b>{profile.roles?.join(', ')}</b></div><div className="identity-row"><span>Session</span><b className="session-live"><i /> Active</b></div></section>
      </div>
      <div className="page-footnote"><span>⌑</span> Your session is encrypted and protected with role-based access controls.</div>
    </div>
  );
}
