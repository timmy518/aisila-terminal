'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

function setup(parts) {
    const fields = Object.create(null), payloads = [], notices = [];
    function element() {
        return {
            style: {}, children: [], value: '', checked: false,
            appendChild(item) { this.children.push(item); },
            append(...items) { this.children.push(...items); },
            set innerHTML(html) { this.text = html; this.children = []; },
            get innerHTML() { return this.text || ''; },
        };
    }
    function byId(name) { return fields[name] ||= element(); }
    const row = values => ({
        querySelector: key => ({value: String(values[key.slice(1)] || ''), checked: !!values[key.slice(1)]}),
    });
    const groups = {
        '.stock-row': [row({ticker: 'test', shares: '1,250.5', market: 'US', 'apply-tax': true}), row({})],
        '.bond-row': [
            row({name: 'Saving', 'asset-sub-type': 'deposit', principal: '10,000', rate: '2', 'freq-or-compound': 'compound'}),
            row({name: 'Bond', 'asset-sub-type': 'bond', principal: '5,000', rate: '4', 'freq-or-compound': '4', 'apply-tax': true}),
        ],
        '.other-row': [row({name: 'Other', val1: '5,500', 'apply-health': true})],
    };
    const input = {
        asset_summary: {total_krw: 10000, foreign_usd: 4, domestic_krw: 6000,
            foreign_breakdown: [{name: 'Sample', value_krw: 4000, value_usd: 4}],
            domestic_breakdown: [{name: 'Saving', value_krw: 6000}]},
        tax_tracking: {financial_income_pre_tax: 20000000, health_qual_income: 20000001, health_prem_income: 150000},
        monthly_cashflow: [], detailed_monthly: [{name: 'Saving', tax_info: 'Info'}], total_annual_cashflow: 12000,
    };
    const ctx = vm.createContext({
        document: {
            querySelectorAll: key => groups[key] || [],
            querySelector: byId, getElementById: byId, createElement: element,
        },
        alert: text => notices.push(text),
        fetch: async (url, opts) => {
            assert.equal(url, '/api/simulate');
            assert.equal(opts.method, 'POST');
            payloads.push(JSON.parse(opts.body));
            return {ok: true, json: async () => input};
        },
        palette: ['gray'], renderChart() {}, renderTable() {},
    });
    for (const [file, text] of Object.entries(parts)) {
        if (/^cashflow\/(calculate|tax|simulation\/\w+)\.js$/.test(file))
            vm.runInContext(text, ctx, {filename: file});
    }
    return {ctx, fields, payloads, notices, groups, input};
}

module.exports = async function cashDisplay(parts) {
    const {ctx, fields, payloads, notices, input} = setup(parts);
    await ctx.runSimulation();
    assert.equal(notices.length, 0);
    const request = payloads[0];
    assert.deepEqual(request.stocks, [{ticker: 'TEST', shares: 1250.5, market: 'US', apply_tax: true, apply_health: true}]);
    const [saving, bond, other] = request.manual_assets;
    assert.equal(saving.annual_rate, 0.02);
    assert.equal(saving.interest_type, 'compound');
    assert.equal(bond.payment_frequency, 4);
    assert.equal(other.principal, 5500);
    assert.equal(other.apply_health, true);
    assert.equal(fields['val-total'].innerText, '10,000원');
    assert.match(fields['val-foreign'].innerText, /40\.0%/);
    assert.equal(fields['status-comp-tax'].className, 'status-panel ok');
    assert.equal(fields['status-qual-text'].className, 'meta-info alert');
    assert.equal(fields['breakdown-foreign'].children.length, 1);
    const [assetLabel, valueLabel] = fields['breakdown-foreign'].children[0].children;
    assert.equal(assetLabel.textContent, 'Sample');
    assert.equal(valueLabel.textContent, '$4.00 · 40.0%');
    assert.equal(fields['tax-info-container'].children.length, 1);
    const cashLegendName = 'A <3 & B';
    input.detailed_monthly[0].name = cashLegendName;
    input.detailed_monthly[0].tax_info = 'Note <1>';
    input.asset_summary.foreign_breakdown[0].name = cashLegendName;
    await ctx.runSimulation();
    const legend = fields['tax-info-container'].children[0];
    assert.equal(legend.children[1].textContent, cashLegendName);
    assert.equal(legend.children[3].textContent, 'Note <1>');
    assert.equal(fields['breakdown-foreign'].children[0].children[0].textContent, cashLegendName);
    input.asset_summary.foreign_breakdown = [];
    input.asset_summary.total_krw = 0;
    await ctx.runSimulation();
    assert.equal(fields['breakdown-foreign'].style.display, 'none');
    assert.match(fields['val-domestic'].innerText, /0\.0%/);
    const waiting = [];
    ctx.fetch = () => new Promise((resolve, reject) => waiting.push({resolve, reject}));
    const staleFailure = ctx.runSimulation();
    const staleResult = ctx.runSimulation();
    const current = ctx.runSimulation();
    waiting[0].reject(new Error('cancelled'));
    await staleFailure;
    assert.equal(fields['.btn-submit'].textContent, '계산 중...');
    assert.equal(notices.length, 0);
    const response = total_krw => ({ok: true, json: async () => ({
        ...input, asset_summary: {...input.asset_summary, total_krw},
    })});
    waiting[2].resolve(response(987));
    await current;
    waiting[1].resolve(response(123));
    await staleResult;
    assert.equal(fields['val-total'].innerText, '987원');
    ctx.fetch = async () => ({...response(777), ok: false, status: 422});
    await ctx.runSimulation();
    assert.equal(notices.length, 1);
    assert.equal(fields['val-total'].innerText, '987원');
    notices.length = 0;
    ctx.fetch = async () => { throw new Error('offline'); };
    await ctx.runSimulation();
    assert.equal(notices.length, 1);
    assert.equal(fields['.btn-submit'].textContent, '시뮬레이션 실행');
};
module.exports.setup = setup;

