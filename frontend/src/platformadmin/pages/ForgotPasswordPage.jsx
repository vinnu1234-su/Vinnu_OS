import { useState } from 'react';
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

export default function ForgotPasswordPage({ onBack }) {
  const [step, setStep] = useState('request');
  const [email, setEmail] = useState('');
  const [otp, setOtp] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const requestOtp = async (event) => {
    event.preventDefault();
    setBusy(true); setError(''); setNotice('');
    try {
      const response = await api.requestPasswordReset(email.trim());
      setStep('reset');
      setNotice(response.message || 'If the account exists, a verification code has been sent to its email address.');
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  };

  const resetPassword = async (event) => {
    event.preventDefault();
    if (password !== confirmPassword) { setError('The new passwords do not match.'); return; }
    if (password.length < 12) { setError('Use at least 12 characters for your new password.'); return; }
    setBusy(true); setError(''); setNotice('');
    try {
      const response = await api.resetPassword(email.trim(), otp, password);
      setStep('complete');
      setNotice(response.message || 'Your password has been reset. You can now sign in.');
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  };

  return (
    <main className="login-page">
      <section className="login-shell">
        <div className="login-art">
          <div className="login-art-grid" />
          <a className="brand-lockup light-brand" href="/login"><span className="brand-mark"><PeopleIcon className="people-icon" /></span><span><strong>vinnu<span>OS</span></strong><small>PLATFORM ADMINISTRATION</small></span></a>
          <div className="login-art-content"><h2>Account <span>Recovery</span></h2><p>Verify your email address and securely choose a new password.</p></div>
          <img className="login-illustration" src="/image.png" alt="Team collaborating around a platform dashboard" />
          <div className="login-art-footer"><span>PLATFORM OPERATIONS</span><span>VINNUOS</span></div>
        </div>
        <svg className="login-divider" viewBox="0 0 70 600" preserveAspectRatio="none" aria-hidden="true"><path d="M35 0 C18 90 15 180 24 250 C29 285 45 305 50 340 C57 390 49 480 35 600 L34 600 C43 480 34 390 29 340 C23 305 19 285 22 250 C13 180 16 90 34 0 Z" /></svg>
        <section className="login-panel">
          <div className="login-panel-inner">
            <div className="mobile-brand"><span className="brand-mark"><PeopleIcon className="people-icon" /></span><strong>vinnu<span>OS</span></strong></div>
            <div className="login-user-icon"><PeopleIcon className="people-icon" /></div>
            <h1>{step === 'request' ? 'Forgot password?' : step === 'reset' ? 'Reset your password' : 'Password updated'}</h1>
            <p className="login-subtitle">{step === 'request' ? 'We will send a verification code to your email.' : step === 'reset' ? 'Enter the six-digit code from your email.' : 'Your account is ready for sign in.'}</p>
            {error && <StateMessage>{error}</StateMessage>}
            {notice && <StateMessage kind={step === 'complete' ? 'success' : 'info'}>{notice}</StateMessage>}
            {step === 'request' && <form className="login-form" onSubmit={requestOtp}>
              <label>Email address<div className="input-wrap"><span className="input-icon"><MailIcon /></span><input type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Email address" required /></div></label>
              <button className="primary-button login-submit" disabled={busy}>{busy ? 'Sending code…' : 'Send verification code'}<span>→</span></button>
              <button className="login-back" type="button" onClick={onBack}>Back to login</button>
            </form>}
            {step === 'reset' && <form className="login-form" onSubmit={resetPassword}>
              <label>Email address<div className="input-wrap"><span className="input-icon"><MailIcon /></span><input type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></div></label>
              <label>Six-digit email code<div className="input-wrap"><span className="input-icon"><LockIcon /></span><input type="text" inputMode="numeric" autoComplete="one-time-code" value={otp} onChange={(event) => setOtp(event.target.value.replace(/\D/g, '').slice(0, 6))} placeholder="000000" pattern="[0-9]{6}" required /></div></label>
              <label>New password<div className="input-wrap"><span className="input-icon"><LockIcon /></span><input type="password" autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} minLength={12} required /></div></label>
              <label>Confirm new password<div className="input-wrap"><span className="input-icon"><LockIcon /></span><input type="password" autoComplete="new-password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} minLength={12} required /></div></label>
              <p className="password-hint">The code is valid for 10 minutes. Use at least 12 characters.</p>
              <button className="primary-button login-submit" disabled={busy}>{busy ? 'Resetting password…' : 'Reset password'}<span>→</span></button>
              <button className="login-back" type="button" onClick={() => { setStep('request'); setOtp(''); setError(''); setNotice(''); }}>Request another code</button>
            </form>}
            {step === 'complete' && <button className="primary-button login-submit recovery-complete" type="button" onClick={onBack}>Return to login<span>→</span></button>}
            <div className="login-footnote"><span className="lock-symbol">▣</span> Your account is protected by role-based access control.</div>
          </div>
        </section>
      </section>
    </main>
  );
}
