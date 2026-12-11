# Coleta de dados oficiais

## MapBiomas - urbanização anual

O script `fetch_mapbiomas.py` consulta o produto oficial **MapBiomas Collection 11 - Cobertura 30 m** pelo Google Earth Engine e recorta a análise ao limite municipal oficial do IBGE (Malha Municipal 2025), baixado e filtrado pelo módulo `ibge_boundary.py`.

- Período disponível configurado: 1985 a 2025.
- Classe urbana: código 24.
- Unidade da estatística: hectares.
- Limite territorial: município de Ibiporã, código IBGE 4109807 (Malha Municipal 2025).
- Saídas: série anual de área urbanizada em CSV e metadados JSON.
- Opcional: exportação dos rasters anuais GeoTIFF para o Google Drive.

### Pré-requisitos

1. Python 3.11 ou superior recomendado.
2. Conta Google com acesso ao Google Earth Engine.
3. Projeto Google Cloud habilitado para Earth Engine.
4. Instalar dependências:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Configurar o projeto Earth Engine

Copie `backend/.env.example` para `backend/.env` e preencha `EE_PROJECT_ID` com o ID do projeto Google Cloud registrado no Earth Engine. O arquivo `.env` é ignorado pelo Git e não deve ser enviado ao repositório. Instale as dependências com `pip install -r requirements.txt`.

Na primeira execução, o script solicitará a autenticação da sua conta Google pelo fluxo do Earth Engine. Não coloque API Keys, Client Secrets OAuth ou arquivos de credenciais no `.env` para essa autenticação local.

### Baixar e gerar o limite municipal de Ibiporã

Com o ambiente virtual ativado e as dependências instaladas, execute a partir da pasta `backend`:

```powershell
python data_sources/ibge_boundary.py
```

O módulo baixa o arquivo oficial `PR_Municipios_2025.zip` do FTP do IBGE, seleciona Ibiporã pelo código 4109807, converte a geometria para EPSG:4326 e gera:

- `data/raw/ibge/ibipora_4109807.geojson`
- `frontend/public/data/ibipora.geojson`

O ZIP e os arquivos brutos permanecem em `data/raw/ibge/municipios_pr` e não devem ser enviados ao Git. O GeoJSON do frontend é gerado localmente pelo comando.

Fonte direta: [IBGE — Malha Municipal 2025, Paraná](https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_municipais/municipio_2025/UFs/PR/PR_Municipios_2025.zip).

### Consultar a série histórica

```powershell
python data_sources/fetch_mapbiomas.py
```

Para também iniciar a exportação dos mapas anuais ao Google Drive:

```powershell
python data_sources/fetch_mapbiomas.py --export-rasters
```

Na primeira execução, o Earth Engine solicitará autenticação. As exportações GeoTIFF são tarefas do Google Earth Engine e precisam ser acompanhadas no painel Tasks do Code Editor ou na interface de tarefas da conta.

### Fontes oficiais

