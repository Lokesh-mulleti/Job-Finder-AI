/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      screens: {
        xs: "420px",
      },
      fontFamily: {
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      colors: {
        /* Warm neutral graphite surfaces instead of cold blue-slate */
        slate: {
          50: "#f4f4f1",
          100: "#ecece9",
          200: "#d5d6d0",
          300: "#b2b5ae",
          400: "#898d88",
          500: "#636763",
          600: "#454846",
          700: "#2e3034",
          800: "#222429",
          900: "#17191d",
          950: "#101114",
        },
        /* Warm terracotta-copper accent scale */
        brand: {
          50: "#fdf5f2",
          100: "#fae8e1",
          200: "#f4cfc2",
          300: "#ebab95",
          400: "#e3886c",
          500: "#d46b4c",
          600: "#bd5335",
          700: "#a04328",
          900: "#3a1b14",
          950: "#26130f",
        },
      },
    },
  },
  plugins: [],
}
