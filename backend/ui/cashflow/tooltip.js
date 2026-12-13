    // 터미널과 화면을 맞추는 부분. 계산은 위 스크립트가 하고, 여기서는 차트 색과 글자 크기만 바꾼다
    if (window.Chart) { Chart.defaults.borderColor = '#2a2a2a'; Chart.defaults.font.size = 11; Chart.defaults.maintainAspectRatio = false; }  // 높이는 .chart-box가 정한다
    // 차트 풍선 도움말은 마우스 포인터 위쪽에 띄운다 (터미널과 같은 규칙). 포인터 그림은 가리키는 점에서 오른쪽 아래로 뻗으므로 큰 포인터를 써도 가려지지 않는다.
    // 위에 자리가 없을 때만 포인터 그림 아래로 충분히 내린다
    if (window.Chart && Chart.Tooltip) {
        Chart.Tooltip.positioners.clearOfPointer = function (items, at) {
            if (!items.length) return false;
            return at.y - (this.height || 90) - 16 >= 0 ? { x: at.x, y: at.y - 16, xAlign: 'center', yAlign: 'bottom' } : { x: at.x, y: at.y + 76, xAlign: 'center', yAlign: 'top' };
        };
        Chart.defaults.plugins.tooltip.position = 'clearOfPointer';
    }
    if (typeof palette !== 'undefined') palette.splice(0, palette.length, '#ffb000', '#00bfff', '#22dd66', '#b388ff', '#ff4444', '#00ced1', '#e6d35c', '#ff8c42');
