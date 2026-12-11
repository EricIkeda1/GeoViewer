# Treinamento de modelos territoriais

Esta etapa compara Random Forest e XGBoost para estimar a probabilidade de uma célula não urbanizada tornar-se urbanizada dentro de uma janela de cinco anos.

## Contrato do dataset

O CSV deve conter uma linha por célula geográfica e, no mínimo:

- `cell_id`: identificador único da célula.
- `spatial_group`: identificador de um bloco/região para validação espacial.
- `urbanized_within_5y`: alvo binário (1 = transição observada para urbano dentro de cinco anos; 0 = não houve transição).
- Variáveis explicativas medidas no início da janela: distância às vias, distância ao tecido urbano, declividade, uso/cobertura do solo, densidade urbana vizinha etc.

O alvo não deve ser inferido da base cartográfica atual. Ele precisa ser construído comparando mapas históricos de uso e cobertura do solo em datas conhecidas. Exclua células que já eram urbanizadas no início da janela, quando o objetivo for prever expansão sobre áreas não urbanizadas.

## Treinamento

Na pasta `backend`, crie um ambiente virtual, instale as dependências e execute:

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python ml/train.py --data ../data/processed/urban_growth_training.csv
```

A validação espacial agrupa células por região, reduzindo o vazamento causado pela proximidade geográfica. Se a coluna `spatial_group` não existir, o script falha. Para uma divisão aleatória (apenas em experimentos exploratórios), informe `--group-column ""`.

## Métricas

O treinamento registra ROC-AUC, Average Precision, precisão, recall, F1 e acurácia. Para classes desbalanceadas, dê atenção especial a Average Precision, recall e precisão. Compare modelos no mesmo conjunto de teste e não escolha apenas pela acurácia.

## Limitações

- O repositório ainda não contém o dataset histórico necessário; nenhum modelo real está treinado.
- A previsão é experimental e não substitui instrumentos oficiais de planejamento urbano.
- A validação espacial é o primeiro baseline. A evolução metodológica deverá incluir validação temporal com janelas históricas sucessivas e teste externo.
- As variáveis devem ser calculadas sem usar informação posterior à data de referência, evitando vazamento temporal.
- A probabilidade estimada depende da calibração do modelo e da representatividade dos dados.
