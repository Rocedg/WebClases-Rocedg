// Automatic translation with Google, only for students who choose Catalan or English in
// Ajustes. In Spanish nothing is loaded and nothing is sent to Google.
// Google reads the language from its own cookie: "googtrans=/es/ca".
(function () {
    const COOKIE = 'googtrans';
    const LANGUAGES = ['ca', 'en'];

    function chosen() {
        const match = document.cookie.match(/(?:^|; )googtrans=(?:%2F|\/)es(?:%2F|\/)(\w+)/);
        return match && LANGUAGES.includes(match[1]) ? match[1] : 'es';
    }

    function choose(language) {
        // Google may repeat the cookie for the whole domain, so both are removed first.
        const expired = COOKIE + '=; path=/; max-age=0';
        document.cookie = expired;
        document.cookie = expired + '; domain=' + location.hostname;
        if (language !== 'es') {
            document.cookie = COOKIE + '=/es/' + language + '; path=/; max-age=31536000; samesite=lax';
        }
        location.reload();
    }

    window.startGoogleTranslation = function () {
        new google.translate.TranslateElement(
            {pageLanguage: 'es', includedLanguages: LANGUAGES.join(','), autoDisplay: false},
            'google-translation'
        );
    };

    async function translate() {
        // The formulas are drawn first, so that Google never sees their source code.
        try { await window.MathJax?.startup?.promise; } catch (error) { /* Translate anyway. */ }
        document.querySelectorAll('mjx-container').forEach(function (formula) {
            formula.classList.add('notranslate');
        });
        const script = document.createElement('script');
        script.src = 'https://translate.google.com/translate_a/element.js?cb=startGoogleTranslation';
        document.head.append(script);
    }

    document.querySelectorAll('input[name="language"]').forEach(function (input) {
        input.checked = input.value === chosen();
        input.addEventListener('change', function () { choose(input.value); });
    });
    document.querySelector('[data-translation-off]').addEventListener('click', function () { choose('es'); });

    if (chosen() !== 'es') {
        document.querySelector('[data-translation-note]').hidden = false;
        window.addEventListener('load', translate);
    }
})();
