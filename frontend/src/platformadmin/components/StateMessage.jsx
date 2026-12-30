export default function StateMessage({ kind = 'error', children, onClose }) {
  return <div className={`state-message ${kind}`} role={kind === 'error' ? 'alert' : 'status'}>{children}{onClose && <button type="button" onClick={onClose} aria-label="Dismiss">×</button>}</div>;
}
