import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import Blueprint, render_template

from repository.agendamento_repository import AgendamentoRepository


agendamento_bp = Blueprint('agendamento', __name__, url_prefix='/agendamentos')


@agendamento_bp.route('/', methods=['GET'])
def index():
    agendamentos = AgendamentoRepository.listar_agendamentos()
    return render_template(
        'agendamento_evento.html',
        agendamentos=agendamentos,
    )
