import os
import sys
from datetime import datetime
from peewee import JOIN

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from conn import db
from models import (
    Orcamento, ItemOrcamento, Servico, PrecoServico,
    Cliente,
)


class OrcamentoRepository:

    @staticmethod
    def listar_todos():
        return list(
            Orcamento
            .select(Orcamento, Cliente)
            .join(Cliente)
            .order_by(Orcamento.criadoEm.desc())
        )

    @staticmethod
    def obter_por_id(orcamento_id):
        return Orcamento.get_or_none(Orcamento.id == orcamento_id)

    @staticmethod
    def listar_itens(orcamento_id):
        return list(
            ItemOrcamento
            .select(ItemOrcamento, Servico, PrecoServico)
            .join(Servico)
            .switch(ItemOrcamento)
            .join(PrecoServico, JOIN.LEFT_OUTER)
            .where(ItemOrcamento.orcamento == orcamento_id)
        )

    @staticmethod
    def criar_completo(dados_orcamento, itens):
        data_evento = dados_orcamento.get('dataEvento')
        if isinstance(data_evento, str) and data_evento:
            data_evento = datetime.strptime(data_evento, '%Y-%m-%d').date()
        elif not data_evento:
            data_evento = None

        hi = dados_orcamento.get('horarioInicio')
        if isinstance(hi, str) and hi:
            hi = datetime.strptime(hi, '%H:%M').time()
        else:
            hi = None

        hf = dados_orcamento.get('horarioFim')
        if isinstance(hf, str) and hf:
            hf = datetime.strptime(hf, '%H:%M').time()
        else:
            hf = None

        tipo = (dados_orcamento.get('tipoOrcamento') or 'PADRAO').upper()

        distancia_km = float(dados_orcamento.get('distanciaKm') or 0)
        valor_km = float(dados_orcamento.get('valorPorKm') or 1.00)
        valor_deslocamento = round(distancia_km * valor_km, 2)

        with db.atomic():
            orcamento = Orcamento.create(
                cliente=dados_orcamento['cliente_id'],
                eventoTitulo=dados_orcamento.get('eventoTitulo'),
                eventoLocal=dados_orcamento.get('eventoLocal'),
                dataEvento=data_evento,
                horarioInicio=hi,
                horarioFim=hf,
                duracaoHorasTotal=dados_orcamento.get('duracaoHorasTotal', 0),
                tipoOrcamento=tipo,
                status='PENDENTE',
                valorTotal=0,
                observacoesLogistica=dados_orcamento.get('observacoes'),
                distanciaKm=distancia_km,
                valorPorKm=valor_km,
                valorDeslocamento=valor_deslocamento,
            )

            total = 0

            if tipo == 'PERSONALIZADO':
                total = float(dados_orcamento.get('valorPersonalizado') or 0)

            else:
                for item in itens:
                    preco = PrecoServico.get_or_none(PrecoServico.id == item['precoServicoId'])
                    if not preco:
                        continue

                    unit = float(preco.valor or 0)
                    if item.get('valor_customizado') is not None:
                        unit = item.get('valor_customizado')

                    sub = round(unit * item['quantidade'], 2)
                    total += sub

                    ItemOrcamento.create(
                        orcamento=orcamento.id,
                        servico=preco.servico.id,
                        precoServico=preco.id,
                        descricaoCustomizada=item.get('descricao') or preco.descricaoVariacao or 'Padrão',
                        quantidade=item['quantidade'],
                        valorUnitario=unit,
                        valorSubtotal=sub,
                        horasCustomizadas=item.get('horas_customizadas')
                    )

            total_com_deslocamento = round(total + valor_deslocamento, 2)
            orcamento.valorTotal = total_com_deslocamento
            orcamento.save(only=[Orcamento.valorTotal])

            return orcamento
