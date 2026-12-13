import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";

document.documentElement.dataset.platform = "windows";
document.documentElement.setAttribute("data-theme", "dark");

ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
