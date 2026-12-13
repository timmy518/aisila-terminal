    function bindLiveCanvas(head, body, chart) {
        head.querySelector('.rt-draw').onchange = (ev) => { const tool = ev.target.value; ev.target.value = ''; if (tool === 'clear') chart.removeOverlay(); else if (tool) chart.createOverlay({ name: tool }); };
        const sizer = new ResizeObserver(() => chart.resize());
        sizer.observe(body);
        return () => sizer.disconnect();
    }
