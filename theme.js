(function () {
    const STORAGE_KEY = "atmoquant-theme";

    function getPreferredTheme() {
        const saved = localStorage.getItem(STORAGE_KEY);
        if (saved === "dark" || saved === "light") {
            return saved;
        }
        if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
            return "dark";
        }
        return "light";
    }

    function applyTheme(theme) {
        document.documentElement.setAttribute("data-theme", theme);
        const btn = document.getElementById("theme-toggle");
        if (btn) {
            const isDark = theme === "dark";
            btn.setAttribute("aria-pressed", String(isDark));
            btn.innerHTML = isDark
                ? '<span class="theme-icon" aria-hidden="true"></span><span>Light</span>'
                : '<span class="theme-icon" aria-hidden="true"></span><span>Dark</span>';
        }
        window.dispatchEvent(new CustomEvent("themechange", { detail: { theme } }));
    }

    // Apply immediately to avoid flash of unstyled theme
    applyTheme(getPreferredTheme());

    document.addEventListener("DOMContentLoaded", () => {
        applyTheme(getPreferredTheme());
        const btn = document.getElementById("theme-toggle");
        if (btn) {
            btn.addEventListener("click", () => {
                const current = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
                const next = current === "dark" ? "light" : "dark";
                localStorage.setItem(STORAGE_KEY, next);
                applyTheme(next);
            });
        }
    });
})();
