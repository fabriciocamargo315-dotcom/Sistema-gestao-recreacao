import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from models import Cliente


class ClienteRepository:

    @staticmethod
    def buscar_por_id(cliente_id):
        try:
            return Cliente.get_by_id(cliente_id)
        except Cliente.DoesNotExist:
            return None

    @staticmethod
    def listar_todos():
        return list(
            Cliente.select()
            .where(Cliente.ativo == True)
            .order_by(Cliente.nome.asc())
        )

    @staticmethod
    def criar(dados):
        return Cliente.create(**dados)

    @staticmethod
    def atualizar(cliente_id, dados):
        cliente = Cliente.get_by_id(cliente_id)
        if cliente:
            for chave, valor in dados.items():
                setattr(cliente, chave, valor)
            cliente.save()
            return cliente
        return None

    @staticmethod
    def deletar(cliente_id):
        """
        Soft delete: marca ativo=False em vez de apagar.
        Preserva a integridade referencial com a tabela orcamento.
        """
        cliente = ClienteRepository.buscar_por_id(cliente_id)
        if cliente:
            cliente.ativo = False
            cliente.save(only=[Cliente.ativo])
            return True
        return False
