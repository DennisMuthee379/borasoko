// Soko Bora admin: dashboard, orders, messages, products, unanswered questions.
// Everything customers type is shown with textContent only, never as HTML.
(() => {
    const { el } = SB;
    const app = document.getElementById('app');
    const logoutBtn = document.getElementById('logout');
    let statuses = [];
    let tab = 'dashboard';
    const TABS = [['dashboard', 'Dashboard'], ['orders', 'Orders'], ['inbox', 'Messages'],
                  ['products', 'Products'], ['unanswered', 'Unanswered']];

    // ---------- login ----------
    function showLogin(message) {
        logoutBtn.hidden = true;
        const err = el('p', { class: 'error' }, message || '');
        const pw = el('input', { type: 'password', required: true, autocomplete: 'current-password', 'aria-label': 'Password' });
        const form = el('form', { class: 'card login stack' }, el('h2', {}, 'Staff login'), pw, err,
            el('button', { class: 'btn', type: 'submit' }, 'Log in'));
        form.addEventListener('submit', async e => {
            e.preventDefault();
            const data = await SB.post('/api/admin/login', { password: pw.value }).catch(() => ({}));
            if (data.ok) start(); else err.textContent = data.error || 'Could not log in.';
        });
        app.replaceChildren(form);
        pw.focus();
    }

    async function start() {
        const me = await SB.get('/api/admin/me').catch(() => ({}));
        if (!me.admin) return showLogin();
        statuses = me.statuses;
        logoutBtn.hidden = false;
        render();
    }

    // Any API call can find the session expired.
    async function api(fn) {
        const data = await fn().catch(() => ({ error: 'Network problem.' }));
        if (data._status === 401) { showLogin('Session expired. Please log in again.'); return null; }
        return data;
    }

    function render() {
        const tabs = el('div', { class: 'tabs' }, TABS.map(([id, label]) =>
            el('button', { class: 'chip' + (id === tab ? ' on' : ''), type: 'button',
                           onclick: () => { tab = id; render(); } }, label)));
        const body = el('div');
        app.replaceChildren(tabs, body);
        ({ dashboard, orders, inbox, products, unanswered }[tab])(body);
    }

    const bar = (label, n, max) => el('div', { class: 'bar' }, el('span', {}, label),
        el('div', { class: 'track' }, el('div', { class: 'fill', 'data-w': Math.round((n / (max || 1)) * 100) })), el('strong', {}, n));
    function applyBars(root) { root.querySelectorAll('.fill').forEach(f => { f.style.width = f.dataset.w + '%'; }); }

    // ---------- dashboard ----------
    async function dashboard(body) {
        const s = await api(() => SB.get('/api/admin/stats'));
        if (!s) return;
        const tile = (label, value, hint) => el('div', { class: 'card tile' },
            el('div', { class: 'muted' }, label), el('div', { class: 'num' }, value), hint ? el('div', { class: 'muted' }, hint) : null);
        const answeredPct = s.chats_7d ? Math.round((s.answered_7d / s.chats_7d) * 100) + '%' : '-';
        const fb = s.helpful_yes + s.helpful_no;
        const topMax = Math.max(1, ...s.top_topics.map(x => x.n));
        const dayMax = Math.max(1, ...s.daily.map(x => x.n));
        body.replaceChildren(
            el('div', { class: 'tile-row' },
                tile('Chats (7 days)', s.chats_7d, `${answeredPct} answered`),
                tile('Orders today', s.orders_today),
                tile('Revenue (paid orders)', SB.kes(s.revenue)),
                tile('Open messages', s.handoffs_open, 'waiting for a reply'),
                tile('Unanswered questions', s.unanswered_total),
                tile('Helpful answers', fb ? Math.round((s.helpful_yes / fb) * 100) + '%' : '-', `${fb} votes, 30 days`),
                tile('Low stock items', s.low_stock, '5 or fewer left')),
            el('div', { class: 'two-col' },
                el('div', { class: 'card bars' }, el('h3', {}, 'Top topics (7 days)'),
                    s.top_topics.length ? s.top_topics.map(x => bar(x.topic, x.n, topMax)) : el('p', { class: 'muted' }, 'No chats yet.')),
                el('div', { class: 'card bars' }, el('h3', {}, 'Chats per day'),
                    s.daily.length ? s.daily.map(x => bar(x.d.slice(5), x.n, dayMax)) : el('p', { class: 'muted' }, 'No chats yet.')),
                el('div', { class: 'card bars' }, el('h3', {}, 'Orders by status'),
                    s.orders_by_status.length ? s.orders_by_status.map(x => bar(x.status, x.n, Math.max(...s.orders_by_status.map(y => y.n))))
                        : el('p', { class: 'muted' }, 'No orders yet.')),
                el('div', { class: 'card stack' }, el('h3', {}, 'Connections'),
                    el('p', {}, 'Email alerts: ', el('strong', {}, s.email_alerts ? 'on' : 'off')),
                    el('p', {}, 'WhatsApp bot: ', el('strong', {}, s.whatsapp_bot ? 'on' : 'off')),
                    el('p', { class: 'muted' }, 'Turn these on with environment variables (see DEPLOY.md).'))));
        applyBars(body);
    }

    // ---------- orders ----------
    async function orders(body) {
        const status = el('select', {}, el('option', { value: '' }, 'All statuses'), statuses.map(s => el('option', { value: s }, s)));
        const q = el('input', { type: 'search', placeholder: 'Search order, name, phone', maxlength: 30 });
        const out = el('div', { class: 'card table-wrap' });
        const note = el('p', { class: 'muted' });
        const picker = el('input', { type: 'file', accept: '.csv,text/csv', class: 'sr-only', id: 'csvfile' });
        picker.addEventListener('change', async () => {
            const f = picker.files[0];
            if (!f) return;
            const text = await f.text();
            const res = await api(() => SB.post('/api/admin/orders-import', { csv: text }));
            if (res) { note.textContent = res.ok ? `Imported: ${res.added} added, ${res.updated} updated, ${res.skipped} skipped.` : (res.error || 'Import failed.'); load(); }
            picker.value = '';
        });

        async function load() {
            const params = new URLSearchParams({ status: status.value, q: q.value });
            const data = await api(() => SB.get('/api/admin/orders?' + params));
            if (!data) return;
            if (!data.orders.length) { out.replaceChildren(el('p', { class: 'muted' }, 'No orders found.')); return; }
            out.replaceChildren(el('table', {},
                el('thead', {}, el('tr', {}, ['Order', 'Date', 'Customer', 'Items', 'Total', 'Status', 'Note', ''].map(h => el('th', {}, h)))),
                el('tbody', {}, data.orders.map(o => {
                    const sel = el('select', {}, statuses.map(s => el('option', { value: s, selected: s === o.status }, s)));
                    const nt = el('input', { value: o.note || '', maxlength: 200, 'aria-label': 'Note for customer' });
                    const save = el('button', { class: 'btn small', type: 'button' }, 'Save');
                    save.addEventListener('click', async () => {
                        const r = await api(() => SB.post('/api/admin/orders/' + o.id, { status: sel.value, note: nt.value }));
                        if (r) save.textContent = r.ok ? 'Saved ✓' : 'Error';
                    });
                    return el('tr', {},
                        el('td', {}, el('strong', {}, o.order_no)), el('td', {}, SB.when(o.created)),
                        el('td', {}, o.name, el('div', { class: 'muted' }, o.phone), el('div', { class: 'muted' }, o.address)),
                        el('td', {}, o.items.length ? o.items.map(i => el('div', {}, `${i.qty} × ${i.name}`)) : '-'),
                        el('td', {}, SB.kes(o.total)), el('td', {}, sel), el('td', {}, nt), el('td', {}, save));
                }))));
        }
        status.addEventListener('change', load);
        q.addEventListener('input', () => { clearTimeout(q._t); q._t = setTimeout(load, 300); });
        body.replaceChildren(
            el('div', { class: 'card stack' },
                el('div', { class: 'row' }, status, q,
                    el('a', { class: 'btn light small', href: '/api/admin/orders.csv' }, 'Export CSV'),
                    el('label', { class: 'btn light small', for: 'csvfile' }, 'Import CSV'), picker),
                el('p', { class: 'muted' }, 'Import columns: name, phone (required); order_no, address, total, status, note. ' +
                    'If order_no already exists its status and note are updated. The customer sees the status and note when they track the order.'),
                note),
            out);
        load();
    }

    // ---------- messages ----------
    async function inbox(body) {
        const data = await api(() => SB.get('/api/admin/inbox'));
        if (!data) return;
        if (!data.messages.length) { body.replaceChildren(el('p', { class: 'muted' }, 'No messages yet.')); return; }
        body.replaceChildren(...data.messages.map(m => {
            const noteBox = el('textarea', { rows: 2, maxlength: 500, placeholder: 'Private staff note', value: m.staff_note || '' });
            const digits = m.contact.replace(/\D/g, '');
            const wa = digits.length >= 9 ? 'https://wa.me/' + (digits.startsWith('0') ? '254' + digits.slice(1) : digits) : null;
            const toggle = el('button', { class: 'btn small' + (m.done ? ' light' : ''), type: 'button' }, m.done ? 'Reopen' : 'Mark done');
            toggle.addEventListener('click', async () => {
                const r = await api(() => SB.post('/api/admin/inbox/' + m.id, { done: !m.done, staff_note: noteBox.value }));
                if (r) inbox(body);
            });
            return el('div', { class: 'card msg stack' + (m.done ? ' done' : '') },
                el('div', { class: 'row' }, el('strong', {}, m.name), el('span', { class: 'muted' }, `${m.contact} · ${m.channel} · ${SB.when(m.created)}`)),
                el('p', {}, m.message), noteBox,
                el('div', { class: 'row' }, toggle,
                    wa ? el('a', { class: 'btn light small', href: wa, target: '_blank', rel: 'noopener' }, 'Reply on WhatsApp') : null,
                    m.contact.includes('@') ? el('a', { class: 'btn light small', href: 'mailto:' + m.contact }, 'Reply by email') : null));
        }));
    }

    // ---------- products ----------
    async function products(body) {
        const data = await api(() => SB.get('/api/admin/products'));
        if (!data) return;
        const msg = el('p', { class: 'error' });
        const rowFor = p => {
            const f = {
                name: el('input', { value: p.name, maxlength: 80 }), unit: el('input', { value: p.unit, maxlength: 20 }),
                category: el('input', { value: p.category, maxlength: 30 }), price: el('input', { type: 'number', min: 0, value: p.price }),
                stock: el('input', { type: 'number', min: 0, value: p.stock }),
                active: el('input', { type: 'checkbox', checked: p.active ? true : null, 'aria-label': 'Visible in shop' }),
            };
            const save = el('button', { class: 'btn small', type: 'button' }, p.id ? 'Save' : 'Add');
            save.addEventListener('click', async () => {
                const r = await api(() => SB.post('/api/admin/products', {
                    id: p.id, name: f.name.value, unit: f.unit.value, category: f.category.value,
                    price: f.price.value, stock: f.stock.value, active: f.active.checked }));
                if (!r) return;
                if (r.ok) products(body); else msg.textContent = r.error || 'Could not save.';
            });
            const del = p.id ? el('button', { class: 'btn danger small', type: 'button' }, 'Delete') : null;
            if (del) del.addEventListener('click', async () => {
                if (!confirm(`Delete ${p.name}?`)) return;
                if (await api(() => SB.del('/api/admin/products/' + p.id))) products(body);
            });
            return el('tr', {}, ['name', 'unit', 'category', 'price', 'stock'].map(k => el('td', {}, f[k])),
                el('td', {}, f.active), el('td', {}, el('div', { class: 'row' }, save, del)));
        };
        body.replaceChildren(
            el('div', { class: 'notice' }, 'The shop starts with SAMPLE products and prices. Edit them to match your real stock before you share the shop link.'),
            msg,
            el('div', { class: 'card table-wrap' }, el('table', {},
                el('thead', {}, el('tr', {}, ['Name', 'Unit', 'Category', 'Price (KES)', 'Stock', 'Shown', ''].map(h => el('th', {}, h)))),
                el('tbody', {}, rowFor({ name: '', unit: '', category: 'General', price: 0, stock: 0, active: 1 }), data.products.map(rowFor)))));
    }

    // ---------- unanswered ----------
    async function unanswered(body) {
        const data = await api(() => SB.get('/api/admin/unanswered'));
        if (!data) return;
        body.replaceChildren(
            el('p', { class: 'muted' }, 'Questions the bot could not answer. Add a topic for the common ones in content.py, then dismiss them here.'),
            data.items.length ? el('div', { class: 'card table-wrap' }, el('table', {},
                el('thead', {}, el('tr', {}, ['When', 'Where', 'Question', ''].map(h => el('th', {}, h)))),
                el('tbody', {}, data.items.map(u => {
                    const b = el('button', { class: 'btn light small', type: 'button' }, 'Dismiss');
                    b.addEventListener('click', async () => { if (await api(() => SB.del('/api/admin/unanswered/' + u.id))) unanswered(body); });
                    return el('tr', {}, el('td', {}, SB.when(u.ts)), el('td', {}, u.channel), el('td', {}, u.text), el('td', {}, b));
                })))) : el('p', {}, 'Nothing here. The bot has answered everything so far.'));
    }

    logoutBtn.addEventListener('click', async () => { await SB.post('/api/admin/logout').catch(() => {}); showLogin(); });
    start();
})();
