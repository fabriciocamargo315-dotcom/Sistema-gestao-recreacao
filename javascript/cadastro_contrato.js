document.addEventListener('DOMContentLoaded', () => {

    document.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-acao]');
        if (!btn) return;
        if (btn.disabled) return;

        const acao = btn.dataset.acao;
        const td = btn.closest('td.acoes[data-id]');
        const id = td ? parseInt(td.dataset.id, 10) : null;

        switch (acao) {
            case 'toggle-status':
                e.stopPropagation();
                toggleStatusMenu(e, id);
                return;

            case 'mudar-status':
                alterarStatus(id, btn.dataset.status);
                return;

            case 'detalhes':
                verDetalhes(id);
                return;

            case 'imprimir-orcamento':
                imprimirOrcamento(id);
                return;

            case 'gerar-contrato':
                gerarContrato(id);
                return;

            case 'ver-congelado':
                verCongelado(id);
                return;

            case 'imprimir':
                imprimirContrato(id);
                return;
        }
    });

    const inputBusca   = document.getElementById('filtro-busca');
    const selectStatus = document.getElementById('filtro-status');
    const dataInicio   = document.getElementById('filtro-data-inicio');
    const dataFim      = document.getElementById('filtro-data-fim');

    [inputBusca, selectStatus, dataInicio, dataFim].forEach(el => {
        if (!el) return;
        el.addEventListener('input', aplicarFiltros);
        el.addEventListener('change', aplicarFiltros);
    });

    document.addEventListener('click', (e) => {
        if (!e.target.closest('.dropdown')) {
            document.querySelectorAll('.dropdown-menu').forEach(m => m.classList.remove('aberto'));
        }
    });

    atualizarEstatisticas();
});

function aplicarFiltros() {
    const termo  = (document.getElementById('filtro-busca')?.value || '').toLowerCase().trim();
    const status = (document.getElementById('filtro-status')?.value || '').toUpperCase();
    const de     = document.getElementById('filtro-data-inicio')?.value || '';
    const ate    = document.getElementById('filtro-data-fim')?.value || '';

    document.querySelectorAll('.linha-orcamento').forEach(tr => {
        let mostrar = true;

        if (termo && !(tr.dataset.busca || '').includes(termo)) mostrar = false;
        if (status && tr.dataset.status !== status) mostrar = false;
        if (de && tr.dataset.data && tr.dataset.data < de) mostrar = false;
        if (ate && tr.dataset.data && tr.dataset.data > ate) mostrar = false;

        tr.style.display = mostrar ? '' : 'none';
    });

    atualizarEstatisticas();
}

function limparFiltros() {
    document.getElementById('filtro-busca').value = '';
    document.getElementById('filtro-status').value = '';
    document.getElementById('filtro-data-inicio').value = '';
    document.getElementById('filtro-data-fim').value = '';
    aplicarFiltros();
}

function atualizarEstatisticas() {
    let concluidos = 0, pendentes = 0, inativos = 0;
    const visiveis = [];

    document.querySelectorAll('.linha-orcamento').forEach(tr => {
        if (tr.style.display === 'none') return;
        visiveis.push(tr);
        const st = (tr.dataset.status || '').toUpperCase();
        if (st === 'CONCLUIDO') concluidos++;
        else if (st === 'INATIVO') inativos++;
        else pendentes++;
    });

    const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    set('stat-ativos', concluidos);
    set('stat-pendentes', pendentes);
    set('stat-inativos', inativos);
    set('stat-total', visiveis.length);
}

function toggleStatusMenu(event, orcamentoId) {
    if (event) event.stopPropagation();

    const td = document.querySelector(`td.acoes[data-id="${orcamentoId}"]`);
    if (!td) return;

    const menu = td.querySelector('.dropdown-menu');
    if (!menu) return;

    const estavaAberto = menu.classList.contains('aberto');
    document.querySelectorAll('.dropdown-menu').forEach(m => m.classList.remove('aberto'));

    if (!estavaAberto) menu.classList.add('aberto');
}

function alterarStatus(orcamentoId, novoStatus) {
    document.querySelectorAll('.dropdown-menu').forEach(m => m.classList.remove('aberto'));

    document.getElementById('modal-status-id').value = orcamentoId;
    document.getElementById('modal-status-novo').value = novoStatus;

    const labels = {
        'CONCLUIDO': 'Concluído',
        'PENDENTE':  'Pendente',
        'INATIVO':   'Inativo',
    };
    const label = labels[novoStatus.toUpperCase()] || novoStatus;

    document.getElementById('modal-status-texto').innerHTML =
        `Deseja marcar o orçamento <strong>#${String(orcamentoId).padStart(4, '0')}</strong> como <strong>${label}</strong>?`;

    abrirModal('modal-status');
}

function confirmarAlteracaoStatus() {
    const id   = document.getElementById('modal-status-id').value;
    const novo = document.getElementById('modal-status-novo').value;

    fetch(`/contratos/${id}/status`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: novo })
    })
    .then(r => r.json())
    .then(data => {
        if (data.status === 'sucesso') {
            const tr = document.querySelector(`.linha-orcamento[data-id="${id}"]`);
            if (tr) {
                tr.dataset.status = novo;
                atualizarBadgeStatus(tr, novo);
            }
            atualizarEstatisticas();
            fecharModal('modal-status');
            mostrarToast(`Status alterado para ${novo}.`, 'sucesso');
        } else {
            mostrarToast(data.mensagem || 'Erro ao alterar status.', 'erro');
        }
    })
    .catch(() => mostrarToast('Erro de comunicação com o servidor.', 'erro'));
}

