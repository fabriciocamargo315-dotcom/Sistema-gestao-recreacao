import os
import sys
from datetime import date

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import Blueprint, render_template, request

from repository.dashboard_repository import DashboardRepository, MESES


dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')


@dashboard_bp.route('/', methods=['GET'])
def index():
    hoje = date.today()

    try:
        ano = int(request.args.get('ano') or hoje.year)
    except (TypeError, ValueError):
        ano = hoje.year

    mes_raw = request.args.get('mes') or ''
    if mes_raw.isdigit() and 1 <= int(mes_raw) <= 12:
        mes = int(mes_raw)
    else:
        mes = None

    anos_disponiveis = DashboardRepository.anos_com_movimento()
    resumo           = DashboardRepository.resumo_periodo(ano, mes)
    resumo_mensal    = DashboardRepository.resumo_mensal(ano)
    dados_grafico    = DashboardRepository.dados_grafico(ano)
    total_ano        = DashboardRepository.total_ano(ano)
    analise          = DashboardRepository.analise_detalhada(ano, mes)

    nome_mes_atual = MESES[mes] if mes else 'Ano completo'

    return render_template(
        'dashboard.html',
        ano=ano,
        mes=mes,
        meses=MESES,
        nome_mes_atual=nome_mes_atual,
        anos_disponiveis=anos_disponiveis,
        resumo=resumo,
        resumo_mensal=resumo_mensal,
        dados_grafico=dados_grafico,
        total_ano=total_ano,
        analise=analise,
    )
