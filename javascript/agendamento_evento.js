const MESES = [
    'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
    'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro',
];

const DIAS_SEMANA = [
    'Domingo', 'Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado',
];

let eventos = [];
let mesAtual = new Date().getMonth();
let anoAtual = new Date().getFullYear();
let dataSelecionada = null;

document.addEventListener('DOMContentLoaded', () => {
    const el = document.getElementById('dados-agendamentos');
    if (el) {
        try {
            eventos = JSON.parse(el.textContent) || [];
        } catch (e) {
            console.error('Erro ao ler dados dos agendamentos:', e);
            eventos = [];
        }
    }

    window.__eventosPorData = {};
    eventos.forEach(ev => {
        if (!window.__eventosPorData[ev.data]) {
            window.__eventosPorData[ev.data] = [];
        }
        window.__eventosPorData[ev.data].push(ev);
    });

    renderCalendario();
});

function mudarMes(delta) {
    mesAtual += delta;
    if (mesAtual < 0) {
        mesAtual = 11;
        anoAtual -= 1;
    } else if (mesAtual > 11) {
        mesAtual = 0;
        anoAtual += 1;
    }
    renderCalendario();
}

function irParaHoje() {
    const hoje = new Date();
    mesAtual = hoje.getMonth();
    anoAtual = hoje.getFullYear();
    renderCalendario();

    const iso = _paraISO(hoje);
    if (window.__eventosPorData[iso]) {
        selecionarDia(iso);
    }
}

function renderCalendario() {
    const grid = document.getElementById('cal-grid');
    const titulo = document.getElementById('cal-titulo');
    if (!grid || !titulo) return;

    titulo.textContent = `${MESES[mesAtual]} ${anoAtual}`;

    grid.innerHTML = '';

    const primeiroDia = new Date(anoAtual, mesAtual, 1);
    const diaSemanaInicial = primeiroDia.getDay();
    const totalDias = new Date(anoAtual, mesAtual + 1, 0).getDate();

    const hojeIso = _paraISO(new Date());

    const mesAnterior = mesAtual === 0 ? 11 : mesAtual - 1;
    const anoAnterior = mesAtual === 0 ? anoAtual - 1 : anoAtual;
    const totalDiasAnterior = new Date(anoAnterior, mesAnterior + 1, 0).getDate();

    for (let i = diaSemanaInicial - 1; i >= 0; i--) {
        const dia = totalDiasAnterior - i;
        grid.appendChild(_criarCelula(dia, anoAnterior, mesAnterior, true));
    }

    for (let dia = 1; dia <= totalDias; dia++) {
        grid.appendChild(_criarCelula(dia, anoAtual, mesAtual, false, hojeIso));
    }

    const celulasAtuais = grid.children.length;
    const totalCelulas = Math.ceil(celulasAtuais / 7) * 7;
    const faltam = totalCelulas - celulasAtuais;

    const mesProximo = mesAtual === 11 ? 0 : mesAtual + 1;
    const anoProximo = mesAtual === 11 ? anoAtual + 1 : anoAtual;

    for (let dia = 1; dia <= faltam; dia++) {
        grid.appendChild(_criarCelula(dia, anoProximo, mesProximo, true));
    }
}

function _criarCelula(dia, ano, mes, foraDoMes, hojeIso) {
    const dataIso = _paraISOAnoMesDia(ano, mes, dia);
    const eventosDia = window.__eventosPorData[dataIso] || [];

    const div = document.createElement('div');
    div.className = 'dia';
    div.dataset.data = dataIso;

    if (foraDoMes) div.classList.add('fora-mes');
    if (dataIso === hojeIso && !foraDoMes) div.classList.add('hoje');
    if (eventosDia.length > 0 && !foraDoMes) div.classList.add('tem-evento');
    if (dataSelecionada === dataIso) div.classList.add('selecionado');

    if (eventosDia.length > 0) {
        const todosConcluidos = eventosDia.every(
            e => (e.status || '').toUpperCase() === 'CONCLUIDO'
        );
        if (todosConcluidos) div.dataset.statusTodos = 'CONCLUIDO';
    }

    const numero = document.createElement('span');
    numero.className = 'dia-numero';
    numero.textContent = dia;
    div.appendChild(numero);

    if (eventosDia.length > 0 && !foraDoMes) {
        const container = document.createElement('div');
        container.className = 'dia-eventos';

        const visiveis = eventosDia.slice(0, 2);

        visiveis.forEach(ev => {
            const mini = document.createElement('div');
            mini.className = 'dia-evento-mini';
            mini.dataset.status = (ev.status || 'PENDENTE').toUpperCase();

            const titulo = document.createElement('span');
            titulo.className = 'dia-evento-titulo';
            titulo.textContent = ev.titulo;

            const local = document.createElement('span');
            local.className = 'dia-evento-local';
            local.innerHTML = `<i class="fa-solid fa-location-dot"></i> ${_escapeHtml(ev.local)}`;

            mini.appendChild(titulo);
            mini.appendChild(local);
            container.appendChild(mini);
        });

        if (eventosDia.length > visiveis.length) {
            const mais = document.createElement('span');
            mais.className = 'dia-evento-mais';
            mais.textContent = `+${eventosDia.length - visiveis.length} evento(s)`;
            container.appendChild(mais);
        }

        div.appendChild(container);
    }

    if (eventosDia.length > 0 && !foraDoMes) {
        const titulos = eventosDia.map(e => e.titulo).join(' · ');
        div.title = `${eventosDia.length} evento(s): ${titulos}`;
    }

    if (!foraDoMes) {
        div.addEventListener('click', () => selecionarDia(dataIso));
    }

    return div;
}

