/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"] ,
  theme: {
    extend: {
      fontSize: {
        base: ["1rem", { lineHeight: "1.625" }],
      },
      fontFamily: {
        sans: ["var(--font-ui)"],
        display: ["var(--font-ui)"],
      },
      colors: {
        brand: {
          DEFAULT: "rgb(var(--color-brand) / <alpha-value>)",
          light: "rgb(var(--color-brand-light) / <alpha-value>)",
          dark: "rgb(var(--color-brand-dark) / <alpha-value>)",
        },
        accent: {
          DEFAULT: "rgb(var(--color-accent) / <alpha-value>)",
          light: "var(--color-surface-tint)",
          yellow: "var(--color-accent-yellow)",
        },
        primary: {
          DEFAULT: "var(--color-primary)",
          strong: "var(--color-primary-strong)",
          on: "var(--color-on-primary)",
        },
        logo: "var(--color-logo-blue)",
        success: {
          DEFAULT: "rgb(var(--color-success-rgb) / <alpha-value>)",
          soft: "var(--color-success-bg)",
          inverse: "var(--color-success-inverse)",
        },
        ember: {
          DEFAULT: "#d2705a",
          dark: "#a5503e",
        },
        warm: {
          50: "#fbfaf7",
          100: "#f4efe7",
        },
        neutral: {
          25: "#f7f9f9",
          50: "#f5f7f7",
          100: "#eef1f9",
          200: "#d9e0e2",
          300: "#bfc9ce",
          400: "#7e8c93",
          500: "#52636b",
          600: "#4a5a61",
          700: "#33454d",
          800: "#24333b",
          900: "#152224",
        },
      },
      borderRadius: {
        lg: "10px",
        md: "8px",
        sm: "6px",
      },
      boxShadow: {
        subtle: "0 1px 2px rgba(15, 23, 42, 0.06)",
        card: "0 2px 4px rgba(15, 23, 42, 0.04), 0 1px 2px rgba(15, 23, 42, 0.06)",
        elevated:
          "0 4px 12px rgba(15, 23, 42, 0.06), 0 2px 4px rgba(15, 23, 42, 0.04)",
        premium:
          "0 10px 30px rgba(15, 23, 42, 0.08), 0 2px 8px rgba(15, 23, 42, 0.04)",
        "premium-lg":
          "0 20px 50px rgba(15, 23, 42, 0.12), 0 8px 20px rgba(15, 23, 42, 0.06)",
      },
    },
  },
  plugins: [],
};
