export default function InlineAlert({ tone = 'info', children }) {
  return <div className={`alert alert--${tone}`}>{children}</div>
}
