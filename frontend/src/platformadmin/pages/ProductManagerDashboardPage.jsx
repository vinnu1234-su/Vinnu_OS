import RoleWorkspace from '../components/RoleWorkspace.jsx';
export default function ProductManagerDashboardPage({ profile }) { return <RoleWorkspace profile={profile} eyebrow="PRODUCT OPERATIONS" title="Product manager dashboard" description="Your product workspace for catalog planning and product operations." modules={['Product catalog', 'Planning', 'Product activity']} />; }
