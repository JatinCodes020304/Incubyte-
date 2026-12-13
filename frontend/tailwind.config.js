/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#20221f",
        muted: "#747771",
        paper: "#f7f7f4",
        forest: "#24634c",
        lime: "#d8f078",
        line: "#e7e8e2",
      },
      fontFamily: { sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"] },
    },
  },
  plugins: [],
};
