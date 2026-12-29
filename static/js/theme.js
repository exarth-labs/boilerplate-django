/* Light, dark or system theme. Loaded in <head> without defer, so the page never flashes the wrong colours. */
(function () {
    'use strict';
    const KEY = 'theme';
    const root = document.documentElement;
    const systemDark = window.matchMedia('(prefers-color-scheme: dark)');

    function stored() {
        try {
            const value = localStorage.getItem(KEY);
            return value === 'light' || value === 'dark' ? value : 'system';
        } catch (error) {
            return 'system';  // storage is blocked
        }
    }

    function markButtons(choice) {
        document.querySelectorAll('[data-theme-choice]').forEach(function (button) {
            const active = button.dataset.themeChoice === choice;
            button.setAttribute('aria-pressed', String(active));
            button.classList.toggle('active', active);
        });
    }

    function apply(choice) {
        const dark = choice === 'dark' || (choice === 'system' && systemDark.matches);
        root.setAttribute('data-bs-theme', dark ? 'dark' : 'light');
        const meta = document.querySelector('meta[name="color-scheme"]');
        if (meta) meta.content = choice === 'system' ? 'light dark' : choice;
        markButtons(choice);
    }

    apply(stored());
    systemDark.addEventListener('change', function () { apply(stored()); });
    window.addEventListener('storage', function (event) {
        if (event.key === KEY || event.key === null) apply(stored());
    });
    document.addEventListener('DOMContentLoaded', function () { markButtons(stored()); });
    document.addEventListener('click', function (event) {
        const button = event.target.closest('[data-theme-choice]');
        if (!button) return;
        const choice = button.dataset.themeChoice;
        try {
            if (choice === 'system') localStorage.removeItem(KEY);
            else localStorage.setItem(KEY, choice);
        } catch (error) { /* storage is blocked: the choice lasts until the next page */ }
        apply(choice);
    });
})();
