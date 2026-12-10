"""Classes do planejador de viagens, independentes de qualquer interface."""

from math import isfinite
import json


CATEGORIAS = ("Transporte", "Hospedagem", "Alimentação", "Passeios", "Compras", "Outros")


def conferir_campos(item, campos, nome):
    """Verifica a estrutura de um registro JSON antes de reconstruí-lo."""
    if not isinstance(item, dict) or set(item) != campos:
        raise ValueError(f"{nome}: campos esperados: {', '.join(sorted(campos))}.")


def validar_texto(texto, nome):
    """Remove espaços das pontas e rejeita textos vazios."""
    if not isinstance(texto, str) or not texto.strip():
        raise ValueError(f"{nome} deve ser um texto não vazio.")
    return texto.strip()


def validar_valor(valor, nome):
    """Aceita números finitos e não negativos, expressos em reais."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"{nome} deve ser um número.")
    if not isfinite(valor) or valor < 0:
        raise ValueError(f"{nome} deve ser finito e maior ou igual a zero.")
    return float(valor)


class Despesa:
    """Um gasto com descrição, categoria e valor total em reais."""

    def __init__(self, descricao, categoria, valor):
        self._descricao = validar_texto(descricao, "Descrição")
        categoria = validar_texto(categoria, "Categoria")
        self._categoria = next(
            (nome for nome in CATEGORIAS if nome.casefold() == categoria.casefold()),
            categoria,
        )
        self._valor = validar_valor(valor, "Valor da despesa")

    @property
    def descricao(self):
        return self._descricao

    @property
    def categoria(self):
        return self._categoria

    @property
    def valor(self):
        return self._valor

    def __str__(self):
        return f"{self.descricao} ({self.categoria})"

    def para_dict(self):
        """Representa a despesa com os campos gravados no JSON."""
        return {"descricao": self.descricao, "categoria": self.categoria, "valor": self.valor}

    @classmethod
    def de_dict(cls, dados):
        """Reconstrói a despesa usando as mesmas validações do cadastro."""
        conferir_campos(dados, {"descricao", "categoria", "valor"}, "Despesa")
        return cls(**dados)


class Viagem:
    """Uma viagem e as despesas usadas para calcular seus custos."""

    def __init__(self, destino, duracao, orcamento):
        self.editar(destino, duracao, orcamento)
        self._despesas = []

    @property
    def destino(self):
        return self._destino

    @property
    def duracao(self):
        return self._duracao

    @property
    def orcamento(self):
        return self._orcamento

    @property
    def despesas(self):
        """Oferece uma sequência de leitura sem expor a lista interna."""
        return tuple(self._despesas)

    def __str__(self):
        return self.destino

    def editar(self, destino, duracao, orcamento):
        """Valida todos os campos antes de alterar o cadastro."""
        destino = validar_texto(destino, "Destino")
        if isinstance(duracao, bool) or not isinstance(duracao, int) or duracao <= 0:
            raise ValueError("Duração deve ser um número inteiro de dias maior que zero.")
        orcamento = validar_valor(orcamento, "Orçamento")
        self._destino, self._duracao, self._orcamento = destino, duracao, orcamento

    def _conferir_despesa(self, despesa, ignorar=None):
        if not isinstance(despesa, Despesa):
            raise TypeError("A despesa deve ser um objeto da classe Despesa.")
        total = sum(d.valor for i, d in enumerate(self._despesas) if i != ignorar)
        if not isfinite(total + despesa.valor):
            raise ValueError("O custo total da viagem excede o limite numérico.")

    def adicionar_despesa(self, despesa):
        """Inclui um objeto Despesa nesta viagem."""
        self._conferir_despesa(despesa)
        self._despesas.append(despesa)

    def editar_despesa(self, indice, despesa):
        """Substitui uma despesa por outra já validada."""
        if not 0 <= indice < len(self._despesas):
            raise IndexError("Despesa inexistente.")
        self._conferir_despesa(despesa, indice)
        self._despesas[indice] = despesa

    def remover_despesa(self, indice):
        """Remove a despesa correspondente à posição selecionada."""
        self._despesas.pop(indice)

    def para_dict(self):
        return {
            "destino": self.destino, "duracao": self.duracao,
            "orcamento": self.orcamento, "despesas": [d.para_dict() for d in self._despesas],
        }

    @classmethod
    def de_dict(cls, dados):
        conferir_campos(dados, {"destino", "duracao", "orcamento", "despesas"}, "Viagem")
        if not isinstance(dados["despesas"], list):
            raise ValueError("As despesas da viagem devem ser uma lista.")
        viagem = cls(dados["destino"], dados["duracao"], dados["orcamento"])
        viagem._despesas = [Despesa.de_dict(gasto) for gasto in dados["despesas"]]
        if not isfinite(viagem.custo_total()):
            raise ValueError("O custo total da viagem excede o limite numérico.")
        return viagem

    def custo_total(self):
        """Soma os valores de todas as despesas; sem despesas, retorna zero."""
        return sum(despesa.valor for despesa in self._despesas)

    def saldo(self):
        """Retorna o orçamento restante; negativo significa orçamento excedido."""
        return self.orcamento - self.custo_total()

    def custo_medio_diario(self):
        """Divide o custo total pelo número de dias da viagem."""
        return self.custo_total() / self.duracao

    def gastos_por_categoria(self):
        """Soma despesas da mesma categoria, inclusive categorias antigas."""
        totais = {}
        rotulos = {}
        for despesa in self._despesas:
            nome = rotulos.setdefault(despesa.categoria.casefold(), despesa.categoria)
            totais[nome] = totais.get(nome, 0) + despesa.valor
        return totais


class PlanejadorViagens:
    """Reúne viagens, busca destinos e compara os custos cadastrados."""

    def __init__(self):
        self._viagens = []

    @property
    def viagens(self):
        return tuple(self._viagens)

    def adicionar_viagem(self, viagem):
        """Inclui um objeto Viagem no planejador."""
        if not isinstance(viagem, Viagem):
            raise TypeError("A viagem deve ser um objeto da classe Viagem.")
        self._viagens.append(viagem)

    def remover_viagem(self, indice):
        """Remove o cadastro escolhido, incluindo suas despesas."""
        self._viagens.pop(indice)

    def exportar_json(self):
        """Exporta apenas dados de entrada; os resultados serão recalculados."""
        dados = {"versao": 1, "viagens": [viagem.para_dict() for viagem in self._viagens]}
        return json.dumps(dados, ensure_ascii=False, indent=2, allow_nan=False)

    @classmethod
    def importar_json(cls, conteudo):
        """Constrói um NOVO planejador. Um erro nunca altera o planejador atual.

        Aceita texto ou bytes UTF-8, até 2 MB, no formato exportado pelo app.
        Os construtores existentes validam os valores de cada objeto.
        """
        try:
            if isinstance(conteudo, bytes):
                if len(conteudo) > 2 * 1024 * 1024:
                    raise ValueError("O arquivo deve ter no máximo 2 MB.")
                conteudo = conteudo.decode("utf-8-sig")
            if not isinstance(conteudo, str):
                raise ValueError("Selecione um arquivo JSON em UTF-8.")
            if len(conteudo.encode("utf-8")) > 2 * 1024 * 1024:
                raise ValueError("O arquivo deve ter no máximo 2 MB.")
            dados = json.loads(conteudo)
            conferir_campos(dados, {"versao", "viagens"}, "Arquivo")
            if type(dados["versao"]) is not int or dados["versao"] != 1:
                raise ValueError("Versão do arquivo não suportada; use a versão 1.")
            if not isinstance(dados["viagens"], list):
                raise ValueError("O campo viagens deve ser uma lista.")
            novo = cls()
            for numero, item in enumerate(dados["viagens"], start=1):
                try:
                    novo.adicionar_viagem(Viagem.de_dict(item))
                except ValueError as erro:
                    raise ValueError(f"Viagem {numero}: {erro}") from erro
            return novo
        except (UnicodeError, json.JSONDecodeError, RecursionError, OverflowError) as erro:
            raise ValueError("Arquivo inválido: use JSON em UTF-8 com valores numéricos válidos.") from erro

    def encontrar_viagens(self, destino):
        """Busca o destino completo, ignorando maiúsculas e espaços nas pontas.

        Retorna uma lista: pode haver várias viagens para o mesmo destino.
        Se não houver correspondências, retorna uma lista vazia.
        """
        destino = validar_texto(destino, "Destino da busca")
        return [
            viagem for viagem in self._viagens
            if viagem.destino.casefold() == destino.casefold()
        ]

    def comparar_viagens(self):
        """Retorna resumos por custo total crescente, sem alterar o cadastro."""
        resumos = []
        for numero, viagem in enumerate(self._viagens, start=1):
            resumos.append({
                # Número do cadastro: não muda quando os resumos são ordenados.
                "numero": numero,
                "destino": viagem.destino,
                "duracao": viagem.duracao,
                "orcamento": viagem.orcamento,
                "custo_total": viagem.custo_total(),
                "saldo": viagem.saldo(),
                "custo_medio_diario": viagem.custo_medio_diario(),
            })
        return sorted(resumos, key=lambda resumo: resumo["custo_total"])
