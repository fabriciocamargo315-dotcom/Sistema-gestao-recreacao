// static/javascript/caixa.js

document.addEventListener('DOMContentLoaded', () => {

    /* ============================================================
       ABAS
       ============================================================ */
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });

    const params = new URLSearchParams(location.search);
    if (params.get('aba') === 'movimentacao') switchTab('movimentacao');

    /* ============================================================
       FORM DE LANÇAMENTO — comportamento dinâmico
       ============================================================ */
    const radiosTipo     = document.querySelectorAll('input[name="tipo"]');
    const campoContrato  = document.getElementById('campo-contrato');
    const campoAjudante  = document.getElementById('campo-ajudante');
    const selectContrato = document.getElementById('orcamentoId');
    const selectAjudante = document.getElementById('ajudanteId');
    const inputValor     = document.getElementById('valor');
    const inputQtd       = document.getElementById('quantidade');
    const checkQuebra    = document.getElementById('isQuebraContrato');

    radiosTipo.forEach(r => r.addEventListener('change', atualizarCamposDinamicos));

    function atualizarCamposDinamicos() {
        const tipo = document.querySelector('input[name="tipo"]:checked')?.value;

        if (tipo === 'ENTRADA') {
            campoContrato.classList.remove('campo-oculto');
            campoAjudante.classList.add('campo-oculto');
            // Contrato agora é OPCIONAL (lançamento avulso permitido)
            selectContrato.required = false;
            if (selectAjudante) selectAjudante.value = '';
        } else {
            campoContrato.classList.add('campo-oculto');
            campoAjudante.classList.remove('campo-oculto');
            selectContrato.required = false;
            selectContrato.value = '';
            if (checkQuebra) checkQuebra.checked = false;

            const info = document.getElementById('info-saldo');
            if (info) info.classList.add('d-none');
        }
        atualizarEstadoQuebra();
    }

    // Quebra de contrato só faz sentido com um contrato selecionado
    function atualizarEstadoQuebra() {
        if (!checkQuebra) return;
        const temContrato = !!selectContrato?.value;
        checkQuebra.disabled = !temContrato;
        if (!temContrato) checkQuebra.checked = false;
    }

    // Máscara de valor + preview
    inputValor?.addEventListener('input', (e) => {
        let v = e.target.value.replace(/\D/g, '');
        if (!v) { e.target.value = ''; atualizarPreview(); return; }
        v = v.padStart(3, '0');
        const inteiros = v.slice(0, -2).replace(/^0+/, '') || '0';
        const centavos = v.slice(-2);
        const intFmt = inteiros.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
        e.target.value = `${intFmt},${centavos}`;
        atualizarPreview();
    });

    inputQtd?.addEventListener('input', atualizarPreview);

    function atualizarPreview() {
        const unit = parseFloat((inputValor?.value || '0').replace(/\./g, '').replace(',', '.')) || 0;
        const qtd  = parseInt(inputQtd?.value || '1', 10) || 1;
        const total = unit * qtd;
        const el = document.getElementById('preview-total');
        if (el) el.textContent = qtd > 1 ? `${qtd} × ${formatarMoeda(unit)} = ${formatarMoeda(total)}` : formatarMoeda(total);
    }

    /* ============================================================
       INFO-SALDO do contrato vinculado
       ============================================================ */
    const infoSaldo   = document.getElementById('info-saldo');
    const infoTotal   = document.getElementById('info-total');
    const infoLancado = document.getElementById('info-lancado');
    const infoFalta   = document.getElementById('info-falta');

    selectContrato?.addEventListener('change', () => {
        atualizarEstadoQuebra();
        atualizarInfoSaldo();
    });
    checkQuebra?.addEventListener('change', atualizarInfoSaldo);

    function atualizarInfoSaldo() {
        if (!selectContrato || !infoSaldo) return;
        const opt = selectContrato.options[selectContrato.selectedIndex];
        const falta = parseFloat(opt?.dataset?.falta || '0');
        const total = parseFloat(opt?.dataset?.total || '0');
        const lancado = parseFloat(opt?.dataset?.lancado || '0');

        if (!selectContrato.value) { infoSaldo.classList.add('d-none'); return; }
        infoSaldo.classList.remove('d-none');

        if (checkQuebra && checkQuebra.checked) {
            infoFalta.parentElement.style.opacity = '0.3';
            infoFalta.textContent = "Livre (Quebra)";
        } else {
            infoFalta.parentElement.style.opacity = '1';
            infoFalta.textContent = formatarMoeda(falta);
        }
        infoTotal.textContent   = formatarMoeda(total);
        infoLancado.textContent = formatarMoeda(lancado);
    }

    /* ============================================================
       CONTADOR DA DESCRIÇÃO E FILTROS
       ============================================================ */
    const textareaDesc = document.getElementById('descricao');
    const contadorDesc = document.getElementById('contador-descricao');
    if (textareaDesc && contadorDesc) {
        const atualizarContador = () => { contadorDesc.textContent = textareaDesc.value.length; };
        textareaDesc.addEventListener('input', atualizarContador);
        atualizarContador();
    }

    ['filtro-busca', 'filtro-tipo', 'filtro-forma', 'filtro-data-inicio', 'filtro-data-fim'].forEach(id => {
        const el = document.getElementById(id);
        if (!el) return;
        el.addEventListener('input', aplicarFiltros);
        el.addEventListener('change', aplicarFiltros);
    });

    document.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-acao="editar"]');
        if (!btn) return;
        const tr = btn.closest('.linha-mov');
        if (tr) abrirModalEdicao(tr);
    });

    /* ============================================================
       EDIÇÃO — MÁSCARAS E CAMPOS DINÂMICOS
       ============================================================ */
    const editValor = document.getElementById('edit-valor');
    editValor?.addEventListener('input', (e) => {
        let v = e.target.value.replace(/\D/g, '');
        if (!v) { e.target.value = ''; return; }
        v = v.padStart(3, '0');
        const inteiros = v.slice(0, -2).replace(/^0+/, '') || '0';
        const centavos = v.slice(-2);
        const intFmt = inteiros.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
        e.target.value = `${intFmt},${centavos}`;
    });

    document.querySelectorAll('input[name="edit_tipo"]').forEach(r => {
        r.addEventListener('change', atualizarContratoEdit);
    });

    function atualizarContratoEdit() {
        const tipo = document.querySelector('input[name="edit_tipo"]:checked')?.value;
        const campoContrato = document.getElementById('edit-campo-contrato');
        const campoAjudante = document.getElementById('edit-campo-ajudante');
        const selContrato = document.getElementById('edit-orcamentoId');
        const selAjudante = document.getElementById('edit-ajudanteId');

        if (tipo === 'ENTRADA') {
            campoContrato.classList.remove('campo-oculto');
            campoAjudante.classList.add('campo-oculto');
            selContrato.required = false; // contrato opcional
            if (selAjudante) selAjudante.value = '';
        } else {
            campoContrato.classList.add('campo-oculto');
            campoAjudante.classList.remove('campo-oculto');
            selContrato.required = false;
            if (selContrato) selContrato.value = '';
        }
    }

    // Data do lançamento: padrão = hoje
    const inputData = document.getElementById('dataMovimentacao');
    if (inputData && !inputData.value) inputData.value = hojeISO();

    // Estado inicial (feito por último, depois de todas as constantes existirem)
    atualizarCamposDinamicos();
});

