import os
import sys
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import (
    Blueprint, render_template, request, redirect,
    url_for, abort, jsonify, Response, current_app
)

from repository.cadastro_repository import CadastroRepository
from repository.cliente_repository import ClienteRepository


contrato_bp = Blueprint('contrato', __name__, url_prefix='/contratos')

STATUS_VALIDOS = ('PENDENTE', 'CONCLUIDO', 'INATIVO')


# ============================================================
#  Tela principal
# ============================================================
@contrato_bp.route('/cadastrar', methods=['GET'])
def cadastrar():
    orcamentos = CadastroRepository.listar_orcamentos()
    return render_template('cadastro_contrato.html', orcamentos=orcamentos)


# ============================================================
#  Alterar status
# ============================================================
@contrato_bp.route('/<int:orcamento_id>/status', methods=['POST'])
def alterar_status(orcamento_id):
    dados = request.get_json(silent=True) or {}
    novo_status = (dados.get('status') or '').upper()

    if novo_status not in STATUS_VALIDOS:
        return jsonify({
            'status': 'erro',
            'mensagem': f'Status inválido. Use um de: {", ".join(STATUS_VALIDOS)}.'
        }), 400

    ok = CadastroRepository.alterar_status(orcamento_id, novo_status)
    if ok:
        return jsonify({'status': 'sucesso'})

    return jsonify({'status': 'erro', 'mensagem': 'Orçamento não encontrado.'}), 404


# ============================================================
#  Detalhes (JSON para o modal)
# ============================================================
@contrato_bp.route('/<int:orcamento_id>/detalhes', methods=['GET'])
def detalhes(orcamento_id):
    dados = CadastroRepository.obter_detalhes(orcamento_id)
    if not dados:
        return jsonify({'status': 'erro', 'mensagem': 'Orçamento não encontrado.'}), 404

    return jsonify({'status': 'sucesso', 'orcamento': dados})


# ============================================================
#  Congelar contrato
# ============================================================
@contrato_bp.route('/<int:orcamento_id>/congelar', methods=['POST'])
def congelar(orcamento_id):
    try:
        ok = CadastroRepository.congelar_dados(orcamento_id)
        if ok:
            return jsonify({'status': 'sucesso'})

        return jsonify({
            'status': 'erro',
            'mensagem': (
                'Não foi possível gerar o contrato. Verifique se existe um '
                'modelo de contrato ativo apontando para um arquivo válido.'
            )
        }), 400
    except Exception:
        current_app.logger.exception('Erro ao congelar o orçamento %s', orcamento_id)
        return jsonify({
            'status': 'erro',
            'mensagem': 'Erro interno ao gerar o contrato. Tente novamente.'
        }), 500


# ============================================================
#  Ver congelado — abre o snapshot
# ============================================================
@contrato_bp.route('/<int:orcamento_id>/congelado', methods=['GET'])
def ver_congelado(orcamento_id):
    orc = CadastroRepository.obter_por_id(orcamento_id)
    if not orc:
        abort(404)

    snapshot = CadastroRepository.obter_snapshot(orcamento_id)
    if not snapshot:
        abort(404)

    contrato_html = snapshot.get('contrato_html') or snapshot.get('contrato_texto')
    if not contrato_html:
        abort(404)

    return Response(contrato_html, mimetype='text/html')


# ============================================================
#  Imprimir contrato (congelado)
# ============================================================
@contrato_bp.route('/<int:orcamento_id>/imprimir', methods=['GET'])
def imprimir(orcamento_id):
    try:
        orc = CadastroRepository.obter_por_id(orcamento_id)
        if not orc:
            return Response(
                f"<h1>Orçamento #{orcamento_id} não encontrado</h1>",
                status=404, mimetype='text/html'
            )
        if not orc.contratoGerado:
            return Response(
                "<h1>Contrato ainda não foi gerado</h1>"
                "<p>Gere o contrato antes de imprimir.</p>",
                status=409, mimetype='text/html'
            )
        snapshot = CadastroRepository.obter_snapshot(orcamento_id)
        if not snapshot:
            return Response(
                "<h1>Snapshot inválido</h1>",
                status=500, mimetype='text/html'
            )
        contrato_html = snapshot.get('contrato_html') or snapshot.get('contrato_texto')
        if not contrato_html:
            current_app.logger.error('Snapshot sem HTML no orçamento %s', orcamento_id)
            return Response(
                "<h1>Contrato indisponível</h1>"
                "<p>Não foi possível exibir o contrato. Tente novamente.</p>",
                status=500, mimetype='text/html'
            )
        return Response(contrato_html, mimetype='text/html')
    except Exception:
        current_app.logger.exception('Erro ao imprimir o contrato %s', orcamento_id)
        return Response(
            "<h1>Erro ao imprimir contrato</h1>"
            "<p>Tente novamente. Se persistir, avise o responsável.</p>",
            status=500, mimetype='text/html'
        )


# ============================================================
#  Imprimir Orçamento (antes de congelar)
# ============================================================
@contrato_bp.route('/<int:orcamento_id>/imprimir-orcamento', methods=['GET'])
def imprimir_orcamento(orcamento_id):
    try:
        # 1. Busca o orçamento no banco
        orc = CadastroRepository.obter_por_id(orcamento_id)
        if not orc:
            return Response(
                f"<h1>Orçamento #{orcamento_id} não encontrado.</h1>", 
                status=404, mimetype='text/html'
            )

        # 2. Renderiza o template HTML (pdf_orcamento.html)
        return render_template(
            'pdf_orcamento.html', 
            orcamento=orc,
            cliente=orc.cliente,
            itens=orc.itens,
            valor_total=float(orc.valorTotal or 0),
            valor_sinal=float(orc.valorTotal or 0) * 0.3,
            gerado_em=datetime.now()
        )
    except Exception:
        current_app.logger.exception('Erro ao imprimir o orçamento %s', orcamento_id)
        return Response(
            "<h1>Erro ao imprimir orçamento</h1>"
            "<p>Tente novamente. Se persistir, avise o responsável.</p>",
            status=500, mimetype='text/html'
        )