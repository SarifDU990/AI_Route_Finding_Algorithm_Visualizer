/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eff6ff',
          100: '#dbeafe',
          500: '#3b82f6',
          600: '#2563eb',
          700: '#1d4ed8',
          900: '#1e3a8a',
        },
        algo: {
          source: '#2563eb',     // Blue
          target: '#dc2626',     // Red
          expanding: '#facc15',  // Yellow
          frontier: '#9333ea',   // Purple
          explored: '#38bdf8',   // Light Blue
          path: '#10b981',       // Green
          congested: '#f97316',  // Orange
          blocked: '#374151',    // Dark Gray
        }
      },
    },
  },
  plugins: [],
}