/* ============================================================
   SALVAR LANÇAMENTO
   ============================================================ */
function salvarLancamento(event) {
    event.preventDefault();

    const form = event.target;
    const formData = new FormData(form);

    const tipo = formData.get('tipo');
    const valorRaw = (formData.get('valor') || '').trim();
    const valorLimpo = valorRaw.replace(/\./g, '').replace(',', '.');
    const valor = parseFloat(valorLimpo);
    const quantidade = parseInt(formData.get('quantidade') || '1', 10);

    if (!valor || valor <= 0) { mostrarToast('Informe um valor válido.', 'erro'); return; }
    if (!quantidade || quantidade < 1) { mostrarToast('Informe uma quantidade válida.', 'erro'); return; }

    const dataMovimentacao = formData.get('dataMovimentacao');
    if (!dataMovimentacao) { mostrarToast('Informe a data do lançamento.', 'erro'); return; }

    const formaPagamento = formData.get('formaPagamento');
    const orcamentoId = formData.get('orcamentoId') || null;
    const ajudanteId = formData.get('ajudanteId') || null;

    // Quebra de contrato só vale quando há contrato vinculado
    const isQuebraContrato = !!orcamentoId && document.getElementById('isQuebraContrato').checked;

    // Valida limite apenas se houver contrato vinculado e não for quebra
    if (tipo === 'ENTRADA' && orcamentoId && !isQuebraContrato) {
        const sel = document.getElementById('orcamentoId');
        const opt = sel.options[sel.selectedIndex];
        const falta = parseFloat(opt?.dataset?.falta || '0');
        const totalNovo = valor * quantidade;

        if (totalNovo > falta + 0.001) {
            mostrarToast(`Valor acima do saldo restante. Faltam apenas ${formatarMoeda(falta)} para concluir este contrato. Se for uma quebra, marque a caixa.`, 'erro');
            return;
        }
    }

    const payload = {
        tipo,
        valor,
        quantidade,
        formaPagamento,
        dataMovimentacao,
        orcamentoId: orcamentoId ? parseInt(orcamentoId, 10) : null,
        ajudanteId: ajudanteId ? parseInt(ajudanteId, 10) : null,
        descricao: (formData.get('descricao') || '').trim() || null,
        isQuebraContrato
    };

    fetch('/caixa/nova', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    })
    .then(r => r.json())
    .then(data => {
        if (data.status !== 'sucesso') { mostrarToast(data.mensagem || 'Erro ao salvar.', 'erro'); return; }
        const total = data.total;
        const plural = data.criadas > 1 ? 's' : '';

        if (data.orcamento_concluido) {
            mostrarToast(`Lançamento registrado. Contrato CONCLUÍDO (total ${formatarMoeda(total)}).`, 'sucesso');
        } else if (data.falta_apos && data.falta_apos > 0) {
            mostrarToast(`${data.criadas} lançamento${plural} registrado${plural} (${formatarMoeda(total)}). Faltam ${formatarMoeda(data.falta_apos)} para concluir.`, 'info');
        } else {
            let sufixo = '';
            if (isQuebraContrato) sufixo = ' (Quebra de Contrato)';
            else if (tipo === 'ENTRADA' && !orcamentoId) sufixo = ' (avulso)';
            mostrarToast(`${data.criadas} lançamento${plural} registrado${plural} (${formatarMoeda(total)})${sufixo}.`, 'sucesso');
        }

        setTimeout(() => { window.location.href = '/caixa/?aba=movimentacao'; }, 1200);
    })
    .catch(() => mostrarToast('Erro de comunicação com o servidor.', 'erro'));
}

