import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import Blueprint, jsonify, redirect, render_template, request, url_for
from repository.servico_repository import ServicoRepository

servico_bp = Blueprint('servico', __name__, url_prefix='/servicos')


@servico_bp.route('/novo', methods=['GET', 'POST'])
def cadastrar():
    if request.method == 'POST':
        servico_id = request.form.get('servico_id')
        dados_servico = {
            'nome': request.form.get('nome_servico'),
            'descricao': request.form.get('descricao_servico') or None,
            'permitePersonalizacao': request.form.get('permite_personalizacao') == '1',
            'ativo': True
        }

        ids        = request.form.getlist('faixa_id[]')
        descricoes = request.form.getlist('faixa_desc[]')
        mins       = request.form.getlist('faixa_min[]')
        maxs       = request.form.getlist('faixa_max[]')
        limites    = request.form.getlist('faixa_limite[]')
        horas      = request.form.getlist('faixa_horas[]')
        valores    = request.form.getlist('faixa_valor[]')

        lista_faixas = []
        for i in range(len(valores)):
            valor_raw = (valores[i] or '0').replace('R$', '').replace('.', '').replace(',', '.').strip()
            try:
                valor_float = float(valor_raw)
            except ValueError:
                valor_float = 0.0

            faixa = {
                'descricaoVariacao': descricoes[i] if i < len(descricoes) and descricoes[i] else 'Pacote Padrão',
                'qtdCriancasMin': int(mins[i]) if i < len(mins) and mins[i].isdigit() else None,
                'qtdCriancasMax': int(maxs[i]) if i < len(maxs) and maxs[i].isdigit() else None,
                'limiteUnidades': int(limites[i]) if i < len(limites) and limites[i].isdigit() else None,
                'horasDuracao': int(horas[i]) if i < len(horas) and horas[i].isdigit() else None,
                'valor': valor_float
            }

            if i < len(ids) and ids[i] and ids[i].isdigit():
                faixa['id'] = int(ids[i])

            lista_faixas.append(faixa)

        if servico_id and servico_id.isdigit():
            ServicoRepository.atualizar_com_precos(int(servico_id), dados_servico, lista_faixas)
        else:
            ServicoRepository.criar_com_precos(dados_servico, lista_faixas)

        return redirect(url_for('servico.cadastrar'))

    servicos = ServicoRepository.listar_todos()
    return render_template('cadastro_servico.html', servicos=servicos)


@servico_bp.route('/obter/<int:servico_id>', methods=['GET'])
def obter_servico(servico_id):
    servico = ServicoRepository.obter_por_id(servico_id)
    if not servico:
        return jsonify({'status': 'erro', 'mensagem': 'Serviço não encontrado'}), 404

    faixas = ServicoRepository.obter_faixas_por_servico_id(servico_id)

    lista_faixas = [{
        'id': f.id,
        'descricao': f.descricaoVariacao or '',
        'min_criancas': f.qtdCriancasMin,
        'max_criancas': f.qtdCriancasMax,
        'limite_unidades': f.limiteUnidades,
        'horas_inclusas': f.horasDuracao,
        'valor': float(f.valor) if f.valor else 0.0
    } for f in faixas]

    dados = {
        'id': servico.id,
        'nome': servico.nome,
        'descricao': servico.descricao or '',
        'permite_personalizacao': bool(servico.permitePersonalizacao),
        'faixas': lista_faixas
    }
    return jsonify({'status': 'sucesso', 'servico': dados})


@servico_bp.route('/desativar/<int:servico_id>', methods=['POST'])
def desativar_servico(servico_id):
    """Soft delete do serviço (alterando ativo para False)."""
    sucesso = ServicoRepository.desativar(servico_id)
    if sucesso:
        return jsonify({'status': 'sucesso', 'mensagem': 'Serviço desativado com sucesso!'})
    return jsonify({'status': 'erro', 'mensagem': 'Falha ao desativar serviço.'}), 400
