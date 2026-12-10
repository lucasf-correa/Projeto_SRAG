# Projeto 3 — Do dado bruto ao dashboard
Projeto Integrador I — Engenharia de Computação / Unipampa.

Equipe: preencher os três integrantes.

## Objetivo e fonte
Pipeline Medallion de registros SRAG de 2019 a 2026.
Fonte: https://dadosabertos.saude.gov.br/dataset/srag-2019-a-2026
Versões fixas: 23/03/2026 (2019–2024), 30/11/2026 (2025–2026).

## Execução
Python 3.11 ou 3.12 recomendado. Na raiz do projeto:

```sh
python -m pip install -r requirements.txt
jupyter notebook
```

Execute os notebooks 01, 02 e 03 nessa ordem, após validação de cada marco pelo professor. Alternativamente, na raiz:

```sh
python -m src.bronze
python -m src.silver
python -m src.gold
python -m streamlit run app.py
```

A coleta exige internet, espaço em disco e tempo de processamento. Os dados brutos e tratados volumosos não são enviados ao Git; são regenerados pelos notebooks. Versionar código, documentação, notebooks e tabelas Gold reais após execução. Se o professor exigir os arquivos volumosos no repositório, combinar estratégia de armazenamento.

## Perguntas
1. Quantos registros existem em cada ano da base?
2. Como os registros se distribuem por UF de notificação em cada ano?

## Decisões
Bronze: download binário sem transformação, tamanho e SHA-256 registrados, oito arquivos obrigatórios. Silver: seleção de campos pertinentes, preservando todos os registros; UF de notificação padronizada, datas convertidas para ISO, ausências e valores inválidos contabilizados. Códigos permanecem textuais. ANO_ARQUIVO é inteiro. CSV não preserva tipos intrínsecos. Gold: contagem de linhas por ano da base e UF de notificação, incluindo categoria não informada; conciliação dos totais. Dashboard: leitura exclusiva da Gold, visualização e filtro por ano.

## Critérios de aceite
- Bronze: oito arquivos, fonte e hashes registrados, notebook executável.
- Silver: origem conferida, transformações e ausências documentadas, nenhuma exclusão de linhas.
- Gold: duas tabelas agregadas e totais reconciliados com Silver.
- Dashboard: tabelas Gold, gráficos, filtro e ressalvas de interpretação.

## Limitações
Contagem de registros não equivale a casos únicos, incidência ou risco. Ano da base não é necessariamente ano de notificação. UF de notificação não equivale à residência. Não há deduplicação ou imputação. Os dados de 2026 são parciais e sujeitos a revisão. As datas de notificação são interpretadas no formato brasileiro DD/MM/AAAA; valores incompatíveis são contabilizados e mantidos ausentes na Silver. Conferir formato e codificação com os arquivos reais antes do aceite. Reexecutar as etapas seguintes sempre que uma camada anterior for atualizada. Os gates acadêmicos dependem da aprovação do professor, não apenas dos testes do código.
