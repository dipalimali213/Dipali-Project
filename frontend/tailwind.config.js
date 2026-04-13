/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#f4fbf7",
          100: "#d8f3e5",
          200: "#adebc9",
          300: "#7ddfa9",
          400: "#47cb84",
          500: "#22b568",
          600: "#159558",
          700: "#117648",
          800: "#105d3c",
          900: "#0f4d34"
        },
        ink: {
          900: "#111827",
          800: "#1f2937"
        }
      },
      fontFamily: {
        display: ["Poppins", "ui-sans-serif", "system-ui"],
        body: ["Manrope", "ui-sans-serif", "system-ui"]
      },
      boxShadow: {
        float: "0 16px 40px -20px rgba(17, 24, 39, 0.3)"
      }
    },
  },
  plugins: [],
};
