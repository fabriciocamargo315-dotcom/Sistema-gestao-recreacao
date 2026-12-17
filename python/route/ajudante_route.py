import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import (
    Blueprint, render_template, request, redirect, url_for
)

from repository.ajudante_repository import AjudanteRepository

ajudante_bp = Blueprint('ajudante', __name__, url_prefix='/ajudantes')


@ajudante_bp.route('/cadastrar', methods=['GET', 'POST'])
def cadastrar():
    if request.method == 'POST':
        ajudante_id = request.form.get('id')
        nome = (request.form.get('nome') or '').strip()
        telefone = (request.form.get('telefone') or '').strip() or None
        documento = (request.form.get('documento') or '').strip() or None

        if nome:
            dados_ajudante = {
                'nome': nome,
                'telefone': telefone,
                'documento': documento
            }

            if ajudante_id and ajudante_id.isdigit():
                AjudanteRepository.atualizar(int(ajudante_id), dados_ajudante)
            else:
                dados_ajudante['ativo'] = True
                AjudanteRepository.criar(dados_ajudante)

        return redirect(url_for('ajudante.cadastrar'))

    ajudantes = AjudanteRepository.listar_todos()
    return render_template('cadastro_ajudante.html', ajudantes=ajudantes)


@ajudante_bp.route('/excluir/<int:ajudante_id>', methods=['POST'])
def excluir(ajudante_id):
    AjudanteRepository.deletar(ajudante_id)
    return redirect(url_for('ajudante.cadastrar'))
