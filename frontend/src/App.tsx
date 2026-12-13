import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { LanguageProvider } from "./i18n/LanguageContext";
import AppLayout from "./layouts/AppLayout";
import DashboardPage from "./pages/DashboardPage";
import DevCheck from "./pages/DevCheck";
import DocumentPage from "./pages/DocumentPage";
import LandingPage from "./pages/LandingPage";
import UploadPage from "./pages/UploadPage";

export default function App() {
  return (
    <LanguageProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route element={<AppLayout />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/upload" element={<UploadPage />} />
            <Route path="/documents/:documentId" element={<DocumentPage />} />
            <Route path="/dev-check" element={<DevCheck />} />
          </Route>
          <Route path="/home" element={<Navigate to="/" replace />} />
          <Route path="*" element={<p className="p-8">Page not found.</p>} />
        </Routes>
      </BrowserRouter>
    </LanguageProvider>
  );
}