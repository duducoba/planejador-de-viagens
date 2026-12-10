# Planejador de viagens

Organize despesas, acompanhe o orçamento e compare viagens. Os valores são informados manualmente em reais. [Abra o aplicativo](https://planejador-de-viagens-duducoba.streamlit.app/) ou execute o projeto no seu computador.

## Executar no Windows

Instale o Python 3.12 com o launcher `py`. No PowerShell, abra a pasta do projeto e rode:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Abra o endereço mostrado no terminal, normalmente `http://localhost:8501`. Use `Ctrl+C` para encerrar. Se o launcher `py` não estiver disponível e `python --version` indicar Python 3.12, use `python -m venv .venv` no primeiro comando.

## Usar o aplicativo

1. Cadastre destino, duração e orçamento. Para experimentar com dados prontos, use **Carregar demonstração fictícia** na barra lateral.
2. Consulte uma viagem pelo seletor ou busque pelo destino completo, sem distinção entre maiúsculas e minúsculas. Os números distinguem cadastros com o mesmo destino.
3. Adicione despesas escolhendo uma categoria da lista. Para fazer correções, abra **Editar ou remover viagem** ou **Editar ou remover despesa**. As exclusões exigem confirmação. Remover a viagem também remove suas despesas.
4. Veja o total, o saldo, a média por dia e os gráficos. A busca filtra o seletor, e a tabela de comparação continua mostrando todas as viagens.
5. Use **Baixar minhas viagens (JSON)** para guardar uma cópia. Uma importação válida ou o carregamento da demonstração substitui todos os cadastros da sessão. Um arquivo inválido preserva os cadastros existentes.

[Dados fictícios usados na demonstração](dados/demonstracao.json).

## Organização e classes

- `modelos.py` concentra os dados, as validações e os cálculos. As propriedades permitem leitura dos atributos, e os métodos validam alterações. As coleções são expostas como tuplas.
- `app.py` monta a interface com Streamlit e exibe os gráficos com Plotly. A tela recebe as entradas e chama as classes para obter os resultados.
- O planejador controla o arquivo JSON, e cada viagem e despesa sabe gravar e reconstruir os próprios dados com `para_dict()` e `de_dict()`.

```text
PlanejadorViagens
  viagens
  adicionar_viagem(), encontrar_viagens(), remover_viagem()
  comparar_viagens(), exportar_json(), importar_json()
        |
        | contém 0 ou mais
        v
Viagem
  destino, duracao, orcamento, despesas
  editar(), adicionar_despesa(), editar_despesa(), remover_despesa()
  custo_total(), saldo(), custo_medio_diario(), gastos_por_categoria()
  para_dict(), de_dict(), __str__()
        |
        | contém 0 ou mais
        v
Despesa
  descricao, categoria, valor
  para_dict(), de_dict(), __str__()
```

Essa relação é composição. Cada classe tem uma responsabilidade própria. A chamada `str(objeto)` usa o método `__str__()` de cada tipo para montar o rótulo do seletor.

## Testar

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe exemplo.py
```

A suíte cobre cálculos, categorias, validação, busca, edição, remoção, campos preservados após erros, sessão e importação/exportação JSON. O exemplo usa as classes sem abrir a interface.

## Limitações

Os preços são manuais, o aplicativo é por sessão e o JSON baixado é a cópia durável. A importação aceita arquivos UTF-8 de até 2 MB do formato do projeto. Categorias personalizadas de arquivos antigos são preservadas e agrupadas sem distinção de maiúsculas e minúsculas. Os valores são calculados com `float` e exibidos com duas casas decimais.
