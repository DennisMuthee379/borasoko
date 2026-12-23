// Shared helpers for the chat, shop and admin pages.
window.SB = (() => {
    let lang = 'en';
    try { lang = localStorage.getItem('sb_lang') === 'sw' ? 'sw' : 'en'; } catch { /* storage blocked */ }

    function el(tag, attrs, ...kids) {
        const node = document.createElement(tag);
        for (const [k, v] of Object.entries(attrs || {})) {
            if (v === null || v === undefined || v === false) continue;
            if (k === 'class') node.className = v;
            else if (k.startsWith('on')) node.addEventListener(k.slice(2), v);
            else if (k === 'value') node.value = v;
            else node.setAttribute(k, v === true ? '' : v);
        }
        for (const kid of kids.flat(Infinity)) {
            if (kid === null || kid === undefined || kid === false) continue;
            node.append(kid.nodeType ? kid : document.createTextNode(String(kid)));   // text only: no HTML injection
        }
        return node;
    }

    async function req(method, url, body) {
        const res = await fetch(url, {
            method, credentials: 'same-origin',
            headers: body ? { 'Content-Type': 'application/json' } : {},
            body: body ? JSON.stringify(body) : undefined,
        });
        const data = await res.json().catch(() => ({}));
        data._status = res.status;
        return data;
    }

    return {
        get lang() { return lang; },
        setLang(l) { lang = l === 'sw' ? 'sw' : 'en'; try { localStorage.setItem('sb_lang', lang); } catch { /* ignore */ } },
        el, req,
        get: u => req('GET', u),
        post: (u, b) => req('POST', u, b || {}),
        del: u => req('DELETE', u),
        kes: n => 'KES ' + Number(n || 0).toLocaleString('en-KE'),
        when: ts => new Date(ts * 1000).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' }),
    };
})();
