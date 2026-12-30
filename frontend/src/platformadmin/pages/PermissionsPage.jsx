import { useCallback, useEffect, useState } from 'react';
import { api } from '../api/client.js';
import PageHeading from '../components/PageHeading.jsx';
import StateMessage from '../components/StateMessage.jsx';

export default function PermissionsPage({ token }) {
  const [permissions, setPermissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [form, setForm] = useState({ permission_code: '', description: '' });
  const [saving, setSaving] = useState(false);
  const load = useCallback(async () => {
    setLoading(true); setError('');
    try { setPermissions(await api.permissions(token)); }
    catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }, [token]);
  useEffect(() => { load(); }, [load]);
  const submit = async (event) => {
    event.preventDefault(); setSaving(true); setError(''); setNotice('');
    try {
      await api.createPermission(token, form);
      setForm({ permission_code: '', description: '' });
      setNotice('Permission added to the catalog. Assign it to a role from the Roles page.');
      await load();
    } catch (requestError) { setError(requestError.message); }
    finally { setSaving(false); }
  };
  return (
    <div className="page-stack">
      <PageHeading eyebrow="ACCESS CONTROL" title="Permissions" description="Permission codes define the actions available to each role." />
      {notice && <StateMessage kind="success" onClose={() => setNotice('')}>{notice}</StateMessage>}
      {error && <StateMessage>{error}</StateMessage>}
      <div className="permissions-layout">
        <section className="panel permission-form-panel"><div className="eyebrow">NEW ACCESS RULE</div><h3>Add a permission</h3><p>Use a consistent domain.action format, such as <code>platform.users.read</code>.</p>
          <form className="permission-create-form" onSubmit={submit}><label>Permission code<input value={form.permission_code} onChange={(event) => setForm((current) => ({ ...current, permission_code: event.target.value }))} placeholder="platform.reports.read" minLength={3} maxLength={150} required /></label><label>Description<input value={form.description} onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))} placeholder="Describe the access this allows" maxLength={500} /></label><button className="primary-button" disabled={saving}>{saving ? 'Adding…' : 'Add permission'} <span>→</span></button></form>
        </section>
        <section className="panel permission-list-panel"><div className="table-toolbar"><div><h3>Permission catalog</h3><p>{permissions.length} access rules</p></div><button className="refresh-button" onClick={load}>↻ <span>Refresh</span></button></div>
          {loading ? <div className="empty-state"><span className="loader" />Loading permissions…</div> : <div className="permission-list">{permissions.map((permission) => <article className="permission-row" key={permission.permission_id}><span className="permission-symbol">⊞</span><span className="permission-details"><b>{permission.permission_code}</b><small>{permission.description || 'No description provided.'}</small></span><span className={`status-pill ${permission.is_active ? 'active' : 'inactive'}`}><i />{permission.is_active ? 'Active' : 'Inactive'}</span></article>)}</div>}
        </section>
      </div>
    </div>
  );
}
