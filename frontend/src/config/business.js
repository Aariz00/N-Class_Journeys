const env = import.meta.env

export const business = {
  phone: env.VITE_CONTACT_PHONE || '',
  whatsapp: env.VITE_WHATSAPP_NUMBER || '',
  email: env.VITE_CONTACT_EMAIL || '',
  address: env.VITE_BUSINESS_ADDRESS || 'Jabalpur, Madhya Pradesh, India',
  privacyPolicy: env.VITE_PRIVACY_POLICY_TEXT || '',
  terms: env.VITE_TERMS_TEXT || '',
}
