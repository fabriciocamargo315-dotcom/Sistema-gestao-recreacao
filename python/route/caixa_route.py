# route/caixa_route.py
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import Blueprint, render_template, request, jsonify

from repository.caixa_repository import CaixaRepository
from models import Ajudante


caixa_bp = Blueprint('caixa', __name__, url_prefix='/caixa')


@caixa_bp.route('/', methods=['GET'])
def index():
    movimentacoes = CaixaRepository.listar_movimentacoes()
    totais = CaixaRepository.calcular_totais()

    # Apenas contratos CONGELADOS e não concluídos
    orcamentos = CaixaRepository.listar_orcamentos_congelados()

    ajudantes = (
        Ajudante
        .select()
        .where(Ajudante.ativo == True)
        .order_by(Ajudante.nome.asc())
    )

    return render_template(
        'caixa.html',
        movimentacoes=movimentacoes,
        totais=totais,
        orcamentos=orcamentos,
        ajudantes=list(ajudantes),
    )


@caixa_bp.route('/nova', methods=['POST'])
def nova():
    dados = request.get_json(silent=True) or {}
    resultado = CaixaRepository.criar_lote(dados)
    if not resultado:
        return jsonify({
            'status': 'erro',
            'mensagem': (
                'Dados inválidos. Verifique: tipo, valor maior que zero, '
                'forma de pagamento e, se houver contrato vinculado, '
                'que ele esteja gerado e pendente.'
            )
        }), 400

    if resultado.get('erro') == 'limite_ultrapassado':
        return jsonify({
            'status': 'erro',
            'mensagem': (
                f'Valor acima do saldo restante. '
                f'Faltam apenas R$ {resultado["falta"]:.2f} para concluir este contrato.'
            ),
            'falta': resultado['falta'],
            'valor_total': resultado['valor_total'],
            'ja_lancado': resultado['ja_lancado'],
        }), 400
    return jsonify({
        'status': 'sucesso',
        'criadas': resultado['criadas'],
        'total': resultado['total'],
        'orcamento_concluido': resultado['orcamento_concluido'],
        'falta_apos': resultado['falta_apos'],
        'mensagem_extra': resultado['mensagem_extra'],
    })


@caixa_bp.route('/editar/<int:movimentacao_id>', methods=['POST'])
def editar(movimentacao_id):
    dados = request.get_json(silent=True) or {}

    ok, mensagem = CaixaRepository.atualizar(movimentacao_id, dados)
    if ok:
        return jsonify({'status': 'sucesso'})

    return jsonify({
        'status': 'erro',
        'mensagem': mensagem or 'Não foi possível atualizar a movimentação.'
    }), 400