import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import Blueprint, redirect, render_template, request, url_for
from repository.cliente_repository import ClienteRepository

cliente_bp = Blueprint('cliente', __name__, url_prefix='/clientes')

@cliente_bp.route('/novo', methods=['GET', 'POST'])
def cadastrar():
    if request.method == 'POST':
        cliente_id = request.form.get('id')
        
        dados = {
            'nome': request.form.get('nome'),
            'email': request.form.get('email'),
            'telefone': request.form.get('telefone'),
            'documento': request.form.get('documento'),
            'tipoCliente': request.form.get('tipo'),
        }
        if cliente_id:
            ClienteRepository.atualizar(int(cliente_id), dados)
        else:
            ClienteRepository.criar(dados)
        return redirect(url_for('cliente.cadastrar'))
    clientes = ClienteRepository.listar_todos()
    return render_template('cadastro_usuario.html', clientes=clientes)


@cliente_bp.route('/excluir/<int:cliente_id>', methods=['POST'])
def excluir(cliente_id):
    ClienteRepository.deletar(cliente_id)
    return redirect(url_for('cliente.cadastrar'))