function selecionarDia(dataIso) {
    dataSelecionada = dataIso;

    document.querySelectorAll('.dia').forEach(d => {
        d.classList.toggle('selecionado', d.dataset.data === dataIso);
    });

    _renderPainel(dataIso);
}

function limparSelecaoDia() {
    dataSelecionada = null;
    document.querySelectorAll('.dia').forEach(d => d.classList.remove('selecionado'));

    const painelConteudo = document.getElementById('painel-conteudo');
    const painelVazio = document.getElementById('painel-vazio');
    painelConteudo.classList.add('d-none');
    painelVazio.classList.remove('d-none');
}

function _renderPainel(dataIso) {
    const painelVazio = document.getElementById('painel-vazio');
    const painelConteudo = document.getElementById('painel-conteudo');
    const painelLista = document.getElementById('painel-lista');

    const [ano, mes, dia] = dataIso.split('-').map(Number);
    const dataObj = new Date(ano, mes - 1, dia);

    document.getElementById('painel-dia-semana').textContent = DIAS_SEMANA[dataObj.getDay()];
    document.getElementById('painel-data').textContent =
        `${dia} de ${MESES[mes - 1]} de ${ano}`;

    painelVazio.classList.add('d-none');
    painelConteudo.classList.remove('d-none');

    const eventosDia = window.__eventosPorData[dataIso] || [];
    painelLista.innerHTML = '';

    if (eventosDia.length === 0) {
        painelLista.innerHTML = `
            <div class="painel-vazio">
                <i class="fa-solid fa-calendar-xmark"></i>
                <p>Nenhum evento neste dia.</p>
            </div>
        `;
        return;
    }

    eventosDia.forEach(ev => {
        painelLista.appendChild(_criarCartaoEvento(ev));
    });
}

function _criarCartaoEvento(ev) {
    const st = (ev.status || 'PENDENTE').toUpperCase();
    const badgeMap = {
        'PENDENTE':  'badge-pendente',
        'CONCLUIDO': 'badge-concluido',
        'INATIVO':   'badge-inativo',
    };
    const labelMap = {
        'PENDENTE':  'Pendente',
        'CONCLUIDO': 'Concluído',
        'INATIVO':   'Inativo',
    };

    const wrapper = document.createElement('div');
    wrapper.className = 'painel-evento';
    wrapper.dataset.status = st;

    const notasHtml = ev.notas
        ? `<div class="painel-evento-notas">
               <strong>Observações logísticas</strong>
               ${_escapeHtml(ev.notas)}
           </div>`
        : '';

    const horarioHtml = ev.horario
        ? `<span><i class="fa-solid fa-clock"></i> ${ev.horario}</span>`
        : '';

    wrapper.innerHTML = `
        <div class="painel-evento-header">
            <h3>${_escapeHtml(ev.titulo)}</h3>
            <span class="painel-evento-badge ${badgeMap[st] || 'badge-pendente'}">
                ${labelMap[st] || st}
            </span>
        </div>
        <div class="painel-evento-info">
            <span><i class="fa-solid fa-user"></i> ${_escapeHtml(ev.cliente)}</span>
            <span><i class="fa-solid fa-location-dot"></i> ${_escapeHtml(ev.local)}</span>
            ${horarioHtml}
        </div>
        ${notasHtml}
        <a href="/contratos/${ev.id}/congelado"
           target="_blank"
           class="painel-evento-link">
            <i class="fa-solid fa-file-signature"></i> Ver contrato
        </a>
    `;
    return wrapper;
}

function _paraISO(data) {
    return _paraISOAnoMesDia(data.getFullYear(), data.getMonth(), data.getDate());
}

function _paraISOAnoMesDia(ano, mes, dia) {
    const m = String(mes + 1).padStart(2, '0');
    const d = String(dia).padStart(2, '0');
    return `${ano}-${m}-${d}`;
}

function _escapeHtml(txt) {
    if (txt == null) return '';
    return String(txt)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}
