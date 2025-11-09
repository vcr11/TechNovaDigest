import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./style.css";
import "./styles/globals.css";

// Register service worker for offline support
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js')
      .then(registration => {
        console.log('SW registered: ', registration);
      })
      .catch(registrationError => {
        console.log('SW registration failed: ', registrationError);
      });
  });
}

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);

// Add basic focus styles for keyboard navigation
const style = document.createElement('style');
style.textContent = `
  .focus\\:ring-2:focus {
    outline: 2px solid #00C39A;
    outline-offset: 2px;
  }
`;
document.head.appendChild(style);
