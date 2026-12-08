import { ArrowUpRight, MapPin } from 'lucide-react'
import { Link } from 'react-router-dom'

function AboutPage() {
  return <main className="about-page">
    <section className="about-intro page-pad"><p className="eyebrow">OUR STORY · JABALPUR, MADHYA PRADESH</p><h1>Made for the<br /><em>way out there.</em></h1><p className="about-lead">N — Class Journeys is a self-drive car rental service based in Jabalpur, Madhya Pradesh.</p></section>
    <div className="about-photo" role="img" aria-label="A self-drive journey across a quiet road in central India" />
    <section className="about-body page-pad"><div className="about-location"><MapPin size={17} /><span>Jabalpur, Madhya Pradesh</span></div><div className="about-prose"><h2>Your journey, your own pace.</h2><p>We make cars available for self-drive journeys. Choose a vehicle from the fleet, share your dates and pickup preferences, and the team will confirm availability with you.</p><p>Collect the car yourself or ask about delivery. Every trip begins with a conversation about the details.</p><Link className="text-link" to="/cars">Explore the fleet <ArrowUpRight size={16} /></Link></div></section>
  </main>
}

export default AboutPage
