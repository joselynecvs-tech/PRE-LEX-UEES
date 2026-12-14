/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        wine: {
          50: "#FBF5F7",
          100: "#F6E8EC",
          200: "#EED1DA",
          300: "#DFACBC",
          400: "#CA7A94",
          500: "#B24F6F",
          600: "#943252",
          700: "#7A1D3B",
          800: "#6B122B",
          900: "#540E22",
          950: "#350614",
        },
      },
      fontFamily: {
        sans: ["'Plus Jakarta Sans'", "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};
