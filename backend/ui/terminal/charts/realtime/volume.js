    function liveVolumeDelta() {
        let lastVol = 0, volAt = 0;
        return tick => {
            if (tick.vol > 0) {
                const delta = lastVol > 0 && tick.vol > lastVol ? tick.vol - lastVol : 0;
                lastVol = tick.vol;
                volAt = Date.now();
                return delta;
            }
            return tick.size > 0 && Date.now() - volAt > 600000 ? tick.size : 0;
        };
    }
