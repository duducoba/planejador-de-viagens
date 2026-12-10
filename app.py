"""Interface Streamlit. As regras e os cálculos ficam em modelos.py."""

import streamlit as st
import plotly.graph_objects as go
from pathlib import Path

from modelos import CATEGORIAS, Despesa, PlanejadorViagens, Viagem


def carregar_dados(conteudo):
    """Troca a sessão somente depois de validar o arquivo completo."""
    try:
        novo = PlanejadorViagens.importar_json(conteudo)
    except ValueError as erro:
        st.session_state.aviso_dados = ("error", f"Não foi possível importar: {erro} Seus cadastros foram mantidos.")
    else:
        st.session_state.planejador = novo
        st.session_state.pop("viagem_preferida", None)
        st.session_state.pop("busca_destino", None)
        limpar_campos("viagem_selecionada_", "despesa_", "editar_viagem_")
        st.session_state.aviso_dados = ("success", "Dados carregados. A lista anterior foi substituída.")


def importar_arquivo():
    """Callback do botão: o envio do arquivo sozinho não altera os dados."""
    arquivo = st.session_state.get("arquivo_json")
    if arquivo is None:
        st.session_state.aviso_dados = ("error", "Selecione um arquivo JSON primeiro.")
    else:
        carregar_dados(arquivo.getvalue())


def carregar_demonstracao():
    """Carrega somente os exemplos fictícios distribuídos com o projeto."""
    caminho = Path(__file__).parent / "dados" / "demonstracao.json"
    carregar_dados(caminho.read_bytes())


def mostrar_exportacao(planejador):
    """Gera o download após processar os cadastros desta execução."""
    st.sidebar.download_button(
        "Baixar minhas viagens (JSON)",
        data=planejador.exportar_json().encode("utf-8"),
        file_name="minhas_viagens.json", mime="application/json", key="exportar_json",
    )


def reais(valor):
    """Formata um número para exibição, sem alterar os cálculos."""
    return "R$ " + f"{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def grafico_barras(rotulos, valores, titulo, eixo_x):
    """Prepara a apresentação de valores já calculados pelas classes."""
    figura = go.Figure(go.Bar(
        x=rotulos,
        y=valores,
        text=[reais(valor) for valor in valores],
        textposition="auto",
        hovertemplate="%{x}<br>%{text}<extra></extra>",
    ))
    figura.update_layout(
        title=titulo,
        xaxis_title=eixo_x,
        yaxis_title="Valor (R$)",
        separators=",.",
    )
    figura.update_xaxes(type="category", categoryorder="array", categoryarray=rotulos)
    figura.update_yaxes(rangemode="tozero", tickprefix="R$ ", tickformat=",.2f")
    return figura


def limpar_campos(*prefixos):
    """Limpa campos em callbacks, antes de os widgets serem desenhados."""
    for chave in list(st.session_state.keys()):
        if chave.startswith(prefixos):
            del st.session_state[chave]


def avisar(tipo, mensagem):
    st.session_state.aviso_formulario = (tipo, mensagem)


def salvar_viagem(prefixo, viagem=None):
    campos = [
        st.session_state[f"{prefixo}_{campo}"]
        for campo in ("destino", "duracao", "orcamento")
    ]
    planejador = st.session_state.planejador
    try:
        if viagem is None:
            planejador.adicionar_viagem(Viagem(*campos))
            st.session_state.viagem_preferida = len(planejador.viagens) - 1
            limpar_campos("viagem_selecionada_")
            limpar_campos(f"{prefixo}_")
        else:
            viagem.editar(*campos)
    except ValueError as erro:
        avisar("error", str(erro))
        return
    # A busca anterior pode ocultar o novo destino ou o destino editado.
    st.session_state.pop("busca_destino", None)
    avisar("success", "Viagem cadastrada!" if viagem is None else "Viagem atualizada!")


def formulario_viagem(prefixo, botao, viagem=None):
    with st.form(prefixo):
        st.text_input("Destino", value=viagem.destino if viagem else "", key=f"{prefixo}_destino")
        st.number_input("Duração (dias)", min_value=1,
                        value=viagem.duracao if viagem else 1, step=1, key=f"{prefixo}_duracao")
        st.number_input("Orçamento (R$)", min_value=0.0,
                        value=viagem.orcamento if viagem else 0.0, step=50.0,
                        format="%.2f", key=f"{prefixo}_orcamento")
        st.form_submit_button(botao, on_click=salvar_viagem, args=(prefixo, viagem))


