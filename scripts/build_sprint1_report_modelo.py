"""Gera uma cópia do relatório da Sprint 1 no formato do modelo da disciplina."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

OUTPUT = ROOT / "docs" / "artigo" / "relatorio_final_formato_modelo.pdf"
FIGURES = ROOT / "results" / "figures"


def styles() -> dict[str, ParagraphStyle]:
    """Reproduz a tipografia, margens e hierarquia visual do modelo acadêmico."""

    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "ModelTitle",
            parent=base["Title"],
            fontName="Times-Bold",
            fontSize=16,
            leading=19,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "authors": ParagraphStyle(
            "ModelAuthors",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=10.5,
            leading=13,
            alignment=TA_CENTER,
            spaceAfter=2,
        ),
        "abstract_title": ParagraphStyle(
            "AbstractTitle",
            parent=base["Normal"],
            fontName="Times-Bold",
            fontSize=10,
            leading=12,
            alignment=TA_CENTER,
            spaceBefore=13,
            spaceAfter=4,
        ),
        "abstract": ParagraphStyle(
            "Abstract",
            parent=base["BodyText"],
            fontName="Times-Roman",
            fontSize=9.5,
            leading=11.5,
            alignment=TA_JUSTIFY,
            leftIndent=0.75 * cm,
            rightIndent=0.75 * cm,
            spaceAfter=3,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName="Times-Roman",
            fontSize=10.5,
            leading=13.2,
            alignment=TA_JUSTIFY,
            spaceAfter=5,
        ),
        "h1": ParagraphStyle(
            "HeadingOne",
            parent=base["Heading1"],
            fontName="Times-Bold",
            fontSize=15,
            leading=18,
            spaceBefore=14,
            spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "HeadingTwo",
            parent=base["Heading2"],
            fontName="Times-Bold",
            fontSize=12.5,
            leading=15,
            spaceBefore=10,
            spaceAfter=5,
        ),
        "caption": ParagraphStyle(
            "Caption",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=9,
            leading=11,
            alignment=TA_CENTER,
            spaceBefore=2,
            spaceAfter=9,
        ),
        "reserved": ParagraphStyle(
            "Reserved",
            parent=base["BodyText"],
            fontName="Times-Italic",
            fontSize=10.5,
            leading=13.2,
            alignment=TA_JUSTIFY,
            spaceAfter=5,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["BodyText"],
            fontName="Times-Roman",
            fontSize=10.5,
            leading=13.2,
            leftIndent=0.7 * cm,
            firstLineIndent=-0.45 * cm,
            spaceAfter=2,
        ),
        "table_header": ParagraphStyle(
            "ModelTableHeader",
            parent=base["BodyText"],
            fontName="Times-Bold",
            fontSize=9,
            leading=11,
            textColor=colors.white,
        ),
        "table_cell": ParagraphStyle(
            "ModelTableCell",
            parent=base["BodyText"],
            fontName="Times-Roman",
            fontSize=9,
            leading=11.2,
            alignment=TA_CENTER,
        ),
        "table_cell_left": ParagraphStyle(
            "ModelTableCellLeft",
            parent=base["BodyText"],
            fontName="Times-Roman",
            fontSize=9,
            leading=11.2,
        ),
        "table_cell_best": ParagraphStyle(
            "ModelTableCellBest",
            parent=base["BodyText"],
            fontName="Times-Bold",
            fontSize=9,
            leading=11.2,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#1b5e20"),
        ),
        "table_cell_best_left": ParagraphStyle(
            "ModelTableCellBestLeft",
            parent=base["BodyText"],
            fontName="Times-Bold",
            fontSize=9,
            leading=11.2,
            textColor=colors.HexColor("#1b5e20"),
        ),
    }


def p(text: str, s: dict[str, ParagraphStyle]) -> Paragraph:
    return Paragraph(text, s["body"])


def bullet(text: str, s: dict[str, ParagraphStyle]) -> Paragraph:
    return Paragraph(f"• {text}", s["bullet"])


def model_table(
    data: list[list[str]], column_widths: list[float], highlight_rows: set[int] | None = None,
) -> Table:
    """Tabela no mesmo espírito tipográfico do modelo (Times, cabeçalho escuro).

    Células de texto puro não quebram linha no reportlab e podem vazar para
    fora da coluna quando o conteúdo é longo, então cada célula vira um
    Paragraph para garantir a quebra automática dentro da largura da coluna.

    highlight_rows: índices (1 = primeira linha de dados, logo após o
    cabeçalho) a destacar em negrito verde com fundo diferenciado - pedido
    explícito da professora, para que o melhor resultado de cada tabela não
    dependa só do texto corrido ao lado para ser percebido.
    """

    s = styles()
    highlight_rows = highlight_rows or set()
    wrapped = [[Paragraph(str(cell), s["table_header"]) for cell in data[0]]]
    for row_index, row in enumerate(data[1:], start=1):
        is_best = row_index in highlight_rows
        left_style = s["table_cell_best_left"] if is_best else s["table_cell_left"]
        cell_style = s["table_cell_best"] if is_best else s["table_cell"]
        wrapped.append(
            [
                Paragraph(str(cell), left_style if column == 0 else cell_style)
                for column, cell in enumerate(row)
            ]
        )
    table = Table(wrapped, colWidths=column_widths, repeatRows=1, hAlign="CENTER")
    style_commands = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2b2b2b")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#999999")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f2f2")]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for row_index in highlight_rows:
        style_commands.append(
            ("BACKGROUND", (0, row_index), (-1, row_index), colors.HexColor("#d9ead3"))
        )
    table.setStyle(TableStyle(style_commands))
    return table


def figure(filename: str, caption: str) -> KeepTogether:
    """Insere figura da EDA com legenda no padrão simples do modelo."""

    image_path = FIGURES / filename
    if not image_path.exists():
        raise FileNotFoundError(
            f"Figura não encontrada: {image_path}. Execute 'python scripts/run_eda.py'."
        )
    # A segunda instância recebe as dimensões no construtor: assim a largura
    # nativa do PNG não substitui a largura definida para a coluna do artigo.
    source_image = Image(str(image_path))
    width = 14.3 * cm
    ratio = source_image.imageHeight / source_image.imageWidth
    image = Image(str(image_path), width=width, height=width * ratio)
    s = styles()
    return KeepTogether([image, Paragraph(caption, s["caption"])])


def page_number(canvas, document) -> None:
    """Coloca apenas a numeração central inferior, como no PDF modelo."""

    canvas.saveState()
    canvas.setFont("Times-Roman", 10)
    canvas.drawCentredString(A4[0] / 2, 1.0 * cm, str(document.page))
    canvas.restoreState()


def build_report() -> Path:
    s = styles()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=2.65 * cm,
        rightMargin=2.65 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.65 * cm,
        title="Predição da gravidade de acidentes em rodovias federais",
        author="Daniel Felix; Davi Klein; Josué Castro; Maximus Ulisses Magalhães",
    )
    story = []

    # Topo da primeira página no mesmo estilo: título, subtítulo e autores sem capa.
    story.extend(
        [
            Paragraph(
                "Predição da gravidade de acidentes em rodovias federais<br/>"
                "<font name='Times-Roman' size='11'>Sprint 4 - Comitês Homogêneos e Heterogêneos</font>",
                s["title"],
            ),
            Paragraph("Daniel Felix &nbsp;&nbsp;&nbsp; Davi Klein", s["authors"]),
            Paragraph("Josué Castro &nbsp;&nbsp;&nbsp; Maximus Ulisses Magalhães", s["authors"]),
            Paragraph("Abstract", s["abstract_title"]),
            Paragraph(
                "Este trabalho apresenta uma análise experimental sobre a classificação da gravidade de "
                "acidentes em rodovias federais brasileiras, usando a base DataTran 2026 da Polícia Rodoviária "
                "Federal (PRF). O objetivo do projeto é classificar cada acidente em uma das três categorias "
                "publicadas pela PRF (sem vítimas, com vítimas feridas, com vítimas fatais), expondo também a "
                "probabilidade de cada classe (predict_proba), utilizando somente informações disponíveis no "
                "momento da ocorrência. São apresentadas a análise exploratória da base, uma baseline de "
                "regressão logística, quatro algoritmos individuais (Regressão Logística, Árvore de Decisão, "
                "k-NN e Rede Neural), dois comitês homogêneos (Random Forest e Gradient Boosting), um comitê "
                "heterogêneo (votação soft entre os quatro algoritmos individuais) e um comitê de stacking "
                "(meta-modelo sobre as probabilidades dos quatro algoritmos-base), todos avaliados e comparados "
                "entre si com as mesmas métricas (acurácia, acurácia balanceada, F1 macro, matriz de confusão). "
                "Random Forest obteve o melhor desempenho entre as dez configurações testadas.",
                s["abstract"],
            ),
            Paragraph(
                "<b>Palavras-chave:</b> aprendizado de máquina; análise de dados; classificação; probabilidade "
                "de classe; acidentes rodoviários; PRF.",
                s["abstract"],
            ),
            Paragraph("1 &nbsp;&nbsp; Introdução", s["h1"]),
            p(
                "O aprendizado de máquina tem sido utilizado para identificar padrões em dados de trânsito e "
                "apoiar decisões de segurança viária. Neste trabalho, investigamos o problema de classificar "
                "acidentes em rodovias federais brasileiras a partir de circunstâncias conhecidas no momento da "
                "ocorrência (dia da semana, horário, tipo de acidente, condições da via e do clima), usando a "
                "base DataTran 2026 da Polícia Rodoviária Federal (PRF). O objetivo principal é prever a classe "
                "de gravidade publicada pela PRF (sem vítimas, com vítimas feridas, com vítimas fatais, Seção "
                "3.1) e, além da classe prevista, expor a probabilidade de cada uma das três classes "
                "(predict_proba) para cada acidente.",
                s,
            ),
            p(
                "O estudo está organizado em etapas. Primeiro, uma análise exploratória identifica a estrutura, "
                "a distribuição e as relações entre os atributos da base (Seção 4.1). Em seguida, quatro "
                "algoritmos individuais são avaliados e comparados (Seção 4.2). Depois, comitês homogêneos - "
                "formados por múltiplos modelos da mesma família - são analisados (Seção 4.3), seguidos por um "
                "comitê heterogêneo, que combina os quatro algoritmos individuais por votação (Seção 4.4), e por "
                "um comitê de stacking, que combina os mesmos quatro algoritmos por um meta-modelo aprendido "
                "(Seção 4.4.1). Por fim, todas as dez configurações são comparadas entre si (Seção 4.5).",
                s,
            ),
            p("As principais perguntas que orientam o estudo são:", s),
            bullet("Quais são as principais características da base de dados?", s),
            bullet("Quais algoritmos individuais apresentam melhor desempenho?", s),
            bullet("A utilização de comitês homogêneos melhora o desempenho em relação aos modelos individuais?", s),
            bullet(
                "A utilização de comitês heterogêneos (votação ou stacking) apresenta vantagens em relação aos "
                "algoritmos individuais e aos comitês homogêneos?",
                s,
            ),
            bullet("Quais estratégias apresentam o melhor equilíbrio entre desempenho e complexidade?", s),
            Paragraph("2 &nbsp;&nbsp; Background e Trabalhos Relacionados", s["h1"]),
            p(
                "Esta seção apresenta os conceitos fundamentais utilizados no trabalho (Seções 2.1 a 2.6) e os "
                "principais estudos relacionados ao problema investigado (Seção 2.7).",
                s,
            ),
            Paragraph("2.1 &nbsp;&nbsp; Aprendizado de Máquina", s["h2"]),
            p(
                "Aprendizado de máquina supervisionado consiste em ajustar um modelo a partir de exemplos "
                "rotulados (pares atributo-alvo) para prever o alvo em exemplos novos. A qualidade de um modelo "
                "é medida pela sua capacidade de generalizar para dados não vistos, não apenas de ajustar o "
                "conjunto de treino (overfitting); por isso os dados são divididos em treino e teste (Seção "
                "3.3), e os hiperparâmetros são escolhidos por validação cruzada apenas no conjunto de treino, "
                "nunca olhando o teste antes da avaliação final.",
                s,
            ),
            Paragraph("2.2 &nbsp;&nbsp; Classificação", s["h2"]),
            p(
                "O problema deste trabalho é de classificação multiclasse: o alvo é a categoria de gravidade "
                "publicada pela PRF (classificacao_acidente, Seção 3.1), uma de três classes - sem vítimas, com "
                "vítimas feridas, com vítimas fatais -, não um valor numérico. Em classificação, o modelo é "
                "avaliado por acertos e erros de categoria (acurácia, precisão, recall, F1, Seção 3.7), em vez "
                "de pela distância numérica entre previsão e valor real (MAE, RMSE, R², métricas típicas de "
                "regressão). Além da classe prevista, cada modelo deste trabalho também expõe a probabilidade "
                "estimada de cada uma das três classes (predict_proba) para cada acidente - uma informação mais "
                "rica do que só o rótulo vencedor, pois permite calibrar o quão confiante o modelo está em cada "
                "previsão.",
                s,
            ),
            Paragraph("2.3 &nbsp;&nbsp; Algoritmos de Aprendizado de Máquina", s["h2"]),
            p(
                "Os quatro algoritmos individuais avaliados neste trabalho (Seção 3.4) representam famílias "
                "distintas de modelos. A <b>Regressão Logística</b> modela a probabilidade de cada classe por "
                "uma função logística (softmax, no caso multiclasse) de uma combinação linear dos atributos, "
                "sendo simples, interpretável e já naturalmente apta a expor predict_proba, mas incapaz de "
                "capturar relações não lineares entre atributos. A <b>Árvore de Decisão</b> particiona o espaço "
                "de atributos recursivamente em regiões, prevendo a classe majoritária (e a proporção de cada "
                "classe) nos exemplos de treino que caem em cada folha; captura não linearidades e interações, "
                "mas um único estimador tende a ter alta variância. O <b>k-NN</b> (k vizinhos mais próximos) "
                "prevê a classe de um exemplo novo pelo voto majoritário (ou pela proporção de classes) entre "
                "os k exemplos de treino mais próximos no espaço de atributos, sem ajustar parâmetros "
                "explícitos; usamos sempre k ímpar para nunca empatar a votação entre as três classes. Seu "
                "desempenho degrada em espaços de alta dimensionalidade (Seção 4.2), como o gerado pelo one-hot "
                "encoding deste projeto. A <b>Rede Neural</b> (MLP, perceptron multicamadas) combina camadas de "
                "neurônios com funções de ativação não lineares, terminando em uma camada softmax que produz "
                "diretamente a probabilidade de cada classe; pode aproximar relações mais complexas que a "
                "Regressão Logística, ao custo de mais hiperparâmetros e menor interpretabilidade.",
                s,
            ),
            Paragraph("2.4 &nbsp;&nbsp; Aprendizado por Comitês", s["h2"]),
            p(
                "Comitês (<i>ensemble learning</i>) combinam as previsões de múltiplos modelos para obter um "
                "desempenho melhor ou mais estável do que qualquer um deles isoladamente. A motivação central é "
                "reduzir a variância (e, em alguns métodos, também o viés) de um único estimador, aproveitando "
                "que erros de modelos diferentes tendem a não ser idênticos: quando os erros não são "
                "perfeitamente correlacionados, combinar as previsões cancela parte do ruído individual. Dois "
                "arranjos são explorados neste trabalho: comitês homogêneos, em que todos os modelos vêm da "
                "mesma família (Seção 2.5), e comitês heterogêneos, em que os modelos combinados são de famílias "
                "diferentes (Seção 2.6).",
                s,
            ),
            Paragraph("2.5 &nbsp;&nbsp; Comitês Homogêneos", s["h2"]),
            p(
                "Comitês homogêneos combinam modelos da mesma família ou algoritmo-base. Dois métodos são "
                "usados neste trabalho (Seção 3.5), ambos baseados em Árvore de Decisão: <b>Random Forest</b> "
                "treina muitas árvores independentes, cada uma em uma amostra bootstrap do treino e "
                "considerando apenas um subconjunto aleatório de atributos em cada divisão (<i>bagging</i>), o "
                "que decorrelaciona os erros das árvores; a classe final é dada por votação entre todas elas "
                "(ou pela média das probabilidades, para predict_proba). <b>Gradient Boosting</b> treina as "
                "árvores em sequência (<i>boosting</i>): cada nova árvore é ajustada ao erro residual da "
                "combinação das árvores anteriores, e a probabilidade final de cada classe vem da soma das "
                "árvores ponderada pela taxa de aprendizado, passada por uma função softmax. Bagging reduz "
                "principalmente a variância de um estimador instável; boosting reduz tanto o viés quanto a "
                "variância, ao custo de um treinamento sequencial, que não pode ser paralelizado entre as "
                "árvores.",
                s,
            ),
            Paragraph("2.6 &nbsp;&nbsp; Comitês Heterogêneos", s["h2"]),
            p(
                "Comitês heterogêneos combinam algoritmos de famílias diferentes, apostando que erros "
                "sistemáticos de um tipo de modelo (por exemplo, a incapacidade da Regressão Logística de "
                "capturar não linearidades) sejam parcialmente compensados por outro tipo de modelo (por "
                "exemplo, a Árvore de Decisão ou a Rede Neural). Este trabalho testa dois arranjos heterogêneos "
                "com os mesmos quatro algoritmos individuais da Seção 2.3 (Seção 3.6). O primeiro é votação "
                "soft (<i>VotingClassifier</i>), que combina a probabilidade de cada classe prevista por cada "
                "algoritmo - média simples ou ponderada - em vez de só a classe vencedora de cada um; os pesos "
                "usados aqui vêm de uma regra simples e fixa (proporcional ao F1 macro de cada algoritmo, Seção "
                "3.6), não de um ajuste automático. O segundo é <i>stacking</i> (<i>StackingClassifier</i>): em "
                "vez de combinar as probabilidades por uma regra fixa, um meta-modelo (aqui, uma regressão "
                "logística) é treinado sobre as probabilidades previstas pelos quatro algoritmos-base em "
                "validação cruzada interna, aprendendo a partir dos dados como combiná-las - potencialmente mais "
                "poderoso que a votação por pesos fixos, mas também mais sujeito a sobreajuste, por ter mais "
                "parâmetros a aprender (Seção 3.6.1).",
                s,
            ),
        ]
    )

    story.extend(
        [
            Paragraph("2.7 &nbsp;&nbsp; Trabalhos Relacionados", s["h2"]),
            p(
                "<b>Scholz e Pinheiro (2023)</b> investigaram a influência de atributos do ambiente e do veículo "
                "na gravidade de acidentes em rodovias federais brasileiras, com dados da PRF de 2017 a 2022 "
                "(862.465 registros após limpeza). O trabalho busca prever se um acidente é grave ou leve, a "
                "partir do estado físico da vítima; a unidade de análise é a pessoa envolvida, não o acidente, e "
                "o alvo é binário. As variáveis foram "
                "testadas em três cenários incrementais: atributos gerais (dia da semana, horário, idade, sexo), "
                "de ambiente (condição meteorológica, tipo de pista, região) e de veículo (tipo, marca, ano de "
                "fabricação, preço obtido via tabela FIPE). Cinco algoritmos foram comparados (Árvore de Decisão, "
                "Random Forest, Naive Bayes, MLP e kNN); o cenário com atributos de veículo teve o melhor "
                "desempenho, com o Naive Bayes alcançando o maior F1-score (61%), superando o Random Forest "
                "mesmo este tendo acurácia nominal maior (86%) - os autores alertam que a acurácia isolada "
                "engana dado o desbalanceamento das classes (85,68% leve, 14,31% grave), ressalva semelhante à "
                "que motivou este relatório a usar F1 macro (e não só acurácia) como métrica de seleção, dado o "
                "desbalanceamento das nossas três classes (Seção 3.7). A semelhança com este projeto está na "
                "fonte dos dados (PRF); a diferença principal é a unidade de análise (pessoa, não acidente) e o "
                "número de classes (binário no trabalho deles, três categorias aqui); também aparece no "
                "tratamento de causa_acidente: Scholz e Pinheiro a excluem por vazamento, enquanto aqui ela "
                "entra como atributo via TargetEncoder (Seção 3.2) - um ponto que merece revisão, já que a causa "
                "também só é apurada pela PRF depois do acidente.",
                s,
            ),
            p(
                "<b>Mafort e Kappel (2025)</b> publicaram recentemente um modelo de gravidade de acidentes nas "
                "rodovias federais do Rio de Janeiro, usando dados da PRF de 2020 a 2023. Depois de filtrar só "
                "o estado e remover registros incompletos, a base deles ficou com 18.104 linhas. O alvo também "
                "vem originalmente das colunas de desfecho (ilesos, feridos_leves, feridos_graves, mortos), mas "
                "colapsado em duas categorias - grave ou não-grave -, diferente das três categorias publicadas "
                "pela PRF que usamos diretamente aqui (Seção 3.1). Entre as variáveis usadas estão tipo de "
                "acidente, fase do dia, clima, localização (latitude e longitude resumidas por PCA) e uma taxa "
                "de acidentes por quilômetro de rodovia, criada pelos próprios autores para capturar trechos "
                "mais perigosos. Testaram sete algoritmos (Regressão Logística, Naive Bayes, kNN, Árvore de "
                "Decisão, Random Forest, SVM e MLP) com busca bayesiana de hiperparâmetros; a Regressão "
                "Logística venceu, com 73,85% de acurácia e AUC-ROC de 69,77%. Rodaram ainda o LIME para "
                "explicar as previsões e chegaram a uma conclusão parecida com a da Seção 4.1.5: tipo de "
                "acidente, fase do dia e clima pesam mais do que as variáveis numéricas isoladas. As principais "
                "diferenças em relação ao que fizemos aqui são o número de classes (binário contra as três "
                "categorias deste projeto), o recorte estadual e o período mais curto (2020-2023, contra o "
                "nacional de 2026 deste projeto).",
                s,
            ),
        ]
    )

    story.extend(
        [
            Paragraph("3 &nbsp;&nbsp; Protocolo Experimental", s["h1"]),
            p(
                "Esta seção descreve o protocolo experimental adotado até aqui, permitindo que a análise "
                "exploratória e os experimentos sejam reproduzidos pela equipe.",
                s,
            ),
            Paragraph("3.1 &nbsp;&nbsp; Base de Dados", s["h2"]),
            p(
                "A base utilizada é a DataTran 2026, disponibilizada pela Polícia Rodoviária Federal (PRF) em seu portal "
                "de dados abertos. Ela registra acidentes ocorridos em rodovias federais brasileiras.",
                s,
            ),
            p(
                "O recorte contém 33.694 instâncias e 30 atributos, referentes ao período de 1º de janeiro a 31 de julho "
                "de 2026. A tarefa é de classificação multiclasse: a variável-alvo é classificacao_acidente, "
                "publicada pela PRF em três categorias (sem vítimas, com vítimas feridas, com vítimas fatais, "
                "Seção 3.1.1 trata o único registro sem esse rótulo publicado).",
                s,
            ),
            bullet("Formato: CSV com separador ponto e vírgula e codificação cp1252.", s),
            bullet(
                "Alvo: classificacao_acidente, 3 classes desbalanceadas - com vítimas feridas 77,26% (26.032), "
                "sem vítimas 15,42% (5.195), com vítimas fatais 7,32% (2.467).",
                s,
            ),
            bullet(
                "Atributos categóricos, numéricos, temporais e geográficos, além de identificador, colunas de "
                "desfecho (usadas só como contingência para o único rótulo ausente) e colunas administrativas "
                "não usadas na modelagem (Tabela 1).",
                s,
            ),
            bullet(
                "Atributos numéricos relevantes: quilômetro, número de veículos e número de pessoas (3 atributos, "
                "além da hora derivada do horário).",
                s,
            ),
            bullet(
                "A classificação publicada (classificacao_acidente) é o próprio alvo e tem 1 registro sem "
                "valor; esse único rótulo ausente é derivado dos desfechos como contingência (Seção 3.1.1), "
                "então todos os 33.694 registros têm classe definida.",
                s,
            ),
            bullet(
                "Ausências adicionais, em colunas administrativas não usadas na modelagem: regional (3.105), "
                "delegacia (3.111) e uop (3.119); não foram encontradas linhas duplicadas.",
                s,
            ),
            p(
                "As colunas de desfecho mortos, feridos, feridos_leves, feridos_graves, ilesos e ignorados não entram "
                "como atributos dos modelos; elas só são usadas como contingência para o único rótulo ausente "
                "(Seção 3.1.1). Essa separação evita vazamento de dados, pois essas informações só se tornam "
                "conhecidas após a ocorrência.",
                s,
            ),
            Paragraph("3.1.1 &nbsp;&nbsp; Tratamento do rótulo ausente", s["h2"]),
            p(
                "A classificação publicada (classificacao_acidente) é usada diretamente como alvo para 33.693 "
                "dos 33.694 registros. O único registro sem rótulo publicado tem a classe derivada dos "
                "desfechos, por precedência: mortos &gt; 0 define \"com vítimas fatais\"; senão, feridos &gt; 0 "
                "define \"com vítimas feridas\"; senão, \"sem vítimas\". Essa regra de contingência nunca "
                "sobrescreve um rótulo já publicado, e afeta apenas essa única linha da base atual.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Tipo de atributo", "Qtd.", "Exemplos"],
                            ["Categóricos (entrada do modelo)", "9", "dia_semana, causa_acidente, tipo_acidente, "
                             "fase_dia, condicao_metereologica, tipo_pista, tracado_via, uso_solo, br"],
                            ["Numéricos (entrada do modelo)", "3", "km, veiculos, pessoas (mais a hora, derivada do horario)"],
                            ["Temporais", "2", "data_inversa, horario"],
                            ["Geográficos", "4", "uf, municipio, latitude, longitude"],
                            ["Identificador", "1", "id"],
                            ["Alvo (classificação publicada)", "1", "classificacao_acidente (3 categorias da "
                             "PRF; ver 3.1.1 para o único rótulo ausente)"],
                            ["Desfecho (só para o rótulo ausente)", "6", "mortos, feridos, feridos_leves, feridos_graves, ilesos, ignorados"],
                            ["Administrativos (não utilizados)", "4", "sentido_via, regional, delegacia, uop"],
                        ],
                        [4.2 * cm, 1.2 * cm, 8.9 * cm],
                    ),
                    Paragraph("Tabela 1. Tipos de atributos da base bruta (30 colunas no total).", s["caption"]),
                ]
            ),
        ]
    )
    story.extend(
        [
            Paragraph("3.2 &nbsp;&nbsp; Pré-processamento", s["h2"]),
            p(
                "O pré-processamento ocorre em duas etapas, cada uma com uma responsabilidade clara.",
                s,
            ),
            bullet(
                "<b>1. Normalização (fora do pipeline, uma única vez, antes de qualquer ajuste de modelo):</b> "
                "horario é convertido em hora inteira (0 a 23); km, veiculos e pessoas têm a vírgula decimal "
                "convertida para ponto; e a coluna tracado_via é decomposta em 12 colunas binárias, uma por "
                "característica física da via (Seção 3.1).",
                s,
            ),
            bullet(
                "<b>2. Pipeline do scikit-learn (ColumnTransformer, ajustado só na partição de treino):</b> cada "
                "grupo de colunas recebe um tratamento diferente, em paralelo, antes de chegar ao classificador - "
                "evitando que qualquer estatística do teste (moda, mediana, categorias ou médias do alvo) "
                "influencie o ajuste.",
                s,
            ),
            p(
                "Ao final, exatamente <b>24 colunas</b> chegam ao classificador. A Tabela 2 lista cada uma delas "
                "pelo nome usado no código, agrupada pelo tratamento que recebe; as demais colunas da base bruta "
                "(Tabela 1) são descartadas e nunca chegam ao modelo.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Grupo (nº de colunas)", "Colunas", "Tratamento"],
                            ["Categóricas de baixa cardinalidade (6)",
                             "dia_semana, tipo_acidente, fase_dia, condicao_metereologica, tipo_pista, uso_solo",
                             "Imputação pela moda + codificação one-hot (uma coluna binária por categoria vista "
                             "no treino)."],
                            ["Categóricas de alta cardinalidade (2)",
                             "causa_acidente (69 categorias), br (110 categorias)",
                             "Imputação pela moda + TargetEncoder (média do alvo por categoria, calculada só no "
                             "treino)."],
                            ["Numéricas originais (4)",
                             "hora, km, veiculos, pessoas",
                             "Imputação pela mediana + padronização (z-score: média 0 e desvio padrão 1)."],
                            ["Binárias derivadas do traçado da via (12)",
                             "tracado_reta, tracado_curva, tracado_aclive, tracado_declive, tracado_intersecao, "
                             "tracado_retorno_regulamentado, tracado_rotatoria, tracado_em_obras, "
                             "tracado_viaduto, tracado_ponte, tracado_desvio_temporario, tracado_tunel",
                             "Mesmo tratamento das numéricas (mediana + padronização); já valem 0 ou 1."],
                            ["Descartadas (não entram no modelo)",
                             "id, data_inversa, horario (já convertido em hora), tracado_via (já decomposta), "
                             "uf, municipio, latitude, longitude, sentido_via, regional, delegacia, uop, mortos, "
                             "feridos, feridos_leves, feridos_graves, ilesos, ignorados",
                             "ColumnTransformer com remainder=\"drop\": nunca chegam ao classificador."],
                        ],
                        [3.6 * cm, 6.6 * cm, 4.1 * cm],
                    ),
                    Paragraph(
                        "Tabela 2. Lista completa das 24 colunas que entram no classificador, agrupadas pelo "
                        "tratamento recebido no Pipeline do scikit-learn (mais as colunas descartadas).",
                        s["caption"],
                    ),
                ]
            ),
            p(
                "A coluna tracado_via chega como combinações livres separadas por ponto e vírgula (por exemplo, "
                "\"Aclive;Reta\"), com 432 valores distintos nas 33.694 linhas e 200 deles aparecendo uma única "
                "vez; \"Aclive;Reta\" e \"Reta;Aclive\" seriam tratadas como categorias diferentes em one-hot "
                "apesar de descreverem o mesmo trecho. Por isso, cada uma das 12 características identificadas "
                "(reta, curva, aclive, declive, interseção de vias, retorno regulamentado, rotatória, obras, "
                "viaduto, ponte, desvio temporário, túnel) vira uma coluna binária própria. causa_acidente (69 "
                "categorias) e br (110 categorias) têm o mesmo problema de cardinalidade; em vez de one-hot, "
                "cada categoria é substituída pela taxa média do alvo dentro dela (TargetEncoder, de "
                "Micci-Barreca, 2001), calculada apenas no treino - a mesma técnica usada por Scholz e Pinheiro "
                "(2023) para marca, tipo de veículo e região (Seção 2.7).",
                s,
            ),
            p(
                "Manter causa_acidente como atributo é uma escolha que precisa ser revisitada: tanto Scholz e "
                "Pinheiro (2023) quanto Mafort e Kappel (2025) a excluem, já que a causa só é apurada pela PRF "
                "depois da ocorrência, o que a aproxima das colunas de desfecho em termos de disponibilidade "
                "temporal (Seção 2.7). Por ora optamos por mantê-la, dado o ganho de sinal observado na EDA "
                "(Seção 4.1.5), mas um teste comparativo com e sem essa coluna deve entrar nas próximas sprints.",
                s,
            ),
            p(
                "Como as três classes são desbalanceadas (77,26% / 15,42% / 7,32%, Seção 3.1), todo classificador "
                "que aceita o parâmetro usa class_weight=\"balanced\" (dá mais peso de erro às classes "
                "minoritárias durante o treino), e a escolha de hiperparâmetros por validação cruzada otimiza o "
                "F1 macro, não a acurácia simples - que premiaria modelos que só acertam a classe majoritária "
                "(Seção 3.7).",
                s,
            ),
            p(
                "A pedido explícito da professora, dado esse desbalanceamento, testamos também duas técnicas "
                "alternativas de balanceamento na mesma Regressão Logística e divisão treino/teste da baseline: "
                "sobreamostragem sintética da classe minoritária (SMOTE, de Chawla et al., 2002) e SMOTE "
                "combinado à limpeza de vizinhos ambíguos (SMOTEENN). As três estratégias foram comparadas por "
                "validação cruzada de 3 folds no treino (mesmo critério das demais escolhas deste projeto, "
                "Seção 3.4) e pelo desempenho final no teste (script "
                "scripts/run_balanceamento_classes.py, função evaluate_class_balancing_strategies em "
                "src/modeling.py).",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Estratégia", "F1 macro (validação cruzada, treino)", "F1 macro (teste)"],
                            ["class_weight=\"balanced\"", "0,4758 ± 0,0027", "0,4802"],
                            ["SMOTE", "0,4763 ± 0,0012", "0,4800"],
                            ["SMOTEENN", "0,3645 ± 0,0026", "0,3738"],
                        ],
                        [4.5 * cm, 5.3 * cm, 4.5 * cm],
                    ),
                    Paragraph(
                        "Comparação de estratégias de balanceamento de classes (Regressão Logística, mesma "
                        "divisão treino/teste da baseline).",
                        s["caption"],
                    ),
                ]
            ),
            p(
                "class_weight=\"balanced\" e SMOTE ficam praticamente empatados, tanto na validação cruzada "
                "(0,476 nos dois) quanto no teste (0,480 nos dois): dar mais peso de erro às classes "
                "minoritárias durante o treino tem, nesta base, o mesmo efeito prático de gerar exemplos "
                "sintéticos adicionais dessas classes. SMOTEENN piora bastante (F1 macro de 0,365 na validação "
                "cruzada e 0,374 no teste) - a etapa de limpeza de vizinhos ambíguos remove também exemplos da "
                "classe majoritária (Com Vítimas Feridas), derrubando a precisão geral sem ganho real para as "
                "classes minoritárias (a acurácia cai para 40%, Tabela acima). Por isso mantivemos "
                "class_weight=\"balanced\" como estratégia padrão deste projeto (Seções 3.4 a 3.6): desempenho "
                "equivalente ao SMOTE, porém mais simples (não precisa gerar dados sintéticos nem reajustar o "
                "pipeline de reamostragem a cada modelo).",
                s,
            ),
            p(
                "Também testamos uma alternativa aos dados sintéticos: em vez de gerar exemplos artificiais, "
                "somamos ao treino acidentes reais \"Com Vítimas Fatais\" de outros anos da mesma base PRF "
                "(2024 e 2025, mesmo esquema de colunas), mantendo o conjunto de teste de 2026 sempre o mesmo "
                "(scripts/run_balanceamento_dados_reais.py). Uma primeira versão desse experimento "
                "(evaluate_real_data_augmentation) reajustava todo o pré-processador - incluindo o "
                "TargetEncoder de causa_acidente e br - já com os dados extras misturados ao treino; o F1 "
                "macro piorava a cada aumento (0,4802 → 0,4791 → 0,4779). Isso não era um efeito do "
                "class_weight=\"balanced\" (por construção, ele sempre mantém o peso total das três classes "
                "igual entre si, não importa quantos exemplos cada uma tenha - conferido diretamente nos "
                "pesos calculados pelo scikit-learn antes e depois do aumento), e sim um viés de seleção no "
                "TargetEncoder: ao somar só os acidentes fatais de 2025 para uma causa - sem os acidentes não "
                "fatais dessa mesma causa naquele ano -, a média de gravidade calculada para ela ficava "
                "artificialmente distorcida (ex.: a causa \"Ausência de reação do condutor\" tinha valor médio "
                "de 1,08 no treino original e caiu para 0,91 ao somar apenas os 779 casos fatais dessa causa "
                "em 2025).",
                s,
            ),
            p(
                "Corrigimos isso em uma segunda versão (evaluate_real_data_augmentation_unbiased): o "
                "TargetEncoder é ajustado só nos dados originais de 2026, e os exemplos extras de 2024/2025 só "
                "entram já transformados por essa régua fixa, sem influenciar a estatística. A Tabela abaixo "
                "reporta essa versão corrigida, que é a usada para a conclusão deste relatório.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Variação", "Tamanho do treino", "Acurácia (teste)", "F1 macro (teste)"],
                            ["Sem aumento (baseline)", "26.955", "0,5792", "0,4802"],
                            ["+ Fatais reais de 2025", "32.165", "0,5784", "0,4779"],
                            ["+ Fatais reais de 2024 e 2025", "37.390", "0,5820", "0,4804"],
                        ],
                        [4.3 * cm, 3.3 * cm, 3.1 * cm, 3.1 * cm],
                    ),
                    Paragraph(
                        "Comparação de aumento do treino com acidentes fatais reais de outros anos, após "
                        "corrigir o viés de seleção do TargetEncoder (Regressão Logística, mesmo conjunto de "
                        "teste de 2026).",
                        s["caption"],
                    ),
                ]
            ),
            p(
                "Sem o viés de seleção, o efeito de mais dados reais fica praticamente neutro: somar fatais de "
                "2025 isoladamente ainda piora (0,4779), mas somar 2024 e 2025 juntos empata tecnicamente com "
                "a baseline (0,4804 contra 0,4802, uma diferença de 0,0002, dentro do ruído esperado). Ou "
                "seja, depois de eliminar o artefato de medição, não há evidência de ganho real nem de perda "
                "real - o aumento de dados simplesmente não ajuda nem atrapalha nesta base. Como não há "
                "benefício que justifique manter e versionar arquivos adicionais de outros anos (nem repetir "
                "esse cuidado de ajuste do codificador em todos os modelos), e por já termos descartado o "
                "ganho do SMOTE acima, mantivemos o treino original de 2026 (sem dados de outros anos) em "
                "todos os dez modelos comparados neste relatório.",
                s,
            ),
            p(
                "Por fim, testamos uma evolução inspirada em Scholz e Pinheiro (2023, Seção 2.7): eles "
                "encontraram que atributos de veículo foram os que mais melhoraram a capacidade preditiva, "
                "entre três cenários testados (base, ambiente, veículo). A PRF publica, para o mesmo recorte "
                "de 2026, um arquivo \"Agrupados por Pessoa\" (uma linha por pessoa envolvida, não por "
                "acidente), de onde agregamos por acidente (scripts/run_atributos_veiculo.py, função "
                "load_vehicle_person_features): idade média dos envolvidos, ano médio de fabricação dos "
                "veículos, e se havia moto ou pedestre envolvido - os atributos que a literatura (Seção 2.7) "
                "aponta como mais relevantes, sem precisar da tabela FIPE nem de marca/modelo do veículo. "
                "Essa comparação é documentada como uma demonstração pontual (Tabela acima da Seção 4.3.2), "
                "sem substituir os atributos usados pelos dez modelos principais deste relatório (Seções 3.4 "
                "a 3.6), já que adotá-la exigiria baixar e versionar, para cada ano, um segundo arquivo da PRF "
                "bem maior que o \"Por Ocorrência\" usado até aqui.",
                s,
            ),
            p(
                "Essa estrutura (ColumnTransformer com um sub-pipeline por grupo de atributo, dentro de um "
                "Pipeline maior com o estimador) deve se manter nas próximas sprints: a etapa \"classifier\" pode "
                "ser trocada por outros algoritmos individuais e comitês, sem reescrever a imputação ou a "
                "codificação. Mantivemos a Regressão Logística como baseline por ser simples, interpretável e "
                "por expor diretamente predict_proba; Random Forest e Gradient Boosting, por serem comitês "
                "homogêneos (muitas árvores), ficam formalizados na Seção 3.5, não na 3.4 (algoritmos "
                "individuais, ver a seguir). O código está em src/modeling.py (build_baseline_pipeline) e "
                "src/data_pipeline.py (prepare_modeling_data), executado por scripts/run_eda.py.",
                s,
            ),
            Paragraph("3.3 &nbsp;&nbsp; Divisão dos Dados", s["h2"]),
            p(
                "Todos os modelos deste relatório - a baseline e os quatro algoritmos individuais da Seção 3.4 - "
                "usam a mesma divisão simples em 80% treino (26.955 acidentes) e 20% teste (6.739 acidentes), "
                "com random_state=42 fixo para reprodutibilidade e comparabilidade. A divisão é estratificada "
                "por classe (train_test_split com stratify=target), preservando em treino e teste a mesma "
                "proporção de classes da base completa (77,26% / 15,42% / 7,32%) - essencial para uma comparação "
                "justa entre modelos, dado o desbalanceamento. Dentro do treino, a escolha de hiperparâmetros de "
                "cada algoritmo individual usa validação cruzada de 3 folds (GridSearchCV, Seção 3.4), otimizando "
                "o F1 macro: o conjunto de teste nunca participa da escolha de hiperparâmetros, só da avaliação "
                "final (Seção 4.2). Um conjunto de validação fixo separado não foi usado porque a validação "
                "cruzada já cumpre esse papel com mais robustez.",
                s,
            ),
            Paragraph("3.4 &nbsp;&nbsp; Algoritmos Individuais", s["h2"]),
            p(
                "Quatro algoritmos individuais (um único estimador, sem comitê) foram comparados à baseline, com "
                "o mesmo pré-processamento (Seção 3.2) e a mesma divisão treino/teste (Seção 3.3): Regressão "
                "Logística (sem hiperparâmetros a ajustar, idêntica à baseline), Árvore de Decisão, k-NN (sempre "
                "com número ímpar de vizinhos, para nunca empatar a votação entre as três classes) e uma Rede "
                "Neural (MLP). Random Forest e Gradient Boosting não entram aqui por serem comitês homogêneos de "
                "árvores (Seção 3.5). A escolha de hiperparâmetros dos três algoritmos restantes usou "
                "GridSearchCV com validação cruzada de 3 folds sobre o treino, otimizando o F1 macro (Tabela 3).",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Algoritmo", "Grade de hiperparâmetros testada", "Valor escolhido"],
                            ["Árvore de Decisão", "max_depth: 6, 10, 14, nenhum limite; min_samples_leaf: 5, 20",
                             "max_depth=6; min_samples_leaf=5"],
                            ["k-NN", "n_neighbors: 11, 21, 41 (ímpares); weights: uniform, distance",
                             "n_neighbors=11; weights=distance"],
                            ["Rede Neural (MLP)", "hidden_layer_sizes: (32,), (64,32); alpha: 0,0001; 0,001",
                             "hidden_layer_sizes=(32,); alpha=0,001"],
                        ],
                        [3.2 * cm, 7.4 * cm, 3.8 * cm],
                    ),
                    Paragraph(
                        "Tabela 3. Grade de hiperparâmetros testada (GridSearchCV, 3 folds, otimizando F1 "
                        "macro) e valor escolhido para cada algoritmo individual.",
                        s["caption"],
                    ),
                ]
            ),
            Paragraph("3.5 &nbsp;&nbsp; Comitês Homogêneos", s["h2"]),
            p(
                "Dois comitês homogêneos de árvores foram avaliados, com a mesma divisão treino/teste e o mesmo "
                "pré-processamento dos algoritmos individuais (Seções 3.2 e 3.3): Random Forest (<i>bagging</i>) "
                "e Gradient Boosting (<i>boosting</i>). Em ambos, o algoritmo-base é a Árvore de Decisão (CART); "
                "eles diferem na estratégia de treinamento e na forma de combinar as previsões, conforme a "
                "Seção 2.5. O número de árvores (n_estimators) foi fixado em cada caso para manter a busca de "
                "hiperparâmetros em tempo viável; os demais hiperparâmetros foram escolhidos por GridSearchCV "
                "com a mesma validação cruzada de 3 folds da Seção 3.4 (Tabela 4).",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Comitê", "Algoritmo-base / nº de modelos", "Grade testada", "Valor escolhido"],
                            ["Random Forest", "Árvore de Decisão / 200 (fixo)",
                             "max_depth: 8, nenhum limite; min_samples_leaf: 1, 5",
                             "max_depth=nenhum limite; min_samples_leaf=1"],
                            ["Gradient Boosting", "Árvore de Decisão / 150 (fixo)",
                             "learning_rate: 0,05; 0,1; min_samples_leaf: 5, 20",
                             "learning_rate=0,1; min_samples_leaf=20"],
                        ],
                        [2.6 * cm, 3.2 * cm, 4.9 * cm, 3.7 * cm],
                    ),
                    Paragraph(
                        "Tabela 4. Configuração dos comitês homogêneos: grade de hiperparâmetros testada "
                        "(GridSearchCV, 3 folds) e valor escolhido.",
                        s["caption"],
                    ),
                ]
            ),
            Paragraph("3.6 &nbsp;&nbsp; Comitês Heterogêneos", s["h2"]),
            p(
                "O comitê heterogêneo combina os quatro algoritmos individuais da Seção 3.4 (Regressão "
                "Logística, Árvore de Decisão, k-NN e Rede Neural), já com os hiperparâmetros escolhidos naquela "
                "seção - reaproveitados aqui, sem repetir a busca. A combinação usa um VotingClassifier com "
                "votação soft (Seção 2.6), que combina as probabilidades de cada classe previstas pelos quatro "
                "algoritmos, em vez de só a classe vencedora de cada um. Duas estratégias foram testadas: pesos "
                "iguais (média simples das probabilidades) e pesos proporcionais ao F1 macro de cada algoritmo "
                "no teste individual (Tabela 5), dando mais peso aos algoritmos mais precisos. Diferente dos "
                "comitês homogêneos, aqui não há busca de hiperparâmetros própria: a única decisão experimental "
                "é a estratégia de pesos, comparada diretamente na Seção 4.4.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Estratégia", "Pesos (regressão logística; árvore; k-NN; MLP)"],
                            ["Pesos iguais", "1; 1; 1; 1 (média simples)"],
                            ["Pesos por F1 macro", "0,4802; 0,5010; 0,3943; 0,4588"],
                        ],
                        [4.0 * cm, 10.4 * cm],
                    ),
                    Paragraph(
                        "Tabela 5. Estratégias de combinação testadas no comitê heterogêneo (VotingClassifier "
                        "com votação soft, 4 modelos).",
                        s["caption"],
                    ),
                ]
            ),
            Paragraph("3.6.1 &nbsp;&nbsp; Comitê de Stacking", s["h2"]),
            p(
                "Além da votação, testamos stacking (Seção 2.6) com os mesmos quatro algoritmos individuais da "
                "Seção 3.4 como base (StackingClassifier). O meta-modelo é uma regressão logística balanceada, "
                "treinada sobre as probabilidades previstas pelos quatro algoritmos-base em uma validação "
                "cruzada interna de 3 folds (stack_method=\"predict_proba\": o meta-modelo aprende a partir das "
                "probabilidades, não das classes previstas). Duas variações foram testadas (Tabela 6): sem "
                "passthrough, em que o meta-modelo só vê as probabilidades dos quatro algoritmos-base, e com "
                "passthrough, em que ele também vê as features originais pré-processadas, além das "
                "probabilidades.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Variação", "Meta-modelo vê", "Validação cruzada interna"],
                            ["Sem passthrough", "Só as 4 probabilidades-base", "3 folds"],
                            ["Com passthrough", "4 probabilidades-base + features originais", "3 folds"],
                        ],
                        [3.4 * cm, 7.0 * cm, 4.0 * cm],
                    ),
                    Paragraph(
                        "Tabela 6. Configuração do comitê de stacking (StackingClassifier, 4 algoritmos-base + "
                        "regressão logística como meta-modelo).",
                        s["caption"],
                    ),
                ]
            ),
            Paragraph("3.7 &nbsp;&nbsp; Métricas de Avaliação", s["h2"]),
            p(
                "Como o alvo é categórico (3 classes), as métricas usadas são de classificação: acurácia "
                "(proporção de acertos), acurácia balanceada (média da recall por classe, mais justa sob "
                "desbalanceamento), precisão, recall e F1 macro (média simples das métricas por classe, dando o "
                "mesmo peso às classes minoritárias) e a matriz de confusão completa. O F1 macro, não a "
                "acurácia, é o critério de seleção de hiperparâmetros (Seções 3.4-3.6), pois a acurácia isolada "
                "premia modelos que só acertam a classe majoritária (com vítimas feridas, 77,26% da base) - o "
                "mesmo alerta levantado por Scholz e Pinheiro (2023, Seção 2.7) para um desbalanceamento "
                "parecido. Além da classe prevista, todo modelo também expõe predict_proba (a probabilidade "
                "estimada de cada uma das três classes) nas tabelas de predição salvas em "
                "results/metrics/baseline_predicoes.csv (baseline) e results/metrics/melhor_modelo_predicoes.csv "
                "(modelo vencedor geral, Seção 4.5) - a demonstração direta desse recurso, solicitada "
                "explicitamente para este relatório.",
                s,
            ),
            Paragraph("3.8 &nbsp;&nbsp; Configuração Experimental", s["h2"]),
            p(
                "Todos os experimentos foram implementados em Python 3.14, usando scikit-learn (pipelines, "
                "modelos e validação cruzada), category_encoders (TargetEncoder), pandas/numpy e matplotlib; os "
                "relatórios são gerados com reportlab. Não foi usado hardware especializado (GPU); os "
                "experimentos rodam em CPU comum, em poucos minutos no total. random_state=42 é fixado em toda "
                "a divisão treino/teste e em todo algoritmo com componente aleatória (Árvore de Decisão, Random "
                "Forest, Gradient Boosting, Rede Neural), garantindo reprodutibilidade - mas cada modelo foi "
                "treinado uma única vez com essa semente, sem repetições com sementes diferentes; a "
                "variabilidade entre sementes não foi medida e é uma limitação reconhecida (Seção 5). A "
                "comparação entre modelos é sempre feita na mesma divisão treino/teste (Seção 3.3) e com as "
                "mesmas métricas (Seção 3.7), e os hiperparâmetros de cada modelo são escolhidos por validação "
                "cruzada de 3 folds somente no treino.",
                s,
            ),
        ]
    )
    story.extend(
        [
            Paragraph("4 &nbsp;&nbsp; Resultados", s["h1"]),
            p("Esta seção apresenta os resultados da análise exploratória e suas interpretações.", s),
            Paragraph("4.1 &nbsp;&nbsp; Parte 1 - Análise Exploratória dos Dados", s["h2"]),
            Paragraph("4.1.1 &nbsp;&nbsp; Qualidade dos dados e distribuição das classes", s["h2"]),
            p(
                "Na Figura 1, as três classes são fortemente desbalanceadas: com vítimas feridas concentra "
                "77,26% dos acidentes (26.032), sem vítimas 15,42% (5.195) e com vítimas fatais apenas 7,32% "
                "(2.467) - a classe de maior interesse prático é também a mais rara. Esse desbalanceamento é a "
                "razão para usar class_weight=\"balanced\" nos classificadores (Seção 3.2) e F1 macro, em vez "
                "de acurácia simples, como critério de seleção de hiperparâmetros e de comparação entre modelos "
                "(Seção 3.7).",
                s,
            ),
            figure("distribuicao_classes.png", "Figura 1: Distribuição da classificação dos acidentes nas três categorias da PRF."),
            p(
                "Na Figura 2, as ausências aparecem concentradas em três colunas administrativas - regional, "
                "delegacia e uop -, cada uma com cerca de 9% de registros em branco; nenhuma delas integra o "
                "conjunto de atributos de modelagem. A quarta coluna com ausência é classificacao_acidente (1 "
                "registro) - a própria variável-alvo -, mas esse único rótulo ausente é preenchido por uma "
                "regra de contingência a partir dos desfechos (Seção 3.1.1), então todos os 33.694 registros "
                "têm classe definida. Não há valores ausentes em km, veículos ou pessoas após a conversão "
                "correta dos campos numéricos.",
                s,
            ),
            figure(
                "valores_ausentes.png",
                "Figura 2: Quantidade de valores ausentes por atributo no arquivo bruto (eixo em escala "
                "logarítmica, para que o único registro ausente em classificacao_acidente continue visível ao "
                "lado das colunas administrativas).",
            ),
            Paragraph("4.1.2 &nbsp;&nbsp; Distribuições e valores discrepantes", s["h2"]),
            p(
                "Na Figura 3, veículos e pessoas estão em escala logarítmica no eixo vertical, pois mais de 90% dos "
                "acidentes concentrados em 1 a 3 unidades escondiam a cauda longa desses atributos em escala "
                "linear. A mediana do horário é 13h. O quilômetro é assimétrico à direita: mediana de 193 km e "
                "máximo de 1.260 km. As medianas de veículos e pessoas são 2, enquanto a escala logarítmica revela "
                "ocorrências raras com até 18 veículos e 88 pessoas, que devem ser avaliadas no contexto do "
                "domínio antes de qualquer remoção.",
                s,
            ),
            figure(
                "distribuicoes_numericas.png",
                "Figura 3: Histogramas das variáveis numéricas (veículos e pessoas em escala logarítmica).",
            ),
            p(
                "A Figura 4 agrupa os acidentes pelas três classes reais (não mais faixas artificiais). O "
                "quilômetro não mostra padrão claro entre classes (mediana de 189 km em com vítimas feridas, 202 "
                "km em sem vítimas e 216 km em com vítimas fatais - diferenças pequenas perto da dispersão "
                "dentro de cada classe). Veículos tem mediana 2 nas três classes; pessoas tem mediana 2 em sem "
                "vítimas e com vítimas feridas, subindo para 3 em com vítimas fatais - condizente com acidentes "
                "fatais envolverem, em média, mais pessoas por ocorrência. Em conjunto, nenhum dos três "
                "atributos numéricos isoladamente separa bem as classes, reforçando o achado da Figura 5.",
                s,
            ),
            figure(
                "boxplots_por_classe.png",
                "Figura 4: Boxplots de km, veículos e pessoas pelas três classes de gravidade "
                "(valores extremos omitidos para comparação mais clara entre classes; a cauda longa já "
                "aparece na Figura 3).",
            ),
            Paragraph("4.1.3 &nbsp;&nbsp; Relações entre atributos numéricos", s["h2"]),
            p(
                "Na Figura 5, a correlação de Pearson mais relevante ocorre entre número de veículos e número de "
                "pessoas envolvidas (r = 0,42), associação moderada e esperada. As demais correlações entre "
                "hora, quilômetro, veículos e pessoas são praticamente nulas (|r| ≤ 0,04). O alvo não entra "
                "nesta matriz por ser categórico - correlação de Pearson não se aplica a uma variável nominal "
                "(Seção 3.7); a relação entre os atributos numéricos e a classe é explorada qualitativamente "
                "nas Figuras 4 e 6.",
                s,
            ),
            figure("correlacao_numericas.png", "Figura 5: Matriz de correlação de Pearson entre os quatro atributos numéricos de modelagem."),
            p(
                "A Figura 6 agrupa o quilômetro em faixas de 100 km e traça a média de pessoas envolvidas em "
                "cada faixa, por classe. A linha de vítimas fatais fica consistentemente acima das outras duas "
                "em praticamente todas as faixas (entre 3,0 e 4,1 pessoas, contra 2,5 a 3,0 em com vítimas "
                "feridas e 1,8 a 2,4 em sem vítimas) - as três linhas nunca se cruzam, o que confirma de forma "
                "direta a diferença de mediana já vista na Figura 4. Ao mesmo tempo, nenhuma das três linhas "
                "mostra uma tendência clara de subir ou descer ao longo do quilômetro: a diferença está na "
                "classe, não na localização - reforçando que o quilômetro isoladamente não separa a gravidade, "
                "e que atributos de contexto e tipo de acidente carregam o sinal mais relevante (Seção 4.1.5).",
                s,
            ),
            figure(
                "dispersao_km_pessoas.png",
                "Figura 6: Média de pessoas envolvidas por faixa de 100 km de quilômetro, por classe de "
                "gravidade.",
            ),
            Paragraph("4.1.4 &nbsp;&nbsp; Padrões temporais", s["h2"]),
            p(
                "Na Figura 7, a maior parte dos registros ocorreu em pleno dia (18.793; 55,78%), seguida por "
                "plena noite (11.436; 33,94%). A proporção de acidentes com vítimas fatais é mais do que o "
                "dobro no amanhecer (11,86%) e na plena noite (10,47%) do que no pleno dia (5,04%) - condizente "
                "com menor visibilidade e, possivelmente, maior velocidade média nesses horários; o anoitecer "
                "fica numa posição intermediária (6,95%).",
                s,
            ),
            figure(
                "fase_dia_por_classe.png",
                "Figura 7: Proporção de classes de gravidade por fase do dia (cada barra somada em 100%; o "
                "total de acidentes de cada fase aparece acima dela).",
            ),
            p(
                "Na Figura 8, domingo apresenta o maior número de acidentes (5.326), seguido de perto por sábado "
                "(5.237) e sexta-feira (5.231). Terça-feira possui a menor contagem (4.227). O padrão sugere maior "
                "volume próximo ao fim de semana, mas a base não contém a exposição ao tráfego necessária para "
                "conclusões causais.",
                s,
            ),
            figure("acidentes_por_dia_semana.png", "Figura 8: Quantidade de acidentes por dia da semana."),
            Paragraph("4.1.5 &nbsp;&nbsp; Gravidade por tipo de acidente", s["h2"]),
            p(
                "Os atributos numéricos de modelagem quase não distinguem as classes (Figuras 4 a 6), o que "
                "levanta a pergunta se um atributo categórico carrega mais sinal. Na Figura 9, os oito tipos de "
                "acidente mais frequentes são ordenados pelo percentual de acidentes com vítimas fatais dentro "
                "de cada tipo. Colisão frontal se destaca isoladamente, com 30,65% dos seus 2.183 casos "
                "terminando em vítimas fatais - mais do que o quíntuplo dos demais tipos, que variam entre "
                "2,97% (colisão lateral no mesmo sentido) e 5,67% (colisão com objeto). Essa diferença é muito "
                "maior do que qualquer relação encontrada entre as variáveis numéricas, reforçando que "
                "atributos categóricos de contexto do acidente carregam o sinal mais relevante para separar as "
                "classes.",
                s,
            ),
            figure(
                "gravidade_por_tipo_acidente.png",
                "Figura 9: Composição das três classes dentro dos oito tipos de acidente mais frequentes, "
                "ordenados pelo percentual de vítimas fatais.",
            ),
            Paragraph("4.1.6 &nbsp;&nbsp; Síntese da análise exploratória", s["h2"]),
            p(
                "A base apresenta volume e variedade de atributos adequados ao problema. O principal achado desta "
                "etapa é que atributos categóricos de contexto - como o tipo do acidente - carregam muito mais "
                "sinal sobre a classe de gravidade do que os atributos numéricos isolados (Seções 4.1.2 e "
                "4.1.3). Para as próximas etapas, devem ser preservados o controle de vazamento de dados, a "
                "avaliação por classe das métricas (não só a acurácia agregada, Seção 4.1.7) e a avaliação "
                "criteriosa de valores extremos.",
                s,
            ),
            Paragraph("4.1.7 &nbsp;&nbsp; Resultado da baseline", s["h2"]),
            p(
                "A baseline (Regressão Logística, Seção 3.2) foi avaliada em uma divisão 80/20 estratificada "
                "(26.955 acidentes de treino, 6.739 de teste), obtendo acurácia de 0,5792, acurácia balanceada "
                "de 0,6017 e F1 macro de 0,4802. A matriz de confusão (Tabela 7) mostra que o erro não é "
                "uniforme entre classes: dos 1.039 acidentes reais sem vítimas no teste, a baseline acerta 648 "
                "(62,4%); dos 5.207 com vítimas feridas, acerta 2.952 (56,7%); dos 493 com vítimas fatais, "
                "acerta 303 (61,5%) - a classe majoritária (com vítimas feridas) é a mais confundida "
                "proporcionalmente, principalmente com sem vítimas (1.292 casos), mesmo com class_weight "
                "\"balanced\" compensando parte do desbalanceamento.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Real \\ Previsto", "Sem Vítimas", "Com Vítimas Feridas", "Com Vítimas Fatais"],
                            ["Sem Vítimas", "648", "298", "93"],
                            ["Com Vítimas Feridas", "1.292", "2.952", "963"],
                            ["Com Vítimas Fatais", "72", "118", "303"],
                        ],
                        [4.2 * cm, 3.4 * cm, 3.6 * cm, 3.4 * cm],
                    ),
                    Paragraph(
                        "Tabela 7. Matriz de confusão da baseline no conjunto de teste (linhas = classe real, "
                        "colunas = classe prevista).",
                        s["caption"],
                    ),
                ]
            ),
            p(
                "Além da classe prevista, a baseline expõe predict_proba: para cada um dos 6.739 registros de "
                "teste, results/metrics/baseline_predicoes.csv traz a probabilidade estimada de cada uma das "
                "três classes. A Tabela 8 mostra as seis primeiras linhas desse arquivo como exemplo concreto: "
                "cada linha é um acidente do conjunto de teste, com a probabilidade das três classes somando "
                "100%.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Real", "Previsto", "P(Sem Vítimas)", "P(C.V.Feridas)", "P(C.V.Fatais)"],
                            ["Com Vítimas Feridas", "Com Vítimas Feridas", "6,4%", "75,0%", "18,6%"],
                            ["Com Vítimas Feridas", "Sem Vítimas", "58,8%", "29,5%", "11,7%"],
                            ["Com Vítimas Feridas", "Com Vítimas Feridas", "30,1%", "56,7%", "13,3%"],
                            ["Sem Vítimas", "Com Vítimas Feridas", "21,0%", "53,1%", "25,9%"],
                            ["Com Vítimas Feridas", "Com Vítimas Fatais", "1,4%", "17,3%", "81,3%"],
                            ["Com Vítimas Fatais", "Com Vítimas Fatais", "3,4%", "8,6%", "88,0%"],
                        ],
                        [3.6 * cm, 3.6 * cm, 3.0 * cm, 3.0 * cm, 3.0 * cm],
                    ),
                    Paragraph(
                        "Tabela 8. Seis primeiros registros de teste da baseline com a probabilidade de cada "
                        "classe (predict_proba); as linhas 2 e 4 são previsões erradas, mas com a probabilidade "
                        "da classe real ainda competitiva, e a linha 5 é um erro confiante (81,3% em Com Vítimas "
                        "Fatais quando o real era Com Vítimas Feridas).",
                        s["caption"],
                    ),
                ]
            ),
            Paragraph("4.2 &nbsp;&nbsp; Parte 2 - Algoritmos Individuais", s["h2"]),
            p(
                "A Tabela 9 reporta o desempenho, no conjunto de teste, dos quatro algoritmos individuais "
                "descritos na Seção 3.4, já com os hiperparâmetros escolhidos por validação cruzada (Tabela 3), "
                "ordenados pelo F1 macro (critério de seleção, Seção 3.7).",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Algoritmo", "Acurácia", "F1 macro"],
                            ["Árvore de Decisão (melhor F1 macro)", "0,6676", "0,5010"],
                            ["Regressão Logística (baseline)", "0,5792", "0,4802"],
                            ["Rede Neural (MLP)", "0,7970", "0,4588"],
                            ["k-NN", "0,7773", "0,3943"],
                        ],
                        [5.5 * cm, 3.4 * cm, 3.4 * cm],
                        highlight_rows={1},
                    ),
                    Paragraph(
                        "Tabela 9. Desempenho dos algoritmos individuais no conjunto de teste, "
                        "ordenados pelo F1 macro (maior é melhor).",
                        s["caption"],
                    ),
                ]
            ),
            figure(
                "comparacao_algoritmos_individuais.png",
                "Figura 10: Acurácia e F1 macro dos algoritmos individuais no conjunto de teste.",
            ),
            p(
                "A Árvore de Decisão teve o melhor F1 macro entre os quatro (0,5010), superando a própria "
                "baseline logística (0,4802) - mas com acurácia simples bem menor que MLP e k-NN (0,6676 contra "
                "0,7970 e 0,7773). Essa aparente contradição é exatamente o alerta da Seção 3.7: MLP e k-NN "
                "acertam muito bem a classe majoritária (com vítimas feridas, 77,26% da base) e quase não "
                "acertam as minoritárias, o que infla a acurácia sem inflar o F1 macro - de fato, o k-NN tem a "
                "maior acurácia junto com o menor F1 macro (0,3943) do grupo, o pior equilíbrio entre as "
                "classes. O k-NN também é a técnica mais sensível à alta dimensionalidade gerada pelo one-hot "
                "encoding das variáveis categóricas de baixa cardinalidade (Seção 3.2) - em muitas dimensões, a "
                "noção de \"vizinho mais próximo\" perde poder discriminativo (maldição da dimensionalidade). "
                "Em conjunto, nenhum dos quatro algoritmos individuais consegue equilibrar bem as três classes "
                "isoladamente, o que motiva testar comitês (Seções 4.3 e 4.4) como próximo passo, não mais "
                "algoritmos individuais isolados.",
                s,
            ),
            Paragraph("4.3 &nbsp;&nbsp; Parte 3 - Comitês Homogêneos", s["h2"]),
            p(
                "A Tabela 10 reporta o desempenho dos dois comitês homogêneos (Seção 3.5) no mesmo conjunto de "
                "teste dos algoritmos individuais.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Comitê", "Acurácia", "F1 macro"],
                            ["Random Forest (melhor F1 macro)", "0,7627", "0,5574"],
                            ["Gradient Boosting", "0,7997", "0,4779"],
                        ],
                        [5.5 * cm, 3.4 * cm, 3.4 * cm],
                        highlight_rows={1},
                    ),
                    Paragraph("Tabela 10. Desempenho dos comitês homogêneos no conjunto de teste.", s["caption"]),
                ]
            ),
            p(
                "Comparado ao algoritmo individual da mesma família (Árvore de Decisão, F1 macro 0,5010, "
                "Tabela 9), Random Forest melhora claramente o F1 macro (0,5574, +11%), confirmando que "
                "combinar muitas árvores reduz a variância de um único estimador, instável sozinho. Gradient "
                "Boosting, apesar da maior acurácia simples (0,7997, a maior entre todos os modelos individuais "
                "e comitês deste relatório), tem F1 macro mais baixo (0,4779) que a própria Árvore de Decisão "
                "individual - o mesmo padrão de acurácia alta/F1 macro baixo discutido na Seção 4.2, "
                "reforçando que boosting, aqui, está otimizando bem a classe majoritária, mas não as "
                "minoritárias. Random Forest é o melhor modelo entre todos os dez avaliados neste relatório "
                "por F1 macro (Seção 4.5).",
                s,
            ),
            Paragraph("4.3.1 &nbsp;&nbsp; Importância por Atributo (Random Forest)", s["h2"]),
            p(
                "A Figura 11 mede a importância por permutação dos atributos no Random Forest já treinado "
                "(scripts/run_importancia_variaveis.py, função compute_permutation_importance): quanto o F1 "
                "macro piora, no conjunto de teste, ao embaralhar os valores de um atributo por vez (mantendo "
                "os demais intactos), repetido 10 vezes para estimar um desvio padrão. Diferente da correlação "
                "univariada da EDA (Seção 4.1.3), essa medida considera interações entre atributos e reflete "
                "o efeito direto no modelo já treinado, não apenas uma associação bruta com o alvo.",
                s,
            ),
            figure(
                "importancia_permutacao.png",
                "Figura 11: Importância por permutação dos 10 atributos mais relevantes no Random Forest "
                "(queda no F1 macro ao embaralhar cada atributo; barras de erro = desvio padrão em 10 "
                "repetições).",
            ),
            p(
                "tipo_acidente domina isolado (queda de 0,135 no F1 macro), mais de quatro vezes o segundo "
                "colocado (causa_acidente, 0,033) - confirmando diretamente no modelo treinado o que a EDA já "
                "sugeria por correlação (Seção 4.1.5): o contexto do acidente carrega muito mais sinal do que "
                "os atributos numéricos isolados. pessoas (0,029) e veiculos (0,020) aparecem entre os mais "
                "relevantes, coerente com a Seção 4.1.2 (acidentes fatais têm, em média, mais pessoas "
                "envolvidas). hora e dia_semana ficam entre os menos importantes (0,005 e 0,006) - os padrões "
                "temporais discutidos na Seção 4.1.4 existem, mas pesam pouco frente ao tipo de acidente na "
                "decisão final do modelo.",
                s,
            ),
            Paragraph(
                "4.3.2 &nbsp;&nbsp; Evolução: Atributos de Veículo e Pessoa (Demonstração)", s["h2"],
            ),
            p(
                "Esta seção demonstra o resultado do experimento descrito na Seção 3.2: somar à Regressão "
                "Logística e ao Random Forest os atributos agregados do arquivo \"Agrupados por Pessoa\" da "
                "PRF (idade média, ano médio de fabricação do veículo, presença de moto e de pedestre). A "
                "Tabela 11 compara os quatro cenários no mesmo conjunto de teste.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Modelo", "Atributos", "Acurácia", "F1 macro"],
                            ["Regressão Logística", "Sem atributos de veículo/pessoa", "0,5792", "0,4802"],
                            ["Regressão Logística", "Com atributos de veículo/pessoa", "0,6084", "0,5201"],
                            ["Random Forest", "Sem atributos de veículo/pessoa", "0,7627", "0,5574"],
                            ["Random Forest (melhor desta demonstração)", "Com atributos de veículo/pessoa", "0,7951", "0,6178"],
                        ],
                        [3.8 * cm, 5.5 * cm, 2.5 * cm, 2.5 * cm],
                        highlight_rows={4},
                    ),
                    Paragraph(
                        "Tabela 11. Desempenho com e sem atributos de veículo/pessoa, nos dois modelos "
                        "testados (conjunto de teste de 2026).",
                        s["caption"],
                    ),
                ]
            ),
            figure(
                "atributos_veiculo.png",
                "Figura 12: F1 macro antes e depois de somar os atributos de veículo/pessoa, na Regressão "
                "Logística e no Random Forest.",
            ),
            p(
                "O ganho é real e substancial nos dois modelos: +0,040 de F1 macro na Regressão Logística "
                "(0,4802 → 0,5201, +8,3%) e +0,060 no Random Forest (0,5574 → 0,6178, +10,8%) - uma magnitude "
                "parecida (e até um pouco maior) que o ganho de +13,46% que Scholz e Pinheiro (2023) obtiveram "
                "ao adicionar atributos de veículo aos seus modelos de árvore (Seção 2.7). Com esses "
                "atributos, o Random Forest alcançaria 0,6178 de F1 macro - acima dos 0,5574 do Random Forest "
                "sem eles (Tabela 10) e do melhor resultado entre os dez modelos principais deste relatório "
                "(Seção 4.5).",
                s,
            ),
            p(
                "A Figura 13 repete a análise de importância por permutação da Seção 4.3.1, agora incluindo os "
                "quatro atributos novos (destacados em laranja) no Random Forest treinado com eles.",
                s,
            ),
            figure(
                "importancia_permutacao_com_veiculo.png",
                "Figura 13: Importância por permutação com os atributos de veículo/pessoa (laranja) somados "
                "aos atributos originais (verde), no Random Forest.",
            ),
            p(
                "<b>moto_envolvida (presença de motocicleta) se torna o atributo mais importante de todo o "
                "modelo</b> (queda de 0,099 no F1 macro), superando até tipo_acidente (0,091) - confirmando "
                "diretamente nesta base o achado de Scholz e Pinheiro (2023) e de Yap et al. (2022, citado por "
                "eles), de que a presença de motocicleta é o fator isolado mais decisivo para a gravidade de "
                "um acidente. idade_media (0,027) também entra entre os mais relevantes, à frente de veiculos "
                "e à altura de causa_acidente; pedestre_envolvido (0,007) tem um efeito menor, mas ainda "
                "positivo, coerente com pedestres serem uma fração pequena dos envolvidos (Seção 2.7) mas "
                "sistematicamente mais vulneráveis. ano_fabricacao_medio (0,002) foi o único dos quatro sem "
                "contribuição relevante nesta base - diferente de Scholz e Pinheiro (2023), que encontraram "
                "relação entre veículos mais antigos e maior gravidade; uma hipótese é que o efeito já "
                "esteja capturado por moto_envolvida (motos tendem a ter uma distribuição de idade diferente "
                "de automóveis), mas isso não foi testado diretamente nesta demonstração.",
                s,
            ),
            Paragraph(
                "4.3.3 &nbsp;&nbsp; Mitigando Superprevisão da Classe Fatal (Demonstração)", s["h2"],
            ),
            p(
                "Com os arquivos \"Agrupados por Pessoa\" de 2024 e 2025 também disponíveis, foi possível "
                "testar pela primeira vez a combinação dos dois experimentos anteriores: somar ao treino de "
                "2026 (já com os atributos de veículo/pessoa da Seção 4.3.2) os acidentes fatais reais de "
                "2024 e 2025 (mesma técnica da Seção 3.2, agora com os atributos de veículo desses dois anos "
                "também agregados). Com class_weight=\"balanced\" recalculado a cada aumento, o F1 macro do "
                "Random Forest piorou (0,6178 → 0,5861) - mas o recall da classe fatal praticamente dobrou "
                "(36,7% → 65,5%), à custa de uma queda forte na precisão (41,6% → 24,2%). A causa: os "
                "10.435 acidentes fatais extras elevam a fatia dessa classe no treino de 7,3% para 33,2% - "
                "deixando de ser rara -, e o volume bruto de novos exemplos reais supera o efeito do peso por "
                "classe, que é recalculado a cada novo tamanho de treino.",
                s,
            ),
            p(
                "Uma primeira tentativa de correção - fixar os pesos pela proporção original da base, em vez "
                "de deixar class_weight=\"balanced\" recalcular - piorou ainda mais o resultado (F1 macro "
                "0,4440 com os dois anos somados): o peso fixo, calibrado para quando a classe fatal era rara, "
                "somado ao volume já alto de exemplos reais, empilha dois efeitos na mesma direção em vez de "
                "cancelá-los. Duas alternativas funcionaram de fato, testadas com scripts/run_mitigacao_fatal_"
                "demais.py:",
                s,
            ),
            bullet(
                "Amostragem parcial: somar só 10% das linhas extras (1.043 de 10.435) elevou o F1 macro para "
                "0,6263 - acima da demonstração sem aumento (0,6178); frações maiores (25%, 50%, 100%) pioram "
                "progressivamente (0,6195; 0,6018; 0,5861).",
                s,
            ),
            bullet(
                "Calibração do limiar de decisão: em vez do argmax padrão (prevê a classe de maior "
                "probabilidade), prever \"Com Vítimas Fatais\" só quando a probabilidade estimada for maior "
                "ou igual a um limiar escolhido. Combinado com o aumento total dos dois anos, o limiar 0,60 "
                "produziu o maior F1 macro encontrado em todo este relatório: <b>0,6332</b>.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Classe", "Antes (acertos de 6.739 no teste)", "Depois (aumento + limiar 0,60)"],
                            ["Sem Vítimas", "613 de 1.039 (59,0%)", "578 de 1.039 (55,6%)"],
                            ["Com Vítimas Feridas", "4.564 de 5.207 (87,7%)", "4.495 de 5.207 (86,3%)"],
                            ["Com Vítimas Fatais", "181 de 493 (36,7%)", "256 de 493 (51,9%)"],
                            ["Total geral", "5.358 de 6.739 (79,5%)", "5.329 de 6.739 (79,1%)"],
                        ],
                        [4.0 * cm, 5.2 * cm, 5.1 * cm],
                    ),
                    Paragraph(
                        "Tabela 12. Acertos por classe no conjunto de teste, antes (Random Forest com atributos "
                        "de veículo, sem aumento) e depois (aumento total de 2024/2025 + limiar de decisão "
                        "0,60 para a classe fatal).",
                        s["caption"],
                    ),
                ]
            ),
            figure(
                "mitigacao_limiar_decisao.png",
                "Figura 14: F1 macro em função do limiar mínimo de probabilidade exigido para prever \"Com "
                "Vítimas Fatais\", com e sem o aumento de dados reais de 2024/2025; o ponto marcado é o melhor "
                "resultado encontrado neste relatório.",
            ),
            p(
                "Em números absolutos, o modelo passa a identificar corretamente <b>75 acidentes fatais a "
                "mais</b> que o modelo oficial (de 181 para 256, de um total de 493 casos fatais reais no "
                "teste), ao custo de 104 acertos a menos somando as outras duas classes - uma troca "
                "favorável quando avaliada pelo F1 macro, a métrica que pondera as três classes igualmente "
                "(Seção 3.7). Esta é, até aqui, a melhor configuração encontrada neste relatório para o "
                "Random Forest, superando inclusive a Tabela 11 (0,6178) - mas permanece uma demonstração, "
                "pela mesma razão da Seção 4.3.2: depende de arquivos adicionais da PRF não usados pelos dez "
                "modelos principais.",
                s,
            ),
            Paragraph("4.4 &nbsp;&nbsp; Parte 4 - Comitês Heterogêneos", s["h2"]),
            p(
                "A Tabela 13 reporta o desempenho do comitê heterogêneo por votação (Seção 3.6) nas duas "
                "estratégias de combinação testadas.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Estratégia", "Acurácia", "F1 macro"],
                            ["Pesos iguais", "0,7820", "0,5421"],
                            ["Pesos por F1 macro (melhor das duas)", "0,7774", "0,5482"],
                        ],
                        [5.5 * cm, 3.4 * cm, 3.4 * cm],
                        highlight_rows={2},
                    ),
                    Paragraph(
                        "Tabela 13. Desempenho do comitê heterogêneo por votação no conjunto de teste, por "
                        "estratégia.",
                        s["caption"],
                    ),
                ]
            ),
            p(
                "As duas estratégias ficam próximas (F1 macro 0,5421 e 0,5482): como os quatro algoritmos "
                "individuais têm F1 macro parecido entre si (0,3943 a 0,5010, Tabela 9), ponderar pelo F1 macro "
                "de cada um (Tabela 6) ajuda pouco sobre a média simples. Em relação aos algoritmos individuais, "
                "o comitê melhora sobre os quatro (Tabela 9), mas não supera o comitê homogêneo Random Forest "
                "(F1 macro 0,5574, Tabela 10) - a votação por probabilidades médias atenua os erros de cada "
                "algoritmo individual, mas não chega ao nível de um comitê de muitas árvores da mesma família.",
                s,
            ),
            Paragraph("4.4.1 &nbsp;&nbsp; Resultado do Comitê de Stacking", s["h2"]),
            p(
                "A Tabela 14 reporta o desempenho do comitê de stacking (Seção 3.6.1) nas duas variações "
                "testadas.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Variação", "Acurácia", "F1 macro"],
                            ["Sem passthrough (melhor das duas)", "0,6014", "0,4929"],
                            ["Com passthrough", "0,5912", "0,4869"],
                        ],
                        [5.5 * cm, 3.4 * cm, 3.4 * cm],
                        highlight_rows={1},
                    ),
                    Paragraph(
                        "Tabela 14. Desempenho do comitê de stacking no conjunto de teste, por variação.",
                        s["caption"],
                    ),
                ]
            ),
            p(
                "Apesar de ser a técnica de combinação mais sofisticada testada neste trabalho, o stacking "
                "teve o pior desempenho entre os quatro comitês (F1 macro 0,4929 sem passthrough e 0,4869 com "
                "passthrough, Tabela 14) - abaixo até da votação por pesos iguais (0,5421, Tabela 13) e do "
                "melhor algoritmo individual isolado (Árvore de Decisão, 0,5010, Tabela 9). Dar ao meta-modelo "
                "acesso também às features originais (passthrough) piorou ligeiramente o resultado em vez de "
                "melhorar, sugerindo que a camada extra de parâmetros não teve sinal suficiente para aprender "
                "algo além do ruído das classes minoritárias, com apenas 3 folds de validação cruzada interna. "
                "Uma hipótese para o desempenho abaixo do esperado é que o meta-modelo (regressão logística) "
                "está aprendendo a partir das mesmas probabilidades já fortemente correlacionadas entre si "
                "(os quatro algoritmos-base erram, em boa parte, nos mesmos registros ambíguos), sobrando pouco "
                "sinal novo para o meta-modelo explorar; testar um meta-modelo não linear ou mais folds "
                "internos fica como trabalho futuro (Seção 5).",
                s,
            ),
            Paragraph("4.5 &nbsp;&nbsp; Comparação Geral dos Resultados", s["h2"]),
            p(
                "A Figura 15 e a Tabela 15 reúnem os dez modelos avaliados neste relatório - quatro algoritmos "
                "individuais (Seção 4.2), dois comitês homogêneos (Seção 4.3), duas estratégias de comitê "
                "heterogêneo por votação (Seção 4.4) e duas variações do comitê de stacking (Seção 4.4.1) - "
                "ordenados pelo F1 macro no mesmo conjunto de teste.",
                s,
            ),
            figure(
                "comparacao_geral_modelos.png",
                "Figura 15: Comparação geral de acurácia e F1 macro entre algoritmos individuais, comitês "
                "homogêneos, heterogêneos e de stacking, no conjunto de teste.",
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Modelo", "Grupo", "Acurácia", "F1 macro"],
                            ["Random Forest (melhor modelo geral)", "Comitê homogêneo", "0,7627", "0,5574"],
                            ["Comitê Heterog. (pesos por F1 macro)", "Comitê heterogêneo", "0,7774", "0,5482"],
                            ["Comitê Heterog. (pesos iguais)", "Comitê heterogêneo", "0,7820", "0,5421"],
                            ["Árvore de Decisão", "Individual", "0,6676", "0,5010"],
                            ["Comitê Stacking (sem passthrough)", "Comitê stacking", "0,6014", "0,4929"],
                            ["Comitê Stacking (com passthrough)", "Comitê stacking", "0,5912", "0,4869"],
                            ["Regressão Logística (baseline)", "Individual", "0,5792", "0,4802"],
                            ["Gradient Boosting", "Comitê homogêneo", "0,7997", "0,4779"],
                            ["Rede Neural (MLP)", "Individual", "0,7970", "0,4588"],
                            ["k-NN", "Individual", "0,7773", "0,3943"],
                        ],
                        [5.3 * cm, 3.4 * cm, 2.3 * cm, 2.1 * cm],
                        highlight_rows={1},
                    ),
                    Paragraph(
                        "Tabela 15. Comparação geral dos dez modelos avaliados, ordenados pelo F1 macro "
                        "(melhor modelo destacado).",
                        s["caption"],
                    ),
                ]
            ),
            p(
                "<b>Random Forest é o melhor modelo entre os dez avaliados com o mesmo conjunto de atributos</b> "
                "(F1 macro 0,5574). O comitê heterogêneo por votação chega perto (0,5482 e 0,5421), "
                "confirmando que combinar os quatro algoritmos individuais por probabilidade reduz a "
                "instabilidade de cada um isoladamente. O comitê de stacking, apesar de ser a técnica mais "
                "sofisticada testada, ficou atrás de todos os outros comitês e até do melhor algoritmo "
                "individual (Seção 4.4.1) - um resultado que não confirma a expectativa inicial de que um "
                "meta-modelo aprendido superaria uma regra de combinação fixa. A demonstração da Seção 4.3.2 "
                "(fora desta comparação direta, por usar atributos de veículo/pessoa indisponíveis para os "
                "outros nove modelos) sugere que o teto de 0,5574 não é definitivo: o mesmo Random Forest "
                "chega a 0,6178 de F1 macro com esses atributos extras. Além da classe prevista, o modelo "
                "vencedor entre os dez comparados (Random Forest) também expõe predict_proba: a Tabela 16 "
                "repete a demonstração da Seção 4.1.7 (Tabela 8), agora para o "
                "melhor modelo entre todos os comparados, não só a baseline - seis primeiras linhas de "
                "results/metrics/melhor_modelo_predicoes.csv.",
                s,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    model_table(
                        [
                            ["Real", "Previsto", "P(Sem Vítimas)", "P(C.V.Feridas)", "P(C.V.Fatais)"],
                            ["Com Vítimas Feridas", "Com Vítimas Feridas", "6,0%", "92,0%", "2,0%"],
                            ["Com Vítimas Feridas", "Com Vítimas Feridas", "27,5%", "64,0%", "8,5%"],
                            ["Com Vítimas Feridas", "Com Vítimas Feridas", "8,5%", "78,0%", "13,5%"],
                            ["Sem Vítimas", "Com Vítimas Feridas", "14,5%", "79,0%", "6,5%"],
                            ["Com Vítimas Feridas", "Com Vítimas Fatais", "2,0%", "35,0%", "63,0%"],
                            ["Com Vítimas Fatais", "Com Vítimas Fatais", "2,0%", "27,5%", "70,5%"],
                        ],
                        [3.6 * cm, 3.6 * cm, 3.0 * cm, 3.0 * cm, 3.0 * cm],
                    ),
                    Paragraph(
                        "Tabela 16. Seis primeiros registros de teste do melhor modelo geral (Random Forest) "
                        "com a probabilidade de cada classe (predict_proba); comparado à Tabela 8 (baseline), as "
                        "probabilidades da classe vencedora tendem a ser mais extremas (ex. 92,0% na primeira "
                        "linha, contra 75,0% na baseline para um caso parecido), condizente com o F1 macro mais "
                        "alto do Random Forest.",
                        s["caption"],
                    ),
                ]
            ),
            p(
                "Considerando só o desempenho (F1 macro), Random Forest vence com folga sobre a baseline "
                "(Regressão Logística), mas por margem menor sobre o comitê heterogêneo por votação (0,5574 "
                "contra 0,5482 e 0,5421) - diferença que pode não justificar a complexidade adicional dependendo "
                "do uso pretendido. O comitê de stacking, apesar de ser a técnica mais sofisticada testada, não "
                "trouxe o ganho esperado nesta base (Seção 4.4.1): isso situa as quatro abordagens em pontos "
                "diferentes do equilíbrio entre desempenho e complexidade - Random Forest entrega o melhor "
                "resultado com uma única busca de hiperparâmetros; a votação heterogênea chega perto reaproveitando "
                "modelos já ajustados, sem busca própria; e o stacking, apesar do custo adicional de uma "
                "validação cruzada interna para treinar o meta-modelo, não superou nenhuma das outras três "
                "abordagens aqui.",
                s,
            ),
        ]
    )
    story.extend(
        [
            Paragraph("5 &nbsp;&nbsp; Conclusão", s["h1"]),
            p(
                "Este trabalho apresentou uma análise experimental sobre a classificação da gravidade de "
                "acidentes em rodovias federais brasileiras, usando a base DataTran 2026 da PRF e as três "
                "categorias de gravidade publicadas pela própria PRF (sem vítimas, com vítimas feridas, com "
                "vítimas fatais), expondo também a probabilidade de cada classe (predict_proba) para cada "
                "acidente.",
                s,
            ),
            p(
                "A análise exploratória (Seção 4.1) mostrou que atributos categóricos de contexto - "
                "especialmente o tipo de acidente - carregam muito mais sinal sobre a gravidade do que os "
                "atributos numéricos isolados (hora, quilômetro, veículos, pessoas), e que as três classes são "
                "fortemente desbalanceadas (77,26% / 15,42% / 7,32%), o que motivou usar F1 macro (e não "
                "acurácia simples) como critério de comparação entre modelos.",
                s,
            ),
            p(
                "Os experimentos com algoritmos individuais (Seção 4.2) indicaram que a Árvore de Decisão tem "
                "o melhor F1 macro entre os quatro avaliados, superando a própria baseline logística, enquanto "
                "MLP e k-NN tiveram acurácia simples alta mas F1 macro baixo - sinal de que esses dois acertam "
                "bem a classe majoritária, mas falham nas minoritárias. Os experimentos com comitês homogêneos "
                "(Seção 4.3) demonstraram que Random Forest melhora claramente sobre uma única Árvore de "
                "Decisão e é o melhor modelo entre todos os dez avaliados neste relatório; o comitê heterogêneo "
                "por votação (Seção 4.4) chega perto dele, superando os quatro algoritmos individuais; e o "
                "comitê de stacking (Seção 4.4.1), apesar de ser a técnica mais sofisticada testada, teve o "
                "pior desempenho entre os quatro comitês - um resultado que não confirma a expectativa inicial "
                "de que um meta-modelo aprendido superaria uma regra de combinação fixa.",
                s,
            ),
            p(
                "De maneira geral, os resultados indicam que Random Forest oferece o melhor equilíbrio entre "
                "desempenho e complexidade entre as abordagens testadas, respondendo às perguntas de pesquisa "
                "estabelecidas na Introdução: a base tem forte desbalanceamento de classes e sinal concentrado "
                "em atributos categóricos; a Árvore de Decisão é o melhor algoritmo individual por F1 macro; "
                "comitês homogêneos melhoram claramente sobre modelos individuais da mesma família; o comitê "
                "heterogêneo por votação apresenta vantagem sobre os algoritmos individuais, mas não sobre o "
                "melhor comitê homogêneo, e o comitê de stacking, apesar da maior sofisticação, não superou "
                "nenhuma das outras abordagens nesta base; e Random Forest é a estratégia com melhor equilíbrio "
                "entre desempenho e complexidade.",
                s,
            ),
            p(
                "Como trabalhos futuros, podem ser investigados: um meta-modelo não linear (ou mais folds "
                "internos) para o comitê de stacking, que teve desempenho abaixo do esperado nesta base (Seção "
                "4.4.1); a repetição dos experimentos com sementes aleatórias diferentes para medir a "
                "variabilidade dos resultados (Seção 3.8); a calibração das probabilidades (predict_proba) "
                "expostas pelos modelos, não avaliada formalmente nesta etapa; e a avaliação do pipeline em "
                "outras bases ou períodos, para verificar se os achados se mantêm fora do recorte de 2026 "
                "utilizado aqui.",
                s,
            ),
            Paragraph("References", s["h1"]),
            p(
                "POLÍCIA RODOVIÁRIA FEDERAL. Dados abertos da PRF. Disponível em: "
                "https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf. Acesso em: 30 set. 2026.",
                s,
            ),
            p(
                "BASE DATATRAN 2026. Arquivo disponibilizado pela Polícia Rodoviária Federal. "
                "Recorte utilizado: acidentes registrados de janeiro a julho de 2026.",
                s,
            ),
            p(
                "SCHOLZ, J. C. W.; PINHEIRO, Y. P. Prevendo a gravidade de acidentes rodoviários no Brasil: a "
                "influência do ambiente e características do veículo. 2023. Trabalho de Conclusão de Curso "
                "(Graduação em Engenharia de Computação) - Universidade Tecnológica Federal do Paraná. "
                "Orientador: Thiago Henrique da Silva.",
                s,
            ),
            p(
                "MAFORT, E. V.; KAPPEL, M. A. A. Técnicas de Aprendizado de Máquina para Predição de Gravidade "
                "de Acidentes em Rodovias do Estado do Rio de Janeiro. Revista Eletrônica de Iniciação "
                "Científica em Computação, v. 23, n. 1, 2025. DOI: 10.5753/reic.2025.6274.",
                s,
            ),
            p(
                "MICCI-BARRECA, D. A preprocessing scheme for high-cardinality categorical attributes in "
                "classification and prediction problems. SIGKDD Explorations Newsletter, v. 3, n. 1, p. 27-32, "
                "2001. DOI: 10.1145/507533.507538.",
                s,
            ),
            p(
                "CHAWLA, N. V.; BOWYER, K. W.; HALL, L. O.; KEGELMEYER, W. P. SMOTE: Synthetic Minority "
                "Over-sampling Technique. Journal of Artificial Intelligence Research, v. 16, p. 321-357, 2002. "
                "DOI: 10.1613/jair.953.",
                s,
            ),
        ]
    )
    document.build(story, onFirstPage=page_number, onLaterPages=page_number)
    return OUTPUT


if __name__ == "__main__":
    report = build_report()
    print(f"Relatório gerado em: {report}")
