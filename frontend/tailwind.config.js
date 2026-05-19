/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      colors: {
        // Subtle palette matching the screenshot
        ink: {
          900: '#1f2937',
          700: '#374151',
          500: '#6b7280',
          400: '#9ca3af',
          300: '#d1d5db',
          200: '#e5e7eb',
          100: '#f3f4f6',
          50:  '#f9fafb',
        },
        brand: {
          600: '#4f46e5', // indigo accent for buttons / links
          500: '#6366f1',
          50:  '#eef2ff',
        },
      },
    },
  },
  plugins: [],
}