function limparFormulario() {
    const form = document.getElementById('form-lancamento');
    if (form) form.reset();

    document.getElementById('campo-contrato').classList.remove('campo-oculto');
    document.getElementById('campo-ajudante').classList.add('campo-oculto');
    document.getElementById('preview-total').textContent = 'R$ 0,00';
    document.getElementById('quantidade').value = 1;

    // reset() apaga a data: recoloca a de hoje
    const data = document.getElementById('dataMovimentacao');
    if (data) data.value = hojeISO();

    const chk = document.getElementById('isQuebraContrato');
    if (chk) {
        chk.checked = false;
        chk.disabled = true; // sem contrato selecionado após o reset
    }

    const contador = document.getElementById('contador-descricao');
    if (contador) contador.textContent = '0';
    const info = document.getElementById('info-saldo');
    if (info) info.classList.add('d-none');
}

/* ============================================================
   EDITAR MOVIMENTAÇÃO
   ============================================================ */
function abrirModalEdicao(tr) {
    const id = tr.dataset.id;
    const tipo = (tr.dataset.tipo || 'ENTRADA').toUpperCase();
    const forma = (tr.dataset.forma || '').toUpperCase();
    const valor = parseFloat(tr.dataset.valor || '0').toFixed(2).replace('.', ',');

    const tds = tr.querySelectorAll('td');
    const descricao = tds[3]?.innerText.trim() || '';
    const orcamentoId = tr.dataset.orcamentoId || '';
    const ajudanteId = tr.dataset.ajudanteId || '';

    document.getElementById('edit-id').value = id;
    document.getElementById('edit-valor').value = valor;
    document.getElementById('edit-data').value = tr.dataset.data || hojeISO();
    document.getElementById('edit-formaPagamento').value = forma;
    document.getElementById('edit-descricao').value = descricao === '—' ? '' : descricao;
    document.querySelector(`input[name="edit_tipo"][value="${tipo}"]`).checked = true;

    const selContrato = document.getElementById('edit-orcamentoId');
    const selAjudante = document.getElementById('edit-ajudanteId');
    const campoContrato = document.getElementById('edit-campo-contrato');
    const campoAjudante = document.getElementById('edit-campo-ajudante');

    // A lista só traz contratos pendentes e ajudantes ativos. Se o vínculo atual
    // não estiver nela (contrato concluído/inativo, ajudante inativo), cria a opção
    // para não enviar o campo vazio e apagar o vínculo ao salvar.
    [selContrato, selAjudante].forEach(sel => {
        sel?.querySelectorAll('option[data-temporaria]').forEach(o => o.remove());
    });
    const rotulo = (tds[4]?.innerText || '').split('\n')[0].trim();

    if (tipo === 'ENTRADA') {
        campoContrato.classList.remove('campo-oculto');
        campoAjudante.classList.add('campo-oculto');
        selContrato.required = false; // contrato opcional
        garantirOpcao(
            selContrato, orcamentoId,
            `#${String(orcamentoId).padStart(4, '0')} — ${rotulo || 'contrato vinculado'}`
        );
        selContrato.value = orcamentoId;
        if (selAjudante) selAjudante.value = '';
    } else {
        campoContrato.classList.add('campo-oculto');
        campoAjudante.classList.remove('campo-oculto');
        selContrato.required = false;
        if (selAjudante) {
            garantirOpcao(selAjudante, ajudanteId, rotulo || 'Ajudante vinculado');
            selAjudante.value = ajudanteId;
        }
        selContrato.value = '';
    }

    abrirModal('modal-edit-mov');
}

