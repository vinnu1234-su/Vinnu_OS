import RoleWorkspace from '../components/RoleWorkspace.jsx';
export default function AdminDashboardPage({ profile }) { return <RoleWorkspace profile={profile} eyebrow="ADMINISTRATION" title="Admin dashboard" description="Manage day-to-day platform operations and keep your workspace organized." modules={['Team operations', 'Role access', 'Activity overview']} />; }