- [MapBiomas - Urbanização Anual](https://brasil.mapbiomas.org/iniciativas-e-produtos/cobertura-e-uso-da-terra/areas-urbanizadas/urbanizacao-anual/)
- [Plataforma MapBiomas](https://plataforma.brasil.mapbiomas.org/)
- [IBGE - Malhas de Setores e divisões territoriais](https://www.ibge.gov.br/geociencias/organizacao-do-territorio.html)
- [Prefeitura de Ibiporã - Formulários, mapas e legislação urbanística](https://www.ibipora.pr.gov.br/pagina/1537_Formularios-e-Requerimentos.html)

## Como será feita a comparação

A série CSV permite comparar a área urbanizada observada oficialmente ano a ano e medir a variação histórica. Os rasters são necessários para identificar quais células passaram de não urbanizadas para urbanizadas e montar amostras de treinamento.

A comparação dos modelos deverá usar períodos históricos separados: treinar com períodos antigos e testar em um período posterior que não foi usado no treinamento. As previsões para esse período serão confrontadas com o mapa MapBiomas correspondente, usando precision, recall, F1, ROC-AUC, Average Precision e matriz de confusão.

**Importante:** a área municipal agregada não substitui a validação espacial por pixel/célula. MapBiomas é uma referência temática independente para o projeto, mas também possui incerteza de classificação. O resultado deve registrar coleção, ano, resolução, classe e data de coleta.


## Camadas vetoriais históricas: ocupação urbana e água

O script `export_mapbiomas_historical_layers.py` exporta polígonos anuais para o Google Drive a partir da imagem multibanda oficial da Coleção 11:

- `urban`: classe 24 (área urbanizada);
- `water`: classe 33 (rio, lago e oceano; não inclui aquicultura);
- intervalo: 1985–2025;
- resolução de origem: 30 m;
- recorte: limite municipal de Ibiporã (IBGE 4109807).

Para exportar toda a série de ambas as camadas:

```powershell
python data_sources/export_mapbiomas_historical_layers.py --years all
```

Para testar primeiro em alguns anos:

```powershell
python data_sources/export_mapbiomas_historical_layers.py --years 1985,1995,2005,2015,2025
```

As tarefas são executadas no Earth Engine e gravam GeoJSONs na pasta do Google Drive informada em `--drive-folder`. A exportação é assíncrona; acompanhe as tarefas no painel Tasks. Baixe os arquivos concluídos para `backend/data/raw/mapbiomas_exports/` e execute:

```powershell
python data_sources/prepare_mapbiomas_geojson.py
```

O preparador organiza os arquivos em `frontend/public/data/urban/urban_ANO.geojson` e `frontend/public/data/water/water_ANO.geojson`. O frontend carrega as duas camadas pelo ano selecionado na linha do tempo. Se só alguns anos forem exportados, os anos sem arquivo permanecerão sem camada; não haverá interpolação inventada.

### Limites importantes

A classe de água representa pixels classificados como rio, lago e oceano no produto de cobertura e uso da terra. Corpos estreitos ou pequenos podem não ser detectados na resolução de 30 m, e a classificação anual não substitui uma base hidrográfica cadastral.

A Coleção 11 não fornece eixos de ruas históricos. A camada de ruas precisa de outra fonte com data explícita (cartas topográficas, plantas municipais ou imagens aéreas/satélite históricas). Não use a rede atual do OpenStreetMap como se fosse histórica. Imagens Landsat podem ajudar a comparar a ocupação ao longo do tempo, mas sua resolução não permite afirmar a existência de cada rua urbana estreita.


## Ruas históricas (OpenStreetMap / ohsome)

O script `fetch_osm_historical_roads.py` consulta snapshots anuais da malha viária no OpenStreetMap por meio da API ohsome v2. A série histórica da base OSM começa em 08/10/2007; por isso, o script trabalha de 2008 em diante. A ausência de uma via num snapshot significa apenas que ela não estava mapeada no OSM naquele momento — não prova que ela não existia fisicamente.

A API v2 exige uma chave gratuita. Gere a chave na documentação do [ohsome API](https://docs.ohsome.org/ohsome-api/v2/) e salve-a em `OHSOME_API_KEY` no arquivo local `backend/.env` (nunca publique essa chave).

Execute a partir da pasta `backend`:

```powershell
python data_sources/fetch_osm_historical_roads.py
```

Por padrão, o script busca snapshots anuais de 2008 a 2025 e grava `frontend/public/data/roads/roads_ANO.geojson`. Para testar um intervalo menor:

```powershell
python data_sources/fetch_osm_historical_roads.py --start-year 2015 --end-year 2025
```

Atribuição: © OpenStreetMap contributors, licença ODbL. A linha de base OSM exibida no mapa é atual e foi atenuada para contexto; somente a camada laranja é o snapshot histórico selecionado.
