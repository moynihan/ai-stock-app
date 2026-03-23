import type { Config } from 'tailwindcss'
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#13111c",
        "bg-card": "#1a1728",
        "bg-border": "#2d2640",
        accent: "#7c3aed",
        "accent-light": "#a78bfa",
        gain: "#4ade80",
        loss: "#f87171",
        muted: "#94a3b8",
      },
    },
  },
  plugins: [],
} satisfies Config
