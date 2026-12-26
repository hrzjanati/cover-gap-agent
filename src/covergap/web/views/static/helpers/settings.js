/** Choices kept in this browser. They still work for the visit when storage is blocked. */

const read = key => {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
};
const write = (key, value) => {
  try {
    localStorage.setItem(key, value);
  } catch { /* nothing to do: the choice lasts until the page closes */ }
};

export const savedLanguage = () => read('language');
export const saveLanguage = code => write('language', code);

export function isDark() {
  const chosen = document.documentElement.style.colorScheme;
  return chosen ? chosen === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
}

export function toggleTheme() {
  const theme = isDark() ? 'light' : 'dark';
  document.documentElement.style.colorScheme = theme;
  write('theme', theme);
}
