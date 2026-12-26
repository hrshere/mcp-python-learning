import { createRoot } from "react-dom/client";
import { App } from "./App";
import { applyTokens } from "./tokens";
import "./styles.css";

applyTokens();
createRoot(document.getElementById("root")!).render(<App />);