def salvar_despesa(prefixo, viagem, indice):
    try:
        despesa = Despesa(*(st.session_state[f"{prefixo}_{campo}"]
                            for campo in ("descricao", "categoria", "valor")))
        if indice is None:
            viagem.adicionar_despesa(despesa)
            limpar_campos(f"{prefixo}_")
        else:
            viagem.editar_despesa(indice, despesa)
    except ValueError as erro:
        avisar("error", str(erro))
        return
    avisar("success", "Despesa adicionada!" if indice is None else "Despesa atualizada!")


def formulario_despesa(prefixo, viagem, indice=None):
    despesa = viagem.despesas[indice] if indice is not None else None
    categorias = CATEGORIAS
    if despesa and despesa.categoria not in categorias:
        # Permite manter a categoria original de um arquivo antigo.
        categorias += (despesa.categoria,)
    with st.form(prefixo):
        st.text_input("Descrição", value=despesa.descricao if despesa else "", key=f"{prefixo}_descricao")
        st.selectbox("Categoria", categorias, index=categorias.index(despesa.categoria) if despesa else None,
                     placeholder="Escolha uma categoria", key=f"{prefixo}_categoria")
        st.number_input("Valor total (R$)", min_value=0.0, value=despesa.valor if despesa else 0.0,
                        step=10.0, format="%.2f", key=f"{prefixo}_valor")
        botao = "Salvar despesa" if despesa else "Adicionar despesa"
        st.form_submit_button(botao, on_click=salvar_despesa, args=(prefixo, viagem, indice))


def remover_viagem(indice, confirmacao):
    if not st.session_state[confirmacao]:
        avisar("error", "Confirme a remoção da viagem.")
        return
    st.session_state.planejador.remover_viagem(indice)
    st.session_state.pop("viagem_preferida", None)
    limpar_campos("viagem_selecionada_", "despesa_", "editar_viagem_")
    avisar("success", "Viagem removida.")


def remover_despesa(viagem, indice, confirmacao):
    if not st.session_state[confirmacao]:
        avisar("error", "Confirme a remoção da despesa.")
        return
    viagem.remover_despesa(indice)
    limpar_campos("despesa_selecionada_", "despesa_preferida_", "despesa_editar_", "despesa_remover_")
    avisar("success", "Despesa removida.")


def confirmar_remocao(prefixo, texto, botao, acao, args):
    chave = f"{prefixo}_confirmar"
    with st.form(prefixo, enter_to_submit=False):
        st.checkbox(texto, key=chave)
        st.form_submit_button(botao, on_click=acao, args=(*args, chave))


def consultar_viagem(planejador):
    st.header("Consultar viagem")
    busca = st.text_input("Buscar pelo destino completo", key="busca_destino").strip()
    viagens = planejador.viagens
    encontradas = planejador.encontrar_viagens(busca) if busca else viagens
    opcoes = [i for i, viagem in enumerate(viagens) if viagem in encontradas]
    if not opcoes:
        st.info("Nenhuma viagem encontrada. Confira o destino ou limpe a busca.")
        return
    rotulos = {i: f"{i + 1}. {viagens[i]}" for i in opcoes}
    preferida = st.session_state.get("viagem_preferida")
    # Uma lista diferente precisa de outro widget para renovar o rótulo no navegador.
    indice = st.selectbox("Selecione uma viagem", opcoes,
                         format_func=rotulos.__getitem__,
                         index=opcoes.index(preferida) if preferida in opcoes else 0,
                         key=f"viagem_selecionada_{hash(tuple(rotulos.items()))}")
    st.session_state.viagem_preferida = indice
    viagem = viagens[indice]
    st.write(f"Duração: {viagem.duracao} dias | Orçamento: {reais(viagem.orcamento)}")
    with st.expander("Editar ou remover viagem"):
        formulario_viagem(f"editar_viagem_{indice}", "Salvar viagem", viagem)
        confirmar_remocao(f"editar_viagem_remover_{indice}", "Confirmo a remoção da viagem e das despesas",
                           "Remover viagem", remover_viagem, (indice,))

    st.subheader("Adicionar despesa")
    formulario_despesa(f"despesa_nova_{indice}", viagem)
    mostrar_resumo(viagem, indice)


