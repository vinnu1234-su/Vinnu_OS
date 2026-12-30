import RoleWorkspace from '../components/RoleWorkspace.jsx';
export default function RetailerDashboardPage({ profile }) { return <RoleWorkspace profile={profile} eyebrow="RETAIL PARTNER" title="Retailer dashboard" description="Your retailer workspace for storefront operations and account activity." modules={['Store overview', 'Products', 'Orders']} />; }
