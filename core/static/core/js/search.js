(() => {
    const search = document.querySelector('#question-search');
    const input = search.querySelector('input');
    const results = search.querySelector('#search-results');
    let timer;
    let pending;

    function reset() {
        clearTimeout(timer);
        pending?.abort();
        results.replaceChildren();
        results.hidden = true;
    }

    async function suggest(query) {
        const controller = new AbortController();
        pending = controller;
        const url = new URL(search.dataset.url, location.origin);
        url.searchParams.set('q', query);
        try {
            const response = await fetch(url, {signal: controller.signal});
            if (!response.ok) return;
            const data = await response.json();
            if (controller.signal.aborted) return;

            for (const item of data.results) {
                const link = document.createElement('a');
                link.className = 'list-group-item list-group-item-action';
                link.href = item.url;
                link.textContent = item.title;
                results.append(link);
            }
            if (!data.results.length) {
                const message = document.createElement('span');
                message.className = 'list-group-item text-muted';
                message.textContent = 'Вопросы не найдены';
                results.append(message);
            }
            results.hidden = false;
        } catch (error) {
            if (!controller.signal.aborted) console.error('Ошибка поиска', error);
        }
    }

    input.addEventListener('input', () => {
        reset();
        const query = input.value.trim();
        if (query.length >= 2) timer = setTimeout(() => suggest(query), 300);
    });
    search.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') {
            reset();
            input.focus();
        }
    });
    search.addEventListener('focusout', (event) => {
        if (!search.contains(event.relatedTarget)) reset();
    });
})();
