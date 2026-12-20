(() => {
    const list = document.querySelector('#answer-list');
    if (!list || typeof Centrifuge === 'undefined') return;

    const notice = document.querySelector('#new-answer-notice');
    const count = document.querySelector('#answer-count');
    const pagination = document.querySelector('#answer-pagination');
    const socket = new URL(list.dataset.wsPath, location.href);
    socket.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';

    const client = new Centrifuge(socket.href, {
        getToken: async () => {
            const response = await fetch(list.dataset.tokenUrl);
            if (!response.ok) throw new Error('Не удалось получить токен WebSocket');
            return (await response.json()).token;
        },
    });
    const subscription = client.newSubscription(list.dataset.channel);
    let queue = Promise.resolve();

    async function showAnswer(id) {
        if (document.getElementById('answer-' + id)) return;
        const url = list.dataset.answerUrl.replace(/0\/$/, id + '/');
        const response = await fetch(url);
        if (!response.ok) throw new Error('Не удалось загрузить новый ответ');
        const data = await response.json();
        document.querySelector('#no-answers')?.remove();
        list.insertAdjacentHTML('beforeend', data.answer);
        count.textContent = data.count;
        pagination.innerHTML = data.pagination;
    }

    subscription.on('publication', ({data}) => {
        if (list.dataset.page !== '1') {
            notice.hidden = false;
            return;
        }
        if (!/^\d+$/.test(data.answer_id)) return;
        queue = queue.then(() => showAnswer(data.answer_id)).catch(() => {
            notice.hidden = false;
        });
    });
    subscription.subscribe();
    client.connect();
})();
