/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          orange: '#F26A21',
          charcoal: '#252525',
          bg: '#F7F7F5',
          white: '#FFFFFF',
          text: '#222222',
          muted: '#777777',
          border: '#E5E5E5',
          success: '#27834A',
          warning: '#D89B20',
          error: '#D94343',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
