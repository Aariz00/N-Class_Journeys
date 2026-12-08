import { useEffect, useState } from 'react'
import { ArrowLeft, ArrowRight, ArrowUpRight, X } from 'lucide-react'
import { Link } from 'react-router-dom'

const photos = [
  { src: '/gallery/fleet-road.jpg', alt: 'Two cars parked along an open road', name: 'The fleet', note: 'Room for every kind of plan' },
  { src: '/gallery/sonet-front.jpg', alt: 'Front view of a black Kia Sonet', name: 'Kia Sonet', note: 'A city favourite' },
  { src: '/gallery/scorpio-pair.jpg', alt: 'Two SUVs together at night', name: 'The SUVs', note: 'Made for the longer road' },
  { src: '/gallery/i20-front.jpg', alt: 'White Hyundai i20 parked in Jabalpur', name: 'Hyundai i20', note: 'Easy-going city miles' },
  { src: '/gallery/scorpio-side.jpg', alt: 'White Mahindra Scorpio parked in the evening', name: 'Mahindra Scorpio', note: 'Ready when the road opens up' },
  { src: '/gallery/sonet-rear-road.jpg', alt: 'Rear view of a Kia Sonet', name: 'Kia Sonet', note: 'A closer look' },
  { src: '/gallery/scorpio-night.jpg', alt: 'Mahindra Scorpio photographed at night', name: 'Mahindra Scorpio', note: 'After-hours presence' },
  { src: '/gallery/sonet-rear.jpg', alt: 'Black Kia Sonet parked on a quiet street', name: 'Kia Sonet', note: 'Every angle, considered' },
  { src: '/gallery/vehicle-detail-1.jpg', alt: 'A car from the N-Class Journeys fleet', name: 'From the fleet', note: 'A closer look' },
  { src: '/gallery/vehicle-detail-2.jpg', alt: 'A car from the N-Class Journeys fleet', name: 'From the fleet', note: 'A closer look' },
]

function GalleryPage() {
  const [activeIndex, setActiveIndex] = useState(null)
  const activePhoto = activeIndex === null ? null : photos[activeIndex]
  const close = () => setActiveIndex(null)

  useEffect(() => {
    if (activeIndex === null) return undefined
    const onKeyDown = (event) => {
      if (event.key === 'Escape') close()
      if (event.key === 'ArrowRight') setActiveIndex((index) => (index + 1) % photos.length)
      if (event.key === 'ArrowLeft') setActiveIndex((index) => (index - 1 + photos.length) % photos.length)
    }
    window.addEventListener('keydown', onKeyDown)
    document.body.style.overflow = 'hidden'
    return () => {
      window.removeEventListener('keydown', onKeyDown)
      document.body.style.overflow = ''
    }
  }, [activeIndex])

  return <main className="gallery-page">
    <section className="gallery-hero" aria-labelledby="gallery-title">
      <img src="/gallery/fleet-road.jpg" alt="Two N-Class Journeys cars parked beside an open road at dusk" fetchPriority="high" />
      <div className="gallery-hero-shade" />
      <div className="gallery-hero-copy">
        <p className="eyebrow">THE N — CLASS FLEET · JABALPUR</p>
        <h1 id="gallery-title">Your next<br /><em>drive starts here.</em></h1>
        <p>Take a closer look at the cars. Imagine where they could take you.</p>
        <a className="gallery-scroll-link" href="#fleet-gallery">Explore the gallery <ArrowRight size={16} /></a>
      </div>
      <div className="gallery-hero-index"><span>01</span><i /><span>10 PHOTOS</span></div>
    </section>

    <section className="gallery-collection page-pad" id="fleet-gallery">
      <div className="gallery-collection-heading">
        <div><p className="eyebrow">A CLOSER LOOK</p><h2>Find your kind of drive.</h2></div>
        <p>From a nimble city run to a weekend out of town, get to know the cars that make the journey.</p>
      </div>
      <div className="photo-grid">
        {photos.map((photo, index) => <button className="photo-tile" type="button" key={photo.src} onClick={() => setActiveIndex(index)} aria-label={`View ${photo.name}: ${photo.alt}`}>
          <img src={photo.src} alt={photo.alt} loading="lazy" />
          <span className="photo-open"><span>VIEW PHOTO</span><ArrowUpRight size={15} /></span>
          <span className="photo-caption"><span className="photo-name">{photo.name}</span><span className="photo-note">{photo.note}</span></span>
          <span className="photo-number">{String(index + 1).padStart(2, '0')}</span>
        </button>)}
      </div>
    </section>

    <section className="gallery-cta page-pad">
      <div><p className="eyebrow">FOUND THE ONE?</p><h2>Make the road yours.</h2><p>Explore the cars, check the details and tell us where you would like to go.</p></div>
      <Link className="button button-light" to="/cars">Meet the fleet <ArrowUpRight size={16} /></Link>
    </section>

    {activePhoto && <div className="gallery-lightbox" role="dialog" aria-modal="true" aria-label="Car photo viewer" onClick={close}>
      <button className="lightbox-close" type="button" aria-label="Close photo viewer" onClick={close}><X size={21} /></button>
      <button className="lightbox-arrow lightbox-previous" type="button" aria-label="Previous photo" onClick={(event) => { event.stopPropagation(); setActiveIndex((activeIndex - 1 + photos.length) % photos.length) }}><ArrowLeft size={21} /></button>
      <figure className="lightbox-figure" onClick={(event) => event.stopPropagation()}>
        <img src={activePhoto.src} alt={activePhoto.alt} />
        <figcaption><span>{activePhoto.name} · {activePhoto.note}</span><span>{String(activeIndex + 1).padStart(2, '0')} / {String(photos.length).padStart(2, '0')}</span></figcaption>
      </figure>
      <button className="lightbox-arrow lightbox-next" type="button" aria-label="Next photo" onClick={(event) => { event.stopPropagation(); setActiveIndex((activeIndex + 1) % photos.length) }}><ArrowRight size={21} /></button>
    </div>}
  </main>
}

export default GalleryPage
