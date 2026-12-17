import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from models import Ajudante


class AjudanteRepository:

    @staticmethod
    def buscar_por_id(ajudante_id):
        try:
            return Ajudante.get_by_id(ajudante_id)
        except Ajudante.DoesNotExist:
            return None

    @staticmethod
    def listar_todos():
        return list(
            Ajudante.select()
            .where(Ajudante.ativo == True)
            .order_by(Ajudante.nome.asc())
        )

    @staticmethod
    def criar(dados):
        return Ajudante.create(**dados)

    @staticmethod
    def atualizar(ajudante_id, dados):
        ajudante = Ajudante.get_by_id(ajudante_id)
        if ajudante:
            for chave, valor in dados.items():
                setattr(ajudante, chave, valor)
            ajudante.save()
            return ajudante
        return None

    @staticmethod
    def deletar(ajudante_id):
        """
        Soft delete: marca ativo=False em vez de apagar.
        Preserva a integridade referencial com a tabela movimentacaoCaixa.
        """
        ajudante = AjudanteRepository.buscar_por_id(ajudante_id)
        if ajudante:
            ajudante.ativo = False
            ajudante.save(only=[Ajudante.ativo])
            return True
        return False
