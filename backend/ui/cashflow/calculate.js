    async function runSimulation() {
        const stocks = cashStockEntries();
        const payload = {manual_assets: cashSavingsEntries().concat(cashOtherEntries()), stocks};

        try {
            const btn = document.querySelector('.btn-submit');
            btn.innerHTML = "계산 중...";
            const data = await requestCashSimulation(payload);
            
            showCashResults(data);
            btn.innerHTML = "시뮬레이션 실행";
        } catch (error) {
            alert('시뮬레이션 결과를 받지 못했습니다. 잠시 뒤 다시 실행해 주세요.');
            document.querySelector('.btn-submit').innerHTML = "시뮬레이션 실행";
        }
    }

