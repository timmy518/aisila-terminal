    // 자동 확대로 꽂을 때: 목록에서 고른 줄은 풀고(기상청 정보면 그 줄을 편다)
    function autoPin(s, eid) {
        if (!s) return;
        const was = openEid; openEid = eid || '';
        showPin(s);
        if (on && was !== openEid) renderList();
    }
    // 1초마다: 자동으로 꽂은 속보·흔들림 표지를 새 값으로 (자리·카드만)
//     function updatePin() {
//         if (!pin) return;
//         if (pin.kind === 'eew' && eew && pin.group === 'eew:' + eew.report_id) showPin(specEew(eew));
//         else if (pin.kind === 'shake' && shake && shake.event && pin.group === 'shake:' + shake.event.id) showPin(specShake(shake.event));
//     }
