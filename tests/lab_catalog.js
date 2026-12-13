// Exercise the lab picker with simulated requests, including delayed responses.
'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

module.exports = async function labCatalog(parts) {
    const ui = {};
    const requests = [];
    const render = [];
    const timers = new Map();
    let counter = 0;
    const ctx = vm.createContext({
        el: id => ui[id] || null, esc: text => String(text).replaceAll('<', '&lt;'),
        catCountry: '', catOpen: true, catalog: null, found: null, msg: '', FIN_ITEMS: [],
        getJSON(url) {
            return new Promise((resolve, reject) => requests.push({url, resolve, reject}));
        },
        setTimeout(fn) { timers.set(++counter, fn); return counter; },
        clearTimeout(id) { timers.delete(id); },
    });
    function node(id) {
        ui[id] = {id, value: '', innerHTML: '', style: {}, focus() {}, setSelectionRange() {}};
        return ui[id];
    }
    const box = node('lab-catbox');
    let builds = 0;
    Object.defineProperty(box, 'innerHTML', {
        set(html) {
            builds++;
            for (const match of html.matchAll(/id="(lab-[a-z-]+)"/g)) node(match[1]);
            ui['lab-cat'].innerHTML = html;
            render.push(html);
        },
    });
    const run = source => vm.runInContext(source, ctx, {timeout: 1500});
    for (const name of ['catalog_request', 'catalog_view', 'catalog']) run(parts['lab/' + name + '.js']);
    const data = {groups: [{country: 'KR', kind: 'sample', items: [{key: 'demo:x', name: 'example'}]}]};
    const first = run('loadCatalog()');
    assert.equal(requests[0].url, '/api/mkt/lab/catalog');
    requests.shift().resolve(data);
    await first;
    assert.ok(ui['lab-cat'].innerHTML.includes('example'));
};
