import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-inter)", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      colors: {
        // Deep navy — reads established, trustworthy, and professional (vs. the
        // brighter startup indigo). Suits a mature trades / inspector audience.
        brand: {
          DEFAULT: "#1e3a5f",
          50: "#f1f5f9",
          100: "#e2e8f0",
          200: "#c7d5e3",
          300: "#9db4ca",
          400: "#5f7d9e",
          500: "#3b587a",
          600: "#294663",
          700: "#1e3a5f",
          800: "#172c47",
          900: "#101f33",
          dark: "#152538",
        },
      },
      boxShadow: {
        card: "0 1px 2px 0 rgb(16 24 40 / 0.04), 0 1px 3px 0 rgb(16 24 40 / 0.08)",
        soft: "0 1px 3px rgb(16 24 40 / 0.06), 0 4px 12px rgb(16 24 40 / 0.05)",
        lift: "0 8px 24px rgb(16 24 40 / 0.10)",
      },
      borderRadius: {
        // Slightly tighter, less playful corners for a more solid, serious feel.
        xl: "0.625rem",
        "2xl": "0.8125rem",
      },
      keyframes: {
        // Calmer, smaller motion — subtle, not bouncy.
        "fade-in": { from: { opacity: "0", transform: "translateY(2px)" }, to: { opacity: "1", transform: "translateY(0)" } },
        "slide-up": { from: { opacity: "0", transform: "translateY(6px)" }, to: { opacity: "1", transform: "translateY(0)" } },
      },
      animation: {
        "fade-in": "fade-in 0.15s ease-out",
        "slide-up": "slide-up 0.18s ease-out",
      },
    },
  },
  plugins: [],
};

export default config;
