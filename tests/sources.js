'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

module.exports = function checkSources(parts) {
    // Keep the old tab indices for saved layouts and append the new analysis tool.
    const pages = vm.runInNewContext(parts['terminal/layout/navigation.js'] + '\nPAGES.map(p => p.id).join(",")');
    assert.equal(pages, 'market,news,map,atlas,research,macro,lab,war,deriv,charts,perp,cashflow,osint');
    const nav = vm.runInNewContext(parts['terminal/layout/navigation.js'] +
        '\n({keys:TOPS.join(","), analysis:PAGES.filter(p => p.group==="ana").map(p=>p.id).join(","), tab:topIdx("osint")})');
    assert.equal(nav.keys, 'market,news,map,atlas,ana,deriv,charts,perp,cashflow,osint');
    assert.equal(nav.analysis, 'research,macro,lab,war');
    assert.equal(nav.tab, 12);
    const original = new Map(), handlers = {}, toggle = {
        addEventListener(type, fn) { handlers[type] = fn; }
    };
    let visible;
    const shell = { classList: {toggle(key, on) { assert.equal(key, 'os-inline'); visible = on; }} };
    const sandbox = {
        $: id => id === 'pages' ? shell : toggle,
        store: {get: (key, fallback) => original.get(key) ?? fallback, set: (key, v) => original.set(key, v)},
        window: {addEventListener(type, fn) { handlers[type] = fn; }}
    };
    const prefs = parts['terminal/sources/context.js'].split('const pageLabels')[0];
    vm.runInNewContext(prefs, {...sandbox});
    assert.equal(visible, false);
    toggle.checked = true;
    handlers.change();
    assert.equal(visible, true);
    vm.runInNewContext(prefs, {...sandbox});
    assert.equal(toggle.checked, true);
    original.clear();
    handlers.storage({key:null});
    assert.equal(visible, false);
    assert.equal(toggle.checked, false);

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

    const bundle = n => parts['terminal/sources/'+n+'.js'];
    const topics = vm.runInNewContext(bundle('topics') + '\n({suggestions})');
    assert.equal(topics.suggestions('news','산불로 인한 통제')[0],'C60-15');
    assert.ok(topics.suggestions('research','AAPL').includes('D090'));
    assert.ok(topics.suggestions('news','은행 기준금리').includes('C76-02'));
    assert.ok(topics.suggestions('social','미확인 관보').includes('D029'));
    assert.equal(topics.suggestions('atlas','weather').filter(k=>k==='C60-23').length,1);
    const visual = vm.runInNewContext(bundle('series')+'\n({chartLayout})',{root:{addEventListener(){}},resultTools:[]});
    const observation=(d,v)=>({date:'2026-01-0'+d,value:v,fields:{'관측값':String(v)}});
    assert.equal(visual.chartLayout([observation(1,null)]),undefined);
    assert.equal(visual.chartLayout([observation(1,0)]).points[0].x,400);
    const shape = visual.chartLayout([observation(3,1),observation(2,null),observation(1,0)]);
    assert.equal(shape.count,2);
    assert.equal(shape.path.split('M').length,3);
    assert.equal(shape.points[1].y,null);
    assert.equal(shape.low,0);
    const lab = vm.runInNewContext(bundle('to_lab')+'\n({labSnapshot})',{resultTools:[],actions:new Map()});
    const single = {series:{id:'s',frequency:'M'},records:[observation(1,0)]};
    assert.equal(lab.labSnapshot(single).freq, 'M');
    single.series.frequency='Y';
    assert.equal(lab.labSnapshot(single).freq, 'A');
    single.series.frequency='2W';
    assert.equal(lab.labSnapshot(single),null);
    const geo = vm.runInNewContext(bundle('regions')+'\n({isRegionalCenter})',{resultTools:[],recordTools:[],actions:new Map()});
    assert.ok(geo.isRegionalCenter([126.98,37.57]));
    assert.ok(!geo.isRegionalCenter([-181,0])&&!geo.isRegionalCenter([1,112])&&!geo.isRegionalCenter(['1',0]));
    const desk = vm.runInNewContext(bundle('differences')+'\n({evidenceGroups})',{deskPanels:[]});
    const first={card:'a',key:'X',url:'https://example.org/',series:{id:'v1',frequency:'M',unit:'%'},date:'2025-01-01',retrieved:'2025-02-04',value:0};
    const diff=desk.evidenceGroups([first,{...first,retrieved:'2025-03-04',value:1},
        {...first,value:2,date:'2025-02-01'}, {...first,card:'b',series:{...first.series,unit:'USD'}}]);
    assert.equal(diff.deltas.length,2);
    assert.equal(diff.deltas[0].revision,true);
    assert.equal(diff.deltas[1].delta,1);
    assert.equal(diff.duplicates.size,1);
    assert.equal(diff.coincident.length,1);
    const files = vm.runInNewContext(bundle('exports')+'\n({csvField,makeCSV,exportRows})',
        {deskTools:[],actions:new Map(),sources:new Map([['k',{name:'source'}]]),data:{links:{}}});
    for (const x of ['=1','+A','@sum',' \t-1','＝5','\u200B=5']) assert.match(files.csvField(x),/^"문자 /);
    assert.equal(files.csvField(-5),'-5');
    assert.equal(files.csvField('A"\nB'),'\"A\"\" B\"');
    assert.ok(files.makeCSV([{a:1}]).startsWith('\ufeff'));
    const exports=files.exportRows([{card:'k',provider:'restricted',title:'private',url:'private',fields:{}}]);
    assert.ok(!JSON.stringify(exports).includes('private'));
    const filings=vm.runInNewContext(bundle('filings')+'\n({issuerFilings})',{sections:[],actions:new Map()});
    const doc={form:'10-K/A',filed:'2026-02-01',period:'2025-12-31',by:'omitted',
        link:'https://www.sec.gov/Archives/edgar/data/900/123/r.htm'};
    const docs=filings.issuerFilings('SAMPLE',{source:'sec',rows:[doc,{...doc,form:'4'},{...doc,link:'bad'}]});
    assert.equal(docs.length,1);
    assert.equal(docs[0].fields['정정 여부'],'정정 공시');
    assert.ok(!JSON.stringify(docs).includes('omitted'));
    const local = vm.runInNewContext(bundle('shipping')+'\n({dayGap})',
        {sections:[],actions:new Map(),root:{addEventListener(){}},modal:{addEventListener(){}}});
    assert.equal(local.dayGap('2028-02-28','2028-03-01'),2);
    assert.equal(local.dayGap('2026-05-12','2026-05-10'),-2);
    const atlas=vm.runInNewContext(bundle('hazards')+'\n({summarizeHazards})',
        {isRegionalCenter:geo.isRegionalCenter,sections:[],actions:new Map(),detailTypes:new Map()});
    const hot=atlas.summarizeHazards('fires',{cols:['lon','lat','n'],rows:[[1,1,3],[1.5,1,2],[7,7,1],[190,50,3]]});
    assert.equal(hot.length,2);
    assert.equal(hot[0].count,5);
    assert.equal(atlas.summarizeHazards('quakes',{cols:['lat','lon','mag'],rows:[[1,0,2.6],[1,1,5.4]]})[0].high,5.4);
    const press=vm.runInNewContext(bundle('model')+bundle('press')+'\n({localPress})',
        {root:{addEventListener(){}},actions:new Map(),sections:[],detailTypes:new Map()});
    const feed=[{ts:200,title:'Event 1',ko:'산불 공지',link:'private'},{ts:100,title:'Event 1'}];
    assert.equal(press.localPress(feed,'').length,0);
    assert.equal(press.localPress(feed,'event')[0].copies,2);
    assert.equal(press.localPress(feed,'event')[0].ts,100);
    assert.ok(!JSON.stringify(press.localPress(feed,'산불')).includes('private'));
    const table = vm.runInNewContext(bundle('table_parse')+'\n({readTable,tableNumber,measureTable,tableDate})');
    const csv=table.readTable('\uFEFF기간,수치,주석\r\n2026-01,"1,230.5","a\nb"\n2026-03,NA,"""x"""\n2026-02,0,ok',',');
    assert.equal(csv.rows[1][2],'"x"');
    const calc=table.measureTable(csv,0,1,'M');
    assert.equal(calc.valid,2);
    assert.equal(calc.mean,615.25);
    assert.equal(calc.rows[0].value,null);
    assert.equal(calc.rows[1].value,0);
    assert.equal(table.tableDate('2026-Q3','Q'),'2026-07-01');
    assert.equal(table.tableDate('2026-02-29','D'),'');
    assert.equal(table.tableDate('2024-02-29','D'),'2024-02-29');
    assert.equal(table.tableNumber('-.14e2'),-14);
    for(const text of ['=3*5','1,23','-1e-700','9007199254740993','Infinity','@test'])
        assert.ok(Number.isNaN(table.tableNumber(text)));
    for(const bad of ['a,a\n1,2','a,b\n"1,2','a,b\n1,2,3','a,b\n"7"x,2','a,b\nx,\0'])
        assert.throws(()=>table.readTable(bad,','));
    const weekly=table.readTable('day\tv\n2026-12-14\t2\n2026-12-20\t1','\t');
    assert.throws(()=>table.measureTable(weekly,0,1,'W'));
    assert.equal(table.measureTable(weekly,0,1,'D').sum,3);
    assert.throws(()=>table.measureTable(csv,0,1,'Y'));
    const textTools=vm.runInNewContext(bundle('text_review')+'\n({reviewText,numericReview,countTerm})');
    const edit=textTools.reviewText('기관\r\n수정 전\n종료','기관\n추가\n수정 후\n종료');
    assert.equal(edit.equal,2);
    assert.equal(edit.dropped,1);
    assert.equal(edit.added,2);
    assert.equal(edit.changes[0].num,2);
    assert.equal(textTools.reviewText(' a  a ','a a',true).equal,1);
    assert.equal(textTools.reviewText('a\na','a').dropped,1);
    assert.throws(()=>textTools.reviewText('a\n'.repeat(500),'a'));
    assert.equal(textTools.countTerm('국문 Term, term','TERM'),2);
    assert.equal(textTools.numericReview('15% 15%','１５％')[0][1],1);
    const file=vm.runInNewContext(bundle('inspect')+'\n({metadataFlags,identifyMatch})',{TextDecoder});
    const meta=str=>file.metadataFlags(Uint8Array.from(Buffer.from(str,'latin1')).buffer);
    assert.equal(meta('%PDF-1.7 /Author (ignored)').flags.length,1);
    assert.ok(!JSON.stringify(meta('%PDF-1.7 /Author (ignored)')).includes('ignored'));
    assert.equal(meta('\xff\xd8\xff\xe1\x00\x08Exif\0\0\xff\xfe\x00\x02').flags[0],'EXIF');
    assert.equal(meta('\x89PNG\r\n\x1a\n\xff\xff\xff\xfftEXt').complete,false);
    assert.equal(meta('\xff\xd8\xff\xff\xff\xff').complete,false);
    assert.equal(meta('other').type,'기타 파일');
    assert.equal(file.identifyMatch('',''),'비교할 수 없음');
    const redact=vm.runInNewContext(bundle('cover')+'\n({canCover,coverBounds})');
    assert.deepEqual([...redact.coverBounds({x:8.1,y:9.9},{x:-3,y:2.5},10,7)],[0,2,9,5]);
    assert.equal(redact.coverBounds({x:1,y:2},{x:1,y:4},10,10),null);
    const specimen={complete:true,type:'PNG',flags:[],width:3000,height:4000};
    assert.ok(redact.canCover(specimen));
    assert.ok(!redact.canCover({...specimen,flags:['애니메이션']}));
    assert.ok(!redact.canCover({...specimen,height:4001}));
    const join=vm.runInNewContext(bundle('reference')+'\n({publicReference,referenceGroups})',{deskPanels:[],recordTools:[]});
    const paper={provider:'crossref',fields:{DOI:'10.1234/Demo'}};
    const revision={provider:'arxiv',fields:{DOI:'10.1234/demo'}};
    const co={provider:'companies',fields:{'법인 번호':'SC200044'}};
    const other={provider:'opencorporates',fields:{'법인 번호':'sc200044','관할':'us'}};
    assert.equal(join.referenceGroups([paper,revision,{...revision,manual:true}])[0].items.length,2);
    assert.equal(join.referenceGroups([co,other]).length,0);
    other.fields['관할']='gb';
    assert.equal(join.referenceGroups([co,other]).length,1);
    assert.equal(join.referenceGroups([{provider:'youtube',fields:{'채널 ID':'Case'}},
        {provider:'channel',fields:{'채널 ID':'case'}}]).length,0);
    assert.equal(join.referenceGroups([{title:'Same'},{title:'Same'}]).length,0);
    const change=vm.runInNewContext(bundle('requests')+'\n'+
        "services=[{name:'gazette'},{name:'crossref'}];readBusy=true;serial=3;switchTo('crossref');"+
        "({activeService,serial,readBusy})",{sections:[],actions:new Map(),notice(){},show(){}});
    assert.equal(change.activeService,'crossref');
    assert.equal(change.serial,4);
    assert.equal(change.readBusy,false);
    const pick=vm.runInNewContext(bundle('reader')+'\n({readerCategories})',{views:new Map()});
    const categories=pick.readerCategories([{name:'ted'},{name:'gazette'},{name:'future'}]);
    assert.equal(categories[0][1][0].name,'gazette');
    assert.equal(categories.at(-1)[1][0].name,'future');
    const track=vm.runInNewContext(bundle('case_review')+'\n({reviewedCases,progressLabel,checkState})',
        {actions:new Map(),root:{addEventListener(){}}});
    assert.equal(track.checkState('J01','one'),0);
    track.reviewedCases.set('J01',new Map([['one',2]]));
    assert.ok(track.progressLabel({id:'J01',ids:['one','two']}).includes('범위 제한 1'));
    assert.ok(track.progressLabel({id:'J02',ids:['one','two']}).includes('미확인 2'));
    const clock=vm.runInNewContext(bundle('time')+'\n({utcMoment,lagTime})',{localTools:new Map()});
    const noon=clock.utcMoment('2026-10-01T12:00','+09:00');
    assert.equal(noon,clock.utcMoment('2026-09-30T23:00','-04:00'));
    assert.equal(noon,clock.utcMoment('2026-10-01T08:30','+05:30'));
    assert.equal(clock.lagTime(noon,0).minutes,-noon/60000);
    assert.equal(clock.lagTime(noon,noon+25*3600000).minutes,1500);
    assert.throws(()=>clock.utcMoment('2025-02-29T03:00','+00:00'));
    assert.throws(()=>clock.utcMoment('2026-12-01T00:00','+14:10'));
    assert.throws(()=>clock.utcMoment('2026-12-01T00:00','-00:60'));
    const compareValues=vm.runInNewContext(bundle('quantity')+'\n({comparableNumbers,calculateRate})',{localTools:new Map()});
    assert.equal(compareValues.comparableNumbers(0,100,false).relative,null);
    assert.equal(compareValues.comparableNumbers(50,60,false).relative,20);
    assert.equal(compareValues.comparableNumbers(50,60,true).relative,null);
    assert.equal(compareValues.comparableNumbers(50,55,true).change,5);
    assert.equal(compareValues.calculateRate(4,500,1000),8);
    assert.throws(()=>compareValues.calculateRate(null,1,100));
    assert.throws(()=>compareValues.calculateRate(4,0,100));
    assert.throws(()=>compareValues.calculateRate(-1,3,100));
    const recipes=vm.runInNewContext(bundle('recipes')+'\nexerciseTools');
    assert.equal(Object.keys(recipes).length,80);
    for(let i=1;i<=80;i++) {
        const choices=recipes['J'+String(i).padStart(2,'0')];
        assert.ok(choices.length>0&&new Set(choices).size===choices.length);
        assert.ok(choices.every(x=>['time','quantity','table','cover','text','file','entity','protection','history','plans'].includes(x)));
    }
    const codeTest=vm.runInNewContext(bundle('legal_id')+'\nlegalId',{localTools:new Map()});
    assert.equal(codeTest('5493001kjtiigc8y1r12'),'5493001KJTIIGC8Y1R12');
    assert.equal(codeTest('A'.repeat(18)+'26'),'A'.repeat(18)+'26');
    assert.equal(codeTest('A'.repeat(18)+'01'),'');
    assert.equal(codeTest('A'.repeat(17)+'ß26'),'');
    const state = {
        sources:new Map(rows.map(r=>[r.id,r])), extras:[], blocks:[],
        actions:new Map(), views:new Map(), detailTypes:new Map(),
        data:{cases:[{id:'J01',ids:['C60-15','C76-03']}]},
        show:v=>assert.equal(v,'compare')
    };
    const actions = vm.runInNewContext(bundle('comparisons') + bundle('cases') +
        '\n({compared, matchingCases, chooseSet, findCase})',state);
    actions.chooseSet(['C60-15','bogus','C60-15','C76-03']);
    assert.equal(actions.compared.size,2);
    assert.equal(actions.matchingCases([...actions.compared]).length,1);
    assert.equal(actions.matchingCases(['bogus']).length,0);
    assert.equal(actions.findCase('J01').ids[0],'C60-15');
    assert.ok(state.views.has('cases') && state.views.has('compare'));
};
