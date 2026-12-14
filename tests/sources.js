'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

module.exports = function checkSources(parts) {
    const model = vm.runInNewContext(parts['terminal/sources/model.js'] +
        '\n({ matches, cleanTerm, indexCards, validSelection, selectCards })');
    const rows = [
        {id:'C60-15', name:'NASA FIRMS', screen:'관제', theme:'산불', grade:'기존 재사용'},
        {id:'C76-03', name:'Canada Gazette', screen:'공개자료', theme:'관보', grade:'시범 제안'}
    ];
    const index = model.indexCards(rows);
    const saved = model.validSelection('["C76-03","C76-03","bad"]', index);
    assert.equal(saved.size, 1);
    assert.equal(model.validSelection('null', index).size, 0);
    assert.equal(model.validSelection('invalid', index).size, 0);
    function result(q, other={}) {
        return model.selectCards(rows, index, {q,...other}, saved).map(c=>c.id).join(',');
    }
    assert.equal(result('  nasa   산불  '), 'C60-15');
    assert.equal(result('C6015'), 'C60-15');
    assert.equal(result('관보',{screen:'관제'}),'');
    assert.equal(result('',{saved:true}),'C76-03');
    assert.equal(result('gazette',{grade:'시범 제안',list:'C'}),'C76-03');
    assert.equal(result('NASA',{list:'D'}),'');
};
