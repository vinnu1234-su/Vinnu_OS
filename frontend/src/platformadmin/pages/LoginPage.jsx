import { useEffect, useState } from 'react';
import { api } from '../api/client.js';
import StateMessage from '../components/StateMessage.jsx';

function PeopleIcon({ className = '' }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="10" cy="8" r="3.2" /><path d="M3.8 19.4c.2-3.2 2.8-5.6 6.2-5.6s6 2.4 6.2 5.6" /><path d="M16.3 5.8a3 3 0 0 1 0 5.8M18 14c1.4.8 2.2 2.1 2.3 4" /></svg>;
}

function MailIcon() {
  return <svg className="field-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><rect x="3.5" y="5" width="17" height="14" rx="2.5" /><path d="m4.5 7 7.5 6 7.5-6" /></svg>;
}

function LockIcon() {
  return <svg className="field-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><rect x="4.5" y="10" width="15" height="11" rx="2.5" /><path d="M8 10V7a4 4 0 1 1 8 0v3M12 14v3" /></svg>;
}

function VisibilityIcon({ hidden }) {
  return <svg className="visibility-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M2.5 12s3.2-6 9.5-6 9.5 6 9.5 6-3.2 6-9.5 6-9.5-6-9.5-6Z" /><circle cx="12" cy="12" r="2.6" />{hidden && <path d="m4 4 16 16" />}</svg>;
}

