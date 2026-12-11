# Treinamento de modelos territoriais

Esta etapa compara Random Forest e XGBoost para estimar a probabilidade de uma célula não urbanizada tornar-se urbanizada dentro de uma janela de cinco anos.

## Contrato do dataset

O CSV deve conter uma linha por célula geográfica e, no mínimo:

- `cell_id`: identificador único da célula.
- `spatial_group`: identificador de um bloco/região para validação espacial.
- `observation_year`: ano inicial da janela histórica de cinco anos (por exemplo, 2015 representa 2015→2020).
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

Quando `observation_year` estiver presente, o teste usa o período mais recente e o treinamento usa períodos anteriores. Com `spatial_group`, o teste também separa regiões inteiras que não aparecem no treinamento, formando um holdout temporal e espacial. Isso é mais rigoroso que uma divisão aleatória. Se não houver coluna temporal, o script usa validação espacial. Para desativar uma dimensão explicitamente, use `--time-column ""` ou `--group-column ""`.

## Métricas

O treinamento registra os períodos usados em treino e teste, a estratégia de validação, ROC-AUC, Average Precision, precisão, recall, F1 e acurácia. O período de teste deve ser confrontado com os mapas anuais oficiais do MapBiomas que deram origem ao alvo. Para classes desbalanceadas, dê atenção especial a Average Precision, recall e precisão. Compare modelos no mesmo conjunto de teste e não escolha apenas pela acurácia.

## Limitações

- O repositório ainda não contém o dataset histórico necessário; nenhum modelo real está treinado.
- A previsão é experimental e não substitui instrumentos oficiais de planejamento urbano.
- A validação espacial é o primeiro baseline. A evolução metodológica deverá incluir validação temporal com janelas históricas sucessivas e teste externo.
- As variáveis devem ser calculadas sem usar informação posterior à data de referência, evitando vazamento temporal.
- A probabilidade estimada depende da calibração do modelo e da representatividade dos dados.
