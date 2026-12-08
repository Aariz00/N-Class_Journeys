import { business } from '../config/business.js'

function LegalPage({ kind }) {
  const isPrivacy = kind === 'privacy'
  const title = isPrivacy ? 'Privacy policy' : 'Terms & conditions'
  const configuredCopy = isPrivacy ? business.privacyPolicy : business.terms
  return <main className="legal-page page-pad"><p className="eyebrow">N — CLASS JOURNEYS</p><h1>{title}</h1>{configuredCopy ? <div className="legal-copy">{configuredCopy.split('\n').filter(Boolean).map((paragraph, index) => <p key={index}>{paragraph}</p>)}</div> : <div className="legal-placeholder"><p>This page is ready for the business’s approved {isPrivacy ? 'privacy policy' : 'rental terms and conditions'}.</p><p>Final wording has not been supplied yet. Please contact the business for current information.</p></div>}</main>
}

export default LegalPage
