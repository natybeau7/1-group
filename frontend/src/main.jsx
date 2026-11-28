import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import AdminPage from "./admin/AdminPage";
import VoiceAssistant from "./student/VoiceAssistant";
import "./styles.css";

function App() {
  return (
    <BrowserRouter>
      <header className="site-header">
        <div className="brand-lockup">
          <img src="/hawassa-logo.jpg" alt="Hawassa University seal" />
          <div>
            <p className="brand">Hawassa University</p>
            <p className="brand-sub">Campus document assistant</p>
          </div>
        </div>
        <nav aria-label="Primary">
          <NavLink to="/assistant">Assistant</NavLink>
          <NavLink to="/admin">Admin</NavLink>
        </nav>
      </header>
      <Routes>
        <Route path="/" element={<VoiceAssistant />} />
        <Route path="/assistant" element={<VoiceAssistant />} />
        <Route path="/admin" element={<AdminPage />} />
      </Routes>
    </BrowserRouter>
  );
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
