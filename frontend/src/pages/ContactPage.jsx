import { ArrowUpRight, Mail, MapPin, Phone } from 'lucide-react'
import { business } from '../config/business.js'

function ContactPage() {
  const whatsappDigits = business.whatsapp.replace(/[^\d]/g, '')
  return <main className="contact-page page-pad">
    <div className="contact-heading"><p className="eyebrow">WE’RE BASED IN JABALPUR</p><h1>Let’s talk<br /><em>about the drive.</em></h1><p>Ask about a car, your travel dates, or pickup and return arrangements.</p></div>
    <div className="contact-content">
      <section className="contact-details"><p className="eyebrow">GET IN TOUCH</p>
        {business.phone && <a className="contact-row" href={`tel:${business.phone}`}><span className="contact-icon"><Phone size={17} /></span><span><small>Call us</small>{business.phone}</span><ArrowUpRight size={16} /></a>}
        {business.whatsapp && <a className="contact-row" href={`https://wa.me/${whatsappDigits}`} target="_blank" rel="noreferrer"><span className="contact-icon contact-whatsapp">W</span><span><small>WhatsApp</small>Message the team</span><ArrowUpRight size={16} /></a>}
        {business.email && <a className="contact-row" href={`mailto:${business.email}`}><span className="contact-icon"><Mail size={17} /></span><span><small>Email</small>{business.email}</span><ArrowUpRight size={16} /></a>}
        {!business.phone && !business.whatsapp && !business.email && <p className="contact-unconfigured">Phone, WhatsApp and email details will appear here once configured by the business.</p>}
        <div className="contact-row contact-address"><span className="contact-icon"><MapPin size={17} /></span><span><small>Location</small>{business.address}</span></div>
      </section>
      <aside className="contact-aside"><p className="eyebrow">A GOOD PLACE TO START</p><h2>Tell us where you’d like to go.</h2><p>When you get in touch, share your travel dates and the car you have in mind. We’ll check the details with you.</p><span className="contact-rule" /><span className="contact-aside-note">N — CLASS JOURNEYS<br />JABALPUR · MADHYA PRADESH</span></aside>
    </div>
  </main>
}

export default ContactPage
