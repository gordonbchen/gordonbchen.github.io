// Apply the saved theme before the page paints. Light is the default.
(() => {
  const root = document.documentElement;
  root.dataset.theme = 'light';
  try {
    if (localStorage.getItem('theme') === 'dark') root.dataset.theme = 'dark';
  } catch { /* The toggle still works when browser storage is unavailable. */ }

  document.addEventListener('DOMContentLoaded', () => {
    const button = document.querySelector('#theme-toggle');
    if (!button) return;
    function update() {
      const light = root.dataset.theme === 'light';
      button.setAttribute('aria-pressed', String(light));
      button.title = `Switch to ${light ? 'dark' : 'light'} theme`;
    }
    update();
    button.disabled = false;
    button.addEventListener('click', () => {
      const theme = root.dataset.theme === 'light' ? 'dark' : 'light';
      root.dataset.theme = theme;
      try { localStorage.setItem('theme', theme); } catch { /* Optional persistence. */ }
      update();
    });
  });
})();
