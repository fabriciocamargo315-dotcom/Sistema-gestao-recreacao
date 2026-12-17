from conn import BaseModel
from peewee import (
    AutoField,
    BooleanField,
    DateField,
    DateTimeField,
    DecimalField,
    ForeignKeyField,
    IntegerField,
    TextField,
    CharField,
    TimeField,
)


from werkzeug.security import generate_password_hash, check_password_hash


class Cliente(BaseModel):
    id = AutoField(primary_key=True)
    nome = CharField(max_length=150)
    documento = CharField(max_length=20)
    telefone = CharField(max_length=20, null=True)
    email = CharField(max_length=150, null=True)
    tipoCliente = CharField(max_length=50, null=True)
    ativo = BooleanField(default=True)
    criadoEm = DateTimeField(null=True)

    class Meta:
        table_name = "cliente"


class Servico(BaseModel):
    id = AutoField(primary_key=True)
    nome = CharField(max_length=150)
    descricao = TextField(null=True)
    tipoCobranca = CharField(max_length=50, null=True)
    permitePersonalizacao = BooleanField(default=False)
    ativo = BooleanField(default=True)

    class Meta:
        table_name = "servico"


class PrecoServico(BaseModel):
    servico = ForeignKeyField(Servico, backref='precos', column_name='servicoId')
    descricaoVariacao = CharField(max_length=100, null=True)
    horasDuracao = IntegerField(null=True)
    qtdCriancasMin = IntegerField(null=True)
    qtdCriancasMax = IntegerField(null=True)
    limiteUnidades = IntegerField(null=True)
    valor = DecimalField(max_digits=10, decimal_places=2)
    ativo = BooleanField(default=True)

    class Meta:
        table_name = 'precoServico'


class ModeloContrato(BaseModel):
    id = AutoField(primary_key=True)
    titulo = CharField(max_length=100)
    conteudo = TextField()
    ativo = BooleanField(default=True)
    criadoEm = DateTimeField(null=True)

    class Meta:
        table_name = "modeloContrato"


class Orcamento(BaseModel):
    id = AutoField(primary_key=True)
    cliente = ForeignKeyField(
        Cliente, backref="orcamentos", column_name="clienteId"
    )
    modeloContrato = ForeignKeyField(
        ModeloContrato,
        backref="orcamentos",
        null=True,
        column_name="modeloContratoId",
    )
    eventoTitulo = CharField(max_length=150, null=True)
    eventoLocal = CharField(max_length=255, null=True)
    dataEvento = DateField(null=True)
    horarioInicio = TimeField(null=True)
    horarioFim = TimeField(null=True)
    duracaoHorasTotal = IntegerField(null=True)
    tipoOrcamento = CharField(max_length=50, null=True)
    valorTotal = DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = CharField(max_length=50, default="PENDENTE")
    contratoGerado = TextField(null=True)
    criadoEm = DateTimeField(null=True)
    observacoesLogistica = TextField(null=True)
    
    distanciaKm = DecimalField(max_digits=10, decimal_places=2, default=0.00)
    valorPorKm = DecimalField(max_digits=10, decimal_places=2, default=1.00)
    valorDeslocamento = DecimalField(max_digits=10, decimal_places=2, default=0.00)

    class Meta:
        table_name = "orcamento"


class ItemOrcamento(BaseModel):
    id = AutoField(primary_key=True)
    orcamento = ForeignKeyField(Orcamento, backref="itens", column_name="orcamentoId")
    servico = ForeignKeyField(Servico, backref="itensOrcamento", null=True, column_name="servicoId")
    precoServico = ForeignKeyField(PrecoServico, backref="itensOrcamento", null=True, column_name="precoServicoId")
    descricaoCustomizada = CharField(max_length=255, null=True)
    quantidade = IntegerField(default=1)
    valorUnitario = DecimalField(max_digits=10, decimal_places=2)
    valorSubtotal = DecimalField(max_digits=10, decimal_places=2)
    
    horasCustomizadas = IntegerField(null=True) 

    class Meta:
        table_name = "itemOrcamento"


class Ajudante(BaseModel):
    id = AutoField(primary_key=True)
    nome = CharField(max_length=150)
    documento = CharField(max_length=20, null=True)
    telefone = CharField(max_length=20, null=True)
    ativo = BooleanField(default=True)
    criadoEm = DateTimeField(null=True)

    class Meta:
        table_name = "ajudante"


class MovimentacaoCaixa(BaseModel):
    id = AutoField(primary_key=True)
    orcamento = ForeignKeyField(
        Orcamento, backref="movimentacoes", null=True, column_name="orcamentoId"
    )
    ajudante = ForeignKeyField(
        Ajudante, backref="movimentacoes", null=True, column_name="ajudanteId"
    )
    tipo = CharField(max_length=50)
    formaPagamento = CharField(max_length=50)
    descricao = CharField(max_length=255, null=True)
    valor = DecimalField(max_digits=10, decimal_places=2)
    dataMovimentacao = DateTimeField(null=True)
    
    isQuebraContrato = BooleanField(default=False)

    class Meta:
        table_name = "movimentacaoCaixa"

class Usuario(BaseModel):
    id = AutoField(primary_key=True)
    nome = CharField(max_length=100, unique=True)
    senha_hash = CharField(max_length=255)

    def set_senha(self, senha):
        self.senha_hash = generate_password_hash(senha)

    def check_senha(self, senha):
        return check_password_hash(self.senha_hash, senha)

    class Meta:
        table_name = "usuario"
