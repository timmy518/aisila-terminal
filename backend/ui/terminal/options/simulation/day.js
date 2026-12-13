    function setSimulationDay(d, legs) {
        const end = legs.length ? Math.min(...legs.map((l) => d.expiries[l.exp].dte)) : 30;  // 가장 먼저 오는 만기까지를 본다
        const slider = $('sim-day');
        slider.max = Math.max(1, Math.floor(end)); sim.day = Math.min(sim.day, Number(slider.max)); slider.value = sim.day;
        $('sim-day-label').textContent = sim.day === 0 ? '오늘' : `${sim.day}일 뒤`;
        return end;
    }
