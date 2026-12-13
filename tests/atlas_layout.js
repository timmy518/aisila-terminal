'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

module.exports = async function atlasLayout(parts) {
    for (const region of ['world', 'kr']) {
        const elements = {}, layers = [], sources = [], restored = [], intervals = [], calls = [];
        const nodes = key => elements[key] ||= {
            style: {}, dataset: {}, classList: {toggle() {}},
            addEventListener(name, fn) { this[name] = fn; },
        };
        const bounds = [[120, 32], [130, 40]];
        const events = {};
        const defs = [{id: 'selected'}, {id: 'blocked'}];
        class MapCanvas {
            constructor(o) { this.options = o; }
            addControl() {}
            on(name, fn) { events[name] = fn; }
            getStyle() { return {layers: [{id: 'town', type: 'symbol', layout: {'text-field': 'name'}}]}; }
            addSource(id) { sources.push(id); }
            addLayer(layer) { layers.push(layer.id); }
            moveLayer() {}
            setLayoutProperty(name, key, value) { calls.push([name, key, value]); }
            getCenter() { return {lng: 120.01234, lat: 34.56789}; }
            getZoom() { return 7.124; }
        }
        const state = {region, view: {center: [5, 10], zoom: 1}, on: {}, sel: {},
            nsHold: ['selected', 'blocked', 'removed']};
        const env = vm.createContext({
            state, map: null, booted: false, worldLayers: [], moveTimer: null,
            TABS: [['map', 'Map']], tab: 'map', WINDY: [], REGIONS: [['kr', 'KR']],
            FONT: [], EMPTY: {}, conf: {layers: defs}, tour: {}, el: nodes,
            maplibregl: {Map: MapCanvas, NavigationControl: class {}, ScaleControl: class {}},
            regionOf: key => [key, key, key === 'kr' ? bounds : null], fitPad: () => 2,
            layer: id => defs.find(l => l.id === id), allowed: l => l.id === 'selected',
            turn: l => restored.push(l.id),
            setInterval: (fn, ms) => intervals.push(ms), setTimeout() {}, clearTimeout() {},
        });
        for (const n of ['hover', 'click', 'badgeImage', 'paintRegion', 'sideClick', 'tourTick',
            'renderLayers', 'renderSide', 'icons', 'drawZones', 'applyRegion', 'setRelief', 'save', 'syncWeather']) {
            env[n] = () => {};
        }
        for (const [file, source] of Object.entries(parts)) {
            if (/^atlas\/(layout|setup\/\w+)\.js$/.test(file))
                vm.runInContext(source, env, {filename: file});
        }
        env.build();
        assert.equal(env.booted, false);
        assert.equal(Boolean(env.map.options.bounds), region === 'kr');
        events.load();
        assert.equal(env.booted, true);
        assert.deepEqual(layers, ['z-base', 'z-raster', 'z-fill', 'z-line', 'at-trail', 'at-ring',
            'at-zones-fill', 'at-zones-line', 'at-zones-name']);
        assert.deepEqual(sources, ['at-pick', 'at-zones']);
        assert.deepEqual(restored, ['selected']);
        assert.equal('nsHold' in state, false);
        assert.equal(calls[0][2][1][1], 'name:ko');
        assert.deepEqual(intervals, [1000, 1000]);
        events.moveend();
        assert.equal(state.view.zoom, region === 'world' ? 7.12 : 1);
        events.wheel();
        assert.ok(env.tour.hold > Date.now());
        assert.equal(typeof nodes('at-regions').onclick, 'function');
    }
};

