import RoleWorkspace from '../components/RoleWorkspace.jsx';
export default function CustomerDashboardPage({ profile }) { return <RoleWorkspace profile={profile} eyebrow="CUSTOMER SPACE" title="Customer dashboard" description="Your customer account, requests, and updates in one place." modules={['My account', 'My requests', 'Support']} />; }
