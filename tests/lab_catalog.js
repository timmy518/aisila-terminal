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

    const click = dataset => ctx.onCatalogClick({target: {closest(selector) {
        const name = selector.slice(6, -1);
        return name in dataset ? {dataset} : null;
    }}});
    ctx.catalog = null;
    const failed = run('loadCatalog()');
    assert.match(ui['lab-cat'].innerHTML, /불러오는 중/);
    requests.shift().reject(new Error('offline'));
    await failed;
    assert.match(ui['lab-cat'].innerHTML, /다시 시도/);
    assert.doesNotMatch(ui['lab-cat'].innerHTML, /불러오는 중|offline/);
    const retry = click({a: 'retry'});
    const duplicate = click({a: 'retry'});
    assert.equal(requests.length, 1);
    assert.doesNotMatch(ui['lab-cat'].innerHTML, /다시 시도/);
    requests.shift().resolve({groups: [{}]});
    await Promise.all([retry, duplicate]);
    assert.match(ui['lab-cat'].innerHTML, /다시 시도/);
    const success = click({a: 'retry'});
    requests.shift().resolve(data);
    await success;
    assert.match(ui['lab-cat'].innerHTML, /example/);
    assert.doesNotMatch(ui['lab-cat'].innerHTML, /다시 시도|불러오는 중/);
};
