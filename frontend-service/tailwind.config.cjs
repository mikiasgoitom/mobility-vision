module.exports = {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#f4efe6",
        ink: "#1f2228",
        tide: "#0b6e99",
        algae: "#14796f",
        ember: "#cf5a2e",
      },
      fontFamily: {
        sans: ["'Space Grotesk'", "system-ui", "sans-serif"],
        mono: ["'IBM Plex Mono'", "ui-monospace", "monospace"],
      },
      boxShadow: {
        panel: "0 12px 30px rgba(31, 34, 40, 0.14)",
      },
    },
  },
  plugins: [],
};
