import { Link, NavLink, Outlet } from "react-router-dom";
import { BrandMark } from "../components/ui";
import { useLanguage } from "../i18n/LanguageContext";
import type { Language } from "../types/api";

const languages: { code: Language; label: string }[] = [
  { code: "en", label: "EN" },
  { code: "hi", label: "हिं" },
];

export default function AppLayout() {
  const { lang, setLang, t } = useLanguage();

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `rounded-md px-3 py-1.5 text-sm font-medium transition ${
      isActive ? "bg-navy-900 text-ivory" : "text-navy-900 hover:bg-surface"
    }`;

  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-navy-900/10 bg-ivory">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-5 py-3">
          <Link to="/" aria-label="SAMJHLY home">
            <BrandMark />
          </Link>

          <nav className="flex items-center gap-1" aria-label="Main">
            <NavLink to="/dashboard" className={linkClass}>
              {t("nav.dashboard")}
            </NavLink>
            <NavLink to="/upload" className={linkClass}>
              {t("nav.upload")}
            </NavLink>
          </nav>

          <div
            role="group"
            aria-label={t("common.language")}
            className="flex overflow-hidden rounded-md border border-navy-900/20"
          >
            {languages.map(({ code, label }) => (
              <button
                key={code}
                type="button"
                aria-pressed={lang === code}
                onClick={() => setLang(code)}
                className={`px-3 py-1.5 text-sm font-semibold transition ${
                  lang === code ? "bg-saffron text-white" : "bg-ivory text-navy-900 hover:bg-surface"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl flex-1 px-5 py-8">
        <Outlet />
      </main>

      <footer className="border-t border-navy-900/10">
        <div className="mx-auto max-w-5xl px-5 py-4 text-sm text-muted">{t("footer.text")}</div>
      </footer>
    </div>
  );
}