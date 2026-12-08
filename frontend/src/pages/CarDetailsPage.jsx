import { ArrowLeft, ArrowUpRight } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { useCars } from '../hooks/useCars.js'
import { formatPrice, VehicleImage } from '../components/VehicleCard.jsx'

function CarDetailsPage() {
  const { slug } = useParams()
  const { car, loading, error } = useCars(slug)

  if (loading) return <main className="detail-page page-pad"><p className="eyebrow">THE FLEET</p><p className="detail-state" role="status">Loading vehicle details…</p></main>
  if (error) return <main className="detail-page page-pad"><p className="eyebrow">THE FLEET</p><h1>Vehicle details are unavailable.</h1><p>Please return to the fleet or try again later.</p><Link className="text-link" to="/cars"><ArrowLeft size={16} /> Back to the cars</Link></main>
  if (!car || car.active === false || car.is_active === false) return <main className="detail-page page-pad"><p className="eyebrow">THE FLEET</p><h1>This car is not available to view.</h1><Link className="text-link" to="/cars"><ArrowLeft size={16} /> Back to the cars</Link></main>

  const name = car.display_name || car.name || [car.brand, car.model].filter(Boolean).join(' ')
  const image = car.cover_image_url || car.main_image_url || car.image_url
  const price = formatPrice(car.rental_price_per_day ?? car.price_per_day)
  const specifications = car.specifications && typeof car.specifications === 'object' ? Object.entries(car.specifications).filter(([, value]) => value !== null && value !== '') : []

  return <main className="detail-page page-pad">
    <Link className="back-link" to="/cars"><ArrowLeft size={15} /> All cars</Link>
    <div className="detail-layout">
      <div className="detail-gallery"><VehicleImage src={image} name={name} /></div>
      <div className="detail-copy"><p className="eyebrow">{car.category || 'SELF-DRIVE CAR'}</p><h1>{name}</h1>
        {price && <p className="detail-price">{price}<span> / day</span></p>}
        {car.description && <p className="detail-description">{car.description}</p>}
        {specifications.length > 0 && <dl className="spec-list">{specifications.map(([label, value]) => <div key={label}><dt>{label.replaceAll('_', ' ')}</dt><dd>{String(value)}</dd></div>)}</dl>}
        <div className="rental-info"><h2>Plan your rental</h2><p>Share your dates, times and pickup preferences with the team. Your booking is confirmed only after availability is checked.</p><Link className="button button-primary" to={`/enquiry?car=${encodeURIComponent(car.slug)}`}>Ask about this car <ArrowUpRight size={16} /></Link></div>
      </div>
    </div>
  </main>
}

export default CarDetailsPage
