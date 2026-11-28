// Interface translations. Content from the API (statements, topics, ideologies)
// is translated server-side in locales/<lang>.json at the project root.
import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import en from "./locales/en.json";
import ptPT from "./locales/pt-PT.json";
import esPE from "./locales/es-PE.json";
import { setApiLanguage } from "./api";

export const LANGUAGES = { en: "English", "pt-PT": "Português", "es-PE": "Español" } as const;
export type Language = keyof typeof LANGUAGES;
const LANG_KEY = "political-avatar.lang";

function detect(): Language {
  try {
    const saved = localStorage.getItem(LANG_KEY);
    if (saved && saved in LANGUAGES) return saved as Language;
  } catch { /* storage unavailable */ }
  for (const lang of navigator.languages ?? [navigator.language]) {
    const base = lang.toLowerCase().split("-")[0];
    if (base === "pt") return "pt-PT";
    if (base === "es") return "es-PE";
    if (base === "en") return "en";
  }
  return "en";
}

export function setLanguage(lang: Language) {
  try { localStorage.setItem(LANG_KEY, lang); } catch { /* storage unavailable */ }
  setApiLanguage(lang);
  document.documentElement.lang = lang;
  return i18n.changeLanguage(lang);
}

const initial = detect();
setApiLanguage(initial);
document.documentElement.lang = initial;

i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, "pt-PT": { translation: ptPT }, "es-PE": { translation: esPE } },
  lng: initial,
  fallbackLng: "en",
  interpolation: { escapeValue: false }, // React already escapes
  returnObjects: true,
});

export default i18n;
