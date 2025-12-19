export default function TextArea({
  id,
  name,
  value,
  onChange,
  placeholder,
  required,
  disabled,
  rows = 4
}) {
  return (
    <textarea
      id={id}
      name={name}
      className="textarea"
      value={value}
      onChange={onChange}
      placeholder={placeholder}
      required={required}
      disabled={disabled}
      rows={rows}
    />
  )
}
