import os
import sys
import json
from datetime import datetime

from peewee import JOIN

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import render_template

from conn import db
from models import (
    Orcamento, ItemOrcamento, Servico,
    PrecoServico, Cliente, ModeloContrato,
)


STATUS_VALIDOS = ('PENDENTE', 'CONCLUIDO', 'INATIVO')


class CadastroRepository:

    @staticmethod
    def listar_orcamentos(filtro_status=None, busca=None):
        query = (
            Orcamento
            .select(Orcamento, Cliente)
            .join(Cliente)
            .order_by(Orcamento.criadoEm.desc())
        )
        if filtro_status:
            st = filtro_status.upper()
            if st in STATUS_VALIDOS:
                query = query.where(Orcamento.status == st)
        if busca:
            termo = f"%{busca}%"
            query = query.where(
                (Cliente.nome ** termo) | (Orcamento.eventoTitulo ** termo)
            )
        return list(query)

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
    def obter_detalhes(orcamento_id):
        orc = CadastroRepository.obter_por_id(orcamento_id)
        if not orc:
            return None

        cliente = Cliente.get_or_none(Cliente.id == orc.cliente.id)
        itens = CadastroRepository.listar_itens(orcamento_id)

        def fmt_hora(h):
            return h.strftime('%H:%M') if h else None

        horario = None
        if orc.horarioInicio:
            horario = f"{fmt_hora(orc.horarioInicio)} às {fmt_hora(orc.horarioFim)}"

        return {
            'id': orc.id,
            'cliente': cliente.nome if cliente else '—',
            'documento': cliente.documento if cliente else '—',
            'eventoTitulo': orc.eventoTitulo,
            'eventoLocal': orc.eventoLocal,
            'dataEvento': orc.dataEvento.strftime('%d/%m/%Y') if orc.dataEvento else None,
            'horario': horario,
            'status': orc.status,
            'tipoOrcamento': orc.tipoOrcamento or 'PADRAO',
            'descricaoPersonalizada': (
                orc.observacoesLogistica
                if (orc.tipoOrcamento or '').upper() == 'PERSONALIZADO'
                else None
            ),
            'valorTotal': float(orc.valorTotal or 0),
            'distanciaKm': float(orc.distanciaKm or 0),
            'valorPorKm': float(orc.valorPorKm or 1.00),
            'valorDeslocamento': float(orc.valorDeslocamento or 0),
            'itens': [{
                'servico': it.servico.nome,
                'variacao': it.descricaoCustomizada or (
                    it.precoServico.descricaoVariacao if it.precoServico else '—'
                ),
                'quantidade': it.quantidade,
                'valorUnitario': float(it.valorUnitario or 0),
                'valorSubtotal': float(it.valorSubtotal or 0),
            } for it in itens],
        }

    @staticmethod
    def alterar_status(orcamento_id, novo_status):
        novo = (novo_status or '').upper()
        if novo not in STATUS_VALIDOS:
            return False

        orc = Orcamento.get_or_none(Orcamento.id == orcamento_id)
        if not orc:
            return False

        orc.status = novo
        orc.save(only=[Orcamento.status])
        return True

    @staticmethod
    def _obter_modelo_ativo(orcamento):
        modelo = None
        if orcamento.modeloContrato:
            modelo = ModeloContrato.get_or_none(
                (ModeloContrato.id == orcamento.modeloContrato.id) &
                (ModeloContrato.ativo == True)
            )
        if not modelo:
            modelo = (ModeloContrato
                      .select()
                      .where(ModeloContrato.ativo == True)
                      .first())
        return modelo

    @staticmethod
    def gerar_texto_contrato(orcamento_id):
        orc = Orcamento.get_or_none(Orcamento.id == orcamento_id)
        if not orc:
            return None

        cliente = Cliente.get_or_none(Cliente.id == orc.cliente.id)
        itens = CadastroRepository.listar_itens(orcamento_id)

        modelo = CadastroRepository._obter_modelo_ativo(orc)
        if not modelo or not modelo.conteudo:
            return None

        return render_template(
            modelo.conteudo,
            cliente=cliente,
            orcamento=orc,
            itens=itens,
            hoje=datetime.now(),
            valor_sinal=float(orc.valorTotal or 0) * 0.3,
            valor_total=float(orc.valorTotal or 0),
        )

    @staticmethod
    def congelar_dados(orcamento_id):
        orc = Orcamento.get_or_none(Orcamento.id == orcamento_id)
        if not orc:
            return False

        cliente = Cliente.get_or_none(Cliente.id == orc.cliente.id)
        itens = CadastroRepository.listar_itens(orcamento_id)

        contrato_html = CadastroRepository.gerar_texto_contrato(orcamento_id)
        if not contrato_html:
            return False

        tipo = (orc.tipoOrcamento or 'PADRAO').upper()

        snapshot = {
            'congelado_em': datetime.now().isoformat(),
            'orcamento': {
                'id': orc.id,
                'eventoTitulo': orc.eventoTitulo,
                'eventoLocal': orc.eventoLocal,
                'dataEvento': orc.dataEvento.isoformat() if orc.dataEvento else None,
                'horarioInicio': orc.horarioInicio.isoformat() if orc.horarioInicio else None,
                'horarioFim': orc.horarioFim.isoformat() if orc.horarioFim else None,
                'duracaoHorasTotal': orc.duracaoHorasTotal,
                'valorTotal': float(orc.valorTotal or 0),
                'observacoesLogistica': orc.observacoesLogistica,
                'status': orc.status,
                'tipoOrcamento': tipo,
                'distanciaKm': float(orc.distanciaKm or 0),
                'valorPorKm': float(orc.valorPorKm or 1.00),
                'valorDeslocamento': float(orc.valorDeslocamento or 0),
            },
            'cliente': {
                'nome': cliente.nome if cliente else None,
                'documento': cliente.documento if cliente else None,
                'telefone': cliente.telefone if cliente else None,
                'email': cliente.email if cliente else None,
            },
            'itens': [{
                'servico': it.servico.nome,
                'variacao': it.descricaoCustomizada or (
                    it.precoServico.descricaoVariacao if it.precoServico else None
                ),
                'quantidade': it.quantidade,
                'valorUnitario': float(it.valorUnitario or 0),
                'valorSubtotal': float(it.valorSubtotal or 0),
            } for it in itens],
            'contrato_html': contrato_html,
        }

        orc.contratoGerado = json.dumps(snapshot, ensure_ascii=False)
        orc.save(only=[Orcamento.contratoGerado])
        return True

    @staticmethod
    def obter_snapshot(orcamento_id):
        orc = Orcamento.get_or_none(Orcamento.id == orcamento_id)
        if not orc or not orc.contratoGerado:
            return None
        try:
            return json.loads(orc.contratoGerado)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def gerar_contrato(orcamento_id):
        return CadastroRepository.congelar_dados(orcamento_id)
