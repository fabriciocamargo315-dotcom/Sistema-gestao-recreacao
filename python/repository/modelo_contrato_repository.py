from models import ModeloContrato


class ModeloContratoRepository:

  @staticmethod
  def buscar_por_id(modelo_id):
    try:
      return ModeloContrato.get_by_id(modelo_id)
    except ModeloContrato.DoesNotExist:
      return None

  @staticmethod
  def listar_todos():
    return list(ModeloContrato.select())

  @staticmethod
  def criar(dados):
    return ModeloContrato.create(**dados)

  @staticmethod
  def atualizar(modelo_id, dados):
    modelo = ModeloContrato.get_by_id(modelo_id)
    for chave, valor in dados.items():
      setattr(modelo, chave, valor)
    modelo.save()
    return modelo
