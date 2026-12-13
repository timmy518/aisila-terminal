    function renderChart(detailedData) {
        const ctx = document.getElementById('cashflowChart').getContext('2d');
        const labels = [
            "1월", "2월", "3월", "4월", "5월", "6월", 
            "7월", "8월", "9월", "10월", "11월", "12월", 
            "", "연 1회"
        ];
        
        const datasets = detailedData.map((asset, index) => {
            return { type: 'bar', label: asset.name, data: asset.data, backgroundColor: palette[index % palette.length], borderWidth: 1, borderColor: '#111' };
        });

        if (mixChart) mixChart.destroy();
        mixChart = new Chart(ctx, {
            type: 'bar', data: { labels: labels, datasets: datasets },
            options: {
                responsive: true, interaction: { mode: 'index', intersect: false },
                scales: { x: { stacked: true, grid: { color: '#222222' } }, y: { stacked: true, beginAtZero: true, grid: { color: '#222222' } } },
                plugins: {
                    legend: { labels: { font: { size: 12 }, color: '#eee' } },
                    tooltip: { 
                        callbacks: { 
                            label: function(context) { 
                                if(context.label === "") return null;
                                let label = context.dataset.label || ''; if (label) { label += ': '; } if (context.parsed.y !== null) { label += formatKRW(context.parsed.y) + '원'; } return label; 
                            } 
                        } 
                    }
                }
            }
        });
    }

