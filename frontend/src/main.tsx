import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import "./index.css";
import Shell from "./App";
import Dashboard from "./pages/Dashboard";
import Monitoring from "./pages/Monitoring";
import AI from "./pages/AI";
import Diagnostic from "./pages/Diagnostic";
import Training from "./pages/Training";
import ImportPage from "./pages/Import";
import Recommendations from "./pages/Recommendations";
import Optimization from "./pages/Optimization";
import Settings from "./pages/Settings";
import About from "./pages/About";
import { ThemeProvider } from "./theme";
import { LangProvider } from "./i18n";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ThemeProvider>
      <LangProvider>
        <BrowserRouter>
        <Routes>
          <Route element={<Shell />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/monitoring" element={<Monitoring />} />
            <Route path="/ai" element={<AI />} />
            <Route path="/transponder/:id" element={<Diagnostic />} />
            <Route path="/training" element={<Training />} />
            <Route path="/import" element={<ImportPage />} />
            <Route path="/recommendations" element={<Recommendations />} />
            <Route path="/optimization" element={<Optimization />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="/about" element={<About />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
      </LangProvider>
    </ThemeProvider>
  </React.StrictMode>
);
