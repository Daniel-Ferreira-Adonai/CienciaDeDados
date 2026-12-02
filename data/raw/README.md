# Dados brutos

O arquivo bruto não é versionado no GitHub. Para reproduzir a análise:

1. Baixe `datatran2026.csv` pelo [Google Drive da equipe](https://drive.google.com/file/d/1A3IirNm0AzRaSosA1IS94DOVmvKsn0Ol/view).
2. Salve-o exatamente neste diretório com o nome `datatran2026.csv`.
3. Execute, na raiz do repositório:

   ```bash
   python scripts/run_eda.py
   ```

O pipeline aceita a codificação original `cp1252` e o separador `;`. O arquivo deve permanecer local e ignorado pelo Git; não faça `git add -f` desse CSV.

Fonte temática: [dados abertos da Polícia Rodoviária Federal (PRF)](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf). O recorte atualmente utilizado cobre janeiro a julho de 2026.

## Arquivos opcionais (balanceamento com dados reais)

`scripts/run_balanceamento_dados_reais.py` (Seção 3.2 do relatório) compara aumentar o treino com acidentes reais "Com Vítimas Fatais" de outros anos, em vez de dados sintéticos (SMOTE). Esse script precisa de dois arquivos adicionais, baixados do mesmo portal da PRF, variação "Agrupados por Ocorrência":

- `datatran2025.csv`
- `datatran2024.csv`

Mesmo formato e codificação do `datatran2026.csv` (CSV com separador `;`, codificação `cp1252`). Sem esses dois arquivos, os demais scripts do projeto funcionam normalmente.

## Arquivo opcional (atributos de veículo e pessoa)

`scripts/run_atributos_veiculo.py` (Seção 3.2/4.3.2 do relatório) demonstra o ganho de somar atributos de veículo e pessoa (idade, ano de fabricação, presença de moto/pedestre), inspirado em Scholz e Pinheiro (2023). Precisa de:

- `acidentes2026.csv`: variação "Agrupados por Pessoa" da PRF (mesmo portal, mesmo recorte de 2026) - uma linha por pessoa envolvida, não por acidente.

Sem esse arquivo, os demais scripts do projeto funcionam normalmente.

## Arquivos opcionais (combinação final: atributos de veículo + dados reais de outros anos)

`scripts/run_atributos_veiculo_dados_reais.py` e `scripts/run_mitigacao_fatal_demais.py` (Seção 4.3.3 do relatório) testam somar ao treino os atributos de veículo/pessoa também dos anos de aumento (Seção 3.2), não só de 2026. Precisam de, além dos arquivos já citados acima:

- `acidentes2024.csv`: variação "Agrupados por Pessoa" de 2024.
- `acidentes2025.csv`: variação "Agrupados por Pessoa" de 2025.

Mesmo formato dos demais (CSV com separador `;`, codificação `cp1252`). Sem esses dois arquivos, os demais scripts do projeto funcionam normalmente.
