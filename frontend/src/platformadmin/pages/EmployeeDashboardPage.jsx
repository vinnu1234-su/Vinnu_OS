import RoleWorkspace from '../components/RoleWorkspace.jsx';
export default function EmployeeDashboardPage({ profile }) { return <RoleWorkspace profile={profile} eyebrow="TEAM MEMBER" title="Employee dashboard" description="Your work profile and team resources for the day ahead." modules={['My work', 'Team updates', 'Resources']} />; }
