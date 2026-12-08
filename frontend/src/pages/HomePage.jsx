import { ArrowDown, ArrowUpRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import heroImage from '../assets/journey-hero.webp'
import { useCars } from '../hooks/useCars.js'
import { VehicleCollection } from '../components/VehicleCard.jsx'
import SectionHeading from '../components/SectionHeading.jsx'

const steps = [
  { number: '01', title: 'Choose your car', copy: 'Explore the fleet and find the right fit for the road ahead.' },
  { number: '02', title: 'Share your plans', copy: 'Tell us your dates, times and preferred pickup arrangements.' },
  { number: '03', title: 'Set off', copy: 'Once your enquiry is confirmed, collect your car or arrange delivery.' },
]

function HomePage() {
  const cars = useCars()

  return <main>
    <section className="hero-section">
      <img className="hero-photo" src={heroImage} alt="A modern SUV on a quiet road through central India at sunrise" fetchPriority="high" />
      <div className="hero-shade" />
      <div className="hero-content">
        <p className="eyebrow">SELF-DRIVE · JABALPUR, MADHYA PRADESH</p>
        <h1>Take the<br /><em>long way.</em></h1>
        <p className="hero-copy">Your own drive, your own pace. Find a car for the journey you have in mind.</p>
        <Link className="button button-primary" to="/cars">Explore the cars <ArrowUpRight size={16} /></Link>
      </div>
      <div className="hero-caption"><span>01 / 03</span><span>THE ROAD IS YOURS</span><ArrowDown size={15} /></div>
    </section>

    <section className="fleet-section page-pad" id="cars">
      <div className="section-topline"><SectionHeading eyebrow="A CAR FOR YOUR WAY" title={<>The fleet,<br />at a glance.</>} copy="Explore the available cars and find the one that feels right for your plans." />
        <Link className="text-link desktop-only" to="/cars">View all cars <ArrowUpRight size={16} /></Link>
      </div>
      <VehicleCollection cars={cars.cars} loading={cars.loading} error={cars.error} errorMessage={cars.errorMessage} featured />
      <Link className="text-link mobile-only" to="/cars">View all cars <ArrowUpRight size={16} /></Link>
    </section>

    <section className="about-band">
      <div className="about-band-image" role="img" aria-label="Open road through the central Indian landscape" />
      <div className="about-band-copy"><p className="eyebrow">N — CLASS JOURNEYS</p><h2>Jabalpur is a good place to begin.</h2><p>We are a self-drive car rental service based in Jabalpur, Madhya Pradesh. Pick your destination; we will help you plan the drive.</p><Link className="text-link" to="/about">A little about us <ArrowUpRight size={16} /></Link></div>
    </section>

    <section className="journey-benefits page-pad">
      <SectionHeading eyebrow="MADE FOR YOUR JOURNEY" title="Good to know before you go." />
      <div className="benefit-grid">
        <article><span>01</span><h3>Self-drive, your way</h3><p>Choose a car and take the wheel for your own plans and pace.</p></article>
        <article><span>02</span><h3>Pickup that works for you</h3><p>Choose to collect the car or ask about staff delivery when you enquire.</p></article>
        <article><span>03</span><h3>Clear plans, confirmed</h3><p>Share your dates and return details. The team confirms availability before a booking is final.</p></article>
      </div>
    </section>

    <section className="process-section page-pad">
      <SectionHeading eyebrow="THREE SIMPLE STEPS" title="From here to there." />
      <div className="steps-grid">{steps.map((step) => <article className="step" key={step.number}><span className="step-number">{step.number}</span><h3>{step.title}</h3><p>{step.copy}</p></article>)}</div>
    </section>

    <section className="closing-cta"><p className="eyebrow">START WITH A DESTINATION</p><h2>Where will the road take you?</h2><Link className="button button-light" to="/cars">Find your car <ArrowUpRight size={16} /></Link></section>
  </main>
}

export default HomePage
