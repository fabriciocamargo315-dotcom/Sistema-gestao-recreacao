document.addEventListener('DOMContentLoaded', () => {
    const el = document.getElementById('dados-grafico');
    const canvas = document.getElementById('grafico-mensal');
    if (!el || !canvas || typeof Chart === 'undefined') return;

    let dados;
    try {
        dados = JSON.parse(el.textContent);
    } catch (e) {
        console.error('Falha ao ler dados do gráfico:', e);
        return;
    }

    const labels   = dados.labels   || [];
    const entradas = dados.entradas || [];
    const saidas   = dados.saidas   || [];
    const saldo    = dados.saldo    || [];

    const corTexto = '#ccc';
    const corGrid  = 'rgba(255, 255, 255, 0.08)';

    new Chart(canvas, {
        type: 'bar',
        data: {
            labels,
            datasets: [
                {
                    label: 'Entradas',
                    data: entradas,
                    backgroundColor: 'rgba(34, 197, 94, 0.75)',
                    borderColor: '#22c55e',
                    borderWidth: 1,
                    borderRadius: 4,
                },
                {
                    label: 'Saídas',
                    data: saidas,
                    backgroundColor: 'rgba(239, 68, 68, 0.75)',
                    borderColor: '#ef4444',
                    borderWidth: 1,
                    borderRadius: 4,
                },
                {
                    label: 'Saldo',
                    data: saldo,
                    type: 'line',
                    borderColor: '#4f8cff',
                    backgroundColor: 'rgba(79, 140, 255, 0.15)',
                    borderWidth: 2,
                    tension: 0.3,
                    pointBackgroundColor: '#4f8cff',
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    fill: false,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#1e1e1e',
                    borderColor: '#333',
                    borderWidth: 1,
                    titleColor: '#fff',
                    bodyColor: '#ddd',
                    padding: 12,
                    callbacks: {
                        label: (ctx) => {
                            const v = ctx.parsed.y || 0;
                            const sinal = ctx.dataset.label === 'Saídas' ? '−' : '';
                            return `${ctx.dataset.label}: ${sinal} R$ ${v.toFixed(2).replace('.', ',')}`;
                        },
                    },
                },
            },
            scales: {
                x: {
                    grid: { color: corGrid, drawBorder: false },
                    ticks: { color: corTexto, font: { family: 'Poppins' } },
                },
                y: {
                    grid: { color: corGrid, drawBorder: false },
                    ticks: {
                        color: corTexto,
                        font: { family: 'Poppins' },
                        callback: (v) => 'R$ ' + v.toLocaleString('pt-BR'),
                    },
                },
            },
        },
    });
});
