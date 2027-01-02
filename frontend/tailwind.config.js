/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#F3F5F7",
        surface: "#FFFFFF",
        ink: {
          primary: "#17212F",
          secondary: "#64748B",
          muted: "#94A3B8",
        },
        brand: {
          DEFAULT: "#0F766E",
          hover: "#115E59",
          soft: "#EAF2F0",
        },
        line: {
          DEFAULT: "#E3E8EF",
          subtle: "#E8EDF2",
        },
        navy: {
          950: "#F3F5F7",
          900: "#FFFFFF",
          800: "#F8FAFC",
          700: "#E3E8EF",
        },
      },
    },
  },
  plugins: [],
};
