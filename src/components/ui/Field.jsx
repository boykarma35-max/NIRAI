export default function Field({ label, htmlFor, hint, children }) {
  return (
    <div className="field">
      <div className="field__header">
        <label className="field__label" htmlFor={htmlFor}>
          {label}
        </label>
        {hint && <div className="field__hint">{hint}</div>}
      </div>
      <div className="field__control">{children}</div>
    </div>
  )
}
