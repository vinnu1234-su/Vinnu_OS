import PageHeading from '../components/PageHeading.jsx';

export default function ProfilePage({ profile }) {
  const user = profile.user || {};
  const initials = (user.full_name || 'U').split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase();
  return <div className="page-stack profile-page"><PageHeading eyebrow="ACCOUNT" title="Profile" description="Your platform account information and assigned access." /><section className="profile-overview-card"><div className="profile-overview-head"><span className="profile-large-avatar">{initials}</span><div><h2>{user.full_name || 'Platform user'}</h2><p>{user.email || user.phone_number || 'No contact details available'}</p></div></div><div className="profile-detail-grid"><article><span>EMAIL ADDRESS</span><b>{user.email || 'Not provided'}</b></article><article><span>PHONE NUMBER</span><b>{user.phone_number || 'Not provided'}</b></article><article><span>ACCOUNT STATUS</span><b className="profile-active-status"><i /> Active</b></article><article><span>ASSIGNED ROLES</span><b>{profile.roles?.join(', ') || 'User'}</b></article></div></section></div>;
}
