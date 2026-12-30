import { useCallback, useEffect, useState } from 'react';
import { api } from '../api/client.js';
import PageHeading from '../components/PageHeading.jsx';
import StateMessage from '../components/StateMessage.jsx';

export default function RolesPage({ token }) {
  const [roles, setRoles] = useState([]);
  const [permissions, setPermissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [modal, setModal] = useState(null);
  const [form, setForm] = useState({ role_name: '', description: '', permission_codes: [] });
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const [roleResult, permissionResult] = await Promise.all([api.roles(token), api.permissions(token)]);
      setRoles(roleResult); setPermissions(permissionResult.filter((item) => item.is_active));
    } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }, [token]);
  useEffect(() => { load(); }, [load]);

  const openCreate = () => { setForm({ role_name: '', description: '', permission_codes: [] }); setModal({ kind: 'create' }); setError(''); };
  const openEdit = (role) => { setForm({ role_name: role.role_name, description: role.description || '', permission_codes: role.permission_codes || [] }); setModal({ kind: 'edit', role }); setError(''); };
  const closeModal = () => { setModal(null); setError(''); };
  const changePermission = (code) => setForm((current) => ({ ...current, permission_codes: current.permission_codes.includes(code) ? current.permission_codes.filter((item) => item !== code) : [...current.permission_codes, code] }));

  const submit = async (event) => {
    event.preventDefault(); setSaving(true); setError(''); setNotice('');
    try {
      if (modal.kind === 'create') {
        await api.createRole(token, form);
        setNotice('Role created. You can assign it to employees from the Employees page.');
      } else {
        await api.replaceRolePermissions(token, modal.role.role_id, form.permission_codes);
        setNotice(`Permissions updated for ${modal.role.role_name}.`);
      }
      closeModal(); await load();
    } catch (requestError) { setError(requestError.message); }
    finally { setSaving(false); }
  };

  const changeRoleStatus = async (role) => {
    const nextActive = !role.is_active;
    if (!nextActive && !window.confirm(`Soft-delete “${role.role_name}”? It will be retained for 30 days and can be restored before purge.`)) return;
    setError(''); setNotice('');
    try {
      await api.setRoleStatus(token, role.role_id, nextActive);
      setNotice(nextActive ? `${role.role_name} restored.` : `${role.role_name} soft-deleted. It is eligible for permanent removal after 30 days.`);
      await load();
    } catch (requestError) { setError(requestError.message); }
  };

  return (
    <div className="page-stack">
      <PageHeading eyebrow="ACCESS CONTROL" title="Roles" description="Group permissions into roles and control what each team can access." action={<button className="primary-button" onClick={openCreate}><span>＋</span> Create role</button>} />
      {notice && <StateMessage kind="success" onClose={() => setNotice('')}>{notice}</StateMessage>}
      {error && !modal && <StateMessage>{error}</StateMessage>}
      <section className="role-grid">
        {loading ? <div className="panel empty-state"><span className="loader" />Loading roles…</div> : roles.map((role, index) => <article className="role-card" key={role.role_id}>
          <div className="role-card-top"><span className={`role-card-icon role-tone-${index % 4}`}>◈</span><span className={`status-pill ${role.is_active ? 'active' : 'inactive'}`}><i />{role.is_active ? 'Active' : 'Inactive'}</span></div>
          <h3>{role.role_name}</h3><p>{role.description || 'No description provided.'}</p>
          <div className="role-card-meta"><span>{role.permission_codes.length} permissions</span>{role.is_system_role && <span className="system-role-tag">SYSTEM ROLE</span>}</div>
          <div className="role-card-permissions">{role.permission_codes.slice(0, 4).map((code) => <span key={code}>{code}</span>)}{role.permission_codes.length > 4 && <span>+{role.permission_codes.length - 4} more</span>}{role.permission_codes.length === 0 && <span className="muted">No permissions assigned</span>}</div>
          {role.deleted_at_utc && <div className="role-deleted-note">Soft-deleted {new Date(role.deleted_at_utc).toLocaleDateString()}. Purge eligible after 30 days.</div>}
          <div className="role-actions"><button className="role-edit-button" disabled={role.is_system_role || !role.is_active} onClick={() => openEdit(role)}>{role.is_system_role ? 'System role protected' : 'Manage permissions'} <span>→</span></button>{!role.is_system_role && <button className={`role-status-action ${role.is_active ? 'remove' : 'restore'}`} onClick={() => changeRoleStatus(role)}>{role.is_active ? 'Soft delete' : 'Restore'}</button>}</div>
        </article>)}
      </section>
      {modal && <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) closeModal(); }}><section className="modal-card role-modal" role="dialog" aria-modal="true">
        <div className="modal-heading"><div><div className="eyebrow">ACCESS CONTROL</div><h2>{modal.kind === 'create' ? 'Create a role' : `Permissions · ${modal.role.role_name}`}</h2></div><button className="modal-close" onClick={closeModal}>×</button></div>
        <p className="modal-description">{modal.kind === 'create' ? 'Give the role a clear name and select its initial access.' : 'Choose the permission codes available to this role.'}</p>
        {error && <StateMessage>{error}</StateMessage>}
        <form className="modal-form" onSubmit={submit}>
          {modal.kind === 'create' && <><label>Role name<input value={form.role_name} onChange={(event) => setForm((current) => ({ ...current, role_name: event.target.value }))} minLength={2} maxLength={100} required /></label><label>Description<input value={form.description} onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))} maxLength={500} /></label></>}
          <div className="permission-picker-label">PERMISSIONS <span>{form.permission_codes.length} selected</span></div>
          <div className="permission-picker">{permissions.map((permission) => <label key={permission.permission_id} className="permission-option"><input type="checkbox" checked={form.permission_codes.includes(permission.permission_code)} onChange={() => changePermission(permission.permission_code)} /><span><b>{permission.permission_code}</b><small>{permission.description || 'No description'}</small></span></label>)}{permissions.length === 0 && <div className="empty-state">No active permissions are available.</div>}</div>
          <div className="modal-actions"><button type="button" className="secondary-button" onClick={closeModal}>Cancel</button><button className="primary-button" disabled={saving}>{saving ? 'Saving…' : modal.kind === 'create' ? 'Create role' : 'Save permissions'}</button></div>
        </form>
      </section></div>}
    </div>
  );
}
