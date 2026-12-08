import { useState } from 'react'
import { ArrowUpRight, Menu, X } from 'lucide-react'
import { Link, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import HomePage from './pages/HomePage.jsx'
import CarsPage from './pages/CarsPage.jsx'
import GalleryPage from './pages/GalleryPage.jsx'
import CarDetailsPage from './pages/CarDetailsPage.jsx'
import AboutPage from './pages/AboutPage.jsx'
import ContactPage from './pages/ContactPage.jsx'
import LegalPage from './pages/LegalPage.jsx'
import EnquiryPage from './pages/EnquiryPage.jsx'
import EnquiryStatusPage from './pages/EnquiryStatusPage.jsx'
import AdminLoginPage from './pages/AdminLoginPage.jsx'
import AdminDashboardPage from './pages/AdminDashboardPage.jsx'
import RequireStaff from './components/RequireStaff.jsx'
import AdminRecordsPage from './pages/AdminRecordsPage.jsx'
import AdminOperationsPage from './pages/AdminOperationsPage.jsx'
import AdminReportsPage from './pages/AdminReportsPage.jsx'
import AdminStaffPage from './pages/AdminStaffPage.jsx'
import './App.css'

const navItems = [
  { label: 'The cars', to: '/cars' },
  { label: 'Gallery', to: '/gallery' },
  { label: 'Our story', to: '/about' },
  { label: 'Contact', to: '/contact' },
]

function Header() {
  const [menuOpen, setMenuOpen] = useState(false)
  const closeMenu = () => setMenuOpen(false)

  return (
    <header className="site-header">
      <Link className="wordmark" to="/" aria-label="N-Class Journeys home" onClick={closeMenu}>
        <span className="mark">N</span>
        <span className="wordmark-text">N — CLASS<br />JOURNEYS</span>
      </Link>
      <nav className="desktop-nav" aria-label="Main navigation">
        {navItems.map((item) => <NavLink key={item.to} to={item.to}>{item.label}</NavLink>)}
      </nav>
      <Link className="header-cta" to="/enquiry">Make an enquiry <ArrowUpRight size={15} strokeWidth={1.8} /></Link>
      <button className="menu-button" type="button" aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'} aria-expanded={menuOpen} onClick={() => setMenuOpen((open) => !open)}>
        {menuOpen ? <X size={21} /> : <Menu size={21} />}
      </button>
      {menuOpen && <nav className="mobile-nav" aria-label="Mobile navigation">
        {navItems.map((item) => <NavLink key={item.to} to={item.to} onClick={closeMenu}>{item.label}</NavLink>)}
        <Link to="/enquiry" onClick={closeMenu}>Make an enquiry <ArrowUpRight size={15} /></Link>
      </nav>}
    </header>
  )
}

function Footer() {
  return (
    <footer className="site-footer">
      <div className="footer-brand"><Link className="wordmark" to="/"><span className="mark">N</span><span className="wordmark-text">N — CLASS<br />JOURNEYS</span></Link><p>Self-drive journeys, from Jabalpur.</p></div>
      <nav className="footer-links" aria-label="Footer navigation">
        <Link to="/cars">The cars</Link><Link to="/gallery">Gallery</Link><Link to="/about">Our story</Link><Link to="/contact">Contact</Link>
        <Link to="/enquiry/status">Check enquiry status</Link><Link to="/privacy">Privacy</Link><Link to="/terms">Terms</Link><Link to="/admin/login">Staff sign in</Link>
      </nav>
      <div className="footer-base"><span>© {new Date().getFullYear()} N — Class Journeys</span><span>Jabalpur · Madhya Pradesh · India</span></div>
    </footer>
  )
}

function NotFoundPage() {
  return <main className="simple-page"><p className="eyebrow">404 · NOT FOUND</p><h1>This road ends here.</h1><Link className="text-link" to="/cars">Return to the cars <ArrowUpRight size={16} /></Link></main>
}

function App() {
  const isAdminArea = useLocation().pathname.startsWith('/admin')
  return <div className="site-shell">{!isAdminArea && <Header />}<Routes>
    <Route path="/" element={<HomePage />} />
    <Route path="/cars" element={<CarsPage />} />
    <Route path="/gallery" element={<GalleryPage />} />
    <Route path="/cars/:slug" element={<CarDetailsPage />} />
    <Route path="/about" element={<AboutPage />} />
    <Route path="/contact" element={<ContactPage />} />
    <Route path="/enquiry" element={<EnquiryPage />} />
    <Route path="/enquiry/status" element={<EnquiryStatusPage />} />
    <Route path="/admin/login" element={<AdminLoginPage />} />
    <Route path="/admin" element={<RequireStaff><AdminDashboardPage /></RequireStaff>} />
    <Route path="/admin/vehicles" element={<RequireStaff><AdminRecordsPage /></RequireStaff>} />
    <Route path="/admin/enquiries" element={<RequireStaff><AdminRecordsPage /></RequireStaff>} />
    <Route path="/admin/customers" element={<RequireStaff><AdminRecordsPage /></RequireStaff>} />
    <Route path="/admin/rentals" element={<RequireStaff><AdminRecordsPage /></RequireStaff>} />
    <Route path="/admin/operations" element={<RequireStaff allowedRoles={['owner','admin_staff','operations_staff']}><AdminOperationsPage /></RequireStaff>} />
    <Route path="/admin/reports" element={<RequireStaff><AdminReportsPage /></RequireStaff>} />
    <Route path="/admin/staff" element={<RequireStaff allowedRoles={['owner']}><AdminStaffPage /></RequireStaff>} />
    <Route path="/privacy" element={<LegalPage kind="privacy" />} />
    <Route path="/terms" element={<LegalPage kind="terms" />} />
    <Route path="*" element={<NotFoundPage />} />
  </Routes>{!isAdminArea && <Footer />}</div>
}

export default App
