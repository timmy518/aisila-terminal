'use strict';
// Parse all delivered scripts as classic browser code. Tests use only local content.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const { files, parts } = JSON.parse(fs.readFileSync(0, 'utf8'));
for (const [key, content] of Object.entries(files)) {
    if (key.endsWith('.js')) new vm.Script(content, {filename: key});
    if (key.endsWith('.html')) {
        const inline = Array.from(content.matchAll(/<script>([\s\S]*?)<\/script>/gi), m => m[1]);
        assert.ok(inline.length);
        inline.forEach(code => new vm.Script(code, {filename: key}));
    }
}
for (const [path, source] of Object.entries(parts)) {
    if (path.endsWith('.js')) new vm.Script(source, {filename: path});
}

const lab = vm.createContext({});
vm.runInContext(files['lab_formula.js'], lab, {timeout: 2500});
const formula = lab.LabFormula;
assert.equal(formula.FUNCS.length, 99);
assert.equal(formula.BY_NAME.get('var'), formula.BY_NAME.get('variance'));
assert.equal(formula.BY_NAME.get('var'), formula.BY_NAME.get('분산'));
assert.equal(formula.run('2+3*4', {}), 14);
assert.equal(formula.stats.mean([1, 2, 3]), 2);
assert.throws(() => formula.parse('1+('));
vm.runInContext(files['lab_formula2.js'], lab, {timeout: 2500});
assert.equal(formula.FUNCS.length, 171);
require('./formulas.js')(formula);
assert.ok(Math.abs(lab.LabFormula2.normsf(0) - 0.5) < 0.00001);


function checkAsync(suite) {
    // A never-settled Promise alone does not keep the Node process alive.
    const watchdog = setTimeout(() => {
        console.error('UI test did not finish');
        process.exitCode = 1;
    }, 5000);
    suite.catch(error => {
        console.error(error);
        process.exitCode = 1;
    }).finally(() => clearTimeout(watchdog));
}
checkAsync(require('./option_clock.js')(parts));
checkAsync(require('./option_sequence.js')(parts));
checkAsync(require('./option_pending.js')(parts));
checkAsync(require('./chart_session.js')(parts));
checkAsync(require('./plot_display.js')(parts));
checkAsync(require('./cash_display.js')(parts));
checkAsync(require('./lab_canvas.js')(parts));
checkAsync(require('./lab_views.js')(parts));
checkAsync(require('./atlas_layout.js')(parts));
checkAsync(require('./option_simulation.js')(parts));
checkAsync(require('./lab_catalog.js')(parts));

require('./sources.js')(parts);
