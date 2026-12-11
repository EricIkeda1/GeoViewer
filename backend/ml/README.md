# IA de previsão da expansão urbana

O GeoViewer usa classificação supervisionada para estimar quais células atualmente não urbanizadas têm maior probabilidade de se tornarem urbanizadas em um horizonte de até cinco anos. A saída é uma projeção experimental, não uma previsão oficial de edificações.

## Fluxo completo
1. Obtenha camadas anuais de área urbana e água do MapBiomas e prepare os GeoJSONs em `frontend/public/data/urban` e `frontend/public/data/water`.
2. Gere amostras históricas em uma grade de 250 m usando apenas variáveis conhecidas no início de cada janela.
3. Treine e compare Random Forest e XGBoost com holdout temporal e espacial.
4. Gere uma projeção para 2030 em três cenários: controlado, tendência e acelerado.
5. Abra o ano futuro na linha do tempo e alterne os cenários no seletor.

## 1. Preparar dados históricos
Na pasta `backend`, com o ambiente virtual ativado:
```powershell
python ml/prepare_training_data.py --years all
```
O script procura pares de anos separados por cinco anos (por exemplo, 2015→2020). Para obter mais janelas de treino, exporte as camadas anuais do MapBiomas, não somente anos de cinco em cinco anos. O limite municipal é obtido do GeoJSON local; se ele não existir, o script usa o download oficial do IBGE.

## 2. Treinar e avaliar
```powershell
pip install -r requirements.txt
python ml/train.py --data data/processed/urban_growth_training.csv
```
Os pipelines são salvos em `artifacts/random_forest.joblib` e `artifacts/xgboost.joblib`; as métricas ficam em `artifacts/model_metadata.json`. A seleção automática usa a maior Average Precision no holdout temporal/espacial. O dataset precisa conter as classes 0 e 1.

## 3. Gerar cenários
```powershell
python ml/generate_forecast.py --base-year 2025 --year 2030 --scenario trend
python ml/generate_forecast.py --base-year 2025 --year 2030 --scenario controlled
python ml/generate_forecast.py --base-year 2025 --year 2030 --scenario accelerated
```
Os GeoJSONs são gravados em `frontend/public/data/urban/forecast/`. O cenário de tendência também gera `urban_2030.geojson`, usado como padrão pela API.

Os cenários controlado e acelerado ajustam as chances (odds) do classificador em torno da tendência. São hipóteses de cenário, não modelos independentes nem políticas urbanísticas reais.

## Variáveis
- Fração da célula já urbanizada no ano-base.
- Densidade urbana em raio de 1 km.
- Distância ao tecido urbano existente.
- Fração de água e distância à água.

A grade usa EPSG:31982 para medições em metros e é exportada para EPSG:4326. A classe-alvo compara cobertura urbana observada em duas datas históricas e exclui células já urbanizadas no início.

## API e interface
- `GET /model/status`: estado do treinamento e métricas.
- `GET /timeline/2030?scenario=trend`
- `GET /timeline/2030?scenario=controlled`
- `GET /timeline/2030?scenario=accelerated`

O seletor aparece na linha do tempo para anos posteriores a 2025. As feições carregam probabilidade, cenário, ano-base, ano projetado e modelo.

## Limitações
- Sem camadas históricas locais e modelo treinado, não haverá projeção; a interface não inventa dados.
- A grade de 250 m modela tendência territorial, não lotes ou edifícios individuais.
- O modelo ainda não incorpora zoneamento, plano diretor, licenças, infraestrutura futura, preço da terra ou decisões políticas.
- Água é variável de contexto, não máscara legal de proteção. Para planejamento, adicionar APP, declividade, zoneamento e áreas protegidas oficiais.
- Probabilidade é estimativa associativa; não significa que uma obra será construída.
- A camada futura é projeção experimental e deve permanecer visualmente distinta das observações históricas.