import RoleWorkspace from '../components/RoleWorkspace.jsx';
export default function RevenueEmployeeDashboardPage({ profile }) { return <RoleWorkspace profile={profile} eyebrow="REVENUE OPERATIONS" title="Revenue dashboard" description="Review revenue reporting and the latest business performance." modules={['Revenue overview', 'Reports', 'Trends']} />; }
