// Runs before the first paint, so a saved theme does not flash. helpers/settings.js saves it.
try {
  document.documentElement.style.colorScheme = localStorage.getItem('theme') ?? '';
} catch { /* storage is blocked: follow the system */ }
