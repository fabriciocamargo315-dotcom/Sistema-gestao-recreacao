from models import MovimentacaoCaixa


class MovimentacaoCaixaRepository:

  @staticmethod
  def buscar_por_id(mov_id):
    try:
      return MovimentacaoCaixa.get_by_id(mov_id)
    except MovimentacaoCaixa.DoesNotExist:
      return None

  @staticmethod
  def listar_todas():
    return list(MovimentacaoCaixa.select())

  @staticmethod
  def criar(dados):
    return MovimentacaoCaixa.create(**dados)
