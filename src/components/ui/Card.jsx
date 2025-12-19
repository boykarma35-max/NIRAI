export default function Card({ title, description, children, actions }) {
  return (
    <section className="card">
      {(title || description) && (
        <header className="card__header">
          {title && <h1 className="card__title">{title}</h1>}
          {description && <p className="card__description">{description}</p>}
        </header>
      )}

      <div className="card__body">{children}</div>

      {actions && <footer className="card__footer">{actions}</footer>}
    </section>
  )
}
