import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx}",
    "./components/**/*.{js,ts,jsx,tsx}",
    "./pages/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: "#2119B8",
          dark: "#1a1390",
          light: "#4A2AE4",
        },
        accent: {
          DEFAULT: "#C74AE4",
          dark: "#6B29D8",
        },
        slate: {
          950: "#151424",
          900: "#1f1f2e",
          700: "#7c7899",
          600: "#8b86ad",
          500: "#9a96b7",
          400: "#a49ccf",
        },
      },
      boxShadow: {
        "soft-xl": "0 24px 48px rgba(21, 20, 36, 0.06)",
        "soft-lg": "0 18px 40px rgba(21, 20, 36, 0.05)",
        "soft-md": "0 16px 32px rgba(21, 20, 36, 0.05)",
      },
      borderRadius: {
        xl: "22px",
      },
      fontFamily: {
        sans: [
          "var(--font-manrope)",
          "Inter",
          '"Helvetica Neue"',
          "Helvetica",
          "Arial",
          "sans-serif",
        ],
      },
    },
  },
  plugins: [],
};

export default config;
