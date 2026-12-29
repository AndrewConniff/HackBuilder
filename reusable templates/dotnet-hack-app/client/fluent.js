import { setTheme } from "@fluentui/web-components";
import { webDarkTheme, webLightTheme } from "@fluentui/tokens";
import "@fluentui/web-components/button.js";
import "@fluentui/web-components/badge.js";
import "@fluentui/web-components/tooltip.js";

const preference = window.matchMedia("(prefers-color-scheme: dark)");
const applyTheme = () => setTheme(preference.matches ? webDarkTheme : webLightTheme);
applyTheme();
preference.addEventListener("change", applyTheme);
