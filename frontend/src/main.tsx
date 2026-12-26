import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import Splash from "./components/splash/Splash";
import { I18nProvider } from "./i18n";
import "./styles/base.css";
import "./styles/page.css";
import "./styles/compare.css";
import "./styles/guide.css";
import "./styles/chat.css";
import "./styles/mark.css";
import "./styles/intro.css";
import "./styles/splash.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <I18nProvider>
      <App />
      <Splash />
    </I18nProvider>
  </StrictMode>,
);
