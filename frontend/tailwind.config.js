/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#070b14",
          900: "#0c1222",
          800: "#131c33",
          700: "#1e2a47",
        },
      },
    },
  },
  plugins: [],
};