export default function LoginPage({ onLogin }) {
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [result, setResult] = useState(null);
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [recoveryStep, setRecoveryStep] = useState('login');
  const [resetEmail, setResetEmail] = useState('');
  const [otp, setOtp] = useState('');

  useEffect(() => {
    const savedEmail = sessionStorage.getItem('vinnuos.remembered_email');
    if (savedEmail) { setIdentifier(savedEmail); setRememberMe(true); }
  }, []);

  const submitLogin = async (event) => {
    event.preventDefault();
    setBusy(true); setError('');
    try {
      const response = await api.login(identifier.trim(), password);
      if (rememberMe) sessionStorage.setItem('vinnuos.remembered_email', identifier.trim());
      else sessionStorage.removeItem('vinnuos.remembered_email');
      if (response.must_change_password) setResult(response);
      else onLogin(response);
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  };

  const submitPasswordChange = async (event) => {
    event.preventDefault();
    if (newPassword !== confirmPassword) { setError('The new passwords do not match.'); return; }
    if (newPassword.length < 12) { setError('Use at least 12 characters for your new password.'); return; }
    setBusy(true); setError('');
    try {
      await api.changePassword(result.access_token, password, newPassword);
      onLogin({ ...result, must_change_password: false });
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  };

  const beginRecovery = () => {
    setResetEmail(identifier.includes('@') ? identifier.trim() : '');
    setRecoveryStep('request');
    setError(''); setNotice('');
  };

  const requestResetOtp = async (event) => {
    event.preventDefault(); setBusy(true); setError(''); setNotice('');
    try {
      const response = await api.requestPasswordReset(resetEmail.trim());
      setRecoveryStep('reset');
      setNotice(response.message);
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  };

  const submitResetPassword = async (event) => {
    event.preventDefault();
    if (newPassword !== confirmPassword) { setError('The new passwords do not match.'); return; }
    if (newPassword.length < 12) { setError('Use at least 12 characters for your new password.'); return; }
    setBusy(true); setError(''); setNotice('');
    try {
      const response = await api.resetPassword(resetEmail.trim(), otp.trim(), newPassword);
      setIdentifier(resetEmail.trim()); setPassword(''); setNewPassword(''); setConfirmPassword(''); setOtp('');
      setRecoveryStep('login'); setNotice(response.message);
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  };

  const changingPassword = Boolean(result);
  const recoveringPassword = !changingPassword && recoveryStep !== 'login';
  return (
    <main className="login-page">
      <section className="login-shell">
        <div className="login-art">
          <div className="login-art-grid" />
          <a className="brand-lockup light-brand" href="/login"><span className="brand-mark"><PeopleIcon className="people-icon" /></span><span><strong>vinnu<span>OS</span></strong><small>PLATFORM ADMINISTRATION</small></span></a>
          <div className="login-art-content">
            <h2>Welcome <span>Back!</span></h2>
            <p>Sign in to your account and manage your platform efficiently.</p>
          </div>
          <img className="login-illustration" src="/image.png" alt="Team collaborating around a platform dashboard" />
          <div className="login-art-footer"><span>PLATFORM OPERATIONS</span><span>VINNUOS</span></div>
        </div>
        <svg className="login-divider" viewBox="0 0 70 600" preserveAspectRatio="none" aria-hidden="true">
          <path d="M35 0 C18 90 15 180 24 250 C29 285 45 305 50 340 C57 390 49 480 35 600 L34 600 C43 480 34 390 29 340 C23 305 19 285 22 250 C13 180 16 90 34 0 Z" />
        </svg>
        <section className="login-panel">
        <div className="login-panel-inner">
          <div className="mobile-brand"><span className="brand-mark"><PeopleIcon className="people-icon" /></span><strong>vinnu<span>OS</span></strong></div>
          {changingPassword ? <div className="login-eyebrow"><span /> ACCOUNT SECURITY</div> : <div className="login-user-icon"><PeopleIcon className="people-icon" /></div>}
          <h1>{changingPassword ? 'Secure your account' : recoveryStep === 'request' ? 'Forgot password?' : recoveryStep === 'reset' ? 'Reset your password' : 'Platform Admin Login'}</h1>
          <p className="login-subtitle">{changingPassword ? 'Choose a new password before entering your workspace.' : recoveringPassword ? 'Verify your email with a one-time code.' : 'Access your account securely'}</p>
          {error && <StateMessage>{error}</StateMessage>}
          {notice && <StateMessage kind="info">{notice}</StateMessage>}
          {!changingPassword && recoveryStep === 'login' ? (
            <form className="login-form" onSubmit={submitLogin}>
              <label>Email or phone number<div className="input-wrap"><span className="input-icon"><MailIcon /></span><input autoComplete="username" value={identifier} onChange={(event) => setIdentifier(event.target.value)} placeholder="Email Address or Phone Number" required /></div></label>
              <label>Password<div className="input-wrap"><span className="input-icon"><LockIcon /></span><input type={showPassword ? 'text' : 'password'} autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Password" required /><button type="button" className="password-toggle" onClick={() => setShowPassword((value) => !value)} aria-label={showPassword ? 'Hide password' : 'Show password'}><VisibilityIcon hidden={!showPassword} /></button></div></label>
              <div className="form-options"><label className="remember-option"><input type="checkbox" checked={rememberMe} onChange={(event) => setRememberMe(event.target.checked)} /> Remember me</label><button className="forgot-button" type="button" onClick={beginRecovery}>Forgot password?</button></div>
              <button className="primary-button login-submit" disabled={busy}>{busy ? 'Signing in…' : 'Login'}<span>→</span></button>
              <div className="login-or"><span />or<span /></div>
              <div className="login-support">Need help? Contact <button type="button" onClick={() => setNotice('Contact your Platform Admin for account support.')}>Platform Support</button></div>
            </form>
          ) : changingPassword ? (
            <form className="login-form" onSubmit={submitPasswordChange}>
              <label>New password<div className="input-wrap"><span className="input-icon"><LockIcon /></span><input type="password" autoComplete="new-password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} minLength={12} required /></div></label>
              <label>Confirm new password<div className="input-wrap"><span className="input-icon"><LockIcon /></span><input type="password" autoComplete="new-password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} minLength={12} required /></div></label>
              <p className="password-hint">Use at least 12 characters. Your other active sessions will be closed.</p>
              <button className="primary-button login-submit" disabled={busy}>{busy ? 'Updating…' : 'Update password'}<span>→</span></button>
            </form>
          ) : recoveryStep === 'request' ? (
            <form className="login-form" onSubmit={requestResetOtp}>
              <label>Email address<div className="input-wrap"><span className="input-icon"><MailIcon /></span><input type="email" autoComplete="email" value={resetEmail} onChange={(event) => setResetEmail(event.target.value)} placeholder="Email Address" required /></div></label>
              <button className="primary-button login-submit" disabled={busy}>{busy ? 'Sending code…' : 'Send verification code'}<span>→</span></button>
              <button className="login-back" type="button" onClick={() => { setRecoveryStep('login'); setError(''); setNotice(''); }}>Back to login</button>
            </form>
          ) : (
            <form className="login-form" onSubmit={submitResetPassword}>
              <label>Email address<div className="input-wrap"><span className="input-icon"><MailIcon /></span><input type="email" autoComplete="email" value={resetEmail} onChange={(event) => setResetEmail(event.target.value)} required /></div></label>
              <label>Six-digit email code<div className="input-wrap"><span className="input-icon"><LockIcon /></span><input type="text" inputMode="numeric" autoComplete="one-time-code" value={otp} onChange={(event) => setOtp(event.target.value.replace(/\D/g, '').slice(0, 6))} placeholder="000000" pattern="[0-9]{6}" required /></div></label>
              <label>New password<div className="input-wrap"><span className="input-icon"><LockIcon /></span><input type="password" autoComplete="new-password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} minLength={12} required /></div></label>
              <label>Confirm new password<div className="input-wrap"><span className="input-icon"><LockIcon /></span><input type="password" autoComplete="new-password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} minLength={12} required /></div></label>
              <p className="password-hint">The code is valid for 10 minutes. Password must be at least 12 characters.</p>
              <button className="primary-button login-submit" disabled={busy}>{busy ? 'Resetting password…' : 'Reset password'}<span>→</span></button>
              <button className="login-back" type="button" onClick={() => { setRecoveryStep('request'); setOtp(''); setError(''); setNotice(''); }}>Request another code</button>
            </form>
          )}
          <div className="login-footnote"><span className="lock-symbol">▣</span> Your account is protected by role-based access control.</div>
        </div>
      </section>
      </section>
    </main>
  );
}
