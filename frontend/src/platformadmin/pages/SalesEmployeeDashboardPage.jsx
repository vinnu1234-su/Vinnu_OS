import RoleWorkspace from '../components/RoleWorkspace.jsx';
export default function SalesEmployeeDashboardPage({ profile }) { return <RoleWorkspace profile={profile} eyebrow="SALES OPERATIONS" title="Sales dashboard" description="Your sales workspace for pipeline activity and performance." modules={['Pipeline', 'Accounts', 'Performance']} />; }
