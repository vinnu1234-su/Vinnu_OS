import { useCallback, useEffect, useState } from 'react';
import { api } from '../api/client.js';
import PageHeading from '../components/PageHeading.jsx';
import StateMessage from '../components/StateMessage.jsx';

const blankForm = { full_name: '', email: '', phone_number: '', initial_password: '', role_names: [] };

export default function EmployeesPage({ token }) {
  const [employees, setEmployees] = useState([]);
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [editing, setEditing] = useState(null);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState(blankForm);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const [employeeResult, roleResult] = await Promise.all([api.employees(token, 0, 100), api.roles(token)]);
      setEmployees(employeeResult.items || []);
      setRoles(roleResult);
    } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }, [token]);
  useEffect(() => { load(); }, [load]);

  const openCreate = () => { setEditing(null); setForm({ ...blankForm, role_names: roles[0] ? [roles[0].role_name] : [] }); setCreating(true); setError(''); };
  const openEdit = (employee) => {
    setCreating(false); setEditing(employee); setError('');
    setForm({ full_name: employee.full_name, email: employee.email || '', phone_number: employee.phone_number || '', role_names: employee.role_names || [], is_active: employee.is_active });
  };
  const closeModal = () => { setCreating(false); setEditing(null); setError(''); };
  const updateField = (event) => setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  const changeRoles = (event) => setForm((current) => ({ ...current, role_names: Array.from(event.target.selectedOptions, (option) => option.value) }));

  const submit = async (event) => {
    event.preventDefault(); setSaving(true); setError(''); setNotice('');
    try {
      if (creating) {
        await api.createEmployee(token, { ...form, email: form.email || null, phone_number: form.phone_number || null });
        setNotice('Employee created successfully. They will be asked to change their temporary password at first sign-in.');
      } else {
        await api.updateEmployee(token, editing.user_id, { full_name: form.full_name, email: form.email || null, phone_number: form.phone_number || null, is_active: form.is_active });
        await api.replaceEmployeeRoles(token, editing.user_id, form.role_names);
        setNotice('Employee details and role access updated.');
      }
      closeModal(); await load();
    } catch (requestError) { setError(requestError.message); }
    finally { setSaving(false); }
  };

  return (
    <div className="page-stack">
      <PageHeading eyebrow="PEOPLE & ACCESS" title="Employees" description="Create platform accounts, update details, and assign role access." action={<button className="primary-button" onClick={openCreate}><span>＋</span> Add employee</button>} />
      {notice && <StateMessage kind="success" onClose={() => setNotice('')}>{notice}</StateMessage>}
      {error && !editing && !creating && <StateMessage>{error}</StateMessage>}
      <section className="panel table-panel">
        <div className="table-toolbar"><div><h3>Platform team</h3><p>{employees.length} account{employees.length === 1 ? '' : 's'} shown</p></div><button className="refresh-button" onClick={load}>↻ <span>Refresh</span></button></div>
        {loading ? <div className="empty-state"><span className="loader" />Loading employees…</div> : employees.length === 0 ? <div className="empty-state"><span className="empty-icon">♙</span><b>No employees found</b><span>Create your first platform employee to get started.</span></div> : (
          <div className="table-scroll"><table><thead><tr><th>EMPLOYEE</th><th>CONTACT</th><th>ROLE ACCESS</th><th>STATUS</th><th>LAST SIGN IN</th><th /></tr></thead><tbody>
            {employees.map((employee, index) => <tr key={employee.user_id}>
              <td><div className="table-person"><span className={`avatar table-avatar avatar-tone-${index % 4}`}>{employee.full_name.split(/\s+/).map((part) => part[0]).slice(0, 2).join('').toUpperCase()}</span><span><b>{employee.full_name}</b><small>Added {new Date(employee.created_at_utc).toLocaleDateString()}</small></span></div></td>
              <td><div className="contact-cell">{employee.email && <span>{employee.email}</span>}{employee.phone_number && <small>{employee.phone_number}</small>}</div></td>
              <td><div className="tag-list">{employee.role_names?.length ? employee.role_names.slice(0, 2).map((role) => <span className="role-tag" key={role}>{role}</span>) : <span className="muted">No roles</span>}{employee.role_names?.length > 2 && <span className="role-tag">+{employee.role_names.length - 2}</span>}</div></td>
              <td><span className={`status-pill ${employee.is_active ? 'active' : 'inactive'}`}><i />{employee.is_active ? 'Active' : 'Inactive'}</span></td>
              <td className="muted">{employee.last_login_at_utc ? new Date(employee.last_login_at_utc).toLocaleDateString() : 'Never'}</td>
              <td><button className="row-action" onClick={() => openEdit(employee)} aria-label={`Edit ${employee.full_name}`}>•••</button></td>
            </tr>)}
          </tbody></table></div>
        )}
      </section>
      {(creating || editing) && <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) closeModal(); }}><section className="modal-card" role="dialog" aria-modal="true" aria-labelledby="employee-modal-title">
        <div className="modal-heading"><div><div className="eyebrow">PEOPLE & ACCESS</div><h2 id="employee-modal-title">{creating ? 'Add employee' : 'Edit employee'}</h2></div><button className="modal-close" onClick={closeModal}>×</button></div>
        <p className="modal-description">{creating ? 'Create an account and choose the roles this employee needs.' : 'Update account details and assigned roles.'}</p>
        {error && <StateMessage>{error}</StateMessage>}
        <form className="modal-form" onSubmit={submit}>
          <label>Full name<input name="full_name" value={form.full_name} onChange={updateField} required maxLength={150} /></label>
          <div className="form-two"><label>Email<input name="email" type="email" value={form.email} onChange={updateField} /></label><label>Phone number<input name="phone_number" type="tel" value={form.phone_number} onChange={updateField} /></label></div>
          {creating && <label>Temporary password<input name="initial_password" type="password" value={form.initial_password} onChange={updateField} minLength={12} required /><small className="field-hint">At least 12 characters. The employee must change it at first login.</small></label>}
          <label>Assigned roles<select multiple value={form.role_names} onChange={changeRoles} required size={Math.min(roles.length, 5) || 3}>{roles.filter((role) => role.is_active).map((role) => <option key={role.role_id} value={role.role_name}>{role.role_name}</option>)}</select><small className="field-hint">Hold Ctrl to select multiple roles.</small></label>
          {!creating && <label className="checkbox-row"><input type="checkbox" checked={form.is_active} onChange={(event) => setForm((current) => ({ ...current, is_active: event.target.checked }))} /> Account is active</label>}
          <div className="modal-actions"><button type="button" className="secondary-button" onClick={closeModal}>Cancel</button><button className="primary-button" disabled={saving || form.role_names.length === 0}>{saving ? 'Saving…' : creating ? 'Create employee' : 'Save changes'}</button></div>
        </form>
      </section></div>}
    </div>
  );
}
