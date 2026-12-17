import os
import sys
from datetime import datetime, date

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import (
    Blueprint, render_template, request, redirect,
    url_for, abort
)

from repository.orcamento_repository import OrcamentoRepository
from repository.servico_repository import ServicoRepository
from repository.cliente_repository import ClienteRepository


orcamento_bp = Blueprint('orcamento', __name__, url_prefix='/orcamentos')


def _validar_dados_evento(form):
    data_str   = form.get('dataEvento')
    inicio_str = form.get('horarioInicio')
    fim_str    = form.get('horarioFim')

    if not data_str:
        return False, 'Data do evento é obrigatória.'

    try:
        data_evento = datetime.strptime(data_str, '%Y-%m-%d').date()
    except ValueError:
        return False, 'Data do evento inválida.'

    if data_evento < date.today():
        return False, 'A data do evento não pode ser no passado.'

    if (inicio_str and not fim_str) or (not inicio_str and fim_str):
        return False, 'Preencha os dois horários (início e fim) ou deixe ambos em branco.'

    if inicio_str and fim_str:
        try:
            hi = datetime.strptime(inicio_str, '%H:%M').time()
            hf = datetime.strptime(fim_str, '%H:%M').time()
        except ValueError:
            return False, 'Horário inválido.'

        if hf <= hi:
            return False, 'O horário final deve ser depois do inicial.'

        minutos = (hf.hour * 60 + hf.minute) - (hi.hour * 60 + hi.minute)
        if minutos < 60:
            return False, 'A duração mínima é de 1 hora.'

        if data_evento == date.today() and hi < datetime.now().time():
            return False, 'Para eventos hoje, o início não pode ser no passado.'

    return True, None


@orcamento_bp.route('/novo', methods=['GET'])
def novo():
    clientes = ClienteRepository.listar_todos()
    servicos = ServicoRepository.listar_todos()
    return render_template(
        'novo_orcamento.html',
        clientes=clientes,
        servicos=servicos
    )


@orcamento_bp.route('/gerar_previa', methods=['POST'])
def gerar_previa():
    acao = request.form.get('acao', 'salvar')
    ok, msg = _validar_dados_evento(request.form)
    
    if not ok:
        return render_template(
            'novo_orcamento.html',
            clientes=ClienteRepository.listar_todos(),
            servicos=ServicoRepository.listar_todos(),
            erro=msg
        ), 400
        
    tipo_orcamento = (request.form.get('tipo_orcamento') or 'PADRAO').upper()
    if tipo_orcamento not in ('PADRAO', 'PERSONALIZADO'):
        tipo_orcamento = 'PADRAO'
        
    descricao_personalizada = (request.form.get('descricao_personalizada') or '').strip() or None
    valor_personalizado_str = (request.form.get('valor_personalizado') or '').strip()
    observacoes = request.form.get('observacoes') or None
    
    try:
        distancia_km = float(request.form.get('distanciaKm') or 0)
    except ValueError:
        distancia_km = 0.0
        
    try:
        valor_por_km = float(request.form.get('valorPorKm') or 1.00)
    except ValueError:
        valor_por_km = 1.00

    dados_orcamento = {
        'cliente_id':    request.form.get('cliente_id'),
        'eventoTitulo':  request.form.get('eventoTitulo'),
        'eventoLocal':   request.form.get('eventoLocal'),
        'dataEvento':    request.form.get('dataEvento'),
        'horarioInicio': request.form.get('horarioInicio') or None,
        'horarioFim':    request.form.get('horarioFim') or None,
        'tipoOrcamento': tipo_orcamento,
        'distanciaKm':   distancia_km,
        'valorPorKm':    valor_por_km,
    }
    
    if tipo_orcamento == 'PERSONALIZADO':
        dados_orcamento['observacoes'] = descricao_personalizada
    else:
        dados_orcamento['observacoes'] = observacoes
        
    itens = []
    if tipo_orcamento == 'PERSONALIZADO':
        valor_limpo = valor_personalizado_str.replace('.', '').replace(',', '.')
        try:
            dados_orcamento['valorPersonalizado'] = float(valor_limpo)
        except ValueError:
            return render_template(
                'novo_orcamento.html',
                clientes=ClienteRepository.listar_todos(),
                servicos=ServicoRepository.listar_todos(),
                erro='Valor personalizado inválido.'
            ), 400
            
        if not descricao_personalizada:
            return render_template(
                'novo_orcamento.html',
                clientes=ClienteRepository.listar_todos(),
                servicos=ServicoRepository.listar_todos(),
                erro='Informe a descrição do serviço personalizado.'
            ), 400
    else:
        precos_ids = request.form.getlist('precos_selecionados[]')
        for preco_id in precos_ids:
            if not preco_id or not preco_id.isdigit():
                continue
                
            qtd_str = request.form.get(f'qtd_{preco_id}', '1')
            qtd = int(qtd_str) if qtd_str.isdigit() else 1
            
            valor_custom_str = request.form.get(f'valor_custom_{preco_id}')
            valor_customizado = None
            if valor_custom_str:
                try:
                    valor_customizado = float(valor_custom_str)
                except ValueError:
                    pass

            horas_custom_str = request.form.get(f'horas_custom_{preco_id}')
            horas_customizadas = None
            if horas_custom_str:
                try:
                    horas_customizadas = int(horas_custom_str)
                except ValueError:
                    pass

            itens.append({
                'precoServicoId': int(preco_id),
                'quantidade': qtd,
                'valor_customizado': valor_customizado,
                'horas_customizadas': horas_customizadas
            })
            
    orcamento = OrcamentoRepository.criar_completo(dados_orcamento, itens)
    
    if acao == 'salvar_pdf':
        return redirect(url_for('orcamento.imprimir', orcamento_id=orcamento.id))
    return redirect(url_for('orcamento.detalhe', orcamento_id=orcamento.id))


@orcamento_bp.route('/<int:orcamento_id>', methods=['GET'])
def detalhe(orcamento_id):
    orcamento = OrcamentoRepository.obter_por_id(orcamento_id)
    if not orcamento:
        abort(404)
    itens = OrcamentoRepository.listar_itens(orcamento_id)
    return render_template(
        'detalhe_orcamento.html',
        orcamento=orcamento,
        itens=itens
    )


@orcamento_bp.route('/<int:orcamento_id>/imprimir', methods=['GET'])
def imprimir(orcamento_id):
    orcamento = OrcamentoRepository.obter_por_id(orcamento_id)
    if not orcamento:
        abort(404)

    cliente = ClienteRepository.buscar_por_id(orcamento.cliente.id)
    if not cliente:
        abort(404)

    itens = OrcamentoRepository.listar_itens(orcamento_id)

    return render_template(
        'pdf_orcamento.html',
        orcamento=orcamento,
        cliente=cliente,
        itens=itens,
        gerado_em=datetime.now(),
        valor_total=float(orcamento.valorTotal or 0),
        valor_sinal=float(orcamento.valorTotal or 0) * 0.3,
    )
