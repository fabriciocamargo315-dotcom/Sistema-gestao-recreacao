import os
import sys
from datetime import date, datetime
from calendar import monthrange
from decimal import Decimal, ROUND_HALF_UP

from peewee import fn, JOIN

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from conn import db
from models import (
    Orcamento, MovimentacaoCaixa, ItemOrcamento,
    Servico, PrecoServico, Cliente, Ajudante,
)


MESES = [
    '', 'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
    'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro',
]

FORMAS_ROTULO = {'DINHEIRO': 'Dinheiro', 'PIX': 'Pix', 'CREDITO': 'Crédito'}

ZERO = Decimal('0')
CENT = Decimal('0.01')


def _dec(valor):
    if isinstance(valor, Decimal):
        return valor
    return Decimal(str(valor or 0))


def _cents(valor):
    return _dec(valor).quantize(CENT, rounding=ROUND_HALF_UP)


def _pct(parte, total):
    total = _dec(total)
    if total <= 0:
        return 0.0
    return round(float(_dec(parte) / total * 100), 1)


def _eh_personalizado(orcamento):
    return (orcamento.get('tipoOrcamento') or '').upper() == 'PERSONALIZADO'


def _eh_inativo(orcamento):
    return (orcamento.get('status') or '').upper() == 'INATIVO'


def _nao_inativo():
    """
    Condição SQL: orçamento NÃO inativo (status nulo conta como ativo).
    Orçamentos INATIVO não entram em nenhuma informação de contrato do
    dashboard; só aparecem pelos lançamentos de quebra de contrato do caixa.
    """
    return Orcamento.status.is_null() | (fn.UPPER(Orcamento.status) != 'INATIVO')


def _contrato_valido():
    """
    Condição SQL de "contrato" no dashboard: orçamento já CONGELADO
    (contratoGerado preenchido) e que não esteja INATIVO.
    Orçamento só digitado, nunca fechado, não é contrato.
    """
    return Orcamento.contratoGerado.is_null(False) & _nao_inativo()


