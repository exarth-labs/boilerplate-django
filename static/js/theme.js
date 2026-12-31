/* Light theme, or dark when the person chose it. Loaded in <head> without defer, so the page never flashes the wrong colours. */
(function () {
    'use strict';
    const KEY = 'theme';

    function stored() {
        try {
            return localStorage.getItem(KEY) === 'dark' ? 'dark' : 'light';
        } catch (error) {
            return 'light';  // storage is blocked
        }
    }

    function apply(theme) {
        document.documentElement.setAttribute('data-bs-theme', theme);
        const meta = document.querySelector('meta[name="color-scheme"]');
        if (meta) meta.content = theme;
    }

    apply(stored());
    window.addEventListener('storage', function (event) {
        if (event.key === KEY || event.key === null) apply(stored());
    });
    document.addEventListener('click', function (event) {
        const button = event.target.closest('[data-theme-choice]');
        if (!button) return;
        const theme = button.dataset.themeChoice;
        try {
            localStorage.setItem(KEY, theme);
        } catch (error) { /* storage is blocked: the choice lasts until the next page */ }
        apply(theme);
    });
})();
