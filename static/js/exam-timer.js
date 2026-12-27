// Countdown of a whole exam. It is off until the student turns it on in the page of the
// exam, and it lives only in this browser, so it keeps running from one exercise to another.
(function () {
    const KEY = 'exam-timer';
    const bar = document.querySelector('[data-exam-timer-bar]');
    const card = document.querySelector('[data-exam-timer-switch]');
    if (!bar) return;

    function read() {
        try { return JSON.parse(localStorage.getItem(KEY)); } catch (error) { return null; }
    }

    function save(timer) {
        try {
            if (timer) localStorage.setItem(KEY, JSON.stringify(timer));
            else localStorage.removeItem(KEY);
        } catch (error) { /* A browser without storage simply has no timer. */ }
        render();
    }

    function render() {
        const timer = read();
        bar.hidden = !timer;
        if (card) card.querySelector('[data-exam-timer-input]').checked = Boolean(timer && timer.slug === card.dataset.slug);
        if (!timer) return;
        const left = Math.max(0, Math.round((timer.end - Date.now()) / 1000));
        const digits = [Math.floor(left / 3600), Math.floor(left / 60) % 60, left % 60];
        const link = bar.querySelector('[data-exam-timer-link]');
        link.textContent = timer.title;
        link.href = bar.dataset.examUrl.replace('SLUG', encodeURIComponent(timer.slug));
        bar.querySelector('[data-exam-timer-left]').textContent = left
            ? digits[0] + ':' + String(digits[1]).padStart(2, '0') + ':' + String(digits[2]).padStart(2, '0')
            : 'Se ha acabado el tiempo';
    }

    bar.querySelector('[data-exam-timer-stop]').addEventListener('click', function () { save(null); });
    if (card) {
        card.querySelector('[data-exam-timer-input]').addEventListener('change', function (event) {
            save(event.target.checked ? {
                slug: card.dataset.slug,
                title: card.dataset.title,
                end: Date.now() + Number(card.dataset.minutes) * 60000
            } : null);
        });
    }
    window.addEventListener('storage', render);
    window.addEventListener('pageshow', render);
    render();
    setInterval(render, 1000);
})();
