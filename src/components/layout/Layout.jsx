import { NavLink } from 'react-router-dom'

const navItems = [
  { to: '/image-to-video', label: 'Image → Video' },
  { to: '/text-to-video', label: 'Text → Video' },
  { to: '/image-generation', label: 'Image Generation' },
  { to: '/jobs', label: 'Jobs' },
  { to: '/downloads', label: 'Downloads' }
]

export default function Layout({ children }) {
  return (
    <div className="appShell">
      <header className="appHeader">
        <div className="container appHeader__inner">
          <div className="brand">
            <div className="brand__mark" aria-hidden="true">
              N
            </div>
            <div className="brand__text">
              <div className="brand__name">NIRAI</div>
              <div className="brand__tagline">Generation Console</div>
            </div>
          </div>

          <nav className="nav" aria-label="Primary">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `nav__link${isActive ? ' nav__link--active' : ''}`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>

      <main className="appMain">
        <div className="container">{children}</div>
      </main>

      <footer className="appFooter">
        <div className="container appFooter__inner">
          <span>© {new Date().getFullYear()} NIRAI</span>
        </div>
      </footer>
    </div>
  )
}
