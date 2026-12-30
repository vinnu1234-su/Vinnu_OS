import RoleWorkspace from '../components/RoleWorkspace.jsx';
export default function ManagerDashboardPage({ profile }) { return <RoleWorkspace profile={profile} eyebrow="MANAGEMENT" title="Manager dashboard" description="A focused overview for managing your team's work and results." modules={['Team overview', 'Reports', 'Approvals']} />; }
