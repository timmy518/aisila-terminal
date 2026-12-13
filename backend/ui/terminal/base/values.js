    const usd = (v, dp = 2) => v == null ? '–' : '$' + Number(v).toLocaleString('en-US', { minimumFractionDigits: dp, maximumFractionDigits: dp });
    const big = (v) => v == null ? '–' : Math.abs(v) >= 1e12 ? `${(v / 1e12).toFixed(2)}T` : Math.abs(v) >= 1e9 ? `${(v / 1e9).toFixed(2)}B` : Math.abs(v) >= 1e6 ? `${(v / 1e6).toFixed(2)}M` : Math.abs(v) >= 1e4 ? `${(v / 1e3).toFixed(1)}K` : Math.round(v).toLocaleString('en-US');
    const pctText = (v, dp = 2) => v == null || !isFinite(v) ? '–' : `${v > 0 ? '+' : ''}${v.toFixed(dp)}%`;
    const tone = (v) => v > 0 ? 'up' : v < 0 ? 'down' : 'flat';
    const kvCell = (label, value, cls, extra) => `<div><small>${label}</small><b class="${cls || ''}">${value}</b>${extra || ''}</div>`;
