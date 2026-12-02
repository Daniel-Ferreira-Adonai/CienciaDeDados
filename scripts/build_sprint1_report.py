"""Gera o relatório em PDF da Sprint 1 a partir dos resultados reproduzíveis."""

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
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

OUTPUT = ROOT / "docs" / "artigo" / "relatorio_final.pdf"
FIGURES = ROOT / "results" / "figures"


def _styles() -> dict[str, ParagraphStyle]:
    """Define um conjunto enxuto de estilos para manter o relatório uniforme."""

    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "ReportTitle",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=23,
            alignment=TA_CENTER,
            spaceAfter=14,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=11,
            leading=15,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#3f4a54"),
            spaceAfter=8,
        ),
        "heading1": ParagraphStyle(
            "Heading1Custom",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=19,
            textColor=colors.HexColor("#0f4c5c"),
            spaceBefore=12,
            spaceAfter=8,
        ),
        "heading2": ParagraphStyle(
            "Heading2Custom",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=colors.HexColor("#1d5f73"),
            spaceBefore=10,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "BodyCustom",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=10.3,
            leading=14.5,
            alignment=TA_JUSTIFY,
            spaceAfter=7,
        ),
        "caption": ParagraphStyle(
            "Caption",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8.5,
            leading=11,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#4d5963"),
            spaceAfter=10,
        ),
        "reserved": ParagraphStyle(
            "Reserved",
            parent=base["BodyText"],
            fontName="Helvetica-Oblique",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#616e7c"),
            spaceAfter=7,
        ),
        "table_header": ParagraphStyle(
            "TableHeader",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=8.6,
            leading=10.5,
            textColor=colors.white,
        ),
        "table_cell": ParagraphStyle(
            "TableCell",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.6,
            leading=10.8,
            alignment=TA_CENTER,
        ),
        "table_cell_left": ParagraphStyle(
            "TableCellLeft",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.6,
            leading=10.8,
            alignment=0,
        ),
    }


def _paragraph(text: str, styles: dict[str, ParagraphStyle]) -> Paragraph:
    return Paragraph(text, styles["body"])


def _figure(filename: str, caption: str, width: float = 16.3 * cm) -> KeepTogether:
    """Adiciona uma figura já gerada pelo pipeline, preservando a proporção."""

    path = FIGURES / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Figura não encontrada: {path}. Execute 'python scripts/run_eda.py'."
        )
    image = Image(str(path))
    ratio = image.imageHeight / image.imageWidth
    image.drawWidth = width
    image.drawHeight = width * ratio
    styles = _styles()
    return KeepTogether([image, Spacer(1, 0.15 * cm), Paragraph(caption, styles["caption"])])


