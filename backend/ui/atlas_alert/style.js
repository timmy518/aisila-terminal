    function style() {
        if (document.getElementById('qa-style')) return;
        const s = document.createElement('style'); s.id = 'qa-style';
        s.textContent = `#qa-box { position: fixed; right: 10px; bottom: 10px; z-index: 99999; display: flex; flex-direction: column-reverse; gap: 6px; max-width: min(380px, calc(100vw - 20px)); }
#qa-box .qa { padding: 8px 10px; background: rgba(20, 20, 20, .97); border: 1px solid #ffb000; border-left-width: 5px; color: #eee; font-size: 13px; line-height: 1.5; box-shadow: 0 4px 16px rgba(0, 0, 0, .6); }
#qa-box .qa.l3 { border-color: #ff3b30; background: rgba(60, 8, 8, .97); } #qa-box .qa.l4 { border-color: #c800ff; background: rgba(45, 0, 62, .97); }
#qa-box .qa b { color: #fff; } #qa-box .qa small { color: #aaa; display: block; } #qa-box .qa .qa-b { display: flex; gap: 6px; margin-top: 5px; }
#qa-box .qa button, #qa-ask button { background: none; border: 1px solid #555; color: #ddd; font: inherit; font-size: 12px; padding: 2px 8px; cursor: pointer; }
#qa-ask { position: fixed; left: 10px; bottom: 10px; z-index: 99998; max-width: min(420px, calc(100vw - 20px)); padding: 8px 10px; background: rgba(20, 20, 20, .97); border: 1px solid #ffb000; color: #ddd; font-size: 12px; line-height: 1.5; }
#qa-ask small { color: #999; display: block; } #qa-ask .qa-b { display: flex; gap: 6px; margin-top: 5px; }`;
        document.head.appendChild(s);
    }
