import { Link } from 'react-router-dom'
import { ArrowUpRight } from 'lucide-react'
import { useCars } from '../hooks/useCars.js'
import { VehicleCollection } from '../components/VehicleCard.jsx'

function CarsPage() {
  const { cars, loading, error, errorMessage } = useCars()
  return <main className="catalog-page page-pad">
    <div className="catalog-heading"><div><p className="eyebrow">N — CLASS JOURNEYS · JABALPUR</p><h1>Meet the fleet.</h1></div><p className="catalog-intro">A considered collection for city drives, weekend escapes and longer roads. Availability is confirmed when you enquire.</p></div>
    <div className="catalog-rule"><span>{loading ? 'Loading cars' : `${cars.length} ${cars.length === 1 ? 'car' : 'cars'}`}</span><span>Prices shown in INR, when provided</span></div>
    <VehicleCollection cars={cars} loading={loading} error={error} errorMessage={errorMessage} />
    {!loading && !error && cars.length > 0 && <p className="catalog-note">Vehicle availability may change. Your dates are confirmed by the team after an enquiry.</p>}
    <section className="catalog-contact"><div><p className="eyebrow">READY TO MAKE A PLAN?</p><h2>Tell us what you have in mind.</h2></div><Link className="text-link" to="/enquiry">Start an enquiry <ArrowUpRight size={16} /></Link></section>
  </main>
}

export default CarsPage
