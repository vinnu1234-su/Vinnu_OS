import RoleWorkspace from '../components/RoleWorkspace.jsx';
export default function UserDashboardPage({ profile }) { return <RoleWorkspace profile={profile} eyebrow="YOUR ACCOUNT" title="User dashboard" description="A clear view of your VinnuOS account and assigned workspace." modules={['Account profile', 'Notifications', 'Recent activity']} />; }
