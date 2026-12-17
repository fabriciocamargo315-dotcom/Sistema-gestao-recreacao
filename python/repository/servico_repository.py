from decimal import Decimal

from conn import db
from models import Servico, PrecoServico, ItemOrcamento
from peewee import prefetch


class ServicoRepository:

    @staticmethod
    def listar_todos():
        """Serviços ativos + apenas faixas ATIVAS."""
        query_servicos = (
            Servico.select()
            .where(Servico.ativo == True)
            .order_by(Servico.nome.asc())
        )
        query_precos = PrecoServico.select().where(PrecoServico.ativo == True)
        return list(prefetch(query_servicos, query_precos))

    @staticmethod
    def obter_por_id(servico_id):
        try:
            return Servico.get((Servico.id == servico_id) & (Servico.ativo == True))
        except Servico.DoesNotExist:
            return None

    @staticmethod
    def obter_faixas_por_servico_id(servico_id):
        """Somente faixas ATIVAS — usadas na tela de edição."""
        return list(
            PrecoServico.select().where(
                (PrecoServico.servico == servico_id) &
                (PrecoServico.ativo == True)
            )
        )

    @staticmethod
    def criar_com_precos(dados_servico, lista_faixas):
        with db.atomic():
            servico = Servico.create(**dados_servico)
            for faixa in lista_faixas:
                faixa['servico'] = servico.id
                faixa['ativo'] = True
                PrecoServico.create(**faixa)
            return servico

    @staticmethod
    def atualizar_com_precos(servico_id, dados_servico, lista_faixas):
        """
        Reconciliação SEM deletar:
          - Faixa com 'id'  → UPDATE
          - Faixa sem 'id'  → INSERT
          - Faixa ativa antiga que não veio no form → ativo=False (soft delete)
        Preserva integridade com itemOrcamento.
        """
        with db.atomic():
            servico = ServicoRepository.obter_por_id(servico_id)
            if not servico:
                return None

            # 1. Atualiza o serviço
            Servico.update(**dados_servico).where(Servico.id == servico_id).execute()

            # 2. Separa as faixas em "existentes" e "novas"
            ids_enviados = set()
            faixas_processadas = []

            for faixa in lista_faixas:
                fid = faixa.pop('id', None)
                if fid:
                    ids_enviados.add(int(fid))
                faixas_processadas.append((fid, faixa))

            # 3. Soft delete nas faixas ativas que NÃO vieram no form
            query = (
                (PrecoServico.servico == servico_id) &
                (PrecoServico.ativo == True)
            )
            if ids_enviados:
                query &= PrecoServico.id.not_in(ids_enviados)

            (PrecoServico
                .update(ativo=False)
                .where(query)
                .execute())

            # 4. Existentes: UPDATE. Se o valor ou as horas mudaram e a faixa já foi
            #    usada em algum orçamento, cria uma faixa nova e desativa a antiga:
            #    os orçamentos antigos continuam apontando para o preço da época.
            #    Faixa nova (ou id que não é uma faixa ativa deste serviço): INSERT.
            for fid, faixa in faixas_processadas:
                atual = None
                if fid:
                    atual = PrecoServico.get_or_none(
                        (PrecoServico.id == fid) &
                        (PrecoServico.servico == servico_id) &
                        (PrecoServico.ativo == True)
                    )

                if atual is None:
                    faixa['servico'] = servico_id
                    faixa['ativo'] = True
                    PrecoServico.create(**faixa)
                    continue

                mudou_preco = (
                    Decimal(str(faixa['valor'])) != Decimal(str(atual.valor))
                    or faixa.get('horasDuracao') != atual.horasDuracao
                )
                ja_usada = (
                    ItemOrcamento.select()
                    .where(ItemOrcamento.precoServico == atual.id)
                    .exists()
                )

                if mudou_preco and ja_usada:
                    (PrecoServico
                        .update(ativo=False)
                        .where(PrecoServico.id == atual.id)
                        .execute())
                    faixa['servico'] = servico_id
                    faixa['ativo'] = True
                    PrecoServico.create(**faixa)
                else:
                    (PrecoServico
                        .update(**faixa, ativo=True)
                        .where(PrecoServico.id == atual.id)
                        .execute())

            return servico

    @staticmethod
    def desativar(servico_id):
        """Soft delete do serviço."""
        servico = ServicoRepository.obter_por_id(servico_id)
        if servico:
            servico.ativo = False
            servico.save()
            return True
        return False

    @staticmethod
    def listar_vitrine():
        """Retorna os serviços com os preços atrelados prontos para o site."""
        from peewee import prefetch # ou já importe no topo do arquivo
        
        # 1. Busca os serviços ativos
        query_servicos = (
            Servico.select()
            .where(Servico.ativo == True)
            .order_by(Servico.nome.asc())
        )
        
        # 2. Busca os preços ativos
        query_precos = PrecoServico.select().where(PrecoServico.ativo == True)
        
        # 3. O prefetch junta o Servico com seus PrecoServico na propriedade .precos
        servicos = list(prefetch(query_servicos, query_precos))
        
        return servicos