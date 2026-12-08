import { ArrowUpRight, Instagram, MapPin, MessageCircle, Phone } from 'lucide-react'
import { business } from '../config/business.js'

function ContactPage() {
  const whatsappDigits = business.whatsapp.replace(/[^\d]/g, '')
  const phoneDigits = business.phone.replace(/[^\d+]/g, '')
  const whatsappLink = `https://wa.me/${whatsappDigits}?text=${encodeURIComponent('Hi N-Class Journeys, I would like to ask about a car rental.')}`

  return <main className="contact-page page-pad">
    <section className="contact-hero">
      <div className="contact-heading">
        <p className="eyebrow">N — CLASS JOURNEYS · JABALPUR</p>
        <h1>Let’s get you<br /><em>on the road.</em></h1>
        <p>Questions about a car or your travel dates? Reach us directly and we’ll help you plan the details.</p>
        <div className="contact-owners">
          <p className="eyebrow">N-CLASS JOURNEYS OWNERS</p>
          <div className="contact-owner-list">{business.owners.map((owner) => <div className="contact-owner" key={owner.name}><span className="contact-owner-mark">{owner.name.charAt(0)}</span><span><strong>{owner.name}</strong><small>{owner.role}</small></span></div>)}</div>
        </div>
      </div>

      <section className="contact-primary-card" aria-labelledby="primary-contact-title">
        <div className="contact-card-top"><span className="contact-live-dot" /><span>CONTACT N-CLASS JOURNEYS</span></div>
        <p className="contact-card-label">PRIMARY CONTACT</p>
        <h2 id="primary-contact-title">{business.contactName}</h2>
        <a className="contact-number" href={`tel:${phoneDigits}`}>{business.phone}</a>
        <p className="contact-card-copy">Call or WhatsApp for car availability, dates, pickup and return arrangements.</p>
        <div className="contact-actions">
          <a className="contact-action contact-action-whatsapp" href={whatsappLink} target="_blank" rel="noreferrer"><MessageCircle size={19} /><span><strong>WhatsApp Yash</strong><small>Quickest way to reach us</small></span><ArrowUpRight size={17} /></a>
          <a className="contact-action contact-action-call" href={`tel:${phoneDigits}`}><Phone size={18} /><span><strong>Call Yash</strong><small>{business.phone}</small></span><ArrowUpRight size={17} /></a>
        </div>
        <p className="contact-card-footnote">Share your dates and the car you have in mind. We’ll confirm availability with you.</p>
      </section>
    </section>

    <section className="contact-more" aria-label="More ways to connect">
      <div className="contact-location"><span className="contact-more-icon"><MapPin size={18} /></span><span><small>BASED IN</small><strong>{business.address}</strong></span></div>
      <a className="contact-instagram" href={business.instagram} target="_blank" rel="noreferrer"><span className="contact-more-icon"><Instagram size={18} /></span><span><small>FOLLOW THE JOURNEYS</small><strong>@nclassjourneys</strong></span><ArrowUpRight size={17} /></a>
      <p className="contact-direct-note">N-Class Journeys · Your drive, your pace.</p>
    </section>
  </main>
}

export default ContactPage
