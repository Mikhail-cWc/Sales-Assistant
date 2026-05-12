/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        wb: {
          primary: "#cb11ab",
          dark: "#481173",
          light: "#df5cbd",
          bg: "#f4f4f4",
          sale: "#ee1b24",
          text: "#242424",
        },
      },

      backgroundImage: {
        "wb-gradient": "linear-gradient(90deg, #cb11ab 0%, #481173 100%)",
      },
    },
  },
  plugins: [],
};
