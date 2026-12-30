import PageHeading from './PageHeading.jsx';

export default function RoleWorkspace({ profile, title, eyebrow, description, modules }) {
  return (
    <div className="page-stack">
      <PageHeading eyebrow={eyebrow} title={title} description={description} />
      <section className="welcome-banner">
        <div><span className="welcome-label">YOUR VINNUOS WORKSPACE</span><h2>Good to see you, {profile.user?.full_name?.split(' ')[0]}.</h2><p>Your account is signed in and ready. Your dashboard modules will appear here as the related service APIs are added.</p></div>
        <div className="welcome-symbol">✳</div>
      </section>
      <div className="workspace-grid">
        {modules.map((module, index) => <article className="workspace-card" key={module}><span className="workspace-card-icon">{['◫', '◇', '↗'][index % 3]}</span><h3>{module}</h3><p>Workspace access is based on your assigned role.</p><span className="module-status"><i /> Ready for service integration</span></article>)}
      </div>
      <div className="role-note"><span>i</span><p>Role-specific pages are available. Data management APIs for this workspace will be connected as those backend services are implemented.</p></div>
    </div>
  );
}
