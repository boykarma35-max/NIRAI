export default function Input({
  id,
  name,
  type = 'text',
  value,
  onChange,
  placeholder,
  required,
  disabled
}) {
  return (
    <input
      id={id}
      name={name}
      type={type}
      className="input"
      value={value}
      onChange={onChange}
      placeholder={placeholder}
      required={required}
      disabled={disabled}
    />
  )
}
