/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: "#E31E24",
          dark: "#C41A1F",
          light: "#FDECEA",
        },
        ink: "#1F2328",
        body: "#2D2D2D",
        muted: "#6B7280",
        line: "#E8E8E8",
        sidebar: "#F8F8F8",
        success: { DEFAULT: "#10B981", bg: "#DEF7EC", text: "#03543F" },
        warning: { DEFAULT: "#F59E0B", bg: "#FEF3C7", text: "#713F12" },
        danger: { DEFAULT: "#EF4444", bg: "#FDE8E8", text: "#9B1C1C" },
        info: { DEFAULT: "#3B82F6", bg: "#EFF6FF", text: "#1E3A8A" },
        darkbg: "#121316",
        darksurface: "#1B1D21",
        darkline: "#2B2E33",
      },
      fontFamily: {
        sans: [
          "Inter",
          "Helvetica Neue",
          "Arial",
          "sans-serif",
        ],
      },
      boxShadow: {
        card: "0 1px 2px rgba(17, 17, 17, 0.04), 0 1px 6px rgba(17, 17, 17, 0.04)",
        pop: "0 10px 30px rgba(227, 30, 36, 0.16)",
      },
      keyframes: {
        scanline: {
          "0%": { transform: "translateY(-100%)" },
          "100%": { transform: "translateY(100%)" },
        },
        pulseRing: {
          "0%": { transform: "scale(0.9)", opacity: "0.9" },
          "70%": { transform: "scale(1.35)", opacity: "0" },
          "100%": { transform: "scale(1.35)", opacity: "0" },
        },
        rise: {
          "0%": { opacity: "0", transform: "translateY(6px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        fadeInUp: {
          "0%": { opacity: "0", transform: "translateY(12px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        scanline: "scanline 1.6s ease-in-out infinite",
        pulseRing: "pulseRing 1.8s cubic-bezier(0.2,0.6,0.4,1) infinite",
        rise: "rise 0.25s ease-out",
        fadeInUp: "fadeInUp 0.3s ease-out both",
      },
    },
  },
  plugins: [],
};
