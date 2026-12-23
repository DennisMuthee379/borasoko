// Soko Bora online shop: browse, cart, checkout. Prices are re-checked on the server.
(() => {
    const { el } = SB;
    const S = {
        en: {
            title: 'Soko Bora Shop', help: 'Help', cart: 'Cart', search: 'Search products…', all: 'All',
            add: 'Add to cart', soldOut: 'Out of stock', left: n => `${n} left`, empty: 'Your cart is empty.',
            subtotal: 'Subtotal', delivery: 'Delivery', total: 'Total', close: 'Close', checkout: 'Place order',
            name: 'Your name', phone: 'Phone number (M-Pesa)', address: 'Delivery address',
            placing: 'Placing…', thanks: 'Order placed!', orderNo: 'Your order number', payTitle: 'How to pay',
            wa: 'Send payment details on WhatsApp', track: 'Track this order in Help (use the order number and last 4 digits of your phone).',
            another: 'Continue shopping', loadFail: 'Could not load products. Please try again.', none: 'No products found.',
            switchTo: 'SW', remove: 'Remove', net: 'Connection problem. Please try again.',
        },
        sw: {
            title: 'Duka la Soko Bora', help: 'Msaada', cart: 'Kikapu', search: 'Tafuta bidhaa…', all: 'Zote',
            add: 'Weka kikapuni', soldOut: 'Zimeisha', left: n => `Zimebaki ${n}`, empty: 'Kikapu chako ni tupu.',
            subtotal: 'Jumla ndogo', delivery: 'Kuletewa', total: 'Jumla', close: 'Funga', checkout: 'Weka agizo',
            name: 'Jina lako', phone: 'Namba ya simu (M-Pesa)', address: 'Anwani ya kuletewa',
            placing: 'Inaweka…', thanks: 'Agizo limewekwa!', orderNo: 'Namba ya agizo lako', payTitle: 'Jinsi ya kulipa',
            wa: 'Tuma maelezo ya malipo kwa WhatsApp', track: 'Fuatilia agizo hili kwenye Msaada (tumia namba ya agizo na tarakimu 4 za mwisho za simu).',
            another: 'Endelea kununua', loadFail: 'Imeshindwa kupakia bidhaa. Tafadhali jaribu tena.', none: 'Hakuna bidhaa.',
            switchTo: 'EN', remove: 'Ondoa', net: 'Tatizo la mtandao. Tafadhali jaribu tena.',
        },
    };
    const t = k => S[SB.lang][k];

    let products = [], cfg = { delivery_fee: 0, whatsapp: '' };
    let cart = {};
    let category = '', query = '';
    try { cart = JSON.parse(localStorage.getItem('sb_cart') || '{}') || {}; } catch { cart = {}; }
    const saveCart = () => { try { localStorage.setItem('sb_cart', JSON.stringify(cart)); } catch { /* ignore */ } };
    const byId = id => products.find(p => p.id === Number(id));
    const count = () => Object.values(cart).reduce((a, b) => a + b, 0);

    function setQty(id, qty) {
        const p = byId(id);
        if (!p) return;
        qty = Math.max(0, Math.min(qty, p.stock, 50));
        if (qty) cart[id] = qty; else delete cart[id];
        saveCart();
        renderGrid();
        renderCartButton();
        if (!document.getElementById('cart').hidden) renderCart();
    }

    function renderCartButton() {
        document.getElementById('cartButton').textContent = `${t('cart')} (${count()})`;
    }

    function renderStatic() {
        document.documentElement.lang = SB.lang;
        document.getElementById('title').textContent = t('title');
        document.getElementById('helpLink').textContent = t('help');
        document.getElementById('langButton').textContent = t('switchTo');
        document.getElementById('search').placeholder = t('search');
        renderCartButton();
    }

    function renderCats() {
        const cats = [...new Set(products.map(p => p.category))];
        document.getElementById('cats').replaceChildren(
            ...['', ...cats].map(c => el('button', {
                type: 'button', class: 'chip' + (c === category ? ' on' : ''),
                onclick: () => { category = c; renderCats(); renderGrid(); },
            }, c || t('all'))));
    }

    function renderGrid() {
        const q = query.toLowerCase();
        const list = products.filter(p => (!category || p.category === category) && (!q || p.name.toLowerCase().includes(q)));
        const grid = document.getElementById('grid');
        if (!list.length) { grid.replaceChildren(el('p', { class: 'muted' }, t('none'))); return; }
        grid.replaceChildren(...list.map(p => {
            const inCart = cart[p.id] || 0;
            const control = inCart
                ? el('div', { class: 'stepper' },
                    el('button', { type: 'button', 'aria-label': '-', onclick: () => setQty(p.id, inCart - 1) }, '−'),
                    el('strong', {}, inCart),
                    el('button', { type: 'button', 'aria-label': '+', onclick: () => setQty(p.id, inCart + 1) }, '+'))
                : el('button', { class: 'btn small', type: 'button', onclick: () => setQty(p.id, 1) }, t('add'));
            return el('article', { class: 'card product' },
                el('h3', {}, p.name), el('span', { class: 'muted' }, p.unit),
                p.stock <= 5 ? el('span', { class: 'muted' }, t('left')(p.stock)) : null,
                el('span', { class: 'price' }, SB.kes(p.price)), control);
        }));
    }

    // ---------- cart + checkout ----------
    function totals() {
        const sub = Object.entries(cart).reduce((s, [id, q]) => s + (byId(id)?.price || 0) * q, 0);
        return { sub, fee: cfg.delivery_fee, total: sub + cfg.delivery_fee };
    }

    function renderCart() {
        const panel = document.getElementById('cart');
        panel.hidden = false;
        const ids = Object.keys(cart);
        const head = el('div', { class: 'row' },
            el('h2', { style: null }, t('cart')),
            el('button', { class: 'btn light small', type: 'button', onclick: () => { panel.hidden = true; } }, t('close')));
        if (!ids.length) { panel.replaceChildren(head, el('p', { class: 'muted' }, t('empty'))); return; }

        const tt = totals();
        const err = el('p', { class: 'error' });
        const btn = el('button', { class: 'btn', type: 'submit' }, t('checkout'));
        const form = el('form', { class: 'stack' },
            el('label', {}, t('name'), el('input', { name: 'name', required: true, maxlength: 80, autocomplete: 'name' })),
            el('label', {}, t('phone'), el('input', { name: 'phone', required: true, maxlength: 20, type: 'tel', autocomplete: 'tel' })),
            el('label', {}, t('address'), el('textarea', { name: 'address', required: true, maxlength: 200, rows: 2 })),
            err, btn);
        form.addEventListener('submit', async e => {
            e.preventDefault();
            btn.disabled = true; btn.textContent = t('placing'); err.textContent = '';
            try {
                const items = Object.entries(cart).map(([id, qty]) => ({ id: Number(id), qty }));
                const data = await SB.post('/api/checkout', { ...Object.fromEntries(new FormData(form)), items, lang: SB.lang });
                if (!data.ok) { err.textContent = data.error || t('net'); return; }
                cart = {}; saveCart(); renderCartButton();
                showSuccess(data);
                load();
            } catch { err.textContent = t('net'); }
            finally { btn.disabled = false; btn.textContent = t('checkout'); }
        });

        panel.replaceChildren(head,
            ...ids.map(id => {
                const p = byId(id);
                return p ? el('div', { class: 'line' },
                    el('div', {}, el('strong', {}, p.name), el('div', { class: 'muted' }, `${p.unit} · ${SB.kes(p.price)}`)),
                    el('div', { class: 'stepper' },
                        el('button', { type: 'button', onclick: () => setQty(id, cart[id] - 1) }, '−'),
                        el('strong', {}, cart[id]),
                        el('button', { type: 'button', onclick: () => setQty(id, cart[id] + 1) }, '+'))) : null;
            }),
            el('div', { class: 'totals' },
                el('div', {}, el('span', {}, t('subtotal')), el('span', {}, SB.kes(tt.sub))),
                el('div', {}, el('span', {}, t('delivery')), el('span', {}, SB.kes(tt.fee))),
                el('div', { class: 'grand' }, el('span', {}, t('total')), el('span', {}, SB.kes(tt.total)))),
            form);
    }

    function showSuccess(data) {
        const panel = document.getElementById('cart');
        const msg = encodeURIComponent(`Hello Soko Bora, I have paid for order ${data.order_no}. M-Pesa code: `);
        panel.replaceChildren(
            el('div', { class: 'success stack' },
                el('h2', {}, t('thanks')),
                el('p', {}, t('orderNo') + ': ', el('strong', {}, data.order_no)),
                el('h3', {}, t('payTitle')),
                el('p', {}, data.instructions),
                cfg.whatsapp ? el('a', { class: 'btn', href: `https://wa.me/${cfg.whatsapp}?text=${msg}`, target: '_blank', rel: 'noopener' }, t('wa')) : null,
                el('p', { class: 'muted' }, t('track'))),
            el('button', { class: 'btn light', type: 'button', onclick: () => { panel.hidden = true; } }, t('another')));
    }

    async function load() {
        try {
            const data = await SB.get('/api/products');
            if (!data.products) throw new Error('bad');
            products = data.products;
            cfg = { delivery_fee: data.delivery_fee || 0, whatsapp: data.whatsapp || '' };
            for (const id of Object.keys(cart)) {            // drop sold-out items, clamp quantities
                const p = byId(id);
                if (!p) delete cart[id]; else cart[id] = Math.min(cart[id], p.stock);
            }
            saveCart();
            document.getElementById('loadError').textContent = '';
            renderStatic(); renderCats(); renderGrid();
        } catch { document.getElementById('loadError').textContent = t('loadFail'); }
    }

    document.getElementById('cartButton').addEventListener('click', renderCart);
    document.getElementById('search').addEventListener('input', e => { query = e.target.value; renderGrid(); });
    document.getElementById('langButton').addEventListener('click', () => {
        SB.setLang(SB.lang === 'en' ? 'sw' : 'en');
        renderStatic(); renderCats(); renderGrid();
        if (!document.getElementById('cart').hidden) renderCart();
    });
    renderStatic();
    load();
})();
