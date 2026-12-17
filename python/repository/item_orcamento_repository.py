from models import ItemOrcamento


class ItemOrcamentoRepository:

  @staticmethod
  def buscar_por_id(item_id):
    try:
      return ItemOrcamento.get_by_id(item_id)
    except ItemOrcamento.DoesNotExist:
      return None

  @staticmethod
  def listar_por_orcamento(orcamento_id):
    return list(
        ItemOrcamento.select().where(ItemOrcamento.orcamento == orcamento_id)
    )

  @staticmethod
  def criar(dados):
    return ItemOrcamento.create(**dados)

  @staticmethod
  def apagar(item_id):
    item = ItemOrcamento.get_by_id(item_id)
    item.delete_instance()
    return True
