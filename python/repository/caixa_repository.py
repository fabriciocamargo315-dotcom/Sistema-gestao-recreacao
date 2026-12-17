# repository/caixa_repository.py
import math
import os
import sys
from datetime import datetime

from peewee import JOIN, fn

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from conn import db
from models import MovimentacaoCaixa, Orcamento, Cliente, Ajudante


class CaixaRepository:

    TIPOS_VALIDOS = ('ENTRADA', 'SAIDA')
    FORMAS_VALIDAS = ('DINHEIRO', 'PIX', 'CREDITO')

    # ============================================================
    #  HELPERS
    # ============================================================
    @staticmethod
    def _parse_data(data_str, hora_base=None):
        """'YYYY-MM-DD' -> datetime. Levanta ValueError se inválida.

        Combina o dia escolhido com a hora de agora (novo lançamento)
        ou com a hora original (edição), mantendo a coluna de horário
        da tabela coerente.
        """
        dia = datetime.strptime(str(data_str)[:10], '%Y-%m-%d').date()
        base = hora_base or datetime.now()
        return datetime.combine(dia, base.time().replace(microsecond=0))

    # ============================================================
    #  LISTAGEM E TOTAIS
    # ============================================================
    @staticmethod
    def listar_movimentacoes(limite=None):
        query = (
            MovimentacaoCaixa
            .select(MovimentacaoCaixa, Orcamento, Cliente, Ajudante)
            .join(Orcamento, JOIN.LEFT_OUTER)
            .join(Cliente, JOIN.LEFT_OUTER)
            .switch(MovimentacaoCaixa)
            .join(Ajudante, JOIN.LEFT_OUTER)
            .order_by(MovimentacaoCaixa.dataMovimentacao.desc())
        )
        if limite:
            query = query.limit(limite)
        return list(query)

    @staticmethod
    def calcular_totais(inicio=None, fim=None):
        query = MovimentacaoCaixa.select()
        if inicio:
            query = query.where(MovimentacaoCaixa.dataMovimentacao >= inicio)
        if fim:
            query = query.where(MovimentacaoCaixa.dataMovimentacao <= fim)

        entradas = 0.0
        saidas = 0.0
        qtd_entradas = 0
        qtd_saidas = 0

        for m in query:
            valor = float(m.valor or 0)
            tipo = (m.tipo or '').upper()
            if tipo == 'ENTRADA':
                entradas += valor
                qtd_entradas += 1
            elif tipo == 'SAIDA':
                saidas += valor
                qtd_saidas += 1

        return {
            'entradas':     round(entradas, 2),
            'saidas':       round(saidas, 2),
            'saldo':        round(entradas - saidas, 2),
            'qtd_entradas': qtd_entradas,
            'qtd_saidas':   qtd_saidas,
        }

    @staticmethod
    def listar_orcamentos_congelados():
        # Só lista os orçamentos com status PENDENTE
        query = (
            Orcamento
            .select(Orcamento, Cliente)
            .join(Cliente)
            .where(
                (Orcamento.contratoGerado.is_null(False)) &
                (Orcamento.status == 'PENDENTE')
            )
            .order_by(Orcamento.criadoEm.desc())
        )

        resultado = []
        for o in query:
            total_lancado = CaixaRepository.total_lancado_orcamento(o.id)
            valor_total = float(o.valorTotal or 0)
            falta = round(max(valor_total - total_lancado, 0), 2)

            resultado.append({
                'id': o.id,
                'cliente': o.cliente.nome if o.cliente else '—',
                'titulo': o.eventoTitulo or '—',
                'valorTotal': round(valor_total, 2),
                'totalLancado': round(total_lancado, 2),
                'falta': falta,
            })

        return resultado

    @staticmethod
    def total_lancado_orcamento(orcamento_id):
        total = (
            MovimentacaoCaixa
            .select(fn.SUM(MovimentacaoCaixa.valor))
            .where(
                (MovimentacaoCaixa.orcamento == orcamento_id) &
                (MovimentacaoCaixa.tipo == 'ENTRADA') &
                (MovimentacaoCaixa.isQuebraContrato == False)  # Não conta quebras no saldo
            )
            .scalar()
        )
        return float(total or 0)

    # ============================================================
    #  CRIAÇÃO (Lote) COM QUEBRA DE CONTRATO E AJUDANTE
    # ============================================================
    @staticmethod
    def criar_lote(dados):
        tipo = (dados.get('tipo') or '').upper()
        if tipo not in CaixaRepository.TIPOS_VALIDOS:
            return None

        forma = (dados.get('formaPagamento') or '').upper()
        if forma not in CaixaRepository.FORMAS_VALIDAS:
            return None

        try:
            valor = float(dados.get('valor') or 0)
            quantidade = int(dados.get('quantidade') or 1)
        except (TypeError, ValueError):
            return None

        if valor <= 0 or quantidade < 1:
            return None

        if quantidade > 999:
            quantidade = 999

        total_novo = round(valor * quantidade, 2)

        orcamento_id = dados.get('orcamentoId') or None
        ajudante_id = dados.get('ajudanteId') or None
        descricao = (dados.get('descricao') or '').strip() or None
        is_quebra = bool(dados.get('isQuebraContrato', False))

        # Data do lançamento (vale para ENTRADA e SAÍDA)
        data_str = dados.get('dataMovimentacao')
        if data_str:
            try:
                data_mov = CaixaRepository._parse_data(data_str)
            except ValueError:
                return None
        else:
            data_mov = datetime.now()

        orcamento = None
        if tipo == 'ENTRADA':
            # Contrato é OPCIONAL. Sem contrato = lançamento avulso.
            if orcamento_id:
                orcamento = Orcamento.get_or_none(Orcamento.id == orcamento_id)
                if not orcamento or not orcamento.contratoGerado:
                    return None

                # Se NÃO for quebra de contrato, valida o limite
                if not is_quebra:
                    ja_lancado = CaixaRepository.total_lancado_orcamento(orcamento_id)
                    valor_total = float(orcamento.valorTotal or 0)
                    falta = round(max(valor_total - ja_lancado, 0), 2)

                    if total_novo > falta:
                        return {
                            'erro': 'limite_ultrapassado',
                            'falta': falta,
                            'valor_total': valor_total,
                            'ja_lancado': round(ja_lancado, 2),
                        }
            else:
                # Avulso: não existe "quebra de contrato" sem contrato
                orcamento_id = None
                is_quebra = False
        else:
            # SAÍDA: não vincula contrato, mas pode vincular ajudante
            orcamento_id = None
            is_quebra = False

        with db.atomic():
            for _ in range(quantidade):
                MovimentacaoCaixa.create(
                    tipo=tipo,
                    valor=valor,
                    formaPagamento=forma,
                    descricao=descricao,
                    orcamento=orcamento_id,
                    ajudante=ajudante_id,
                    isQuebraContrato=is_quebra,
                    dataMovimentacao=data_mov,
                )

            # Se for quebra de contrato, inativa o orçamento
            if tipo == 'ENTRADA' and is_quebra and orcamento:
                orcamento.status = 'INATIVO'
                orcamento.save(only=[Orcamento.status])

        resultado = {
            'criadas': quantidade,
            'total': total_novo,
            'orcamento_concluido': False,
            'falta_apos': None,
            'mensagem_extra': None,
        }

        # Verifica se o contrato foi concluído (só se for entrada normal COM contrato)
        if tipo == 'ENTRADA' and orcamento and not is_quebra:
            novo_total_lancado = CaixaRepository.total_lancado_orcamento(orcamento_id)
            valor_total = float(orcamento.valorTotal or 0)
            falta = round(max(valor_total - novo_total_lancado, 0), 2)

            if novo_total_lancado >= valor_total - 0.01:
                orcamento.status = 'CONCLUIDO'
                orcamento.save(only=[Orcamento.status])
                resultado['orcamento_concluido'] = True
                resultado['falta_apos'] = 0.0
            else:
                resultado['falta_apos'] = falta
                resultado['mensagem_extra'] = f'Faltam R$ {falta:.2f} para concluir este contrato.'

        return resultado

    # ============================================================
    #  ATUALIZAÇÃO (EDIÇÃO)
    # ============================================================
    @staticmethod
    def _reavaliar_status(orcamento_id):
        """Recalcula PENDENTE/CONCLUIDO a partir do que já foi lançado.
        Contrato INATIVO (quebra) nunca é alterado aqui."""
        if not orcamento_id:
            return
        orc = Orcamento.get_or_none(Orcamento.id == orcamento_id)
        if not orc or not orc.contratoGerado:
            return
        if (orc.status or '').upper() == 'INATIVO':
            return

        lancado = CaixaRepository.total_lancado_orcamento(orcamento_id)
        valor_total = float(orc.valorTotal or 0)
        novo = 'CONCLUIDO' if lancado >= valor_total - 0.01 else 'PENDENTE'
        if orc.status != novo:
            orc.status = novo
            orc.save(only=[Orcamento.status])

    @staticmethod
    def atualizar(movimentacao_id, dados):
        """Retorna (True, None) ou (False, mensagem)."""
        mov = MovimentacaoCaixa.get_or_none(MovimentacaoCaixa.id == movimentacao_id)
        if not mov:
            return False, 'Movimentação não encontrada.'

        tipo = (dados.get('tipo') or '').upper()
        if tipo not in CaixaRepository.TIPOS_VALIDOS:
            return False, 'Tipo inválido.'

        forma = (dados.get('formaPagamento') or '').upper()
        if forma not in CaixaRepository.FORMAS_VALIDAS:
            return False, 'Forma de pagamento inválida.'

        try:
            valor = float(dados.get('valor') or 0)
        except (TypeError, ValueError):
            return False, 'Valor inválido.'
        if not math.isfinite(valor) or valor <= 0 or valor > 99999999.99:
            return False, 'Informe um valor válido.'
        valor = round(valor, 2)

        # Troca só o dia, mantém a hora original
        nova_data = mov.dataMovimentacao
        data_str = dados.get('dataMovimentacao')
        if data_str:
            try:
                nova_data = CaixaRepository._parse_data(
                    data_str, hora_base=mov.dataMovimentacao
                )
            except ValueError:
                return False, 'Data inválida.'

        try:
            orcamento_id = int(dados['orcamentoId']) if dados.get('orcamentoId') else None
            ajudante_id = int(dados['ajudanteId']) if dados.get('ajudanteId') else None
        except (TypeError, ValueError):
            return False, 'Vínculo inválido.'

        # Contrato só em ENTRADA; ajudante só em SAIDA
        if tipo == 'SAIDA':
            orcamento_id = None
        else:
            ajudante_id = None

        anterior = mov.__data__.get('orcamento')
        era_entrada = (mov.tipo or '').upper() == 'ENTRADA'
        era_quebra = bool(mov.isQuebraContrato)

        # A marca de quebra não é editável: é preservada como está.
        if era_quebra and (orcamento_id != anterior or tipo != 'ENTRADA'):
            return False, (
                'Lançamento de quebra de contrato deve continuar como entrada '
                'do mesmo contrato.'
            )

        if ajudante_id and not Ajudante.get_or_none(Ajudante.id == ajudante_id):
            return False, 'Ajudante não encontrado.'

        orcamento = None
        if orcamento_id:
            orcamento = Orcamento.get_or_none(Orcamento.id == orcamento_id)
            if not orcamento or not orcamento.contratoGerado:
                return False, 'Contrato inexistente ou ainda não gerado.'
            if orcamento_id != anterior and (orcamento.status or '').upper() == 'INATIVO':
                return False, 'Contrato inativo não recebe pagamentos.'

            # Limite: o que já foi lançado (sem este lançamento) + o novo valor
            if not era_quebra:
                lancado = CaixaRepository.total_lancado_orcamento(orcamento_id)
                if orcamento_id == anterior and era_entrada:
                    lancado -= float(mov.valor or 0)
                valor_total = float(orcamento.valorTotal or 0)
                falta = round(max(valor_total - lancado, 0), 2)
                if valor > falta + 0.001:
                    return False, (
                        f'Valor acima do saldo restante. '
                        f'Faltam apenas R$ {falta:.2f} para concluir este contrato.'
                    )

        with db.atomic():
            mov.tipo = tipo
            mov.valor = valor
            mov.formaPagamento = forma
            mov.descricao = (dados.get('descricao') or '').strip() or None
            mov.orcamento = orcamento_id
            mov.ajudante = ajudante_id
            mov.dataMovimentacao = nova_data
            mov.save(only=[
                MovimentacaoCaixa.tipo,
                MovimentacaoCaixa.valor,
                MovimentacaoCaixa.formaPagamento,
                MovimentacaoCaixa.descricao,
                MovimentacaoCaixa.orcamento,
                MovimentacaoCaixa.ajudante,
                MovimentacaoCaixa.dataMovimentacao,
            ])

            # O contrato antigo e o novo podem mudar de situação
            for oid in {anterior, orcamento_id}:
                CaixaRepository._reavaliar_status(oid)

        return True, None
