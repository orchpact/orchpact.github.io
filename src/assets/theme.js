// Apply the same preference before first paint on the homepage and documentation.
try {
  const theme = localStorage.getItem("orchpact-public-theme");
  if (theme === "light" || theme === "dark")
    document.documentElement.dataset.opTheme = theme;
} catch {
  /* Storage can be disabled. CSS follows the system preference. */
}
