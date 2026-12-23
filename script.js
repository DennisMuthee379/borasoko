// Soko Bora chat. Topic buttons answer instantly from data loaded once;
// typed questions go to the backend. English and Kiswahili.
(() => {
    const { el } = SB;
    const chat = document.getElementById('chatContent');
    const suggestions = document.getElementById('suggestions');
    const form = document.getElementById('chatForm');
    const input = document.getElementById('messageInput');
    const statusDot = document.getElementById('statusDot');
    const statusText = document.getElementById('statusText');
    const langButton = document.getElementById('langButton');

    const S = {
        en: {
            welcome: 'Welcome to Soko Bora Supermarket Customer Help Desk!\nTap a topic below or type your question.',
            placeholder: 'Ask anything, e.g. where is my order?', today: 'Today', status: 'Customer Help Desk',
            reconnecting: 'Reconnecting…', offline: "Sorry, the help desk isn't reachable right now. Please try again in a moment.",
            allTopics: 'Here is everything I can help with:', helpful: 'Was this helpful?', yes: 'Yes', no: 'No',
            thanks: 'Thanks for the feedback!', shop: 'Open online shop', switchTo: 'SW',
            order: 'Order', qty: 'Quantity', placing: 'Placing…', orderPlaced: 'Order placed!', orderNumber: 'Your order number', popular: 'Popular items:', left: n => `${n} left`,
            orderNo: 'Order number (e.g. SB1001)', last4: 'Last 4 digits of your phone', check: 'Check order',
            name: 'Your name', contact: 'Phone or email', message: 'How can we help?', send: 'Send message',
            phoneM: 'Phone number (M-Pesa)', address: 'Delivery address',
        },
        sw: {
            welcome: 'Karibu kwenye Huduma kwa Wateja ya Soko Bora Supermarket!\nChagua mada hapa chini au andika swali lako.',
            placeholder: 'Uliza chochote, mf. agizo langu liko wapi?', today: 'Leo', status: 'Huduma kwa Wateja',
            reconnecting: 'Inaunganisha tena…', offline: 'Samahani, huduma haipatikani kwa sasa. Tafadhali jaribu tena baadaye kidogo.',
            allTopics: 'Haya ndiyo mambo ninayoweza kusaidia:', helpful: 'Je, hii ilisaidia?', yes: 'Ndiyo', no: 'Hapana',
            thanks: 'Asante kwa maoni yako!', shop: 'Fungua duka la mtandaoni', switchTo: 'EN',
            order: 'Agiza', qty: 'Idadi', placing: 'Inaweka…', orderPlaced: 'Agizo limewekwa!', orderNumber: 'Namba ya agizo lako', popular: 'Bidhaa maarufu:', left: n => `Zimebaki ${n}`,
            orderNo: 'Namba ya agizo (mf. SB1001)', last4: 'Tarakimu 4 za mwisho za simu', check: 'Angalia agizo',
            name: 'Jina lako', contact: 'Simu au barua pepe', message: 'Tukusaidie vipi?', send: 'Tuma ujumbe',
            phoneM: 'Namba ya simu (M-Pesa)', address: 'Anwani ya kuletewa',
        },
    };
    const t = key => S[SB.lang][key];

    const topics = new Map();
    let menu = [];
    let busy = false;

    // ---------- helpers ----------
    const tTitle = tp => (SB.lang === 'sw' ? tp.title_sw : tp.title) || tp.title;
    const tAnswer = tp => (SB.lang === 'sw' ? tp.answer_sw : tp.answer) || tp.answer;
    const asItems = list => list.map(r => (typeof r === 'string'
        ? { id: r, title: topics.has(r) ? tTitle(topics.get(r)) : r } : r));
    const scrollDown = () => requestAnimationFrame(() => { chat.scrollTop = chat.scrollHeight; });
    const now = () => new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    function chips(list, cls) {
        return el('div', { class: cls }, asItems(list).map(i =>
            el('button', { type: 'button', 'data-topic': i.id }, i.title)));
    }

    function makeForm(kind) {
        const track = kind === 'track_order';
        const fields = track
            ? [['order_no', t('orderNo')], ['last4', t('last4')]]
            : [['name', t('name')], ['contact', t('contact')], ['message', t('message'), true]];
        const btn = el('button', { type: 'submit' }, track ? t('check') : t('send'));
        const f = el('form', { class: 'mini-form' },
            fields.map(([name, ph, big]) => el(big ? 'textarea' : 'input',
                { name, placeholder: ph, required: true, maxlength: big ? 1000 : 80, rows: big ? 3 : null })),
            btn);
        f.addEventListener('submit', async e => {
            e.preventDefault();
            btn.disabled = true;
            try {
                const body = { ...Object.fromEntries(new FormData(f)), lang: SB.lang };
                const data = await SB.post(track ? '/api/order' : '/api/handoff', body);
                addBot(data.answer || data.error || t('offline'), { related: data.ok ? [] : menu });
                if (data.ok) f.remove();
            } catch {
                addBot(t('offline'), { related: menu });
            } finally { btn.disabled = false; }
        });
        return f;
    }

    // ---------- products you can order inside the chat ----------
    function productCard(p) {
        const holder = el('div', { class: 'product-card' });
        const showButton = () => holder.replaceChildren(
            el('div', {}, el('strong', {}, p.name), el('div', { class: 'muted-line' }, `${p.unit} · ${SB.kes(p.price)}`)),
            el('button', { type: 'button', class: 'order-btn', onclick: showForm }, t('order')));
        function showForm() {
            const qty = el('input', { name: 'qty', type: 'number', min: 1, max: Math.min(p.stock, 50), value: 1, required: true, 'aria-label': t('qty') });
            const err = el('p', { class: 'form-error' });
            const btn = el('button', { type: 'submit' }, t('order'));
            const f = el('form', { class: 'mini-form' },
                el('strong', {}, `${p.name} (${p.unit}) · ${SB.kes(p.price)}`),
                el('label', { class: 'qty-row' }, t('qty'), qty),
                el('input', { name: 'name', placeholder: t('name'), required: true, maxlength: 80, autocomplete: 'name' }),
                el('input', { name: 'phone', placeholder: t('phoneM'), required: true, maxlength: 20, type: 'tel', autocomplete: 'tel' }),
                el('textarea', { name: 'address', placeholder: t('address'), required: true, maxlength: 200, rows: 2 }),
                err, btn);
            f.addEventListener('submit', async e => {
                e.preventDefault();
                btn.disabled = true; btn.textContent = t('placing'); err.textContent = '';
                try {
                    const v = Object.fromEntries(new FormData(f));
                    const data = await SB.post('/api/checkout', {
                        name: v.name, phone: v.phone, address: v.address, lang: SB.lang,
                        items: [{ id: p.id, qty: Number(v.qty) }] });
                    if (!data.ok) { err.textContent = data.error || t('offline'); return; }
                    holder.replaceChildren(el('div', {}, el('strong', {}, t('orderPlaced')), ' ' + p.name));
                    addBot(`${t('orderNumber')}: ${data.order_no}\n\n${data.instructions}`, { related: ['track_order', 'payment'] });
                } catch { err.textContent = t('offline'); }
                finally { btn.disabled = false; btn.textContent = t('order'); }
            });
            holder.replaceChildren(f);
        }
        showButton();
        return holder;
    }

    function productList(list) {
        return el('div', { class: 'product-list' }, list.map(productCard));
    }

    function feedbackRow(topicId) {
        const row = el('div', { class: 'feedback' }, t('helpful'));
        for (const [label, value] of [[t('yes'), true], [t('no'), false]]) {
            row.append(el('button', {
                type: 'button',
                onclick: () => {
                    SB.post('/api/feedback', { topic: topicId, helpful: value, lang: SB.lang }).catch(() => {});
                    row.replaceChildren(t('thanks'));
                },
            }, label));
        }
        return row;
    }

    // ---------- messages ----------
    function addMessage(text, who, opts = {}) {
        const bubble = el('div', { class: `message ${who}-message` }, el('p', {}, text));
        if (opts.action) bubble.append(makeForm(opts.action));
        if (opts.products && opts.products.length) bubble.append(productList(opts.products));
        if (opts.link) bubble.append(el('a', { class: 'action-link', href: opts.link }, t('shop')));
        if (opts.related && opts.related.length) bubble.append(chips(opts.related, 'related'));
        if (opts.topicId) bubble.append(feedbackRow(opts.topicId));
        bubble.append(el('span', { class: 'message-time' }, now()));
        const row = el('div', { class: `message-row ${who}-row` },
            who === 'bot' ? el('div', { class: 'avatar', 'aria-hidden': 'true' }, 'SB') : null, bubble);
        chat.append(row);
        scrollDown();
        return row;
    }
    const addBot = (text, opts) => addMessage(text, 'bot', opts);

    function showTyping() {
        const row = el('div', { class: 'message-row bot-row' },
            el('div', { class: 'avatar', 'aria-hidden': 'true' }, 'SB'),
            el('div', { class: 'message bot-message typing', 'aria-label': 'Typing' }, el('span'), el('span'), el('span')));
        chat.append(row);
        scrollDown();
        return row;
    }

    function setOnline(ok) {
        statusDot.classList.toggle('offline', !ok);
        statusText.textContent = ok ? t('status') : t('reconnecting');
    }

    function applyLanguage() {
        document.documentElement.lang = SB.lang;
        input.placeholder = t('placeholder');
        langButton.textContent = t('switchTo');
        document.getElementById('chatDate').textContent = t('today');
        setOnline(!statusDot.classList.contains('offline'));
        if (menu.length) suggestions.replaceChildren(...chips(menu, 'x').children);
    }

    // ---------- backend ----------
    async function loadTopics() {
        try {
            const res = await fetch('/api/topics');
            if (!res.ok) throw new Error(res.status);
            const data = await res.json();
            data.topics.forEach(tp => topics.set(tp.id, tp));
            menu = data.menu;
            applyLanguage();
            setOnline(true);
        } catch { setOnline(false); }
    }

    function answerTopic(id) {
        const tp = topics.get(id);
        if (!tp) return sendText(id);
        addMessage(tTitle(tp), 'user');
        const row = addBot(tAnswer(tp), { related: tp.related, action: tp.action, link: tp.link, topicId: id });
        if (id === 'shop') showPopular(row);
        fetch('/api/log', {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, keepalive: true,
            body: JSON.stringify({ topic: id, lang: SB.lang }),
        }).catch(() => {});
    }

    async function showPopular(row) {
        try {
            const data = await SB.get('/api/products');
            const list = (data.products || []).slice(0, 5);
            if (!list.length) return;
            const bubble = row.querySelector('.message');
            bubble.insertBefore(el('p', { class: 'popular' }, t('popular')), bubble.querySelector('.action-link'));
            bubble.insertBefore(productList(list), bubble.querySelector('.action-link'));
            scrollDown();
        } catch { /* shop link still works */ }
    }

    async function sendText(text) {
        text = text.trim();
        if (!text || busy) return;
        busy = true;
        addMessage(text, 'user');
        input.value = '';
        const typing = showTyping();
        const timer = new AbortController();
        const kill = setTimeout(() => timer.abort(), 8000);
        try {
            const res = await fetch('/api/chat', {
                method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: timer.signal,
                body: JSON.stringify({ message: text, lang: SB.lang }),
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok && !data.error) throw new Error(res.status);
            setOnline(true);
            typing.remove();
            addBot(data.error || data.answer, { related: data.related || [], action: data.action, link: data.link, topicId: data.id, products: data.products });
        } catch {
            typing.remove();
            setOnline(false);
            addBot(t('offline'), { related: menu });
        } finally {
            clearTimeout(kill);
            busy = false;
            input.focus();
        }
    }

    function resetChat() {
        chat.replaceChildren(el('div', { class: 'chat-date', id: 'chatDate' }, t('today')));
        addBot(t('welcome'));
    }

    // ---------- wiring ----------
    document.addEventListener('click', e => {
        const b = e.target.closest('[data-topic]');
        if (b) answerTopic(b.dataset.topic);
    });
    form.addEventListener('submit', e => { e.preventDefault(); sendText(input.value); });
    document.getElementById('clearChat').addEventListener('click', resetChat);
    document.getElementById('menuButton').addEventListener('click', () => {
        const all = [...topics.values()].map(tp => ({ id: tp.id, title: tTitle(tp) }));
        addBot(t('allTopics'), { related: all.length ? all : menu });
    });
    langButton.addEventListener('click', () => { SB.setLang(SB.lang === 'en' ? 'sw' : 'en'); applyLanguage(); });

    applyLanguage();
    resetChat();
    loadTopics();
})();
