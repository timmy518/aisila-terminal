
    // ---------------------------------------------------------------- 지켜보기 (일본 탭) · 창
    function watch(flag, opts) {
        if (flag) {
            map = opts.map; root = opts.root; openWin = opts.openWindow || null; if (opts.ready) ready = opts.ready; if (opts.auto) autoOn = opts.auto;
            if (opts.region === 'kr') {  // 대한민국 탭 (2026-10-27): 강진 모니터는 받지 않고 일본 동해·대한해협 쪽 쓰나미만
                if (mode === 'jp') { watching = false; if (!on) detach(); }
                mode = 'kr'; krAttach();
            } else {
                if (mode === 'kr') krDetach();
                mode = 'jp'; watching = true; attach();
            }
        } else {
            if (mode === 'kr') krDetach();
            mode = ''; watching = false;
            if (!on) detach(); else { hideToast(); }
        }
    }
