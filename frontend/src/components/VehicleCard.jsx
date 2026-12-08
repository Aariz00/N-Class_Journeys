import { ArrowUpRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import representativeVehiclePhoto from "../assets/journey-hero.webp"

export function formatPrice(value) {
  if (value === null || value === undefined || value === '') return null
  const amount = Number(value)
  if (!Number.isFinite(amount)) return null
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(amount)
}

export function VehicleImage({ src, name, className = '' }) {
  if (src) return <img className={className} src={src} alt={name} loading="lazy" onError={(event) => {
    event.currentTarget.onerror = null
    event.currentTarget.src = representativeVehiclePhoto
    event.currentTarget.alt = `Representative fleet photo for ${name}`
  }} />
  return <div className={`vehicle-image-fallback ${className}`} role="img" aria-label={`Representative fleet photo for ${name}`} style={{ backgroundImage: `url("${representativeVehiclePhoto}")` }}>
    <span>Representative photo</span>
  </div>
}

export function VehicleCard({ car }) {
  const name = car.display_name || car.name || [car.brand, car.model].filter(Boolean).join(' ')
  const image = car.cover_image_url || car.main_image_url || car.image_url
  const price = formatPrice(car.rental_price_per_day ?? car.price_per_day)
  const slug = car.slug || car.public_id || car.id
  const detailsPath = slug ? `/cars/${encodeURIComponent(slug)}` : '/cars'
  const enquiryPath = slug ? `/enquiry?car=${encodeURIComponent(slug)}` : '/enquiry'

  return <article className="vehicle-card">
    <Link className="vehicle-image-link" to={detailsPath} aria-label={`View ${name}`}>
      <VehicleImage className="vehicle-image" src={image} name={name} />
      {car.category && <span className="vehicle-category">{car.category}</span>}
      {(car.availability_label || car.availability_status) && <span className="vehicle-availability">{car.availability_label || car.availability_status}</span>}
    </Link>
    <div className="vehicle-card-info">
      <div><h3>{name}</h3>{price && <p className="vehicle-price">{price}<span> / day</span></p>}</div>
      <Link className="round-link" to={detailsPath} aria-label={`View ${name} details`}><ArrowUpRight size={17} /></Link>
    </div>
    <Link className="vehicle-enquire-link" to={enquiryPath}>Enquire about this car <ArrowUpRight size={14} /></Link>
  </article>
}

export function VehicleCollection({ cars, loading, error, errorMessage, featured = false }) {
  if (loading) return <div className="collection-state" role="status">Loading vehicles…</div>
  if (error) return <div className="collection-state collection-error" role="status">{errorMessage || 'The vehicle catalogue is not available right now.'}</div>
  if (!cars.length) return <div className="collection-state">Vehicle details will appear here when the fleet is added to the catalogue.</div>
  const featuredCars = cars.filter((car) => car.is_featured)
  const visibleCars = featured ? (featuredCars.length ? featuredCars.slice(0, 3) : cars.slice(0, 3)) : cars
  return <div className="vehicle-grid">{visibleCars.map((car) => <VehicleCard key={car.slug || car.id} car={car} />)}</div>
}
