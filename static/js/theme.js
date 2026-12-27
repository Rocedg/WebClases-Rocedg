// Light, dark or like the device. It runs in <head>, before anything is drawn, so the page
// never flashes in the other colours. The choice is kept in this browser only.
(function () {
    const KEY = 'theme';
    const device = window.matchMedia('(prefers-color-scheme: dark)');

    function chosen() {
        try { return localStorage.getItem(KEY) || 'light'; } catch (error) { return 'light'; }
    }

    function apply() {
        const theme = chosen();
        const dark = theme === 'dark' || (theme === 'auto' && device.matches);
        document.documentElement.dataset.bsTheme = dark ? 'dark' : 'light';
    }

    apply();
    device.addEventListener('change', apply);
    window.addEventListener('storage', apply);

    // Paper is always light.
    window.addEventListener('beforeprint', function () {
        document.documentElement.dataset.bsTheme = 'light';
    });
    window.addEventListener('afterprint', apply);

    document.addEventListener('DOMContentLoaded', function () {
        document.querySelectorAll('input[name="theme"]').forEach(function (input) {
            input.checked = input.value === chosen();
            input.addEventListener('change', function () {
                try { localStorage.setItem(KEY, input.value); } catch (error) { /* Only for this page. */ }
                apply();
            });
        });
    });
})();
