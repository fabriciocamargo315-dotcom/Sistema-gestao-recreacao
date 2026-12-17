import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from peewee import JOIN

from conn import db
from models import Orcamento, Cliente


class AgendamentoRepository:
    """
    Lê os contratos congelados e devolve os agendamentos
    no formato consumido pelo calendário (JS).
    """

    @staticmethod
    def listar_agendamentos():
        query = (
            Orcamento
            .select(Orcamento, Cliente)
            .join(Cliente)
            .where(
                Orcamento.contratoGerado.is_null(False) &
                Orcamento.dataEvento.is_null(False) &
                (Orcamento.status != 'INATIVO')
            )
            .order_by(Orcamento.dataEvento.asc())
        )
        resultado = []
        for o in query:
            hi = o.horarioInicio.strftime('%H:%M') if o.horarioInicio else None
            hf = o.horarioFim.strftime('%H:%M')    if o.horarioFim    else None
            if hi and hf:
                horario = f"{hi} às {hf}"
            elif hi:
                horario = hi
            else:
                horario = None
            resultado.append({
                'id':       o.id,
                'data':     o.dataEvento.strftime('%Y-%m-%d'),
                'titulo':   o.eventoTitulo or 'Evento sem título',
                'local':    o.eventoLocal or 'Local a definir',
                'horario':  horario,
                'cliente':  o.cliente.nome if o.cliente else '—',
                'documento': o.cliente.documento if o.cliente else '—',
                'notas':    o.observacoesLogistica,
                'status':   (o.status or 'PENDENTE').upper(),
                'valor':    float(o.valorTotal or 0),
                'tipo':     (o.tipoOrcamento or 'PADRAO').upper(),
            })
        return resultado