function atualizarBadgeStatus(tr, status) {
    const td = tr.querySelector('td:nth-child(6)');
    if (!td) return;

    const mapa = {
        'CONCLUIDO': `<span class="badge badge-success"><i class="fa-solid fa-circle-check"></i> Concluído</span>`,
        'INATIVO':   `<span class="badge badge-secondary"><i class="fa-solid fa-circle-xmark"></i> Inativo</span>`,
        'PENDENTE':  `<span class="badge badge-warning"><i class="fa-solid fa-clock"></i> Pendente</span>`,
    };
    td.innerHTML = mapa[status.toUpperCase()] || status;
}

function verDetalhes(id) {
    const conteudo = document.getElementById('modal-detalhes-conteudo');
    conteudo.innerHTML = '<p class="text-muted">Carregando...</p>';
    abrirModal('modal-detalhes');

    fetch(`/contratos/${id}/detalhes`)
        .then(r => r.json())
        .then(data => {
            if (data.status !== 'sucesso') {
                conteudo.innerHTML = `<p class="text-erro">${esc(data.mensagem || 'Erro.')}</p>`;
                return;
            }
            conteudo.innerHTML = renderDetalhes(data.orcamento);
        })
        .catch(() => {
            conteudo.innerHTML = '<p class="text-erro">Erro ao carregar detalhes.</p>';
        });
}

function esc(valor) {
    return String(valor ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function renderDetalhes(o) {
    const moeda = v => `R$ ${Number(v).toFixed(2).replace('.', ',')}`;

    const linhas = (o.itens || []).map(it => `
        <tr>
            <td>${esc(it.servico)}</td>
            <td>${esc(it.variacao)}</td>
            <td class="text-center">${esc(it.quantidade)} ${esc(it.unidadeMedida)}</td>
            <td class="text-end">${moeda(it.valorUnitario)}</td>
            <td class="text-end">${moeda(it.valorSubtotal)}</td>
        </tr>
    `).join('');

    const campo = (rotulo, valor) =>
        `<div><span class="label">${rotulo}:</span> <span class="value">${esc(valor || '—')}</span></div>`;

    return `
        <div class="detalhes-grid">
            ${campo('Cliente', o.cliente)}
            ${campo('Documento', o.documento)}
            ${campo('Evento', o.eventoTitulo)}
            ${campo('Local', o.eventoLocal)}
            ${campo('Data', o.dataEvento)}
            ${campo('Horário', o.horario)}
            ${campo('Status', o.status)}
            ${campo('Valor Total', moeda(o.valorTotal))}
        </div>
        <h4 class="mt-3">Itens</h4>
        <table class="tabela-subdetalhes">
            <thead>
                <tr>
                    <th>Serviço</th>
                    <th>Variação</th>
                    <th class="text-center">Qtd</th>
                    <th class="text-end">Unitário</th>
                    <th class="text-end">Subtotal</th>
                </tr>
            </thead>
            <tbody>${linhas}</tbody>
        </table>
    `;
}

function gerarContrato(id) {
    if (!confirm(
        'Gerar contrato para este orçamento?\n\n' +
        'Após gerado, os dados serão congelados e não poderão ser alterados.'
    )) return;

    fetch(`/contratos/${id}/congelar`, { method: 'POST' })
        .then(r => r.json())
        .then(data => {
            if (data.status === 'sucesso') {
                mostrarToast('Contrato gerado e congelado com sucesso!', 'sucesso');
                setTimeout(() => window.location.reload(), 700);
            } else {
                mostrarToast(data.mensagem || 'Erro ao gerar contrato.', 'erro');
            }
        })
        .catch(() => mostrarToast('Erro de comunicação com o servidor.', 'erro'));
}

function verCongelado(id) {
    window.open(`/contratos/${id}/congelado`, '_blank');
}

function imprimirContrato(id) {
    const iframe = document.getElementById('iframe-contrato');

    if (!iframe) {
        window.open(`/contratos/${id}/imprimir?auto=1`, '_blank');
        return;
    }

    const url = `/contratos/${id}/imprimir?auto=1&t=${Date.now()}`;
    iframe.src = 'about:blank';
    setTimeout(() => {
        iframe.src = url;
    }, 50);
}

function imprimirOrcamento(id) {
    const iframe = document.getElementById('iframe-contrato');

    if (!iframe) {
        window.open(`/contratos/${id}/imprimir-orcamento?auto=1`, '_blank');
        return;
    }

    const url = `/contratos/${id}/imprimir-orcamento?auto=1&t=${Date.now()}`;
    iframe.src = 'about:blank';
    setTimeout(() => {
        iframe.src = url;
    }, 50);
}

function abrirModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.add('aberto');
}

function fecharModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove('aberto');
}

function mostrarToast(msg, tipo = 'info') {
    const t = document.getElementById('toast');
    if (!t) return;
    t.textContent = msg;
    t.className = `toast aberto toast-${tipo}`;
    setTimeout(() => t.classList.remove('aberto'), 3500);
}
