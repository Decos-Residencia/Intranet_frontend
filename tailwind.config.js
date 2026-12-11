/* Configuração do Tailwind (antes ficava inline no index.html, para a CDN "Play").
   O CSS é gerado por scripts/gerar-css.sh em assets/css/tailwind.css e versionado: o site não tem
   etapa de build na Vercel e não depende mais de serviço externo para ter estilo (spec 006, D-006). */
module.exports = {
  content: ["./index.html", "./src/**/*.js"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        wine: { DEFAULT: "#8E1B2E", 50: "#FCE9ED", 100: "#F7D6DD", 600: "#8E1B2E", 700: "#6E0F22", 800: "#5A0C1C" },
        crimson: { DEFAULT: "#C8102E", 500: "#C8102E" },
      },
      fontFamily: { sans: ["Public Sans", "system-ui", "sans-serif"] },
    },
  },
};
