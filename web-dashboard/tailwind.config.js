/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        dark: {
          900: '#06070D',
          800: '#0F111E',
          700: '#181C30',
          600: '#232946',
        },
        brand: {
          blue: '#3b82f6',
          green: '#10b981',
          orange: '#f97316',
        }
      }
    },
  },
  plugins: [],
}
