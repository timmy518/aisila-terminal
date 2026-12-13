    function style() {
        if (document.getElementById('jq-style')) return;
        const s = document.createElement('style'); s.id = 'jq-style';
        s.textContent = `#jq-box { position: absolute; right: 6px; top: 44px; z-index: 4; width: 296px; max-width: calc(100% - 12px); max-height: calc(100% - 80px); display: flex; flex-direction: column; background: rgba(0, 0, 0, .93); border: 1px solid var(--border-dim, #333); font-size: 12px; color: var(--text, #ccc); }
#jq-box .jq-head { display: flex; align-items: center; gap: 5px; padding: 4px 6px; border-bottom: 1px solid var(--line, #222); }
#jq-box .jq-head b { flex: 1; color: var(--text-bright, #fff); font-weight: normal; } #jq-box .jq-head .dim { color: #888; font-size: 11px; }
#jq-box .jq-head button, #jq-toast button { background: none; border: 1px solid var(--border-dim, #333); color: #bbb; font: inherit; font-size: 11px; padding: 1px 6px; cursor: pointer; }
#jq-box .jq-body { overflow-y: auto; } #jq-box.folded .jq-body { display: none; }
#jq-box .jq-eew { padding: 6px; background: #5a0d0d; color: #fff; border-bottom: 1px solid #a33; line-height: 1.5; } #jq-box .jq-eew.warn { background: #8b0000; } #jq-box .jq-eew small { color: #f3c6c6; }
#jq-box .jq-det { padding: 5px 6px; background: #4a3300; color: #fff3d6; border-bottom: 1px solid #a8761a; line-height: 1.55; } #jq-box .jq-det.over { background: #2a2416; color: #cdbf9e; } #jq-box .jq-det small { color: #e7cf9a; }
#jq-box .jq-tsu { padding: 5px 6px; background: #0d2a4a; color: #e6f0ff; border-bottom: 1px solid #2b5c99; line-height: 1.5; }
#jq-box .jq-tsu.lv4 { background: #3a0050; border-color: #c800ff; } #jq-box .jq-tsu.lv3 { background: #5a0d0d; border-color: #ff2800; } #jq-box .jq-tsu.lv2 { background: #3d3800; border-color: #c9c200; } #jq-box .jq-tsu.lv0 { background: #1d2733; }
#jq-box .jq-tsu small { color: #b7cbe6; } #jq-box .jq-th { margin-top: 4px; color: #ffcf66; font-size: 11px; } #jq-box .jq-ta { font-size: 11.5px; } #jq-box .jq-ta .jq-si, #jq-toast .jq-si { min-width: 34px; }
#jq-box .jq-mon { position: relative; width: 100%; aspect-ratio: 352 / 400; background: #fff; }
#jq-box .jq-mon img { position: absolute; inset: 0; width: 100%; height: 100%; } #jq-box .jq-mon img[hidden] { display: none; }
#jq-box .jq-scale { display: flex; align-items: center; justify-content: space-between; gap: 6px; padding: 3px 6px; border-bottom: 1px solid var(--line, #222); color: #888; font-size: 11px; } #jq-box .jq-scale img { height: 14px; max-width: 60%; }
#jq-box .jq-now { padding: 4px 6px; border-bottom: 1px solid var(--line, #222); line-height: 1.55; } #jq-box .jq-now small { color: #888; } #jq-box .jq-now:empty { display: none; }
#jq-box .jq-msg { padding: 3px 6px; color: #e8a33a; font-size: 11px; } #jq-box .jq-msg:empty { display: none; }
#jq-box .jq-row { display: grid; grid-template-columns: 70px 34px 1fr; gap: 4px; align-items: center; padding: 3px 6px; border-bottom: 1px solid var(--line, #1c1c1c); cursor: pointer; } #jq-box .jq-row:hover { background: #161616; }
#jq-box .jq-row.sel { background: #1b2633; box-shadow: inset 3px 0 0 #ffb000; }
#jq-box .jq-row .t { color: #999; font-size: 11px; } #jq-box .jq-row .w { color: var(--text-bright, #eee); } #jq-box .jq-row .w small { color: #888; display: block; font-size: 10px; }
#jq-box .jq-si, #jq-toast .jq-si, .jq-pin .jq-si { display: inline-block; min-width: 28px; text-align: center; color: #000; border-radius: 2px; font-size: 11px; padding: 1px 0; }
#jq-box .jq-more { padding: 4px 8px 6px 80px; color: #aaa; font-size: 11px; line-height: 1.6; border-bottom: 1px solid var(--line, #1c1c1c); }
#jq-box .jq-sub { padding: 4px 6px; color: #888; font-size: 11px; border-bottom: 1px solid var(--line, #222); }
#jq-box .jq-src { padding: 5px 6px; color: #666; font-size: 10px; line-height: 1.5; }
#jq-toast { position: absolute; left: 6px; z-index: 4; max-width: min(330px, calc(100% - 12px)); padding: 6px 8px; background: rgba(74, 51, 0, .95); border: 1px solid #a8761a; color: #fff3d6; font-size: 12px; line-height: 1.55; }
#jq-toast.eew { background: rgba(90, 13, 13, .95); border-color: #a33; } #jq-toast.tsu { background: rgba(29, 39, 51, .96); border-color: #3fa9f5; } #jq-toast.tsu.lv4 { background: rgba(58, 0, 80, .96); border-color: #c800ff; } #jq-toast.tsu.lv3 { background: rgba(90, 13, 13, .96); border-color: #ff2800; } #jq-toast.tsu.lv2 { background: rgba(61, 56, 0, .96); border-color: #c9c200; } #jq-toast.jma { background: rgba(13, 42, 74, .95); border-color: #2b5c99; color: #e6f0ff; }
.jq-pin { width: 0; height: 0; pointer-events: none; }
.jq-pin i { position: absolute; display: block; pointer-events: none; box-sizing: border-box; }
.jq-pin .dot { left: -5px; top: -5px; width: 10px; height: 10px; border-radius: 50%; background: #ff2d2d; box-shadow: 0 0 0 2px #fff, 0 0 6px 2px rgba(0, 0, 0, .85); }
.jq-pin .ring, .jq-pin .pulse { left: -17px; top: -17px; width: 34px; height: 34px; border-radius: 50%; border: 2px solid #ffb000; }
.jq-pin .ring { box-shadow: 0 0 0 1px rgba(0, 0, 0, .75), inset 0 0 0 1px rgba(0, 0, 0, .75); } .jq-pin .pulse { animation: jqpulse 1.6s ease-out infinite; }
.jq-pin .h { top: -1px; width: 14px; height: 2px; background: #ffb000; box-shadow: 0 0 0 1px rgba(0, 0, 0, .6); } .jq-pin .h.l { left: -33px; } .jq-pin .h.r { left: 19px; }
.jq-pin .v { left: -1px; width: 2px; height: 14px; background: #ffb000; box-shadow: 0 0 0 1px rgba(0, 0, 0, .6); } .jq-pin .v.t { top: -33px; } .jq-pin .v.b { top: 19px; }
@keyframes jqpulse { from { transform: scale(1); opacity: .9; } to { transform: scale(3.2); opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .jq-pin .pulse { animation: none; opacity: 0; } }
.jq-pin .card { position: absolute; left: 0; bottom: 40px; transform: translateX(-50%); width: max-content; min-width: 150px; max-width: 240px; padding: 5px 24px 5px 8px; background: rgba(0, 0, 0, .93); border: 1px solid #ffb000; color: #eee; font-size: 12px; line-height: 1.5; pointer-events: auto; cursor: default; }
.jq-pin .card b { color: #fff; font-weight: normal; } .jq-pin .card small { display: block; color: #999; font-size: 10.5px; }
.jq-pin .card::after { content: ''; position: absolute; left: var(--ax, 50%); bottom: -7px; margin-left: -6px; border: 6px solid transparent; border-bottom: 0; border-top-color: #ffb000; }
.jq-pin .card button { position: absolute; right: 2px; top: 2px; background: none; border: 0; color: #aaa; font: inherit; font-size: 14px; line-height: 1; padding: 2px 5px; cursor: pointer; } .jq-pin .card button:hover { color: #fff; }
.jq-pin .card small.jq-tag { color: #ffcf66; font-size: 11px; }
.jq-pin.k-eew .ring, .jq-pin.k-eew .pulse { border-color: #ff3b30; } .jq-pin.k-eew .h, .jq-pin.k-eew .v { background: #ff3b30; } .jq-pin.k-eew .card { border-color: #ff3b30; background: rgba(50, 6, 6, .94); } .jq-pin.k-eew .card::after { border-top-color: #ff3b30; } .jq-pin.k-eew .card small.jq-tag { color: #ff9b94; }
.jq-pin.k-shake .ring, .jq-pin.k-shake .pulse { border-color: #ff7a1a; } .jq-pin.k-shake .h, .jq-pin.k-shake .v { background: #ff7a1a; } .jq-pin.k-shake .card { border-color: #ff7a1a; } .jq-pin.k-shake .card::after { border-top-color: #ff7a1a; } .jq-pin.k-shake .card small.jq-tag { color: #ffb27a; } .jq-pin.k-shake .dot { background: #ff7a1a; }
.jq-pin .card.below { bottom: auto; top: 40px; } .jq-pin .card.below::after { bottom: auto; top: -7px; border: 6px solid transparent; border-top: 0; border-bottom-color: #ffb000; }
.jq-pin.k-eew .card.below::after { border-bottom-color: #ff3b30; } .jq-pin.k-shake .card.below::after { border-bottom-color: #ff7a1a; }
.jq-pin.compact .card { left: 22px; bottom: auto; top: -17px; transform: none !important; min-width: 0; max-width: 150px; padding: 3px 20px 3px 6px; font-size: 11px; line-height: 1.4; } .jq-pin.compact .card::after, .jq-pin.compact .h.r { display: none; }
.jq-pin.compact.cl .card { left: auto; right: 22px; } .jq-pin.compact.cl .h.l { display: none; } .jq-pin.compact.cl .h.r { display: block; }
#jq-toast small { color: #e7cf9a; } #jq-toast.jma small { color: #b7cbe6; } #jq-toast .jq-tb { display: flex; gap: 6px; margin-top: 4px; } #jq-toast .jq-sep { border-top: 1px solid rgba(255, 255, 255, .25); margin: 5px 0; }
@media (max-width: 520px) { #jq-box { left: 6px; right: 6px; width: auto; top: auto !important; bottom: 26px; max-height: 58%; } #jq-toast { top: auto !important; bottom: 26px; } }`;
        document.head.appendChild(s);
    }
