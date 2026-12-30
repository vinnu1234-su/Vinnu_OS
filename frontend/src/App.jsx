import { useEffect, useMemo, useState } from 'react';
import { api } from './platformadmin/api/client.js';
import AppShell from './platformadmin/components/AppShell.jsx';
import LoginPage from './platformadmin/pages/LoginPage.jsx';
import ForgotPasswordPage from './platformadmin/pages/ForgotPasswordPage.jsx';
import PlatformAdminDashboardPage from './platformadmin/pages/PlatformAdminDashboardPage.jsx';
import EmployeesPage from './platformadmin/pages/EmployeesPage.jsx';
import RolesPage from './platformadmin/pages/RolesPage.jsx';
import PermissionsPage from './platformadmin/pages/PermissionsPage.jsx';
import AdminDashboardPage from './platformadmin/pages/AdminDashboardPage.jsx';
import RetailerDashboardPage from './platformadmin/pages/RetailerDashboardPage.jsx';
import UserDashboardPage from './platformadmin/pages/UserDashboardPage.jsx';
import CustomerDashboardPage from './platformadmin/pages/CustomerDashboardPage.jsx';
import EmployeeDashboardPage from './platformadmin/pages/EmployeeDashboardPage.jsx';
import SalesEmployeeDashboardPage from './platformadmin/pages/SalesEmployeeDashboardPage.jsx';
import RevenueEmployeeDashboardPage from './platformadmin/pages/RevenueEmployeeDashboardPage.jsx';
import ProductManagerDashboardPage from './platformadmin/pages/ProductManagerDashboardPage.jsx';
import ManagerDashboardPage from './platformadmin/pages/ManagerDashboardPage.jsx';
import RevenuePage from './platformadmin/pages/RevenuePage.jsx';
import ProfilePage from './platformadmin/pages/ProfilePage.jsx';
import SettingsPage from './platformadmin/pages/SettingsPage.jsx';

const TOKEN_KEY = 'vinnuos.platform_admin.access_token';

function roleDashboard(roles = []) {
  const normalized = roles.map((role) => role.toLowerCase().replace(/[\s_-]/g, ''));
  if (normalized.includes('platformsuperadmin') || normalized.includes('platformadmin')) return 'platform-admin';
  if (normalized.includes('admin')) return 'admin';
  if (normalized.includes('revenueemployee')) return 'revenue-employee';
  if (normalized.includes('salesemployee')) return 'sales-employee';
  if (normalized.includes('productmanager')) return 'product-manager';
  if (normalized.includes('retailer')) return 'retailer';
  if (normalized.includes('manager')) return 'manager';
  if (normalized.includes('employee')) return 'employee';
  if (normalized.includes('customer')) return 'customer';
  if (normalized.includes('user')) return 'user';
  return 'user';
}

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY));
  const [profile, setProfile] = useState(null);
  const [authLoading, setAuthLoading] = useState(Boolean(localStorage.getItem(TOKEN_KEY)));
  const [path, setPath] = useState(window.location.pathname);
  const dashboard = useMemo(() => roleDashboard(profile?.roles), [profile]);

  const navigate = (nextPath, replace = false) => {
    if (replace) window.history.replaceState({}, '', nextPath);
    else window.history.pushState({}, '', nextPath);
    setPath(nextPath);
  };

  useEffect(() => {
    const onPopState = () => setPath(window.location.pathname);
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  useEffect(() => {
    if (!token || !profile) return;
    const selectedRole = roleDashboard(profile.roles);
    const basePaths = ['/platformadmin/platform-admin', '/platformadmin/admin', '/platformadmin/retailer', '/platformadmin/user', '/platformadmin/customer', '/platformadmin/employee', '/platformadmin/sales-employee', '/platformadmin/revenue-employee', '/platformadmin/product-manager', '/platformadmin/manager'];
    const adminPaths = [...basePaths, '/platformadmin/employees', '/platformadmin/roles', '/platformadmin/permissions', '/platformadmin/revenue', '/platformadmin/profile', '/platformadmin/settings'];
    const canManage = ['platform-admin', 'admin'].includes(selectedRole);
    const validPaths = canManage ? adminPaths : [`/platformadmin/${selectedRole}`];
    const destination = validPaths.includes(path) ? path : `/platformadmin/${selectedRole}`;
    if (destination !== path) {
      window.history.replaceState({}, '', destination);
      setPath(destination);
    }
  }, [token, profile, path]);

  useEffect(() => {
    if (!token) {
      setProfile(null);
      setAuthLoading(false);
      return;
    }
    let alive = true;
    api.me(token)
      .then((data) => { if (alive) setProfile(data); })
      .catch(() => {
        if (!alive) return;
        localStorage.removeItem(TOKEN_KEY);
        setToken(null);
        setProfile(null);
      })
      .finally(() => { if (alive) setAuthLoading(false); });
    return () => { alive = false; };
  }, [token]);

  const onLogin = (result) => {
    localStorage.setItem(TOKEN_KEY, result.access_token);
    setToken(result.access_token);
    setProfile({
      user: result.user,
      roles: result.roles,
      permissions: result.permissions,
      must_change_password: result.must_change_password,
    });
    navigate(`/platformadmin/${roleDashboard(result.roles)}`);
  };

  const onLogout = async () => {
    try { await api.logout(token); } catch { /* Clear local session even if the API is unavailable. */ }
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setProfile(null);
    navigate('/login', true);
  };

  if (!token && path === '/forgot-password') {
    return <ForgotPasswordPage onBack={() => navigate('/login', true)} />;
  }
  if (!token || path === '/login') return <LoginPage onLogin={onLogin} onForgotPassword={() => navigate('/forgot-password')} />;
  if (authLoading || !profile) {
    return <main className="loading-screen"><span className="loader" />Checking your session…</main>;
  }

  const pageMap = {
    '/platformadmin/platform-admin': <PlatformAdminDashboardPage profile={profile} token={token} navigate={navigate} />,
    '/platformadmin/admin': <AdminDashboardPage profile={profile} />,
    '/platformadmin/retailer': <RetailerDashboardPage profile={profile} />,
    '/platformadmin/user': <UserDashboardPage profile={profile} />,
    '/platformadmin/customer': <CustomerDashboardPage profile={profile} />,
    '/platformadmin/employee': <EmployeeDashboardPage profile={profile} />,
    '/platformadmin/sales-employee': <SalesEmployeeDashboardPage profile={profile} />,
    '/platformadmin/revenue-employee': <RevenueEmployeeDashboardPage profile={profile} />,
    '/platformadmin/product-manager': <ProductManagerDashboardPage profile={profile} />,
    '/platformadmin/manager': <ManagerDashboardPage profile={profile} />,
    '/platformadmin/employees': <EmployeesPage token={token} />,
    '/platformadmin/roles': <RolesPage token={token} />,
    '/platformadmin/permissions': <PermissionsPage token={token} />,
    '/platformadmin/revenue': <RevenuePage />,
    '/platformadmin/profile': <ProfilePage profile={profile} />,
    '/platformadmin/settings': <SettingsPage profile={profile} />,
  };
  const rolePath = `/platformadmin/${dashboard}`;
  const canManage = ['platform-admin', 'admin'].includes(dashboard);
  const allowedPaths = canManage ? Object.keys(pageMap) : [rolePath];
  const selectedPath = allowedPaths.includes(path) ? path : rolePath;

  return (
    <AppShell profile={profile} currentPath={selectedPath} navigate={navigate} onLogout={onLogout}>
      {pageMap[selectedPath] || pageMap[rolePath]}
    </AppShell>
  );
}
