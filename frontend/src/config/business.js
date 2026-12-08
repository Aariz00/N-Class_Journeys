const env = import.meta.env

export const business = {
  phone: env.VITE_CONTACT_PHONE || '+91 81098 14317',
  whatsapp: env.VITE_WHATSAPP_NUMBER || '+91 81098 14317',
  email: env.VITE_CONTACT_EMAIL || '',
  address: env.VITE_BUSINESS_ADDRESS || 'Jabalpur, Madhya Pradesh, India',
  contactName: 'Yash Nagwanshi',
  owners: [
    { name: 'Yash Nagwanshi', role: 'Owner · Main contact' },
    { name: 'Hasim Ali', role: 'Owner' },
  ],
  instagram: env.VITE_INSTAGRAM_URL || 'https://www.instagram.com/nclassjourneys/',
  privacyPolicy: env.VITE_PRIVACY_POLICY_TEXT || '',
  terms: env.VITE_TERMS_TEXT || '',
}
