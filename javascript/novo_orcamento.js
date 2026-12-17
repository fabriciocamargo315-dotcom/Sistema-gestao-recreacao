document.addEventListener('DOMContentLoaded', () => {
    const filtroCliente = document.getElementById('filtro-cliente');
    if (filtroCliente) {
        filtroCliente.addEventListener('input', () => {
            const termo = filtroCliente.value.trim().toLowerCase();
            document.querySelectorAll('.linha-cliente').forEach(tr => {
                tr.style.display = (!termo || tr.dataset.busca.includes(termo)) ? '' : 'none';
            });
        });
    }

    document.querySelectorAll('.servico-item').forEach(item => {
        const btn = item.querySelector('.cabecalho-servico');
        const faixas = item.querySelector('.faixas-servico');
        btn?.addEventListener('click', () => {
            const aberto = !faixas.classList.contains('d-none');
            document.querySelectorAll('.faixas-servico').forEach(f => f.classList.add('d-none'));
            if (!aberto) faixas.classList.remove('d-none');
        });
    });

    document.querySelectorAll('.input-valor-custom').forEach(input => {
        input.addEventListener('input', (e) => {
            let v = e.target.value.replace(/\D/g, '');
            if (!v) { e.target.value = ''; return; }
            v = v.padStart(3, '0');
            e.target.value = `${v.slice(0, -2).replace(/^0+/, '') || '0'},${v.slice(-2)}`;
        });
    });

    const corpoItens = document.getElementById('corpo-itens');
    const totalGeral = document.getElementById('total-geral');

    document.querySelectorAll('.btn-adicionar').forEach(btn => {
        btn.addEventListener('click', () => {
            const tr = btn.closest('tr');
            const qtd = parseInt(tr.querySelector('.input-qtd').value) || 1;

            let valor = parseFloat(tr.dataset.valor) || 0;
            const inputValor = tr.querySelector('.input-valor-custom');
            if (inputValor) {
                const vLimpo = parseFloat(inputValor.value.replace(/\./g, '').replace(',', '.'));
                if (!isNaN(vLimpo) && vLimpo > 0) valor = vLimpo;
            }

            let horas = parseFloat(tr.dataset.horas) || 0;
            const inputHoras = tr.querySelector('.input-horas-custom');
            if (inputHoras) {
                const hDigitadas = parseInt(inputHoras.value);
                if (!isNaN(hDigitadas) && hDigitadas >= 0) horas = hDigitadas;
            }

            adicionarItem(tr, qtd, valor, horas);
            tr.querySelector('.input-qtd').value = 1;
        });
    });

    function adicionarItem(linhaOrigem, qtd, valorUnit, horasUnit) {
        const precoId = linhaOrigem.dataset.precoId;
        const servico = linhaOrigem.dataset.servico;
        const variacao = linhaOrigem.dataset.variacao;
        const subtotal = valorUnit * qtd;

        const linhaExistente = corpoItens.querySelector(`tr[data-preco-id="${precoId}"]`);
        if (linhaExistente) {
            const qtdInput = linhaExistente.querySelector('.qtd-item');
            qtdInput.value = parseInt(qtdInput.value) + qtd;
            
            linhaExistente.dataset.valorUnit = valorUnit;
            linhaExistente.dataset.horasUnit = horasUnit;

            recalcularLinha(linhaExistente);
            recalcularTotal();
            return;
        }

        document.getElementById('linha-vazia')?.remove();

        const tr = document.createElement('tr');
        tr.dataset.precoId = precoId;
        tr.dataset.valorUnit = valorUnit;
        tr.dataset.horasUnit = horasUnit;
        
        tr.innerHTML = `
            <td>
                ${servico}
                <input type="hidden" name="precos_selecionados[]" value="${precoId}">
                <input type="hidden" name="valor_custom_${precoId}" class="input-hidden-valor" value="${valorUnit}">
                <input type="hidden" name="horas_custom_${precoId}" class="input-hidden-horas" value="${horasUnit}">
            </td>
            <td>${variacao}</td>
            <td class="text-center">
                <input type="number" class="form-control form-control-sm text-center qtd-item" name="qtd_${precoId}" value="${qtd}" min="1" max="999" style="width: 60px; margin: 0 auto;">
            </td>
            <td class="text-center horas-total">${(horasUnit * qtd).toFixed(0)}h</td>
            <td class="text-end valor-unitario">R$ ${valorUnit.toFixed(2).replace('.', ',')}</td>
            <td class="text-end subtotal-item">R$ ${subtotal.toFixed(2).replace('.', ',')}</td>
            <td class="text-center"><button type="button" class="btn btn-sm btn-outline-danger btn-remover">✕</button></td>
        `;

        tr.querySelector('.qtd-item').addEventListener('change', (e) => {
            let v = parseInt(e.target.value) || 1;
            e.target.value = Math.min(Math.max(v, 1), 999);
            recalcularLinha(tr);
            recalcularTotal();
        });
        tr.querySelector('.btn-remover').addEventListener('click', () => {
            tr.remove();
            if (corpoItens.querySelectorAll('tr[data-preco-id]').length === 0) {
                corpoItens.innerHTML = `<tr id="linha-vazia"><td colspan="7" class="text-center text-muted py-3">Nenhum item adicionado.</td></tr>`;
            }
            recalcularTotal();
        });

        corpoItens.appendChild(tr);
        recalcularTotal();
    }

    function recalcularLinha(tr) {
        const qtd = Math.max(1, parseInt(tr.querySelector('.qtd-item').value) || 1);
        const valorUnit = parseFloat(tr.dataset.valorUnit) || 0;
        const horasUnit = parseFloat(tr.dataset.horasUnit) || 0;
        
        tr.querySelector('.subtotal-item').textContent = `R$ ${(valorUnit * qtd).toFixed(2).replace('.', ',')}`;
        tr.querySelector('.horas-total').textContent = `${(horasUnit * qtd).toFixed(0)}h`;
    }

    function recalcularTotal() {
        let total = 0;
        corpoItens.querySelectorAll('tr[data-preco-id]').forEach(tr => {
            const sub = parseFloat(tr.querySelector('.subtotal-item').textContent.replace('R$', '').replace(/\./g, '').replace(',', '.').trim()) || 0;
            total += sub;
        });
        if (totalGeral) totalGeral.textContent = `R$ ${total.toFixed(2).replace('.', ',')}`;
    }

    const radios = document.querySelectorAll('input[name="tipo_orcamento"]');
    radios.forEach(r => r.addEventListener('change', () => {
        const modo = document.querySelector('input[name="tipo_orcamento"]:checked').value;
        document.getElementById('bloco-padrao').style.display = (modo === 'PERSONALIZADO') ? 'none' : '';
        document.getElementById('bloco-personalizado').style.display = (modo === 'PERSONALIZADO') ? '' : 'none';
    }));
});
