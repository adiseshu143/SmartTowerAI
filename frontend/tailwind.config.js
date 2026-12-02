/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'Manrope', 'system-ui', 'sans-serif'],
      },
      colors: {
        navy: '#0F172A',
        brandBlue: '#2563EB',
        sustainability: '#10B981',
        cyanAccent: '#06B6D4',
        surface: '#F8FAFC',
        secondaryText: '#64748B',
      },
    },
  },
  plugins: [],
}
