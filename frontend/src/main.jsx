import React from "react";
import { createRoot } from "react-dom/client";
import App from "./features/account/Account.jsx";
import WorkspaceMotion from "./components/WorkspaceMotion.jsx";
import "@fontsource-variable/dm-sans";
import "./styles/styles.css";
import "./styles/workspace.css";
import "./styles/chart-colors.css";
import "./styles/phone.css";

import "./styles/sales.css";
import "./styles/charts.css";
import "./styles/workspace-upgrade.css";
import "./styles/workspace-dialogs.css";
import { TextSizeProvider } from "./components/Accessibility";
import "./styles/accessibility.css";

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <TextSizeProvider><App /></TextSizeProvider>
    <WorkspaceMotion />
  </React.StrictMode>
);