function garantirOpcao(select, valor, texto) {
    if (!select || !valor) return;
    const existe = Array.from(select.options).some(o => o.value === String(valor));
    if (existe) return;
    const opt = document.createElement('option');
    opt.value = valor;
    opt.textContent = texto;
    opt.dataset.temporaria = '1';
    select.appendChild(opt);
}

function salvarEdicao(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);

    const id = formData.get('id');
    const tipo = formData.get('edit_tipo');
    const valorRaw = (formData.get('edit_valor') || '').trim();
    const valor = parseFloat(valorRaw.replace(/\./g, '').replace(',', '.'));
    const formaPagamento = formData.get('edit_formaPagamento');
    const orcamentoId = formData.get('edit_orcamentoId') || null;
    const ajudanteId = formData.get('edit_ajudanteId') || null;

    if (!valor || valor <= 0) { mostrarToast('Informe um valor válido.', 'erro'); return; }

    const dataMovimentacao = formData.get('edit_data');
    if (!dataMovimentacao) { mostrarToast('Informe a data do lançamento.', 'erro'); return; }

    const payload = {
        tipo,
        valor,
        formaPagamento,
        dataMovimentacao,
        orcamentoId: orcamentoId ? parseInt(orcamentoId, 10) : null,
        ajudanteId: ajudanteId ? parseInt(ajudanteId, 10) : null,
        descricao: (formData.get('edit_descricao') || '').trim() || null,
    };

    fetch(`/caixa/editar/${id}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    })
    .then(r => r.json())
    .then(data => {
        if (data.status === 'sucesso') {
            mostrarToast('Movimentação atualizada.', 'sucesso');
            fecharModal('modal-edit-mov');
            setTimeout(() => window.location.reload(), 500);
        } else {
            mostrarToast(data.mensagem || 'Erro ao atualizar.', 'erro');
        }
    })
    .catch(() => mostrarToast('Erro de comunicação com o servidor.', 'erro'));
}

/* ============================================================
   ABAS, FILTROS, RESUMO, MODAL E TOAST
   ============================================================ */
function switchTab(nome) {
    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    const conteudo = document.getElementById(`tab-${nome}`);
    const botao = document.querySelector(`.tab-btn[data-tab="${nome}"]`);
    if (conteudo) conteudo.classList.add('active');
    if (botao) botao.classList.add('active');
}

function aplicarFiltros() {
    const termo  = (document.getElementById('filtro-busca')?.value || '').toLowerCase().trim();
    const tipo   = (document.getElementById('filtro-tipo')?.value || '').toUpperCase();
    const forma  = (document.getElementById('filtro-forma')?.value || '').toUpperCase();
    const de     = document.getElementById('filtro-data-inicio')?.value || '';
    const ate    = document.getElementById('filtro-data-fim')?.value || '';

    document.querySelectorAll('.linha-mov').forEach(tr => {
        let mostrar = true;
        if (termo && !(tr.dataset.busca || '').includes(termo)) mostrar = false;
        if (tipo && tr.dataset.tipo !== tipo) mostrar = false;
        if (forma && tr.dataset.forma !== forma) mostrar = false;
        if (de && tr.dataset.data && tr.dataset.data < de) mostrar = false;
        if (ate && tr.dataset.data && tr.dataset.data > ate) mostrar = false;
        tr.style.display = mostrar ? '' : 'none';
    });
    recalcularResumo();
}

function limparFiltros() {
    document.getElementById('filtro-busca').value = '';
    document.getElementById('filtro-tipo').value = '';
    document.getElementById('filtro-forma').value = '';
    document.getElementById('filtro-data-inicio').value = '';
    document.getElementById('filtro-data-fim').value = '';
    aplicarFiltros();
}

function recalcularResumo() {
    let entradas = 0, saidas = 0, qtdEntradas = 0, qtdSaidas = 0;
    document.querySelectorAll('.linha-mov').forEach(tr => {
        if (tr.style.display === 'none') return;
        const valor = parseFloat(tr.dataset.valor) || 0;
        const tipo = (tr.dataset.tipo || '').toUpperCase();
        if (tipo === 'ENTRADA') { entradas += valor; qtdEntradas++; }
        else if (tipo === 'SAIDA') { saidas += valor; qtdSaidas++; }
    });
    const saldo = entradas - saidas;
    setTexto('total-entradas', formatarMoeda(entradas));
    setTexto('total-saidas',   formatarMoeda(saidas));
    setTexto('total-saldo',    formatarMoeda(saldo));
    setTexto('qtd-entradas', `${qtdEntradas} lançamento${qtdEntradas !== 1 ? 's' : ''}`);
    setTexto('qtd-saidas',   `${qtdSaidas} lançamento${qtdSaidas !== 1 ? 's' : ''}`);
    const cardSaldo = document.getElementById('card-saldo');
    if (cardSaldo) {
        cardSaldo.classList.remove('positivo', 'negativo');
        cardSaldo.classList.add(saldo >= 0 ? 'positivo' : 'negativo');
    }
}

function abrirModal(id) { const el = document.getElementById(id); if (el) el.classList.add('aberto'); }
function fecharModal(id) { const el = document.getElementById(id); if (el) el.classList.remove('aberto'); }
function setTexto(id, valor) { const el = document.getElementById(id); if (el) el.textContent = valor; }
function formatarMoeda(v) { return 'R$ ' + (v || 0).toFixed(2).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '.'); }
function hojeISO() {
    const d = new Date();
    d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); // fuso local
    return d.toISOString().slice(0, 10);
}
function mostrarToast(msg, tipo = 'info') {
    const t = document.getElementById('toast');
    if (!t) return;
    t.textContent = msg;
    t.className = `toast aberto toast-${tipo}`;
    setTimeout(() => t.classList.remove('aberto'), 3500);
}