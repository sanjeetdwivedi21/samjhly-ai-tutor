
import { useEffect, useState } from "react";
import {
  FileSearch,
  Languages,
  PenLine,
  Quote,
  Target,
  Upload,
  ArrowRight,
  LayoutDashboard,
} from "lucide-react";
import { getHealth } from "../api/client";
import { Link } from "react-router-dom";

type BackendStatus = "checking" | "online" | "offline";

const steps = [
  { icon: Upload, title: "Upload", text: "Add a PDF, paste your notes, or share a webpage." },
  { icon: FileSearch, title: "Understand", text: "SAMJHLY finds the topics that your material actually covers." },
  { icon: PenLine, title: "Answer", text: "Write answers in your own words, in English or Hindi." },
  { icon: Target, title: "Improve", text: "See what you missed and practice your weak topics." },
];

const features = [
  {
    icon: Quote,
    title: "Evidence from your material",
    text: "Every evaluation points to the exact quotation and page it is based on.",
  },
  {
    icon: Target,
    title: "Weak topic tracking",
    text: "Your attempts are tracked per topic so practice goes where it is needed.",
  },
  {
    icon: Languages,
    title: "English and Hindi",
    text: "Get questions and feedback in the language you are comfortable with.",
  },
];

export default function LandingPage() {
  const [status, setStatus] = useState<BackendStatus>("checking");

  useEffect(() => {
    getHealth()
      .then(() => setStatus("online"))
      .catch(() => setStatus("offline"));
  }, []);

  const statusLabel = {
    checking: "Checking server…",
    online: "Server online",
    offline: "Server not reachable",
  }[status];

  const dotColor = {
    checking: "bg-muted",
    online: "bg-green-600",
    offline: "bg-red-600",
  }[status];

  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-navy-900/10">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-5 py-4">
          <Link to="/" className="text-xl font-bold tracking-wide text-navy-900">
            SAMJH<span className="text-saffron">LY</span>
          </Link>

          <div className="flex items-center gap-4">
            <Link
              to="/dashboard"
              className="hidden sm:inline-flex items-center gap-2 text-sm font-semibold text-navy-900 hover:text-saffron-dark"
            >
              <LayoutDashboard size={17} />
              Dashboard
            </Link>

            <span className="flex items-center gap-2 text-sm text-muted">
              <span className={`inline-block h-2.5 w-2.5 rounded-full ${dotColor}`} />
              {statusLabel}
            </span>
          </div>
        </div>
      </header>

      <main className="flex-1">
        <section className="mx-auto max-w-5xl px-5 py-16 sm:py-24">
          <p className="mb-3 text-sm font-semibold uppercase tracking-widest text-saffron-dark">
            Your personal AI study tutor
          </p>

          <h1 className="max-w-3xl text-4xl font-bold leading-tight text-navy-900 sm:text-6xl">
            Don&rsquo;t just read. Understand.
          </h1>

          <p className="mt-5 max-w-2xl text-lg text-muted">
            Turn your study material into a personal tutor that tests what you truly understand.
          </p>

          <div className="mt-8 flex flex-wrap gap-3">
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-6 py-3 font-semibold text-ivory transition hover:bg-navy-700"
            >
              Get Started
              <ArrowRight size={18} />
            </Link>

            <Link
              to="/upload"
              className="inline-flex items-center gap-2 rounded-lg border border-navy-900 px-6 py-3 font-semibold text-navy-900 transition hover:bg-surface"
            >
              <Upload size={18} />
              Upload Your Material
            </Link>
          </div>

          <a
            href="#how-it-works"
            className="mt-5 inline-block text-sm font-semibold text-saffron-dark hover:underline"
          >
            See how it works ↓
          </a>
        </section>

        <section id="how-it-works" className="bg-surface">
          <div className="mx-auto max-w-5xl px-5 py-14">
            <h2 className="mb-8 text-2xl font-bold text-navy-900">
              How it works
            </h2>

            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {steps.map(({ icon: Icon, title, text }, index) => (
                <div key={title} className="rounded-lg bg-ivory p-5">
                  <div className="mb-3 flex items-center gap-2 text-saffron-dark">
                    <Icon size={20} />
                    <span className="text-sm font-semibold">
                      Step {index + 1}
                    </span>
                  </div>
                  <h3 className="mb-1 font-semibold text-navy-900">{title}</h3>
                  <p className="text-sm text-muted">{text}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-5xl px-5 py-14">
          <h2 className="mb-8 text-2xl font-bold text-navy-900">
            Built to check real understanding
          </h2>

          <div className="grid gap-5 sm:grid-cols-3">
            {features.map(({ icon: Icon, title, text }) => (
              <div key={title} className="border-l-4 border-saffron pl-4">
                <div className="mb-2 flex items-center gap-2 text-navy-900">
                  <Icon size={18} />
                  <h3 className="font-semibold">{title}</h3>
                </div>
                <p className="text-sm text-muted">{text}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-navy-900/10">
        <div className="mx-auto max-w-5xl px-5 py-5 text-sm text-muted">
          SAMJHLY &middot; Hackathon build in progress
        </div>
      </footer>
    </div>
  );
}