def mostrar_resumo(viagem, indice):
    st.subheader("Resumo da viagem")
    total, saldo, media = st.columns(3)
    total.metric("Custo total", reais(viagem.custo_total()))
    saldo.metric("Saldo", reais(viagem.saldo()))
    media.metric("Custo médio diário", reais(viagem.custo_medio_diario()))
    if viagem.saldo() < 0:
        st.warning("Atenção: as despesas ultrapassaram o orçamento desta viagem.")

    st.subheader("Despesas cadastradas")
    despesas = viagem.despesas
    if despesas:
        st.table([
            {"Descrição": d.descricao, "Categoria": d.categoria, "Valor": reais(d.valor)}
            for d in despesas
        ])
        with st.expander("Editar ou remover despesa"):
            rotulos = [f"{i + 1}. {despesa}" for i, despesa in enumerate(despesas)]
            chave_preferida = f"despesa_preferida_{indice}"
            gasto = st.selectbox("Selecione uma despesa", range(len(despesas)),
                                 format_func=rotulos.__getitem__,
                                 index=st.session_state.get(chave_preferida, 0),
                                 key=f"despesa_selecionada_{indice}_{hash(tuple(rotulos))}")
            st.session_state[chave_preferida] = gasto
            formulario_despesa(f"despesa_editar_{indice}_{gasto}", viagem, gasto)
            confirmar_remocao(f"despesa_remover_{indice}_{gasto}", "Confirmo a remoção da despesa",
                               "Remover despesa", remover_despesa, (viagem, gasto))
    else:
        st.info("Esta viagem ainda não tem despesas.")

    st.subheader("Gastos por categoria")
    categorias = viagem.gastos_por_categoria()
    if categorias:
        st.plotly_chart(grafico_barras(
            list(categorias), list(categorias.values()), f"Gastos de {indice + 1}. {viagem}", "Categoria",
        ), key="grafico_categorias")
    else:
        st.info("Adicione despesas à viagem selecionada para ver o gráfico por categoria.")


def main():
    st.set_page_config(page_title="Planejador de viagens", page_icon="🧳")
    st.title("Planejador de viagens")
    st.caption("Informe seus valores em reais e acompanhe o orçamento da viagem.")
    st.info("Baixe suas viagens em JSON para guardá-las. Recarregar ou fechar a aba pode encerrar a sessão.")

    # Só cria o planejador na primeira execução desta sessão.
    # Nas demais interações, recupera o mesmo objeto e suas viagens.
    if "planejador" not in st.session_state:
        st.session_state.planejador = PlanejadorViagens()
    planejador = st.session_state.planejador

    with st.sidebar:
        st.header("Salvar e carregar")
        st.caption("Importar ou carregar a demonstração substitui todas as viagens da sessão. Baixe uma cópia antes, se quiser mantê-las.")
        st.file_uploader("Arquivo de viagens (.json, até 2 MB)", type=["json"], max_upload_size=2, key="arquivo_json")
        st.button("Importar e substituir viagens", key="importar_json", on_click=importar_arquivo)
        st.button("Carregar demonstração fictícia", key="carregar_demo", on_click=carregar_demonstracao)
        st.caption("A demonstração usa preços inventados, sem pesquisa de mercado.")
        if "aviso_dados" in st.session_state:
            tipo, mensagem = st.session_state.pop("aviso_dados")
            if tipo == "error":
                st.error(mensagem)
            else:
                st.success(mensagem)

    aviso = st.session_state.pop("aviso_formulario", None)
    if aviso:
        tipo, mensagem = aviso
        if tipo == "error":
            st.error(mensagem)
        else:
            st.success(mensagem)

    st.header("Cadastrar viagem")
    formulario_viagem("cadastro_viagem", "Cadastrar viagem")

    if not planejador.viagens:
        mostrar_exportacao(planejador)
        st.info("Cadastre uma viagem para começar a adicionar despesas.")
        return

    consultar_viagem(planejador)

    st.header("Comparação de viagens")
    st.caption("Ordenação pelo menor custo total. O número identifica o cadastro da viagem.")
    # A tabela e o gráfico usam a mesma comparação, calculada pelo planejador.
    comparacao = planejador.comparar_viagens()
    rotulos = [f"{resumo['numero']}. {resumo['destino']}" for resumo in comparacao]
    st.table([
        {
            "Viagem": rotulo,
            "Duração (dias)": resumo["duracao"],
            "Orçamento": reais(resumo["orcamento"]),
            "Custo total": reais(resumo["custo_total"]),
            "Saldo": reais(resumo["saldo"]),
            "Custo médio diário": reais(resumo["custo_medio_diario"]),
        }
        for rotulo, resumo in zip(rotulos, comparacao)
    ])
    st.plotly_chart(grafico_barras(
        rotulos, [resumo["custo_total"] for resumo in comparacao],
        "Custo total por viagem", "Viagem",
    ), key="grafico_viagens")
    mostrar_exportacao(planejador)


if __name__ == "__main__":
    main()
