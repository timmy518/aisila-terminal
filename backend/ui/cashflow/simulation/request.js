    async function requestCashSimulation(payload) {
        const apiUrl = '/api/simulate';  // 화면과 API가 같은 서버라 상대 주소면 된다 — NAS 주소를 코드에 두지 않는다 (11-06)
        const response = await fetch(apiUrl, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
        if (!response.ok) throw new Error('Simulation request failed');
        return response.json();
    }
