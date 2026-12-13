    let latestSimulation = 0;

    async function runSimulation() {
        const request = ++latestSimulation;
        const btn = document.querySelector('.btn-submit');
        btn.textContent = '계산 중...';
        try {
            const stocks = cashStockEntries();
            const manual_assets = cashSavingsEntries().concat(cashOtherEntries());
            const data = await requestCashSimulation({manual_assets, stocks});
            if (request === latestSimulation) showCashResults(data);
        } catch (error) {
            if (request === latestSimulation) {
                alert('시뮬레이션 결과를 받지 못했습니다. 잠시 뒤 다시 실행해 주세요.');
            }
        } finally {
            if (request === latestSimulation) btn.textContent = '시뮬레이션 실행';
        }
    }

