function switchTab(tabName) {
    document.querySelectorAll('.tab-content').forEach(tab => tab.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));

    const activeTab = document.getElementById(`tab-${tabName}`);
    if (activeTab) activeTab.classList.add('active');

    const activeBtn = document.querySelector(`.tab-btn[onclick="switchTab('${tabName}')"]`);
    if (activeBtn) activeBtn.classList.add('active');
}

function toggleFaixas(servicoId) {
    const linhaDetalhes = document.getElementById(`faixas-${servicoId}`);
    const iconeSeta = document.getElementById(`seta-${servicoId}`);
    if (!linhaDetalhes) return;

    const displayAtual = window.getComputedStyle(linhaDetalhes).display;
    if (displayAtual === 'none') {
        linhaDetalhes.style.setProperty('display', 'table-row', 'important');
        if (iconeSeta) iconeSeta.classList.add('rotacionado');
    } else {
        linhaDetalhes.style.setProperty('display', 'none', 'important');
        if (iconeSeta) iconeSeta.classList.remove('rotacionado');
    }
}

function adicionarFaixa(dados = {}) {
    const tbody = document.querySelector('#tabela-faixas tbody');
    if (!tbody) return;

    const tr = document.createElement('tr');

    let valorFormatado = '';
    if (dados.valor !== undefined && dados.valor !== null && dados.valor !== '') {
        valorFormatado = typeof dados.valor === 'number'
            ? dados.valor.toFixed(2).replace('.', ',')
            : dados.valor;
    }

    tr.innerHTML = `
        <td class="d-none">
            <input type="hidden" name="faixa_id[]" value="${dados.id || ''}">
        </td>
        <td><input type="text"   name="faixa_desc[]"   class="input-inline" value="${dados.descricao || ''}" placeholder="Ex: Pacote Básico"></td>
        <td><input type="number" name="faixa_min[]"    class="input-inline" value="${dados.min_criancas ?? ''}" placeholder="0"></td>
        <td><input type="number" name="faixa_max[]"    class="input-inline" value="${dados.max_criancas ?? ''}" placeholder="0"></td>
        <td><input type="number" name="faixa_limite[]" class="input-inline" value="${dados.limite_unidades ?? ''}" placeholder="Ex: 100"></td>
        <td><input type="number" name="faixa_horas[]"  class="input-inline" value="${dados.horas_inclusas ?? ''}" placeholder="Ex: 4"></td>
        <td><input type="text"   name="faixa_valor[]"  class="input-inline" value="${valorFormatado}" placeholder="0,00"></td>
        <td class="text-center">
            <button type="button" class="btn-action delete" onclick="removerFaixa(this)">
                <i class="fa-solid fa-xmark"></i>
            </button>
        </td>
    `;
    tbody.appendChild(tr);
}

function removerFaixa(button) {
    const row = button.closest('tr');
    const tbody = row.parentElement;
    if (tbody.querySelectorAll('tr').length > 1) {
        row.remove();
    } else {
        alert('O serviço precisa ter ao menos uma linha de faixa de preço.');
    }
}

function editarServico(servicoId) {
    fetch(`/servicos/obter/${servicoId}`)
        .then(response => {
            if (!response.ok) throw new Error('Erro ao carregar dados do serviço');
            return response.json();
        })
        .then(data => {
            if (data.status === 'sucesso') {
                carregarServicoParaEdicao(data.servico);
            } else {
                alert(data.mensagem || 'Serviço não encontrado.');
            }
        })
        .catch(error => {
            console.error('Erro:', error);
            alert('Falha ao comunicar com o servidor.');
        });
}

function carregarServicoParaEdicao(dadosServico) {
    switchTab('cadastro');

    document.getElementById('form-titulo').innerText = 'Editar Serviço';
    document.getElementById('form-titulo-aba').innerText = 'Editar Serviço';
    document.getElementById('btn-submit').innerText = 'Atualizar Serviço';
    document.getElementById('btn-cancelar').style.display = 'inline-block';

    document.getElementById('servico_id').value = dadosServico.id;
    document.getElementById('nome_servico').value = dadosServico.nome;
    document.getElementById('descricao_servico').value = dadosServico.descricao || '';
    document.getElementById('permite_personalizacao').checked = dadosServico.permite_personalizacao;

    const tbody = document.querySelector('#tabela-faixas tbody');
    tbody.innerHTML = '';

    if (dadosServico.faixas && dadosServico.faixas.length > 0) {
        dadosServico.faixas.forEach(faixa => adicionarFaixa(faixa));
    } else {
        adicionarFaixa();
    }
}

function limparFormularioServico() {
    const form = document.getElementById('form-servico');
    if (form) form.reset();

    document.getElementById('servico_id').value = '';
    document.getElementById('form-titulo').innerText = 'Cadastrar Novo Serviço';
    document.getElementById('form-titulo-aba').innerText = 'Novo Serviço';
    document.getElementById('btn-submit').innerText = 'Salvar Serviço';
    document.getElementById('btn-cancelar').style.display = 'none';

    const tbody = document.querySelector('#tabela-faixas tbody');
    if (tbody) {
        tbody.innerHTML = '';
        adicionarFaixa();
    }

    switchTab('lista');
}

function desativarServico(servicoId) {
    if (!confirm('Deseja realmente desativar este serviço?')) return;

    fetch(`/servicos/desativar/${servicoId}`, { method: 'POST' })
        .then(res => res.json())
        .then(data => {
            if (data.status === 'sucesso') {
                window.location.reload();
            } else {
                alert(data.mensagem || 'Erro ao desativar.');
            }
        })
        .catch(err => {
            console.error(err);
            alert('Erro na requisição.');
        });
}

document.addEventListener('DOMContentLoaded', () => {
    const tbody = document.querySelector('#tabela-faixas tbody');
    if (tbody && tbody.querySelectorAll('tr').length === 0) {
        adicionarFaixa();
    }
});
