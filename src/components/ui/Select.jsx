export default function Select({
  id,
  name,
  value,
  onChange,
  options,
  required,
  disabled
}) {
  return (
    <select
      id={id}
      name={name}
      className="select"
      value={value}
      onChange={onChange}
      required={required}
      disabled={disabled}
    >
      {options.map((opt) => (
        <option key={opt.value} value={opt.value}>
          {opt.label}
        </option>
      ))}
    </select>
  )
}