class DashboardRepository:
    """
    Agrega dados de orçamentos (contratos) e movimentações de caixa
    para o dashboard.

    Regra de "contrato":
      - só conta orçamento CONGELADO (contrato gerado);
      - orçamento só digitado, sem contrato gerado, não aparece aqui.

    Regra dos contratos INATIVOS:
      - não contam como contrato (quantidade, valor, serviços, personalizados,
        deslocamento e ajustes de hora/valor);
      - o caixa continua refletindo o dinheiro que realmente entrou/saiu,
        incluindo os lançamentos de quebra de contrato ligados a eles.
    """

    @staticmethod
    def _intervalo(ano, mes=None):
        """
        Retorna (inicio, fim) como datetimes [inicio, fim).
        Se mes=None → ano inteiro.
        """
        if mes:
            inicio = datetime(ano, mes, 1)
            if mes == 12:
                fim = datetime(ano + 1, 1, 1)
            else:
                fim = datetime(ano, mes + 1, 1)
        else:
            inicio = datetime(ano, 1, 1)
            fim = datetime(ano + 1, 1, 1)
        return inicio, fim

    @staticmethod
    def anos_com_movimento():
        """
        Retorna a lista de anos que têm contrato (congelado e ativo) ou movimentação.
        Se vazio, retorna apenas o ano atual.
        """
        anos = set()

        for o in Orcamento.select(Orcamento.dataEvento).where(
            Orcamento.dataEvento.is_null(False) & _contrato_valido()
        ):
            anos.add(o.dataEvento.year)

        for m in MovimentacaoCaixa.select(MovimentacaoCaixa.dataMovimentacao).where(
            MovimentacaoCaixa.dataMovimentacao.is_null(False)
        ):
            anos.add(m.dataMovimentacao.year)

        if not anos:
            anos.add(date.today().year)

        return sorted(anos, reverse=True)

    @staticmethod
    def resumo_periodo(ano, mes=None):
        inicio, fim = DashboardRepository._intervalo(ano, mes)

        orc_q = (Orcamento
                 .select(Orcamento.id, Orcamento.valorTotal)
                 .where(
                     (Orcamento.dataEvento >= inicio.date()) &
                     (Orcamento.dataEvento < fim.date()) &
                     _contrato_valido()
                 ))
        qtd_contratos = 0
        valor_contratos = ZERO
        for o in orc_q:
            qtd_contratos += 1
            valor_contratos += _dec(o.valorTotal)

        mov_q = (MovimentacaoCaixa
                 .select()
                 .where(
                     (MovimentacaoCaixa.dataMovimentacao >= inicio) &
                     (MovimentacaoCaixa.dataMovimentacao < fim)
                 ))

        entradas = ZERO
        saidas = ZERO
        qtd_entradas = 0
        qtd_saidas = 0

        for m in mov_q:
            valor = _dec(m.valor)
            tipo = (m.tipo or '').upper()
            if tipo == 'ENTRADA':
                entradas += valor
                qtd_entradas += 1
            elif tipo == 'SAIDA':
                saidas += valor
                qtd_saidas += 1

        return {
            'qtd_contratos': qtd_contratos,
            'valor_contratos': _cents(valor_contratos),
            'entradas': _cents(entradas),
            'saidas': _cents(saidas),
            'saldo': _cents(entradas - saidas),
            'qtd_entradas': qtd_entradas,
            'qtd_saidas': qtd_saidas,
        }

    @staticmethod
    def resumo_mensal(ano):
        resultado = []

        for mes in range(1, 13):
            r = DashboardRepository.resumo_periodo(ano, mes)
            resultado.append({
                'mes': mes,
                'nome_mes': MESES[mes],
                'qtd_contratos': r['qtd_contratos'],
                'valor_contratos': r['valor_contratos'],
                'entradas': r['entradas'],
                'saidas': r['saidas'],
                'saldo': r['saldo'],
            })

        return resultado

    @staticmethod
    def dados_grafico(ano):
        mensal = DashboardRepository.resumo_mensal(ano)

        return {
            'labels':   [m['nome_mes'] for m in mensal],
            'entradas': [float(m['entradas']) for m in mensal],
            'saidas':   [float(m['saidas']) for m in mensal],
            'saldo':    [float(m['saldo']) for m in mensal],
        }

    @staticmethod
    def total_ano(ano):
        r = DashboardRepository.resumo_periodo(ano, mes=None)
        return {
            'qtd_contratos': r['qtd_contratos'],
            'entradas': r['entradas'],
            'saidas': r['saidas'],
            'saldo': r['saldo'],
        }

    @staticmethod
    def analise_detalhada(ano, mes=None):
        inicio, fim = DashboardRepository._intervalo(ano, mes)

        orcamentos = list(
            Orcamento
            .select(
                Orcamento.id, Orcamento.valorTotal, Orcamento.valorDeslocamento,
                Orcamento.tipoOrcamento, Orcamento.status, Orcamento.eventoTitulo,
                Orcamento.dataEvento, Orcamento.observacoesLogistica,
                Cliente.nome.alias('clienteNome'),
            )
            .join(Cliente)
            .where(
                (Orcamento.dataEvento >= inicio.date()) &
                (Orcamento.dataEvento < fim.date()) &
                _contrato_valido()
            )
            .dicts()
        )
        ids = [o['id'] for o in orcamentos]

        itens = []
        if ids:
            itens = list(
                ItemOrcamento
                .select()
                .where(ItemOrcamento.orcamento.in_(ids))
                .dicts()
            )

        servicos = {s['id']: s for s in Servico.select().dicts()}
        precos = {p['id']: p for p in PrecoServico.select().dicts()}

        entradas = list(
            MovimentacaoCaixa
            .select()
            .where(
                (fn.UPPER(MovimentacaoCaixa.tipo) == 'ENTRADA') &
                (MovimentacaoCaixa.dataMovimentacao >= inicio) &
                (MovimentacaoCaixa.dataMovimentacao < fim)
            )
            .dicts()
        )

        ids_mov = list({m['orcamento'] for m in entradas if m['orcamento']})
        orc_map = {}
        if ids_mov:
            orc_map = {
                o['id']: o
                for o in (
                    Orcamento
                    .select(
                        Orcamento.id, Orcamento.valorTotal, Orcamento.valorDeslocamento,
                        Orcamento.tipoOrcamento, Orcamento.status,
                        Cliente.nome.alias('clienteNome'),
                    )
                    .join(Cliente)
                    .where(Orcamento.id.in_(ids_mov))
                    .dicts()
                )
            }

        analise = DashboardRepository._montar_analise(
            orcamentos, itens, servicos, precos, entradas, orc_map
        )

        filtro_saida = (
            (fn.UPPER(MovimentacaoCaixa.tipo) == 'SAIDA') &
            (MovimentacaoCaixa.dataMovimentacao >= inicio) &
            (MovimentacaoCaixa.dataMovimentacao < fim)
        )
        saidas_ajudante = list(
            MovimentacaoCaixa
            .select(
                MovimentacaoCaixa.id, MovimentacaoCaixa.valor,
                MovimentacaoCaixa.ajudante, MovimentacaoCaixa.dataMovimentacao,
                MovimentacaoCaixa.formaPagamento, MovimentacaoCaixa.descricao,
            )
            .where(filtro_saida & MovimentacaoCaixa.ajudante.is_null(False))
            .dicts()
        )
        total_saidas = (
            MovimentacaoCaixa
            .select(fn.SUM(MovimentacaoCaixa.valor))
            .where(filtro_saida)
            .scalar()
        )
        ajudantes = {
            a['id']: a
            for a in Ajudante.select(Ajudante.id, Ajudante.nome, Ajudante.ativo).dicts()
        }
        analise['ajudantes'] = DashboardRepository._resumo_ajudantes(
            saidas_ajudante, ajudantes, total_saidas
        )

        return analise

    @staticmethod
    def _resumo_ajudantes(saidas, ajudantes, total_saidas):
        """
        Cálculo puro: quanto cada ajudante recebeu no período.
        saidas       : movimentações SAIDA com ajudante (dicts)
        ajudantes    : {id: dict com nome/ativo}
        total_saidas : total de todas as saídas do período (para a %)
        """
        grupos = {}
        for m in saidas:
            aid = m['ajudante']
            g = grupos.setdefault(aid, {
                'id': aid, 'qtd': 0, 'total': ZERO, 'ultimo': None, 'lancamentos': [],
            })
            g['qtd'] += 1
            g['total'] += _dec(m['valor'])
            forma = (m.get('formaPagamento') or '').upper()
            g['lancamentos'].append({
                'id': m.get('id'),
                'data': m.get('dataMovimentacao'),
                'valor': _dec(m['valor']),
                'forma': FORMAS_ROTULO.get(forma, forma.title() or '—'),
                'descricao': m.get('descricao') or '',
            })
            data = m.get('dataMovimentacao')
            if data and (g['ultimo'] is None or data > g['ultimo']):
                g['ultimo'] = data

        total = sum((g['total'] for g in grupos.values()), ZERO)
        qtd_pagamentos = sum(g['qtd'] for g in grupos.values())

        lista = []
        for g in sorted(grupos.values(), key=lambda x: x['total'], reverse=True):
            a = ajudantes.get(g['id'])
            lancamentos = sorted(
                g['lancamentos'],
                key=lambda l: (l['data'] or datetime.min, l['id'] or 0),
                reverse=True,
            )
            lista.append({
                'id': g['id'],
                'nome': a['nome'] if a else 'Ajudante removido',
                'ativo': bool(a['ativo']) if a else False,
                'qtd': g['qtd'],
                'total': g['total'],
                'media': _cents(g['total'] / g['qtd']),
                'ultimo': g['ultimo'],
                'pct': _pct(g['total'], total),
                'lancamentos': lancamentos,
            })

        return {
            'total': total,
            'qtd_pagamentos': qtd_pagamentos,
            'qtd_ajudantes': len(lista),
            'pct_saidas': _pct(total, total_saidas),
            'lista': lista,
        }

    @staticmethod
    def _montar_analise(orcamentos, itens, servicos, precos, entradas, orc_map):
        """
        Cálculo puro (não acessa o banco).
        orcamentos : contratos congelados e ATIVOS do período (dicts, com 'clienteNome')
        itens      : itens desses orçamentos (dicts)
        servicos   : {id: dict}      precos: {id: dict}
        entradas   : movimentações ENTRADA do período (dicts)
        orc_map    : {id: dict} dos orçamentos ligados às entradas
        """

        deslocamento_contratado = ZERO
        personalizados_contratado = ZERO
        ids_personalizados = set()
        lista_personalizados = []

        for o in orcamentos:
            if _eh_inativo(o):
                continue

            total = _dec(o['valorTotal'])
            desl = _dec(o['valorDeslocamento'])
            deslocamento_contratado += desl

            if _eh_personalizado(o):
                valor_servico = total - desl
                personalizados_contratado += valor_servico
                ids_personalizados.add(o['id'])
                lista_personalizados.append({
                    'id': o['id'],
                    'cliente': o.get('clienteNome') or '—',
                    'evento': o.get('eventoTitulo') or '—',
                    'data': o.get('dataEvento'),
                    'descricao': o.get('observacoesLogistica') or '—',
                    'valor': valor_servico,
                    'deslocamento': desl,
                })

        lista_personalizados.sort(key=lambda p: p['valor'], reverse=True)
        qtd_contratos = len([o for o in orcamentos if not _eh_inativo(o)])

        grupos = {}
        for it in itens:
            if it['orcamento'] in ids_personalizados:
                continue

            servico = servicos.get(it['servico'])
            preco = precos.get(it['precoServico'])
            nome = servico['nome'] if servico else 'Sem serviço'
            variacao = (
                it.get('descricaoCustomizada')
                or (preco.get('descricaoVariacao') if preco else None)
                or 'Padrão'
            )
            subtotal = _dec(it['valorSubtotal'])
            qtd = it.get('quantidade') or 0

            g = grupos.setdefault(nome, {
                'nome': nome, 'qtd': 0, 'valor': ZERO,
                'contratos': set(), 'variacoes': {},
            })
            g['qtd'] += qtd
            g['valor'] += subtotal
            g['contratos'].add(it['orcamento'])

            v = g['variacoes'].setdefault(variacao, {'nome': variacao, 'qtd': 0, 'valor': ZERO})
            v['qtd'] += qtd
            v['valor'] += subtotal

        servicos_contratado = sum((g['valor'] for g in grupos.values()), ZERO)

        por_servico = []
        for g in sorted(grupos.values(), key=lambda x: x['valor'], reverse=True):
            variacoes = sorted(g['variacoes'].values(), key=lambda x: x['valor'], reverse=True)
            por_servico.append({
                'nome': g['nome'],
                'qtd': g['qtd'],
                'contratos': len(g['contratos']),
                'valor': g['valor'],
                'pct': _pct(g['valor'], servicos_contratado),
                'variacoes': [
                    {**v, 'pct': _pct(v['valor'], g['valor'])} for v in variacoes
                ],
            })

        total_contratado = servicos_contratado + personalizados_contratado + deslocamento_contratado

        contratado = {
            'total': total_contratado,
            'qtd_contratos': qtd_contratos,
            'servicos': servicos_contratado,
            'personalizados': personalizados_contratado,
            'qtd_personalizados': len(ids_personalizados),
            'deslocamento': deslocamento_contratado,
            'itens': [
                {'chave': 'servicos', 'rotulo': 'Serviços',
                 'valor': servicos_contratado, 'pct': _pct(servicos_contratado, total_contratado)},
                {'chave': 'personalizados', 'rotulo': 'Serviços personalizados',
                 'valor': personalizados_contratado, 'pct': _pct(personalizados_contratado, total_contratado)},
                {'chave': 'deslocamento', 'rotulo': 'Deslocamento',
                 'valor': deslocamento_contratado, 'pct': _pct(deslocamento_contratado, total_contratado)},
            ],
        }

        personalizados = {
            'qtd': len(lista_personalizados),
            'total': personalizados_contratado,
            'ticket': (personalizados_contratado / len(lista_personalizados)).quantize(CENT)
                      if lista_personalizados else ZERO,
            'lista': lista_personalizados,
        }

        linhas_ajuste = []
        ganho = ZERO
        perda = ZERO
        saldo_tabela = ZERO

        cliente_por_orc = {o['id']: o.get('clienteNome') or '—' for o in orcamentos}

        for it in itens:
            if it['orcamento'] in ids_personalizados:
                continue
            preco = precos.get(it['precoServico'])
            if not preco:
                continue

            qtd = it.get('quantidade') or 0
            valor_tabela = _dec(preco['valor'])
            valor_cobrado = _dec(it['valorUnitario'])
            horas_tabela = preco.get('horasDuracao')
            horas_custom = it.get('horasCustomizadas')
            horas_cobradas = horas_custom if horas_custom is not None else horas_tabela

            mudou_valor = valor_cobrado != valor_tabela
            mudou_horas = (
                horas_custom is not None
                and horas_tabela is not None
                and horas_custom != horas_tabela
            )
            if not (mudou_valor or mudou_horas):
                continue

            delta_valor = _cents((valor_cobrado - valor_tabela) * qtd)

            if horas_tabela and horas_tabela > 0 and horas_cobradas is not None:
                esperado = valor_tabela * Decimal(horas_cobradas) / Decimal(horas_tabela)
                resultado = _cents((valor_cobrado - esperado) * qtd)
            else:
                resultado = delta_valor

            saldo_tabela += delta_valor
            if resultado > 0:
                ganho += resultado
            elif resultado < 0:
                perda += resultado

            servico = servicos.get(it['servico'])
            linhas_ajuste.append({
                'orcamento': it['orcamento'],
                'cliente': cliente_por_orc.get(it['orcamento'], '—'),
                'servico': servico['nome'] if servico else 'Sem serviço',
                'variacao': it.get('descricaoCustomizada') or preco.get('descricaoVariacao') or 'Padrão',
                'qtd': qtd,
                'horas_tabela': horas_tabela,
                'horas_cobradas': horas_cobradas,
                'valor_tabela': valor_tabela,
                'valor_cobrado': valor_cobrado,
                'delta_valor': delta_valor,
                'resultado': resultado,
            })

        linhas_ajuste.sort(key=lambda l: abs(l['resultado']), reverse=True)

        ajustes = {
            'qtd': len(linhas_ajuste),
            'ganho': ganho,
            'perda': perda,
            'saldo': ganho + perda,
            'saldo_tabela': saldo_tabela,
            'linhas': linhas_ajuste,
        }

        total_entradas = ZERO
        quebra = ZERO
        lista_quebras = []
        deslocamento_recebido = ZERO
        servicos_recebido = ZERO
        personalizados_recebido = ZERO
        outras = ZERO

        for m in entradas:
            valor = _dec(m['valor'])
            total_entradas += valor
            orc = orc_map.get(m.get('orcamento'))

            if m.get('isQuebraContrato'):
                quebra += valor
                lista_quebras.append({
                    'data': m.get('dataMovimentacao'),
                    'orcamento': m.get('orcamento'),
                    'cliente': (orc or {}).get('clienteNome') or '—',
                    'descricao': m.get('descricao') or '—',
                    'valor': valor,
                })
                continue

            if not orc or _eh_inativo(orc):
                outras += valor
                continue

            total_orc = _dec(orc['valorTotal'])
            desl_orc = _dec(orc['valorDeslocamento'])

            parte_desl = ZERO
            if total_orc > 0 and desl_orc > 0:
                parte_desl = _cents(valor * min(Decimal(1), desl_orc / total_orc))
            parte_serv = valor - parte_desl

            deslocamento_recebido += parte_desl
            if _eh_personalizado(orc):
                personalizados_recebido += parte_serv
            else:
                servicos_recebido += parte_serv

        lista_quebras.sort(key=lambda q: q['data'] or datetime.min, reverse=True)

        entradas_resumo = {
            'total': total_entradas,
            'servicos': servicos_recebido,
            'personalizados': personalizados_recebido,
            'deslocamento': deslocamento_recebido,
            'quebra': quebra,
            'qtd_quebra': len(lista_quebras),
            'outras': outras,
            'itens': [
                {'chave': 'servicos', 'rotulo': 'Serviços',
                 'valor': servicos_recebido, 'pct': _pct(servicos_recebido, total_entradas)},
                {'chave': 'personalizados', 'rotulo': 'Serviços personalizados',
                 'valor': personalizados_recebido, 'pct': _pct(personalizados_recebido, total_entradas)},
                {'chave': 'deslocamento', 'rotulo': 'Deslocamento (estimado)',
                 'valor': deslocamento_recebido, 'pct': _pct(deslocamento_recebido, total_entradas)},
                {'chave': 'quebra', 'rotulo': 'Quebra de contrato',
                 'valor': quebra, 'pct': _pct(quebra, total_entradas)},
                {'chave': 'outras', 'rotulo': 'Outras entradas (sem contrato ativo)',
                 'valor': outras, 'pct': _pct(outras, total_entradas)},
            ],
        }

        lancamentos = []
        for m in entradas:
            if m.get('isQuebraContrato'):
                continue
            forma = (m.get('formaPagamento') or '').upper()
            lancamentos.append({
                'data': m.get('dataMovimentacao'),
                'orcamento': m.get('orcamento'),
                'cliente': (orc_map.get(m.get('orcamento')) or {}).get('clienteNome'),
                'descricao': m.get('descricao') or '—',
                'forma': FORMAS_ROTULO.get(forma, forma.title() or '—'),
                'valor': _dec(m['valor']),
            })
        lancamentos.sort(key=lambda l: l['data'] or datetime.min, reverse=True)

        return {
            'contratado': contratado,
            'lancamentos': lancamentos,
            'entradas': entradas_resumo,
            'por_servico': por_servico,
            'personalizados': personalizados,
            'ajustes': ajustes,
            'quebras': lista_quebras,
        }