def _table(data: list[list[str]], column_widths: list[float]) -> Table:
    # Células com texto puro não quebram linha no reportlab e podem vazar para
    # fora da coluna (ou da página) quando o conteúdo é longo; envolver cada
    # célula em um Paragraph garante a quebra automática dentro da largura
    # definida para a coluna.
    styles = _styles()
    wrapped = [[Paragraph(str(cell), styles["table_header"]) for cell in data[0]]]
    for row in data[1:]:
        wrapped.append(
            [
                Paragraph(str(cell), styles["table_cell_left"] if column == 0 else styles["table_cell"])
                for column, cell in enumerate(row)
            ]
        )
    table = Table(wrapped, colWidths=column_widths, repeatRows=1, hAlign="CENTER")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f4c5c")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#b7c4ce")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f7f8")]),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def _header_footer(canvas, document) -> None:
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#b7c4ce"))
    canvas.line(document.leftMargin, A4[1] - 1.35 * cm, A4[0] - document.rightMargin, A4[1] - 1.35 * cm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#52616b"))
    canvas.drawString(document.leftMargin, A4[1] - 1.05 * cm, "Ciência de Dados - UNIFOR | Sprint 4")
    canvas.drawRightString(A4[0] - document.rightMargin, 0.95 * cm, f"Página {document.page}")
    canvas.restoreState()


def build_report() -> Path:
    """Compõe apenas os conteúdos previstos para a Sprint 1 do projeto."""

    styles = _styles()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        rightMargin=2.0 * cm,
        leftMargin=2.0 * cm,
        topMargin=2.0 * cm,
        bottomMargin=1.7 * cm,
        title="Relatório - Sprint 4 - Ciência de Dados",
        author="Daniel Felix; Davi Klein; Josué Castro; Maximus Ulisses Magalhães",
    )
    story = []

    story.extend(
        [
            Spacer(1, 3.0 * cm),
            Paragraph("UNIVERSIDADE DE FORTALEZA - UNIFOR", styles["subtitle"]),
            Paragraph("Disciplina: Ciência de Dados", styles["subtitle"]),
            Spacer(1, 1.8 * cm),
            Paragraph(
                "Classificação da gravidade de acidentes em rodovias federais com aprendizado de máquina",
                styles["title"],
            ),
            Paragraph("Relatório técnico - Sprint 1 (revisado para a Sprint 4)", styles["subtitle"]),
            Spacer(1, 1.2 * cm),
            Paragraph("Daniel Felix", styles["subtitle"]),
            Paragraph("Davi Klein", styles["subtitle"]),
            Paragraph("Josué Castro", styles["subtitle"]),
            Paragraph("Maximus Ulisses Magalhães", styles["subtitle"]),
            Spacer(1, 2.2 * cm),
            Paragraph("Fortaleza - CE", styles["subtitle"]),
            Paragraph("16 de novembro de 2026", styles["subtitle"]),
            PageBreak(),
            Paragraph("Resumo", styles["heading1"]),
            _paragraph(
                "Este relatório apresenta uma análise experimental sobre a classificação da gravidade de "
                "acidentes em rodovias federais brasileiras, usando a base DataTran 2026 da Polícia Rodoviária "
                "Federal (PRF). O objetivo do projeto é classificar cada acidente em uma das três categorias "
                "publicadas pela PRF - Sem Vítimas, Com Vítimas Feridas e Com Vítimas Fatais - a partir de "
                "informações disponíveis no momento da ocorrência, expondo também a probabilidade de cada "
                "categoria (predict_proba), não apenas a classe vencedora. São apresentadas a análise "
                "exploratória da base, uma baseline de regressão logística, quatro algoritmos individuais "
                "(Regressão Logística, Árvore de Decisão, k-NN e Rede Neural), dois comitês homogêneos (Random "
                "Forest e Gradient Boosting), um comitê heterogêneo (votação entre os quatro algoritmos "
                "individuais) e um comitê de stacking (meta-modelo treinado sobre as probabilidades dos quatro "
                "algoritmos-base) - dez configurações no total, avaliadas e comparadas entre si com as mesmas "
                "métricas (acurácia, acurácia balanceada, precisão/revocação/F1 macro e matriz de confusão). "
                "Random Forest obteve o melhor desempenho entre as dez configurações testadas.",
                styles,
            ),
            _paragraph(
                "Palavras-chave: ciência de dados; acidentes rodoviários; classificação; predict_proba; "
                "análise exploratória; PRF.",
                styles,
            ),
            Paragraph("1 Introdução", styles["heading1"]),
            _paragraph(
                "O aprendizado de máquina tem sido utilizado para identificar padrões em dados de trânsito e "
                "apoiar decisões de segurança viária. Neste trabalho, investigamos o problema de classificar a "
                "gravidade de acidentes em rodovias federais brasileiras a partir de circunstâncias conhecidas "
                "no momento da ocorrência (dia da semana, horário, tipo de acidente, condições da via e do "
                "clima), usando a base DataTran 2026 da Polícia Rodoviária Federal (PRF). O objetivo principal é "
                "prever a classificação publicada pela PRF em três categorias (Sem Vítimas, Com Vítimas Feridas, "
                "Com Vítimas Fatais, Seção 3.1) e, além da classe prevista, expor a probabilidade de cada uma "
                "das três categorias para cada acidente (predict_proba) - uma exigência explícita da disciplina "
                "para esta etapa do trabalho.",
                styles,
            ),
            _paragraph(
                "O estudo está organizado em etapas. Primeiro, uma análise exploratória identifica a estrutura, "
                "a distribuição e as relações entre os atributos da base (Seção 4.1). Em seguida, quatro "
                "algoritmos individuais são avaliados e comparados (Seção 4.2). Depois, comitês homogêneos - "
                "formados por múltiplos modelos da mesma família - são analisados (Seção 4.3), seguidos por um "
                "comitê heterogêneo, que combina os quatro algoritmos individuais por votação (Seção 4.4), e por "
                "um comitê de stacking, que combina os mesmos quatro algoritmos com um meta-modelo aprendido "
                "(Seção 4.5). Por fim, todas as dez configurações são comparadas entre si (Seção 4.6).",
                styles,
            ),
            _paragraph(
                "As principais perguntas que orientam o estudo são:",
                styles,
            ),
            _paragraph(
                "• Quais são as principais características da base de dados?<br/>"
                "• Quais algoritmos individuais apresentam melhor desempenho?<br/>"
                "• A utilização de comitês homogêneos melhora o desempenho em relação aos modelos individuais?<br/>"
                "• A utilização de comitês heterogêneos e de stacking apresenta vantagens em relação aos "
                "algoritmos individuais e aos comitês homogêneos?<br/>"
                "• Quais estratégias apresentam o melhor equilíbrio entre desempenho e complexidade?",
                styles,
            ),
            Paragraph("2 Background e Trabalhos Relacionados", styles["heading1"]),
            Paragraph("2.1 Conceitos de Aprendizado de Máquina e Comitês", styles["heading2"]),
            _paragraph(
                "Aprendizado de máquina supervisionado consiste em ajustar um modelo a partir de exemplos "
                "rotulados (pares atributo-alvo) para prever o alvo em exemplos novos. Quando o alvo é uma "
                "categoria, como a classificação em três níveis de gravidade deste projeto, o problema é de "
                "classificação; quando é um valor numérico contínuo, o problema é de regressão - este trabalho é "
                "de classificação, conforme o modelo de relatório da disciplina. Além da classe prevista, um "
                "classificador probabilístico como os usados aqui também estima, para cada exemplo, a "
                "probabilidade de pertencer a cada classe (predict_proba) - uma informação mais rica do que só a "
                "classe vencedora, pois expõe o quão confiante o modelo está e permite ajustar o limiar de "
                "decisão conforme o custo de cada tipo de erro. A qualidade de um modelo é medida pela sua "
                "capacidade de generalizar para dados não vistos, não apenas de ajustar o conjunto de treino "
                "(overfitting); por isso os dados são divididos em treino e teste (Seção 3.3), e os "
                "hiperparâmetros são escolhidos por validação cruzada apenas no treino, nunca olhando o teste "
                "antes da avaliação final.",
                styles,
            ),
            _paragraph(
                "Os quatro algoritmos individuais avaliados neste trabalho (Seção 3.4) representam famílias "
                "distintas de modelos. A Regressão Logística ajusta uma combinação linear dos atributos seguida "
                "de uma função softmax, que converte essa combinação em uma probabilidade por classe; é simples "
                "e interpretável, mas assume fronteiras de decisão aproximadamente lineares entre classes. A "
                "Árvore de Decisão particiona o espaço de atributos recursivamente em regiões, prevendo a "
                "proporção de cada classe observada em cada folha; é capaz de capturar não linearidades e "
                "interações, mas um único estimador tende a ter alta variância. O k-NN (k vizinhos mais "
                "próximos) prevê a classe de um exemplo novo pela votação (e a probabilidade, pela proporção) "
                "dos k exemplos de treino mais próximos no espaço de atributos, sem ajustar parâmetros "
                "explícitos; usamos sempre um número ímpar de vizinhos para que a votação nunca empate entre "
                "duas classes, e seu desempenho degrada em espaços de alta dimensionalidade (Seção 4.2), como o "
                "gerado pelo one-hot encoding deste projeto. A Rede Neural (MLP, perceptron multicamadas) "
                "combina camadas de neurônios com funções de ativação não lineares, podendo aproximar relações "
                "mais complexas que a Regressão Logística, ao custo de mais hiperparâmetros e menor "
                "interpretabilidade.",
                styles,
            ),
            _paragraph(
                "Comitês (ensemble learning) combinam as previsões de múltiplos modelos para obter um "
                "desempenho melhor ou mais estável do que qualquer um deles isoladamente - a motivação central é "
                "reduzir a variância (e, em alguns métodos, também o viés) de um único estimador, aproveitando "
                "que erros de modelos diferentes tendem a não ser idênticos. Comitês homogêneos (Seção 3.5) "
                "combinam modelos da mesma família ou algoritmo-base; neste trabalho, Random Forest agrega "
                "muitas Árvores de Decisão treinadas em amostras bootstrap com subconjuntos aleatórios de "
                "atributos por divisão (bagging), combinando as previsões pelo voto majoritário, enquanto "
                "Gradient Boosting treina árvores sequencialmente, cada uma ajustando o erro da combinação "
                "anterior (boosting). Comitês heterogêneos (Seção 3.6) combinam algoritmos de famílias "
                "diferentes; aqui, os quatro algoritmos individuais são combinados por votação suave "
                "(VotingClassifier, que faz a média das probabilidades previstas por cada membro, em vez de só "
                "contar votos da classe vencedora de cada um - essencial para que o comitê também exponha "
                "predict_proba). Por fim, o stacking (Seção 3.7) é uma terceira forma de combinar modelos "
                "heterogêneos: em vez de uma média fixa (igual ou ponderada) entre os membros, um meta-modelo é "
                "treinado sobre as probabilidades que os quatro algoritmos-base produzem em validação cruzada "
                "interna, aprendendo a própria combinação em vez de recebê-la como hiperparâmetro.",
                styles,
            ),
            Paragraph("2.2 Trabalhos Relacionados", styles["heading2"]),
            _paragraph(
                "Scholz e Pinheiro (2023) investigaram a influência de atributos do ambiente e do veículo na "
                "gravidade de acidentes em rodovias federais brasileiras, com dados da PRF de 2017 a 2022 "
                "(862.465 registros após limpeza). O trabalho busca prever se um acidente é grave ou leve, a "
                "partir do estado físico da vítima; a unidade de análise é a pessoa envolvida, não o acidente, e "
                "o alvo é binário (diferente do alvo de três classes por acidente deste projeto). As variáveis "
                "foram testadas em três cenários incrementais: atributos gerais (dia da semana, horário, idade, "
                "sexo), de ambiente (condição meteorológica, tipo de pista, região) e de veículo (tipo, marca, "
                "ano de fabricação, preço obtido via tabela FIPE). Cinco algoritmos foram comparados (Árvore de "
                "Decisão, Random Forest, Naive Bayes, MLP e kNN); o cenário com atributos de veículo teve o "
                "melhor desempenho, com o Naive Bayes alcançando o maior F1-score (61%), superando o Random "
                "Forest mesmo este tendo acurácia nominal maior (86%) - os autores alertam que a acurácia "
                "isolada engana dado o desbalanceamento das classes (85,68% leve, 14,31% grave), ressalva "
                "semelhante à que motiva este relatório a usar o F1 macro (e não a acurácia isolada) para "
                "escolher hiperparâmetros e comparar modelos (Seção 3.8), já que aqui o desbalanceamento é ainda "
                "mais acentuado entre três classes (77,26% / 15,42% / 7,32%, Seção 4.1.1). A semelhança com este "
                "projeto está na fonte dos dados (PRF) e na natureza do problema (classificação); a diferença "
                "está na unidade de análise (pessoa, não acidente), no número de classes (binário, não três) e "
                "no tratamento de causa_acidente: Scholz e Pinheiro a excluem por vazamento, enquanto aqui ela "
                "entra como atributo via TargetEncoder (Seção 3.2) - um ponto que merece revisão, já que a causa "
                "também só é apurada pela PRF depois do acidente.",
                styles,
            ),
            _paragraph(
                "Mafort e Kappel (2025) publicaram recentemente um modelo de gravidade de acidentes nas "
                "rodovias federais do Rio de Janeiro, usando dados da PRF de 2020 a 2023. Depois de filtrar só "
                "o estado e remover registros incompletos, a base deles ficou com 18.104 linhas. O alvo também "
                "vem das colunas de desfecho (ilesos, feridos_leves, feridos_graves, mortos), mas colapsado em "
                "duas categorias - grave ou não-grave -, diferente das três categorias originais da PRF mantidas "
                "neste projeto (Seção 3.1). Entre as variáveis usadas estão tipo de acidente, fase do dia, clima, "
                "localização (latitude e longitude resumidas por PCA) e uma taxa de acidentes por quilômetro de "
                "rodovia, criada pelos próprios autores para capturar trechos mais perigosos. Testaram sete "
                "algoritmos (Regressão Logística, Naive Bayes, kNN, Árvore de Decisão, Random Forest, SVM e MLP) "
                "com busca bayesiana de hiperparâmetros; a Regressão Logística venceu, com 73,85% de acurácia e "
                "AUC-ROC de 69,77% - desempenho superior ao da nossa Regressão Logística (57,92% de acurácia, "
                "Tabela 9), o que é esperado: o problema deles é binário (dois rótulos a distinguir) e o nosso é "
                "de três classes bem mais desbalanceadas. Rodaram ainda o LIME para explicar as previsões e "
                "chegaram a uma conclusão parecida com a da Seção 4.1.5: tipo de acidente, fase do dia e clima "
                "pesam mais do que as variáveis numéricas isoladas. As principais diferenças em relação ao que "
                "fizemos aqui são o alvo binário (contra as três classes deste projeto), o recorte estadual e o "
                "período mais curto (2020-2023, contra o nacional de 2026 deste projeto).",
                styles,
            ),
            Paragraph("3 Protocolo Experimental", styles["heading1"]),
            Paragraph("3.1 Base de Dados", styles["heading2"]),
            _paragraph(
                "A base utilizada é a DataTran 2026, disponibilizada pela Polícia Rodoviária Federal (PRF) em seu "
                "portal de dados abertos. Ela contém registros de acidentes em rodovias federais e permite "
                "estudar características do evento, da via e do contexto em que o acidente ocorreu.",
                styles,
            ),
            _paragraph(
                "O recorte analisado contém 33.694 instâncias e 30 atributos, referentes ao período de 1º de "
                "janeiro a 31 de julho de 2026. Os atributos incluem identificadores, data e horário, localização, "
                "características da rodovia, condições do acidente, pessoas e veículos envolvidos, além da "
                "classificação do acidente - o alvo deste trabalho.",
                styles,
            ),
        ]
    )

    profile_data = [
        ["Característica", "Descrição"],
        ["Formato", "CSV com separador ponto e vírgula e codificação cp1252"],
        ["Instâncias", "33.694 acidentes"],
        ["Atributos", "30 colunas no arquivo bruto"],
        ["Período", "01/01/2026 a 31/07/2026"],
        ["Tarefa", "Classificação multiclasse (3 classes)"],
        ["Variável-alvo", "classificacao_acidente: Sem Vítimas, Com Vítimas Feridas ou Com Vítimas Fatais "
         "(Seção 3.1.1)"],
        ["Distribuição do alvo", "Com Vítimas Feridas 77,26%; Sem Vítimas 15,42%; Com Vítimas Fatais 7,32%"],
    ]
    attribute_types_data = [
        ["Tipo de atributo", "Qtd.", "Exemplos"],
        ["Categóricos (entrada do modelo)", "9", "dia_semana, causa_acidente, tipo_acidente, fase_dia, "
         "condicao_metereologica, tipo_pista, tracado_via, uso_solo, br"],
        ["Numéricos (entrada do modelo)", "3", "km, veiculos, pessoas (mais a hora, derivada do horario)"],
        ["Temporais", "2", "data_inversa, horario"],
        ["Geográficos", "4", "uf, municipio, latitude, longitude"],
        ["Identificador", "1", "id"],
        ["Alvo (variável de saída)", "1", "classificacao_acidente, publicada pela PRF em três categorias "
         "(Seção 3.1.1)"],
        ["Desfecho (usados só como reserva para o alvo ausente)", "6", "mortos, feridos, feridos_leves, "
         "feridos_graves, ilesos, ignorados"],
        ["Administrativos (não utilizados)", "4", "sentido_via, regional, delegacia, uop"],
    ]
    story.extend(
        [
            KeepTogether(
                [
                    _table(profile_data, [4.1 * cm, 12.1 * cm]),
                    Spacer(1, 0.25 * cm),
                    Paragraph("Tabela 1 - Perfil da base selecionada.", styles["caption"]),
                ]
            ),
            _paragraph(
                "A base possui atributos categóricos, numéricos, temporais e geográficos, além de um "
                "identificador, de colunas de desfecho e de colunas administrativas que não entram na "
                "modelagem. A classificação publicada pela PRF (classificacao_acidente) é o alvo deste projeto, "
                "usada diretamente sempre que presente; as colunas de desfecho só entram para preencher o alvo "
                "no único registro sem classificação publicada (Seção 3.1.1). A Tabela 2 quantifica essa divisão "
                "para as 30 colunas do arquivo bruto.",
                styles,
            ),
            KeepTogether(
                [
                    _table(attribute_types_data, [4.6 * cm, 1.4 * cm, 10.2 * cm]),
                    Spacer(1, 0.25 * cm),
                    Paragraph("Tabela 2 - Tipos de atributos da base bruta (30 colunas no total).", styles["caption"]),
                ]
            ),
            _paragraph(
                "A análise verificou ausência em quatro colunas, sobre um total de 33.694 registros: "
                "classificacao_acidente (1 registro), regional (3.105), delegacia (3.111) e uop (3.119). Não "
                "foram identificados IDs ou linhas duplicadas. As três colunas administrativas nunca entram na "
                "modelagem; a única ausência em classificacao_acidente é resolvida pela derivação de reserva "
                "descrita a seguir, então todos os 33.694 acidentes têm um alvo definido.",
                styles,
            ),
            Paragraph("3.1.1 Tratamento do Rótulo Ausente", styles["heading2"]),
            _paragraph(
                "classificacao_acidente (Sem Vítimas, Com Vítimas Feridas ou Com Vítimas Fatais) é usada "
                "diretamente como alvo sempre que publicada. Um único registro, entre os 33.694, não tem "
                "classificação publicada; para esse caso (e apenas para esse caso), o rótulo é derivado das "
                "colunas de desfecho (mortos e feridos), com a mesma precedência usada pela própria PRF: "
                "fatalidade (mortos > 0) tem prioridade sobre ferimento (feridos > 0 e mortos = 0), que por sua "
                "vez tem prioridade sobre nenhuma vítima (mortos = 0 e feridos = 0). As colunas de desfecho nunca "
                "entram como atributo de entrada do modelo - apenas nessa derivação pontual do rótulo ausente -, "
                "o que preserva a garantia de que nenhuma informação só disponível após o acidente alcança o "
                "classificador (Seção 3.2).",
                styles,
            ),
            Paragraph("3.2 Pré-processamento", styles["heading2"]),
            _paragraph(
                "O pré-processamento ocorre em duas etapas. A primeira, fora do pipeline de aprendizado, normaliza "
                "o arquivo bruto antes de qualquer ajuste de modelo: horario é convertido em hora inteira (0 a "
                "23), km/veiculos/pessoas têm a vírgula decimal convertida para ponto, e tracado_via é decomposta "
                "em colunas binárias (detalhado adiante). A segunda etapa roda dentro de um Pipeline do "
                "scikit-learn, treinado apenas sobre a partição de treino, para que nenhuma estatística do teste "
                "(moda, mediana, categorias ou médias do alvo) influencie o ajuste.",
                styles,
            ),
            KeepTogether(
                [
                    _table(
                        [
                            ["Grupo de atributos", "Etapas de pré-processamento"],
                            ["Categóricos de baixa cardinalidade (6 colunas)", "Imputação pela moda seguida de "
                             "codificação one-hot; categorias não vistas no treino são ignoradas no teste."],
                            ["Categóricos de alta cardinalidade (causa_acidente: 69 categorias; br: 110 "
                             "categorias)", "Imputação pela moda seguida de codificação pela média do alvo "
                             "(TargetEncoder, ajustada só no treino; como o alvo é categórico, a biblioteca "
                             "ordinal-codifica as três classes pela ordem de gravidade antes de calcular a "
                             "média)."],
                            ["tracado_via (1 coluna bruta, 432 combinações distintas)", "Decomposta em 12 colunas "
                             "binárias, uma por característica física da via (reta, curva, aclive, interseção "
                             "etc.)."],
                            ["Numéricos (hora, km, veículos, pessoas + as 12 colunas de tracado_via)", "Imputação "
                             "pela mediana seguida de padronização (z-score: média 0 e desvio padrão 1)."],
                            ["Demais colunas (id, datas, desfecho, administrativas, geográficas)", "Descartadas "
                             "pelo ColumnTransformer (remainder=\"drop\"); nunca chegam ao classificador."],
                        ],
                        [4.4 * cm, 11.9 * cm],
                    ),
                    Spacer(1, 0.25 * cm),
                    Paragraph(
                        "Tabela 3 - Pré-processamento aplicado por grupo de atributos, dentro do Pipeline do scikit-learn.",
                        styles["caption"],
                    ),
                ]
            ),
            _paragraph(
                "A coluna tracado_via chega como combinações livres separadas por ponto e vírgula (por exemplo, "
                "\"Aclive;Reta\"), com 432 valores distintos nas 33.694 linhas e 200 deles aparecendo uma única "
                "vez; além de gerar centenas de colunas esparsas em one-hot, \"Aclive;Reta\" e \"Reta;Aclive\" "
                "seriam tratadas como categorias diferentes apesar de descreverem o mesmo trecho. Por isso, cada "
                "uma das 12 características identificadas (reta, curva, aclive, declive, interseção de vias, "
                "retorno regulamentado, rotatória, obras, viaduto, ponte, desvio temporário, túnel) vira uma "
                "coluna binária própria. causa_acidente (69 categorias) e br (110 categorias) têm o mesmo "
                "problema de cardinalidade; em vez de one-hot, cada categoria é substituída pela taxa média do "
                "alvo dentro dela (TargetEncoder, de Micci-Barreca, 2001), calculada apenas no treino - a mesma "
                "técnica usada por Scholz e Pinheiro (2023) para marca, tipo de veículo e região (Seção 2.2).",
                styles,
            ),
            _paragraph(
                "Manter causa_acidente como atributo é uma escolha que precisa ser revisitada: tanto Scholz e "
                "Pinheiro (2023) quanto Mafort e Kappel (2025) a excluem, já que a causa só é apurada pela PRF "
                "depois da ocorrência, o que a aproxima das colunas de desfecho em termos de disponibilidade "
                "temporal (Seção 2.2). Por ora optamos por mantê-la, dado o ganho de sinal observado na EDA "
                "(Seção 4.1.5), mas um teste comparativo com e sem essa coluna deve entrar nas próximas sprints.",
                styles,
            ),
            _paragraph(
                "Como o alvo é categórico e desbalanceado (77,26% Com Vítimas Feridas, 15,42% Sem Vítimas, "
                "7,32% Com Vítimas Fatais, Seção 4.1.1), a Regressão Logística, a Árvore de Decisão e o Random "
                "Forest usam class_weight=\"balanced\": cada classe recebe peso inversamente proporcional à sua "
                "frequência no treino, para que o modelo não minimize o erro simplesmente por sempre prever a "
                "classe majoritária. k-NN, Rede Neural e Gradient Boosting não têm esse parâmetro no "
                "scikit-learn; para esses três, o desbalanceamento é compensado na escolha de hiperparâmetros, "
                "que usa F1 macro (não acurácia) como critério (Seção 3.8).",
                styles,
            ),
            _paragraph(
                "A pedido explícito da professora, testamos também duas alternativas ao peso balanceado na "
                "mesma Regressão Logística e divisão treino/teste: sobreamostragem sintética da classe "
                "minoritária (SMOTE, Chawla et al., 2002) e SMOTE combinado à limpeza de vizinhos ambíguos "
                "(SMOTEENN), comparadas por validação cruzada de 3 folds no treino e pelo desempenho final no "
                "teste (scripts/run_balanceamento_classes.py).",
                styles,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    _table(
                        [
                            ["Estratégia", "F1 macro (validação cruzada, treino)", "F1 macro (teste)"],
                            ["class_weight=\"balanced\"", "0,4758 ± 0,0027", "0,4802"],
                            ["SMOTE", "0,4763 ± 0,0012", "0,4800"],
                            ["SMOTEENN", "0,3645 ± 0,0026", "0,3738"],
                        ],
                        [5.0 * cm, 6.0 * cm, 5.3 * cm],
                    ),
                    Paragraph(
                        "Comparação de estratégias de balanceamento de classes (Regressão Logística, mesma "
                        "divisão treino/teste da baseline).",
                        styles["caption"],
                    ),
                ]
            ),
            _paragraph(
                "class_weight=\"balanced\" e SMOTE praticamente empatam (F1 macro de 0,476 na validação "
                "cruzada e de 0,480 no teste, nos dois casos): nesta base, dar mais peso de erro às classes "
                "minoritárias tem o mesmo efeito prático de gerar exemplos sintéticos adicionais delas. "
                "SMOTEENN piora bastante (F1 macro de 0,365 na validação cruzada e 0,374 no teste, com a "
                "acurácia caindo para 40%) - a etapa de limpeza de vizinhos ambíguos remove também exemplos da "
                "classe majoritária, derrubando a precisão geral sem ganho real para as classes minoritárias. "
                "Mantivemos class_weight=\"balanced\" como estratégia padrão do projeto: desempenho equivalente "
                "ao SMOTE, mais simples (sem gerar dados sintéticos) e já disponível diretamente nos "
                "classificadores do scikit-learn.",
                styles,
            ),
            _paragraph(
                "Também testamos uma alternativa aos dados sintéticos: somar ao treino acidentes reais "
                "\"Com Vítimas Fatais\" de outros anos da mesma base PRF (2024 e 2025, mesmo esquema de "
                "colunas), mantendo o conjunto de teste de 2026 sempre o mesmo "
                "(scripts/run_balanceamento_dados_reais.py). Uma primeira versão reajustava todo o "
                "pré-processador - incluindo o TargetEncoder de causa_acidente e br - já com os dados extras "
                "misturados ao treino; o F1 macro piorava a cada aumento (0,4802 → 0,4791 → 0,4779). Isso não "
                "era efeito do class_weight=\"balanced\" (ele sempre mantém o peso total das três classes "
                "igual entre si, não importa quantos exemplos cada uma tenha), e sim um viés de seleção no "
                "TargetEncoder: ao somar só os fatais de 2025 para uma causa - sem os não fatais dessa mesma "
                "causa naquele ano -, a média de gravidade calculada para ela ficava distorcida (ex.: a causa "
                "\"Ausência de reação do condutor\" tinha valor médio de 1,08 e caiu para 0,91 ao somar "
                "apenas os 779 casos fatais dessa causa em 2025).",
                styles,
            ),
            _paragraph(
                "Corrigimos isso ajustando o TargetEncoder só nos dados originais de 2026, somando os "
                "exemplos extras já transformados por essa régua fixa. A Tabela abaixo reporta essa versão "
                "corrigida, usada para a conclusão deste relatório.",
                styles,
            ),
            Spacer(1, 0.2 * cm),
            KeepTogether(
                [
                    _table(
                        [
                            ["Variação", "Tamanho do treino", "Acurácia (teste)", "F1 macro (teste)"],
                            ["Sem aumento (baseline)", "26.955", "0,5792", "0,4802"],
                            ["+ Fatais reais de 2025", "32.165", "0,5784", "0,4779"],
                            ["+ Fatais reais de 2024 e 2025", "37.390", "0,5820", "0,4804"],
                        ],
                        [5.0 * cm, 3.6 * cm, 3.4 * cm, 3.3 * cm],
                    ),
                    Paragraph(
                        "Comparação de aumento do treino com acidentes fatais reais de outros anos, após "
                        "corrigir o viés de seleção do TargetEncoder (Regressão Logística, mesmo conjunto de "
                        "teste de 2026).",
                        styles["caption"],
                    ),
                ]
            ),
            _paragraph(
                "Sem o viés de seleção, o efeito fica praticamente neutro: 2025 isoladamente ainda piora "
                "(0,4779), mas 2024 e 2025 juntos empatam tecnicamente com a baseline (0,4804 contra 0,4802, "
                "dentro do ruído esperado) - não há evidência de ganho nem de perda real. Como não há "
                "benefício que justifique versionar e manter arquivos adicionais de outros anos, mantivemos o "
                "treino original de 2026 em todos os dez modelos comparados neste relatório.",
                styles,
            ),
            _paragraph(
                "Essa estrutura (ColumnTransformer com um sub-pipeline por grupo de atributo, dentro de um "
                "Pipeline maior com o estimador) se manteve estável ao longo das sprints: a etapa "
                "\"classifier\" foi trocada entre os dez modelos das Seções 3.4 a 3.7 sem precisar reescrever a "
                "imputação ou a codificação dos atributos. O código está em src/modeling.py "
                "(build_baseline_pipeline, _build_preprocessor) e src/data_pipeline.py (prepare_modeling_data), "
                "executado por scripts/run_eda.py, scripts/run_individual_algorithms.py e "
                "scripts/run_committees.py.",
                styles,
            ),
            Paragraph("3.3 Divisão dos Dados", styles["heading2"]),
            _paragraph(
                "Todos os dez modelos deste relatório usam a mesma divisão em 80% treino (26.955 acidentes) e "
                "20% teste (6.739 acidentes), com random_state=42 fixo para que os resultados sejam "
                "reproduzíveis e diretamente comparáveis entre si. A divisão é estratificada pelo alvo "
                "(train_test_split com stratify), para que a proporção das três classes no treino e no teste "
                "permaneça igual à da base completa (77,26% / 15,42% / 7,32%) - essencial dado o desbalanceamento "
                "das classes, para que nenhuma das duas partições sub-represente a classe minoritária (Com "
                "Vítimas Fatais, 7,32%). Dentro da divisão de treino, a escolha de hiperparâmetros de cada "
                "algoritmo individual e comitê homogêneo usa validação cruzada de 3 folds (GridSearchCV, "
                "otimizando F1 macro, Seções 3.4 e 3.5): o conjunto de teste nunca participa da escolha de "
                "hiperparâmetros, só da avaliação final reportada na Seção 4. Um conjunto de validação fixo "
                "separado não foi usado porque a validação cruzada já cumpre esse papel com mais robustez, "
                "evitando depender de uma única partição.",
                styles,
            ),
            Paragraph("3.4 Algoritmos Individuais", styles["heading2"]),
            _paragraph(
                "Quatro algoritmos individuais (um único estimador, sem comitê) foram comparados à baseline, "
                "usando o mesmo pré-processamento (Seção 3.2) e a mesma divisão treino/teste (Seção 3.3): "
                "Regressão Logística (sem hiperparâmetros a ajustar, idêntica à baseline), Árvore de Decisão, "
                "k-NN e uma Rede Neural (MLP). Random Forest e Gradient Boosting não entram aqui por serem "
                "comitês homogêneos de árvores (Seção 3.5). Para os três algoritmos com hiperparâmetros, a "
                "escolha usou GridSearchCV com validação cruzada de 3 folds sobre o treino, otimizando o F1 "
                "macro; no k-NN, a grade testada usa apenas números ímpares de vizinhos, para que a votação "
                "entre as três classes nunca empate. A Tabela 4 lista a grade testada e o valor escolhido em "
                "cada caso.",
                styles,
            ),
            KeepTogether(
                [
                    _table(
                        [
                            ["Algoritmo", "Grade de hiperparâmetros testada", "Valor escolhido"],
                            ["Árvore de Decisão", "max_depth: 6, 10, 14, nenhum limite; min_samples_leaf: 5, 20",
                             "max_depth=6; min_samples_leaf=5"],
                            ["k-NN", "n_neighbors: 11, 21, 41 (ímpares); weights: uniform, distance",
                             "n_neighbors=11; weights=distance"],
                            ["Rede Neural (MLP)", "hidden_layer_sizes: (32,), (64,32); alpha: 0,0001; 0,001",
                             "hidden_layer_sizes=(32,); alpha=0,001"],
                        ],
                        [3.4 * cm, 8.4 * cm, 4.5 * cm],
                    ),
                    Spacer(1, 0.25 * cm),
                    Paragraph(
                        "Tabela 4 - Grade de hiperparâmetros testada (GridSearchCV, 3 folds, otimizando F1 "
                        "macro) e valor escolhido para cada algoritmo individual.",
                        styles["caption"],
                    ),
                ]
            ),
            Paragraph("3.5 Comitês Homogêneos", styles["heading2"]),
            _paragraph(
                "Dois comitês homogêneos de árvores foram avaliados, com a mesma divisão treino/teste e o mesmo "
                "pré-processamento dos algoritmos individuais (Seções 3.2 e 3.3): Random Forest (bagging) e "
                "Gradient Boosting (boosting). Em ambos, o algoritmo-base é a Árvore de Decisão (CART); eles "
                "diferem na estratégia de treinamento e na forma de combinar as previsões. Random Forest treina "
                "N árvores independentes (aqui, 200), cada uma em uma amostra bootstrap do treino e considerando "
                "apenas um subconjunto aleatório de atributos em cada divisão, o que decorrelaciona os erros das "
                "árvores; a previsão final é o voto majoritário (e a probabilidade, a proporção de árvores que "
                "escolheram cada classe). Gradient Boosting treina as árvores em sequência (aqui, 150): cada "
                "nova árvore é ajustada ao erro da combinação das árvores anteriores. O número de árvores "
                "(n_estimators) foi fixado em cada caso para manter a busca de hiperparâmetros em tempo viável; "
                "os demais hiperparâmetros foram escolhidos por GridSearchCV com a mesma validação cruzada de 3 "
                "folds da Seção 3.4 (Tabela 5).",
                styles,
            ),
            KeepTogether(
                [
                    _table(
                        [
                            ["Comitê", "Algoritmo-base / nº de modelos", "Grade testada", "Valor escolhido"],
                            ["Random Forest", "Árvore de Decisão / 200 (fixo)",
                             "max_depth: 8, nenhum limite; min_samples_leaf: 1, 5",
                             "max_depth=nenhum limite; min_samples_leaf=1"],
                            ["Gradient Boosting", "Árvore de Decisão / 150 (fixo)",
                             "learning_rate: 0,05; 0,1; min_samples_leaf: 5, 20",
                             "learning_rate=0,1; min_samples_leaf=20"],
                        ],
                        [2.8 * cm, 3.6 * cm, 5.3 * cm, 4.6 * cm],
                    ),
                    Spacer(1, 0.25 * cm),
                    Paragraph(
                        "Tabela 5 - Configuração dos comitês homogêneos: grade de hiperparâmetros testada "
                        "(GridSearchCV, 3 folds) e valor escolhido.",
                        styles["caption"],
                    ),
                ]
            ),
            Paragraph("3.6 Comitês Heterogêneos", styles["heading2"]),
            _paragraph(
                "O comitê heterogêneo combina os quatro algoritmos individuais da Seção 3.4 (Regressão "
                "Logística, Árvore de Decisão, k-NN e Rede Neural), já com os hiperparâmetros escolhidos naquela "
                "seção - reaproveitados aqui, sem repetir a busca. A combinação usa um VotingClassifier com "
                "votação suave (voting=\"soft\"), que faz a média das probabilidades previstas pelos quatro "
                "membros - necessário para que o comitê também exponha predict_proba, e não apenas a classe "
                "vencedora. Duas estratégias de combinação foram testadas: pesos iguais (média simples das "
                "probabilidades) e pesos proporcionais ao F1 macro de cada algoritmo no teste individual (Tabela "
                "8), dando mais peso aos algoritmos mais precisos. Diferente dos comitês homogêneos, aqui não há "
                "busca de hiperparâmetros própria: a única decisão experimental é a estratégia de pesos, "
                "comparada diretamente na Seção 4.4.",
                styles,
            ),
            KeepTogether(
                [
                    _table(
                        [
                            ["Estratégia", "Pesos (regressão logística; árvore; k-NN; MLP)"],
                            ["Pesos iguais", "1; 1; 1; 1 (média simples)"],
                            ["Pesos por F1 macro", "0,4802; 0,5010; 0,3943; 0,4588"],
                        ],
                        [4.2 * cm, 12.1 * cm],
                    ),
                    Spacer(1, 0.25 * cm),
                    Paragraph(
                        "Tabela 6 - Estratégias de combinação testadas no comitê heterogêneo (VotingClassifier, "
                        "votação suave, 4 modelos).",
                        styles["caption"],
                    ),
                ]
            ),
            Paragraph("3.7 Comitê de Stacking", styles["heading2"]),
            _paragraph(
                "O comitê de stacking é a terceira forma de combinar os mesmos quatro algoritmos individuais "
                "(Seção 3.4), e a única entre as três (Seções 3.5-3.7) que aprende a combinação em vez de "
                "recebê-la como regra fixa. Um StackingClassifier treina cada um dos quatro algoritmos-base em "
                "folds internos de validação cruzada (cv=3) e usa as probabilidades previstas por eles "
                "(stack_method=\"predict_proba\") como entrada de um meta-modelo - aqui, uma nova Regressão "
                "Logística balanceada - que aprende a combinar essas quatro probabilidades em uma previsão "
                "final. Duas variações foram testadas: sem passthrough, em que o meta-modelo só vê as "
                "probabilidades dos quatro algoritmos-base, e com passthrough, em que ele também recebe as "
                "features originais já pré-processadas, além dessas probabilidades.",
                styles,
            ),
            KeepTogether(
                [
                    _table(
                        [
                            ["Estratégia", "O que o meta-modelo recebe"],
                            ["Sem passthrough", "Só as probabilidades dos 4 algoritmos-base (12 valores: 4 "
                             "algoritmos x 3 classes)"],
                            ["Com passthrough", "As probabilidades dos 4 algoritmos-base + as features originais "
                             "pré-processadas"],
                        ],
                        [4.2 * cm, 12.1 * cm],
                    ),
                    Spacer(1, 0.25 * cm),
                    Paragraph(
                        "Tabela 7 - Estratégias testadas no comitê de stacking (StackingClassifier, "
                        "meta-modelo = Regressão Logística balanceada).",
                        styles["caption"],
                    ),
                ]
            ),
            Paragraph("3.8 Métricas de Avaliação", styles["heading2"]),
            _paragraph(
                "Como o alvo tem três classes desbalanceadas (77,26% / 15,42% / 7,32%, Seção 4.1.1), a acurácia "
                "isolada pode enganar - um modelo que sempre previsse \"Com Vítimas Feridas\" já acertaria "
                "77,26% sem usar nenhum dado. Por isso reportamos acurácia, acurácia balanceada (a média das "
                "taxas de acerto por classe, tratando as três igualmente independente da frequência) e "
                "precisão/revocação/F1 macro (a média simples dessas métricas calculadas por classe, sem dar "
                "peso extra à classe majoritária); a escolha de hiperparâmetros em todo o relatório usa o F1 "
                "macro, não a acurácia, como critério. A matriz de confusão (Seção 4.1.7) detalha onde cada "
                "modelo erra entre as três classes. Além da classe prevista, todos os classificadores também "
                "expõem predict_proba - a probabilidade de cada uma das três classes para cada acidente -, "
                "conforme exigido pela disciplina para esta etapa: as tabelas results/metrics/"
                "baseline_predicoes.csv (baseline) e results/metrics/melhor_modelo_predicoes.csv (melhor modelo "
                "geral, Seção 4.6) trazem essa probabilidade registro a registro no conjunto de teste, não só a "
                "classe vencedora.",
                styles,
            ),
            Paragraph("3.9 Configuração Experimental", styles["heading2"]),
            _paragraph(
                "Todos os experimentos foram implementados em Python 3.14, usando scikit-learn (pipelines, "
                "modelos, votação, stacking e validação cruzada), category_encoders (TargetEncoder), "
                "pandas/numpy (manipulação de dados) e matplotlib (figuras); os relatórios são gerados com "
                "reportlab. Não foi usado hardware especializado (GPU); os experimentos rodam em CPU comum, em "
                "poucos minutos no total. random_state=42 é fixado em toda a divisão treino/teste e em todo "
                "algoritmo com componente aleatória (Árvore de Decisão, Random Forest, Gradient Boosting, Rede "
                "Neural, Stacking), garantindo que cada execução do pipeline reproduza exatamente os mesmos "
                "números - mas cada modelo foi treinado uma única vez com essa semente, sem repetições com "
                "sementes diferentes; a variabilidade entre sementes não foi medida e é uma limitação "
                "reconhecida (Seção 5). A comparação entre modelos é sempre feita na mesma divisão treino/teste "
                "(Seção 3.3) e com as mesmas métricas (Seção 3.8), e os hiperparâmetros de cada modelo são "
                "escolhidos por validação cruzada de 3 folds somente no treino, nunca olhando o teste antes da "
                "avaliação final.",
                styles,
            ),
            Paragraph("4 Resultados", styles["heading1"]),
            Paragraph("4.1 Parte 1 - Análise Exploratória dos Dados", styles["heading2"]),
            Paragraph("4.1.1 Qualidade dos dados e distribuição das classes", styles["heading2"]),
            _paragraph(
                "Na Figura 1, as três classes estão fortemente desbalanceadas: Com Vítimas Feridas concentra "
                "77,26% dos acidentes (26.032), Sem Vítimas 15,42% (5.195) e Com Vítimas Fatais apenas 7,32% "
                "(2.467) - a classe de maior interesse prático é também a mais rara. Esse desbalanceamento é a "
                "razão pela qual a divisão treino/teste é estratificada (Seção 3.3), os modelos usam "
                "class_weight=\"balanced\" quando disponível (Seção 3.2) e todas as comparações usam F1 macro em "
                "vez de acurácia isolada (Seção 3.8).",
                styles,
            ),
            _figure(
                "distribuicao_classes.png",
                "Figura 1 - Distribuição das três classes de gravidade dos acidentes.",
            ),
            _paragraph(
                "Na Figura 2, as ausências aparecem concentradas em três colunas administrativas - regional, "
                "delegacia e uop -, cada uma com cerca de 9% de registros em branco (entre 3.105 e 3.119 "
                "ausências); nenhuma dessas colunas integra o conjunto de atributos de modelagem, então essas "
                "ausências não afetam os experimentos. A quarta coluna com ausência é classificacao_acidente, "
                "com um único registro, resolvido pela derivação de reserva (Seção 3.1.1). Nenhum dos atributos "
                "numéricos de modelagem - km, veículos e pessoas - tem valores ausentes, pois a vírgula decimal "
                "do arquivo original foi convertida corretamente para ponto antes da conversão para número.",
                styles,
            ),
            _figure(
                "valores_ausentes.png",
                "Figura 2 - Quantidade de valores ausentes por atributo no arquivo bruto.",
            ),
            Paragraph("4.1.2 Distribuições e valores discrepantes", styles["heading2"]),
            _paragraph(
                "Na Figura 3, hora e quilômetro estão em escala linear, enquanto veículos e pessoas foram "
                "colocados em escala logarítmica no eixo vertical: em escala linear, mais de 90% dos acidentes "
                "concentrados em 1 a 3 veículos ou pessoas escondiam por completo a cauda longa desses dois "
                "atributos. A mediana do horário é 13h, com maior concentração de acidentes no início da manhã e "
                "no fim da tarde. O quilômetro é assimétrico à direita, com mediana de 193 km e máximo de "
                "1.260 km. Em veículos e pessoas, as medianas são 2 e 2, respectivamente, mas a escala "
                "logarítmica revela acidentes raros com até 18 veículos e 88 pessoas envolvidas, que devem ser "
                "avaliados no contexto do domínio antes de qualquer remoção.",
                styles,
            ),
            _figure(
                "distribuicoes_numericas.png",
                "Figura 3 - Histogramas das variáveis numéricas utilizadas na análise exploratória "
                "(veículos e pessoas em escala logarítmica).",
            ),
            _paragraph(
                "A Figura 4 compara km, veículos e pessoas entre as três classes reais (veículos e pessoas em "
                "escala logarítmica, pelo mesmo motivo da Figura 3). As três classes têm distribuições muito "
                "parecidas nesses três atributos numéricos - a mediana de pessoas e veículos é praticamente a "
                "mesma (2) nas três classes, e a de quilômetro varia pouco (entre 185 e 205 km). Isso é um "
                "primeiro indício de que km, veículos e pessoas, isolados, não separam bem as classes de "
                "gravidade - confirmado na próxima subseção.",
                styles,
            ),
            _figure(
                "boxplots_por_classe.png",
                "Figura 4 - Boxplots de km, veículos e pessoas por classe de gravidade "
                "(veículos e pessoas em escala logarítmica).",
            ),
            PageBreak(),
            Paragraph("4.1.3 Relações entre atributos numéricos", styles["heading2"]),
            _paragraph(
                "Na Figura 5, a correlação de Pearson mais relevante aparece entre número de veículos e número "
                "de pessoas envolvidas (r = 0,42), uma associação moderada e esperada - acidentes com mais "
                "veículos tendem a envolver mais pessoas. As demais correlações entre hora, km, veículos e "
                "pessoas são praticamente nulas (|r| ≤ 0,04). Como o alvo é categórico, a correlação de Pearson "
                "não se aplica a ele; a Figura 6 investiga a relação entre os atributos numéricos e a classe de "
                "outra forma.",
                styles,
            ),
            _figure(
                "correlacao_numericas.png",
                "Figura 5 - Matriz de correlação de Pearson entre os atributos numéricos de modelagem.",
            ),
            _paragraph(
                "A Figura 6 mostra a dispersão de quilômetro e pessoas envolvidas (amostra de até 12 mil "
                "acidentes, para manter a figura legível), colorida pela classe de gravidade real. As três "
                "classes aparecem sobrepostas por toda a extensão do quilômetro e da faixa de pessoas "
                "envolvidas, sem uma região claramente dominada por uma única classe - consistente com a "
                "correlação praticamente nula entre esses atributos numéricos e a gravidade observada na Figura "
                "5. Isso reforça que atributos de contexto categóricos, não os numéricos isolados, devem "
                "carregar o sinal mais relevante (Seção 4.1.5).",
                styles,
            ),
            _figure(
                "dispersao_km_pessoas.png",
                "Figura 6 - Relação entre quilômetro da rodovia e pessoas envolvidas, por classe de gravidade.",
            ),
            Paragraph("4.1.4 Padrões temporais", styles["heading2"]),
            _paragraph(
                "Na Figura 7, a maior parte dos registros ocorreu em pleno dia (18.793; 55,78%), seguida por "
                "plena noite (11.436; 33,94%); amanhecer e anoitecer somam juntos pouco mais de 10% dos casos. "
                "A proporção de acidentes fatais varia visivelmente entre fases: é maior no amanhecer (196 de "
                "1.652; 11,86%) e na plena noite (1.197 de 11.436; 10,47%) do que no anoitecer (126 de 1.813; "
                "6,95%) e, principalmente, no pleno dia (948 de 18.793; 5,04%) - mais que o dobro da taxa diurna. "
                "Essa diferença é maior do que qualquer correlação numérica encontrada na Figura 5, e é "
                "consistente com o que se esperaria de menor visibilidade e maior velocidade média fora do "
                "horário diurno.",
                styles,
            ),
            _figure(
                "fase_dia_por_classe.png",
                "Figura 7 - Classificação dos acidentes por fase do dia.",
            ),
            _paragraph(
                "Na Figura 8, domingo apresentou o maior número de acidentes (5.326), seguido de perto por "
                "sábado (5.237) e sexta-feira (5.231); terça-feira teve a menor contagem (4.227). O padrão "
                "sugere maior volume de acidentes do meio para o fim de semana, mas essa observação deve ser "
                "interpretada junto à exposição ao tráfego, que não está disponível na base.",
                styles,
            ),
            _figure(
                "acidentes_por_dia_semana.png",
                "Figura 8 - Quantidade de acidentes por dia da semana.",
            ),
            Paragraph("4.1.5 Gravidade por tipo de acidente", styles["heading2"]),
            _paragraph(
                "Os atributos numéricos de modelagem quase não distinguem as três classes (Figuras 4 a 6), o "
                "que levanta a pergunta se um atributo categórico carrega mais sinal. Na Figura 9, os oito tipos "
                "de acidente mais frequentes (de Queda de ocupante de veículo, 1.624 casos, a Colisão traseira, "
                "6.767 casos) são ordenados pela proporção de acidentes fatais dentro de cada tipo. Colisão "
                "frontal se destaca isoladamente: 30,65% dos seus 2.183 casos são fatais, mais de cinco vezes a "
                "proporção do segundo colocado (Colisão com objeto, 5,67%) e dez vezes a do tipo mais seguro "
                "(Colisão lateral mesmo sentido, 2,97%). Essa diferença é muito maior do que qualquer relação "
                "encontrada entre as variáveis numéricas (Figuras 5 e 6), e reforça a conclusão de que combinar "
                "atributos categóricos de contexto do acidente deve ser prioridade nos próximos modelos - e "
                "ajuda a explicar por que causa_acidente e tipo_acidente aparecem como atributos relevantes ao "
                "longo deste relatório (Seções 3.2 e 4.2).",
                styles,
            ),
            _figure(
                "gravidade_por_tipo_acidente.png",
                "Figura 9 - Composição das três classes dentro dos oito tipos de acidente mais frequentes.",
            ),
            Paragraph("4.1.6 Síntese da análise exploratória", styles["heading2"]),
            _paragraph(
                "A base apresenta volume suficiente e variedade de atributos para o problema proposto. O "
                "principal achado desta etapa é que atributos categóricos de contexto - como o tipo do acidente - "
                "carregam muito mais sinal sobre a gravidade do que os atributos numéricos isolados, cujas "
                "distribuições são muito parecidas entre as três classes (Seções 4.1.2 e 4.1.3). As principais "
                "decisões para a próxima etapa são: preservar o tratamento de leakage, tratar o desbalanceamento "
                "das classes com class_weight e com F1 macro como critério de seleção (não acurácia), manter os "
                "valores extremos para avaliação criteriosa e testar modelos capazes de combinar atributos "
                "numéricos, categóricos e temporais.",
                styles,
            ),
            Paragraph("4.1.7 Resultado da baseline", styles["heading2"]),
            _paragraph(
                "A baseline (Regressão Logística balanceada, Seção 3.2) foi avaliada na divisão estratificada "
                "80/20 do conjunto de modelagem (26.955 acidentes de treino, 6.739 de teste), obtendo acurácia "
                "de 57,92%, acurácia balanceada de 60,17% e F1 macro de 48,02%. A matriz de confusão mostra onde "
                "o modelo erra: dos 1.039 acidentes Sem Vítimas no teste, 648 são classificados corretamente, "
                "mas 298 são confundidos com Com Vítimas Feridas; dos 5.207 Com Vítimas Feridas, 2.952 são "
                "corretos, com 1.292 confundidos com Sem Vítimas e 963 com Com Vítimas Fatais; dos 493 Com "
                "Vítimas Fatais, apenas 303 são corretos, com 118 confundidos com Com Vítimas Feridas e 72 com "
                "Sem Vítimas - a classe mais rara e mais crítica é também a que o modelo mais confunde em termos "
                "relativos. Além da classe prevista, a baseline também expõe a probabilidade de cada uma das "
                "três classes para cada acidente de teste (predict_proba) - a resposta direta ao pedido da "
                "disciplina de reportar essa probabilidade, não só a classe vencedora. A Tabela 8 mostra as seis "
                "primeiras linhas de results/metrics/baseline_predicoes.csv como exemplo concreto: cada linha é "
                "um acidente do conjunto de teste, com a probabilidade estimada de pertencer a cada uma das três "
                "classes somando 100%. Mantivemos a Regressão Logística como baseline por ser simples e "
                "interpretável; os demais algoritmos individuais e os comitês são comparados a ela nas seções a "
                "seguir.",
                styles,
            ),
            KeepTogether(
                [
                    _table(
                        [
                            ["Classe real", "Classe prevista", "P(Sem Vítimas)", "P(C.V.Feridas)", "P(C.V.Fatais)"],
                            ["Com Vítimas Feridas", "Com Vítimas Feridas", "6,4%", "75,0%", "18,6%"],
                            ["Com Vítimas Feridas", "Sem Vítimas", "58,8%", "29,5%", "11,7%"],
                            ["Com Vítimas Feridas", "Com Vítimas Feridas", "30,1%", "56,7%", "13,3%"],
                            ["Sem Vítimas", "Com Vítimas Feridas", "21,0%", "53,1%", "25,9%"],
                            ["Com Vítimas Feridas", "Com Vítimas Fatais", "1,4%", "17,3%", "81,3%"],
                            ["Com Vítimas Fatais", "Com Vítimas Fatais", "3,4%", "8,6%", "88,0%"],
                        ],
                        [3.1 * cm, 3.3 * cm, 3.1 * cm, 3.1 * cm, 3.1 * cm],
                    ),
                    Spacer(1, 0.25 * cm),
                    Paragraph(
                        "Tabela 8 - Seis primeiros registros de teste da baseline com a probabilidade de cada "
                        "classe (predict_proba); as linhas 2 e 4 mostram previsões erradas, mas com a "
                        "probabilidade da classe real ainda competitiva, e a linha 5 mostra um erro confiante "
                        "(81,3% em Com Vítimas Fatais quando o real era Com Vítimas Feridas).",
                        styles["caption"],
                    ),
                ]
            ),
            Paragraph("4.2 Parte 2 - Algoritmos Individuais", styles["heading2"]),
            _paragraph(
                "A Tabela 9 reporta o desempenho, no conjunto de teste, dos quatro algoritmos individuais "
                "descritos na Seção 3.4, já com os hiperparâmetros escolhidos por validação cruzada (Tabela 4).",
                styles,
            ),
            KeepTogether(
                [
                    _table(
                        [
                            ["Algoritmo", "Acurácia", "F1 macro"],
                            ["Árvore de Decisão", "66,76%", "50,10%"],
                            ["Regressão Logística (baseline)", "57,92%", "48,02%"],
                            ["Rede Neural (MLP)", "79,70%", "45,88%"],
                            ["k-NN", "77,73%", "39,43%"],
                        ],
                        [6.3 * cm, 4.75 * cm, 4.75 * cm],
                    ),
                    Spacer(1, 0.25 * cm),
                    Paragraph(
                        "Tabela 9 - Desempenho dos algoritmos individuais no conjunto de teste, "
                        "ordenados pelo F1 macro (maior é melhor).",
                        styles["caption"],
                    ),
                ]
            ),
            _figure(
                "comparacao_algoritmos_individuais.png",
                "Figura 10 - Acurácia e F1 macro dos algoritmos individuais no conjunto de teste.",
            ),
            _paragraph(
                "A Árvore de Decisão teve o melhor F1 macro entre os quatro (50,10%), superando a própria "
                "baseline logística (48,02%), apesar de nenhum dos dois ter a maior acurácia simples - um "
                "exemplo direto de por que a acurácia isolada enganaria aqui (Seção 3.8): Rede Neural (79,70%) "
                "e k-NN (77,73%) têm acurácia bem mais alta que a Árvore e a baseline, mas F1 macro mais baixo "
                "(45,88% e 39,43%), sinal de que os dois acertam muito a classe majoritária (Com Vítimas "
                "Feridas, 77,26% da base) e falham desproporcionalmente nas duas classes minoritárias. O k-NN "
                "teve o pior F1 macro dos quatro: além de ser a técnica mais sensível à alta dimensionalidade "
                "gerada pelo one-hot encoding das variáveis categóricas de baixa cardinalidade (Seção 3.2), o "
                "hiperparâmetro escolhido (n_neighbors=11, o menor da grade ímpar testada) sugere que vizinhanças "
                "maiores diluiriam ainda mais as classes minoritárias dentro da vizinhança, dominada pela classe "
                "majoritária. Em conjunto, esses resultados reforçam a conclusão da Seção 4.1.6: o próximo ganho "
                "relevante deve vir de combinar modelos (comitês, Seções 3.5-3.7) ou de mais engenharia de "
                "atributos, não de testar mais algoritmos individuais isoladamente.",
                styles,
            ),
            Paragraph("4.3 Parte 3 - Comitês Homogêneos", styles["heading2"]),
            _paragraph(
                "A Tabela 10 reporta o desempenho dos dois comitês homogêneos (Seção 3.5) no mesmo conjunto de "
                "teste dos algoritmos individuais.",
                styles,
            ),
            KeepTogether(
                [
                    _table(
                        [
                            ["Comitê", "Acurácia", "F1 macro"],
                            ["Random Forest", "76,27%", "55,74%"],
                            ["Gradient Boosting", "79,97%", "47,79%"],
                        ],
                        [6.3 * cm, 4.75 * cm, 4.75 * cm],
                    ),
                    Spacer(1, 0.25 * cm),
                    Paragraph(
                        "Tabela 10 - Desempenho dos comitês homogêneos no conjunto de teste.",
                        styles["caption"],
                    ),
                ]
            ),
            _paragraph(
                "Comparado ao algoritmo individual que usa a mesma família (Árvore de Decisão, F1 macro 50,10%, "
                "Tabela 9), Random Forest melhora claramente o F1 macro para 55,74% (+11%) - o maior F1 macro "
                "entre todos os dez modelos avaliados neste relatório (Seção 4.6). Isso responde diretamente a "
                "uma das perguntas da Introdução: combinar muitas árvores (bagging) reduz a variância de um "
                "único estimador de árvore, que sozinho é instável, especialmente nas classes minoritárias. "
                "Gradient Boosting, apesar de ter a maior acurácia simples entre todos os dez modelos (79,97%), "
                "tem F1 macro bem mais baixo que Random Forest (47,79% contra 55,74%) - o mesmo padrão observado "
                "na Rede Neural e no k-NN (Seção 4.2): sem class_weight disponível nessa classe do scikit-learn, "
                "Gradient Boosting tende a maximizar o acerto na classe majoritária em vez de equilibrar as "
                "três, o que infla a acurácia sem beneficiar igualmente as classes minoritárias.",
                styles,
            ),
            Paragraph("4.4 Parte 4 - Comitês Heterogêneos", styles["heading2"]),
            _paragraph(
                "A Tabela 11 reporta o desempenho do comitê heterogêneo (Seção 3.6) nas duas estratégias de "
                "combinação testadas.",
                styles,
            ),
            KeepTogether(
                [
                    _table(
                        [
                            ["Estratégia", "Acurácia", "F1 macro"],
                            ["Pesos iguais", "78,20%", "54,21%"],
                            ["Pesos por F1 macro", "77,74%", "54,82%"],
                        ],
                        [6.3 * cm, 4.75 * cm, 4.75 * cm],
                    ),
                    Spacer(1, 0.25 * cm),
                    Paragraph(
                        "Tabela 11 - Desempenho do comitê heterogêneo no conjunto de teste, por estratégia de "
                        "combinação.",
                        styles["caption"],
                    ),
                ]
            ),
            _paragraph(
                "As duas estratégias de combinação têm desempenho parecido, com uma pequena vantagem de F1 "
                "macro para os pesos por F1 macro (54,82% contra 54,21%) às custas de uma acurácia levemente "
                "menor - esperado, já que essa estratégia dá mais peso à Árvore de Decisão (F1 macro individual "
                "mais alto, Tabela 9) e menos ao k-NN (o mais fraco), reequilibrando a combinação em favor das "
                "classes minoritárias. Em relação aos algoritmos individuais, o comitê heterogêneo melhora sobre "
                "três dos quatro (Regressão Logística, k-NN e, por pouco, a Rede Neural), mas não supera a "
                "Árvore de Decisão sozinha (F1 macro 50,10%, Tabela 9) nem o comitê homogêneo Random Forest "
                "(55,74%, Tabela 10) - a votação suave, mesmo ponderada, ainda dilui o sinal da Árvore de Decisão "
                "com o sinal mais fraco do k-NN e da Rede Neural em cada previsão, em vez de aprender quando "
                "confiar mais em cada um, o que motiva testar o stacking a seguir (Seção 4.5).",
                styles,
            ),
            Paragraph("4.5 Parte 5 - Comitê de Stacking", styles["heading2"]),
            _paragraph(
                "A Tabela 12 reporta o desempenho do comitê de stacking (Seção 3.7) nas duas variações testadas.",
                styles,
            ),
            KeepTogether(
                [
                    _table(
                        [
                            ["Estratégia", "Acurácia", "F1 macro"],
                            ["Sem passthrough", "60,14%", "49,29%"],
                            ["Com passthrough", "59,12%", "48,69%"],
                        ],
                        [6.3 * cm, 4.75 * cm, 4.75 * cm],
                    ),
                    Spacer(1, 0.25 * cm),
                    Paragraph(
                        "Tabela 12 - Desempenho do comitê de stacking no conjunto de teste, por variação.",
                        styles["caption"],
                    ),
                ]
            ),
            _paragraph(
                "Ao contrário do que se esperaria da técnica mais sofisticada entre as testadas neste relatório, "
                "o stacking teve o pior F1 macro entre os quatro grupos de modelos (49,29% sem passthrough, "
                "48,69% com passthrough) - abaixo dos dois comitês homogêneos e heterogêneos, e muito perto da "
                "própria baseline (48,02%, Tabela 9). Dar ao meta-modelo acesso também às features originais "
                "(com passthrough) piorou ligeiramente o resultado em vez de melhorá-lo, sugerindo que esses "
                "atributos extras não trouxeram sinal novo para o meta-modelo além do que as quatro "
                "probabilidades já carregavam, só mais parâmetros para ajustar com a mesma quantidade de dados "
                "de validação cruzada interna (cv=3). Uma hipótese para o desempenho abaixo do esperado é que o "
                "meta-modelo (uma Regressão Logística) tem a mesma limitação de fronteira aproximadamente linear "
                "da baseline (Seção 2.1), e pode não estar conseguindo aprender uma combinação não linear das "
                "quatro probabilidades que supere a votação suave ponderada (Seção 4.4); testar um meta-modelo "
                "não linear (por exemplo, uma Árvore de Decisão rasa) ou um cv interno maior fica como trabalho "
                "futuro (Seção 5).",
                styles,
            ),
            Paragraph("4.6 Comparação Geral dos Resultados", styles["heading2"]),
            _paragraph(
                "A Figura 11 e a Tabela 13 reúnem os dez modelos avaliados neste relatório - quatro algoritmos "
                "individuais (Seção 4.2), dois comitês homogêneos (Seção 4.3), duas estratégias de comitê "
                "heterogêneo (Seção 4.4) e duas variações de comitê de stacking (Seção 4.5) - ordenados pelo F1 "
                "macro no mesmo conjunto de teste.",
                styles,
            ),
            _figure(
                "comparacao_geral_modelos.png",
                "Figura 11 - Comparação geral de acurácia e F1 macro entre algoritmos individuais, comitês "
                "homogêneos, heterogêneos e de stacking, no conjunto de teste.",
            ),
            KeepTogether(
                [
                    _table(
                        [
                            ["Modelo", "Grupo", "Acurácia", "F1 macro"],
                            ["Random Forest", "Comitê homogêneo", "76,27%", "55,74%"],
                            ["Comitê Heterogêneo (pesos por F1 macro)", "Comitê heterogêneo", "77,74%", "54,82%"],
                            ["Comitê Heterogêneo (pesos iguais)", "Comitê heterogêneo", "78,20%", "54,21%"],
                            ["Árvore de Decisão", "Individual", "66,76%", "50,10%"],
                            ["Comitê Stacking (sem passthrough)", "Comitê stacking", "60,14%", "49,29%"],
                            ["Comitê Stacking (com passthrough)", "Comitê stacking", "59,12%", "48,69%"],
                            ["Regressão Logística (baseline)", "Individual", "57,92%", "48,02%"],
                            ["Gradient Boosting", "Comitê homogêneo", "79,97%", "47,79%"],
                            ["Rede Neural (MLP)", "Individual", "79,70%", "45,88%"],
                            ["k-NN", "Individual", "77,73%", "39,43%"],
                        ],
                        [5.2 * cm, 3.9 * cm, 3.1 * cm, 3.1 * cm],
                    ),
                    Spacer(1, 0.25 * cm),
                    Paragraph(
                        "Tabela 13 - Comparação geral dos dez modelos avaliados, ordenados pelo F1 macro no "
                        "conjunto de teste.",
                        styles["caption"],
                    ),
                ]
            ),
            _paragraph(
                "Considerando o F1 macro - a métrica que não favorece a classe majoritária -, Random Forest "
                "(55,74%) é o melhor modelo entre os dez avaliados, superando inclusive os dois comitês "
                "heterogêneos (54,21% e 54,82%) que combinam quatro algoritmos diferentes, e com folga sobre o "
                "comitê de stacking (48,69% a 49,29%), apesar de ser a técnica mais sofisticada testada (Seção "
                "4.5). Em acurácia simples, porém, o ranking muda bastante: Gradient Boosting (79,97%) e a Rede "
                "Neural (79,70%) lideram, mas ambos com F1 macro bem mais baixo (47,79% e 45,88%) - reforçando, "
                "em escala, o ponto da Seção 3.8 de que a acurácia isolada não deve guiar a escolha do melhor "
                "modelo neste problema desbalanceado. O comitê de stacking, a única técnica entre os dez modelos "
                "que precisaria de dados suficientes para aprender uma combinação não trivial, parece ter sido "
                "a mais penalizada pelo desbalanceamento das classes e pela validação cruzada interna com "
                "poucos folds (cv=3) - um resultado que motiva revisão em trabalho futuro (Seção 5), não uma "
                "conclusão definitiva sobre a técnica. A Tabela 14 repete a demonstração de predict_proba da "
                "Seção 4.1.7 (Tabela 8), agora para o modelo vencedor (Random Forest) no conjunto de teste - "
                "seis primeiras linhas de results/metrics/melhor_modelo_predicoes.csv.",
                styles,
            ),
            KeepTogether(
                [
                    _table(
                        [
                            ["Classe real", "Classe prevista", "P(Sem Vítimas)", "P(C.V.Feridas)", "P(C.V.Fatais)"],
                            ["Com Vítimas Feridas", "Com Vítimas Feridas", "6,0%", "92,0%", "2,0%"],
                            ["Com Vítimas Feridas", "Com Vítimas Feridas", "27,5%", "64,0%", "8,5%"],
                            ["Com Vítimas Feridas", "Com Vítimas Feridas", "8,5%", "78,0%", "13,5%"],
                            ["Sem Vítimas", "Com Vítimas Feridas", "14,5%", "79,0%", "6,5%"],
                            ["Com Vítimas Feridas", "Com Vítimas Fatais", "2,0%", "35,0%", "63,0%"],
                            ["Com Vítimas Fatais", "Com Vítimas Fatais", "2,0%", "27,5%", "70,5%"],
                        ],
                        [3.1 * cm, 3.3 * cm, 3.1 * cm, 3.1 * cm, 3.1 * cm],
                    ),
                    Spacer(1, 0.25 * cm),
                    Paragraph(
                        "Tabela 14 - Seis primeiros registros de teste do melhor modelo geral (Random Forest) "
                        "com a probabilidade de cada classe (predict_proba); comparado à Tabela 8 (baseline), as "
                        "probabilidades da classe vencedora tendem a ser mais extremas (ex. 92,0% na primeira "
                        "linha, contra 75,0% na baseline para um caso parecido), condizente com o F1 macro mais "
                        "alto do Random Forest.",
                        styles["caption"],
                    ),
                ]
            ),
            _paragraph(
                "Comparando com a literatura (Seção 2.2): Mafort e Kappel (2025) obtiveram 73,85% de acurácia "
                "com Regressão Logística em um problema binário (grave/não-grave); nossa Regressão Logística, no "
                "problema de três classes mais desbalanceadas deste projeto, chega a 57,92% de acurácia e 48,02% "
                "de F1 macro - um desempenho mais modesto, mas esperado, já que distinguir três classes "
                "(incluindo a rara Com Vítimas Fatais, 7,32%) é estruturalmente mais difícil do que distinguir "
                "duas. Scholz e Pinheiro (2023), também em um problema binário mas com desbalanceamento "
                "comparável ao nosso (85,68%/14,31% deles, contra a classe Com Vítimas Fatais com 7,32% aqui), "
                "reportam F1-score de até 61% (Naive Bayes) nesse cenário mais simples; nosso melhor F1 macro "
                "(55,74%, Random Forest) fica na mesma ordem de grandeza, apesar do problema aqui ter uma classe "
                "a mais e ser avaliado pela média macro entre as três, não pelo F1 de uma única classe positiva. "
                "A comparação direta entre os três trabalhos é limitada pelas diferenças de unidade de análise, "
                "número de classes e período/recorte geográfico da base, mas sugere que o desempenho obtido aqui "
                "é consistente com a dificuldade conhecida do problema, não anormalmente baixo.",
                styles,
            ),
            Paragraph("5 Conclusão", styles["heading1"]),
            _paragraph(
                "Este trabalho apresentou uma análise experimental sobre a classificação da gravidade de "
                "acidentes em rodovias federais brasileiras, usando a base DataTran 2026 da PRF, mantendo as "
                "três categorias originais publicadas pela PRF (Sem Vítimas, Com Vítimas Feridas, Com Vítimas "
                "Fatais) como alvo e expondo, para cada acidente, a probabilidade de cada uma das três categorias "
                "(predict_proba) além da classe prevista.",
                styles,
            ),
            _paragraph(
                "A análise exploratória (Seção 4.1) mostrou que as três classes são fortemente desbalanceadas "
                "(77,26% / 15,42% / 7,32%) e que atributos categóricos de contexto - especialmente o tipo de "
                "acidente - carregam muito mais sinal sobre a gravidade do que os atributos numéricos isolados "
                "(hora, quilômetro, veículos, pessoas), cujas distribuições são muito parecidas entre as três "
                "classes.",
                styles,
            ),
            _paragraph(
                "Os algoritmos individuais (Seção 4.2) indicaram que a Árvore de Decisão tem o melhor F1 macro "
                "entre os quatro avaliados, superando a própria baseline logística, enquanto Rede Neural e k-NN, "
                "apesar de maior acurácia simples, têm F1 macro mais baixo por favorecerem a classe majoritária. "
                "Os comitês homogêneos (Seção 4.3) confirmaram que combinar múltiplas árvores melhora claramente "
                "sobre uma única Árvore de Decisão, com Random Forest alcançando o melhor F1 macro deste "
                "relatório (55,74%). O comitê heterogêneo (Seção 4.4) apresentou uma melhoria parcial sobre os "
                "algoritmos individuais mais fracos, mas não superou Random Forest; e o comitê de stacking "
                "(Seção 4.5), apesar de ser a técnica de combinação mais sofisticada testada, teve o pior "
                "desempenho entre os quatro grupos de modelos - um resultado que motiva revisão da configuração "
                "do meta-modelo, não uma conclusão definitiva sobre a técnica.",
                styles,
            ),
            _paragraph(
                "De maneira geral, os resultados indicam que Random Forest oferece o melhor equilíbrio entre "
                "desempenho e robustez entre as dez configurações testadas, respondendo às perguntas de pesquisa "
                "estabelecidas na Introdução: a base tem forte desbalanceamento entre as três classes e sinal "
                "concentrado em atributos categóricos; a Árvore de Decisão é o melhor algoritmo individual por "
                "F1 macro; comitês homogêneos melhoram claramente sobre modelos individuais da mesma família; "
                "comitês heterogêneos trazem uma melhoria parcial, mas não superam o melhor comitê homogêneo; e "
                "o stacking, apesar da expectativa inicial, não superou nenhuma das outras estratégias de comitê "
                "nesta configuração.",
                styles,
            ),
            _paragraph(
                "Como trabalhos futuros, podem ser investigados: um meta-modelo não linear ou um cv interno "
                "maior para o comitê de stacking, já que o resultado obtido aqui (Seção 4.5) ficou abaixo do "
                "esperado para a técnica; a repetição dos experimentos com sementes aleatórias diferentes para "
                "medir a variabilidade dos resultados (Seção 3.9); testar SMOTE e SMOTEENN também nos "
                "algoritmos de árvore e nos comitês (Seções 3.4 a 3.6), não só na Regressão Logística (Seção "
                "3.2, onde não superaram o peso balanceado por classe); e a avaliação do pipeline em outras "
                "bases ou períodos, para verificar se os achados se mantêm fora do recorte de 2026 utilizado "
                "aqui.",
                styles,
            ),
            Paragraph("Referências", styles["heading1"]),
            _paragraph(
                "POLÍCIA RODOVIÁRIA FEDERAL. Dados abertos da PRF. Disponível em: "
                "https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf. "
                "Acesso em: 30 set. 2026.",
                styles,
            ),
            _paragraph(
                "BASE DATATRAN 2026. Arquivo disponibilizado pela Polícia Rodoviária Federal. "
                "Recorte utilizado: acidentes registrados de janeiro a julho de 2026.",
                styles,
            ),
            _paragraph(
                "SCHOLZ, J. C. W.; PINHEIRO, Y. P. Prevendo a gravidade de acidentes rodoviários no Brasil: a "
                "influência do ambiente e características do veículo. 2023. Trabalho de Conclusão de Curso "
                "(Graduação em Engenharia de Computação) - Universidade Tecnológica Federal do Paraná. "
                "Orientador: Thiago Henrique da Silva.",
                styles,
            ),
            _paragraph(
                "MAFORT, E. V.; KAPPEL, M. A. A. Técnicas de Aprendizado de Máquina para Predição de Gravidade "
                "de Acidentes em Rodovias do Estado do Rio de Janeiro. Revista Eletrônica de Iniciação "
                "Científica em Computação, v. 23, n. 1, 2025. DOI: 10.5753/reic.2025.6274.",
                styles,
            ),
            _paragraph(
                "MICCI-BARRECA, D. A preprocessing scheme for high-cardinality categorical attributes in "
                "classification and prediction problems. SIGKDD Explorations Newsletter, v. 3, n. 1, p. 27-32, "
                "2001. DOI: 10.1145/507533.507538.",
                styles,
            ),
            _paragraph(
                "CHAWLA, N. V.; BOWYER, K. W.; HALL, L. O.; KEGELMEYER, W. P. SMOTE: Synthetic Minority "
                "Over-sampling Technique. Journal of Artificial Intelligence Research, v. 16, p. 321-357, 2002. "
                "DOI: 10.1613/jair.953.",
                styles,
            ),
        ]
    )

    document.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    return OUTPUT


if __name__ == "__main__":
    report = build_report()
    print(f"Relatório gerado em: {report}")
