# GeoViewer

**Plataforma web de visualização, exploração e análise da evolução territorial de Ibiporã (PR).**

O GeoViewer é um projeto full stack que reúne cartografia digital, séries históricas, imagens de satélite, dados geoespaciais e experimentos de inteligência artificial em uma interface interativa. A plataforma foi concebida para permitir que o usuário explore o território municipal em diferentes períodos, visualize camadas temáticas sobre o mapa e acompanhe transformações na ocupação urbana e nos elementos da paisagem.

## Objetivo do projeto

O objetivo principal do GeoViewer é **organizar e tornar acessíveis informações geográficas de Ibiporã em uma experiência visual, temporal e comparável**, apoiando a compreensão de como o município se transformou e oferecendo uma base tecnológica para estudos exploratórios sobre sua expansão urbana.

A plataforma busca ir além de um mapa estático. A proposta é combinar dados de diferentes fontes e períodos em um ambiente no qual seja possível navegar pelo território, selecionar anos, ativar camadas e observar diferenças entre registros históricos e a configuração atual de referência. Com isso, o projeto pretende facilitar a leitura espacial das mudanças municipais e demonstrar como tecnologias web, geoprocessamento e aprendizado de máquina podem ser integradas em uma ferramenta de inteligência geográfica.

### O que a plataforma pretende oferecer

- **Exploração cartográfica:** navegar pelo mapa de Ibiporã, aproximar ou afastar a visualização, centralizar o município e consultar feições geográficas.
- **Visualização de dados próprios:** importar arquivos GeoJSON, carregar geometrias no mapa e inspecionar seus atributos, permitindo utilizar bases cartográficas preparadas externamente.
- **Análise temporal:** selecionar anos na linha do tempo para consultar as camadas históricas disponíveis e acompanhar a evolução territorial ao longo do período documentado.
- **Comparação temática:** visualizar informações de ocupação urbana, água e, quando houver dados históricos válidos, elementos da malha viária. A disponibilidade depende dos arquivos e das fontes existentes para cada ano.
- **Contextualização por imagens:** consultar imagens de satélite históricas disponibilizadas pelas fontes integradas e utilizar a cartografia atual como referência visual, sem confundir a base atual com um registro histórico.
- **Indicadores de camada:** apresentar contagens e informações de disponibilidade das feições carregadas para o ano selecionado, ajudando a interpretar o conteúdo exibido.
- **Experimentos de expansão urbana:** preparar dados históricos e desenvolver modelos que estimem áreas com maior probabilidade de urbanização em um horizonte futuro, com cenários exploratórios e validação contra dados observados.
- **Acesso em diferentes dispositivos:** oferecer uma interface responsiva para desktop e dispositivos móveis.

### Escopo geográfico e temporal

O foco inicial é o município de **Ibiporã, Paraná**, utilizando o limite municipal oficial do IBGE como referência espacial. A integração com MapBiomas permite trabalhar com informações anuais de cobertura e uso da terra no período de 1985 a 2025; outras camadas, como imagens de satélite e snapshots históricos do OpenStreetMap, possuem períodos de cobertura e condições próprias.

A linha do tempo não significa que todas as fontes tenham dados para todos os anos. Quando uma camada não está disponível, a interface deve informar essa condição em vez de apresentar dados inventados ou tratar a cartografia atual como se fosse histórica.

### Resultado esperado

O resultado esperado é uma plataforma geoespacial modular, na qual frontend, API e rotinas de dados trabalhem em conjunto para transformar arquivos e fontes cartográficas em informação visual compreensível. Em sua evolução, o GeoViewer deverá permitir não apenas observar mudanças já registradas, mas também explorar cenários futuros de expansão urbana, sempre distinguindo claramente:

1. **Observação histórica:** informação proveniente de uma fonte e de um período identificáveis.
2. **Referência atual:** mapa ou camada contemporânea utilizada para orientação espacial.
3. **Projeção experimental:** resultado de modelo computacional, condicionado aos dados, hipóteses e limitações do treinamento.

As projeções não substituem estudos técnicos, instrumentos oficiais de planejamento urbano ou levantamentos cadastrais. O projeto tem caráter experimental e demonstrativo, com potencial de apoiar análises exploratórias e a comunicação de informações territoriais.

## Interface e experiência de uso

O GeoViewer foi desenvolvido para adaptar a exploração cartográfica a diferentes tamanhos de tela, mantendo o mapa como elemento central da experiência.

| Desktop | Dispositivo móvel |
|:---:|:---:|
| **Visão ampla do território**<br>Painel lateral para gerenciar camadas, importar GeoJSON e consultar atributos. | **Navegação responsiva**<br>Controles reorganizados e linha do tempo adaptada à tela menor. |
| <img src="https://github.com/user-attachments/assets/e6dd6a50-8311-4811-a2f5-1f576aaff01b" alt="GeoViewer em desktop, com painel de camadas, mapa de Ibiporã e linha do tempo" width="100%"> | <img src="https://github.com/user-attachments/assets/7e92c0f4-8d2f-4677-a072-1669536c0bfa" alt="GeoViewer em dispositivo móvel, com mapa e painel da evolução urbana" width="230"> |

### Recursos presentes na interface

- **Mapa interativo:** navegação pelo território, zoom e centralização de Ibiporã.
- **Gerenciamento de camadas:** visualização das camadas carregadas e importação de arquivos GeoJSON.
- **Consulta de atributos:** inspeção das informações associadas às feições geográficas.
- **Linha do tempo:** seleção do ano para visualizar as camadas históricas disponíveis.
- **Indicadores:** contagem de feições de ocupação urbana, água e ruas, conforme os dados disponíveis para o período.
- **Legenda e referências:** identificação da camada vetorial ativa e do limite municipal utilizado como referência.

> A disponibilidade das informações varia conforme a fonte e o ano. A cartografia atual de referência não deve ser interpretada como registro histórico.

## Funcionalidades

- Mapa interativo com zoom e navegação.
- Mapa-base OpenStreetMap.
- Importação de arquivos GeoJSON e JSON no formato FeatureCollection.
- Visualização de geometrias e consulta dos atributos por popup.
- Painel lateral com informações da fonte de dados.
- Busca textual nos atributos carregados.
- Interface responsiva.

## Tecnologias

- React
- TypeScript
- Vite
- Leaflet e React Leaflet
- Lucide React
- OpenStreetMap

## Estrutura do projeto

O projeto está separado em duas aplicações principais:

- `frontend/`: interface web em React, TypeScript, Vite e Leaflet.
- `backend/`: API em Python/FastAPI, integração com fontes de dados e pipeline de Machine Learning.
- `data/`: área compartilhada para documentação e dados processados utilizados no treinamento.

```text
GeoViewer/
├── fullstack/
│   ├── docker-compose.yml
│   ├── backend/
│   │   └── Dockerfile
│   └── frontend/
│       └── Dockerfile
├── frontend/
│   ├── public/
│   │   └── data/
│   ├── src/
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts
├── backend/
│   ├── app/
│   ├── data_sources/
│   ├── ml/
│   └── requirements.txt
├── data/
│   ├── processed/
│   └── README.md
├── .dockerignore
├── .gitignore
└── README.md
```

A pasta `fullstack/` concentra somente a configuração de execução conjunta com Docker Compose e os Dockerfiles. O código das aplicações continua separado em `frontend/` e `backend/`.

## Executar com Docker (recomendado)

Requisitos: Docker Desktop instalado e em execução, com Docker Compose disponível.

Na raiz do repositório, execute:

```bash
docker compose -f fullstack/docker-compose.yml up --build
```

A configuração de orquestração e os Dockerfiles ficam em `fullstack/`. Execute os comandos a partir da raiz do repositório, informando o arquivo Compose. O Compose inicia os dois serviços:

- **Frontend:** http://localhost:5173
- **Backend / API:** http://localhost:8000
- **Documentação da API:** http://localhost:8000/docs
- **Health check:** http://localhost:8000/health

O frontend usa `VITE_API_URL=http://localhost:8000` para acessar a API pelo navegador. O código-fonte fica montado nos containers para permitir desenvolvimento com recarga automática.

### Comandos úteis

```bash
# Ver os serviços e seus estados
docker compose -f fullstack/docker-compose.yml ps

# Acompanhar os logs
docker compose -f fullstack/docker-compose.yml logs -f

# Acompanhar apenas a API
docker compose -f fullstack/docker-compose.yml logs -f backend

# Parar os serviços
docker compose -f fullstack/docker-compose.yml down

# Reconstruir as imagens após mudanças nas dependências ou Dockerfiles
docker compose -f fullstack/docker-compose.yml up --build
```

### Google Earth Engine no Docker

O arquivo `backend/.env` continua sendo a configuração local da API. Crie-o a partir de `backend/.env.example` e informe seu `EE_PROJECT_ID`. O Compose carrega esse arquivo quando ele existe.

Para autenticar o Earth Engine dentro do container:

```bash
docker compose -f fullstack/docker-compose.yml run --rm backend earthengine authenticate
```

As credenciais ficam em `.docker/earthengine` no computador e são montadas no container; essa pasta está ignorada pelo Git. A autenticação é necessária para os recursos que consultam o Google Earth Engine. O endpoint `/health` e as funcionalidades que não dependem do Earth Engine podem iniciar sem ela.

Os dados em `frontend/public/data` são compartilhados com a API em modo somente leitura. Arquivos locais de dados e artefatos do backend permanecem no projeto, fora da imagem, para não serem apagados quando os containers forem recriados.

## Como executar o frontend

Requisitos: Node.js 20 ou superior e npm.

No terminal:

```bash
cd frontend
npm install
npm run dev
```

Acesse o endereço local exibido pelo Vite no terminal.

Para validar e gerar a versão de produção:

```bash
npm run typecheck
npm run build
npm run preview
```

## Dados cartográficos

O diretório `frontend/public/data` contém o arquivo inicial `ibipora.geojson`, preparado para receber a base cartográfica. Para visualizar dados, importe um arquivo GeoJSON pela opção **Importar camada** no painel.

### Fluxo recomendado para converter DWG

1. Abra o arquivo DWG no QGIS ou converta-o para DXF com uma ferramenta compatível.
2. Inspecione as camadas e confirme o sistema de referência de coordenadas (SRC/CRS).
3. Exporte as geometrias desejadas para GeoJSON em um CRS geográfico compatível com o mapa web, normalmente WGS 84 (EPSG:4326).
4. Importe o arquivo GeoJSON no GeoViewer.

> O projeto não converte DWG diretamente no navegador. A conversão e a validação do sistema de coordenadas fazem parte da preparação dos dados.

## Executar o backend

No Windows PowerShell:

```powershell
cd backend
python -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

A documentação interativa ficará disponível em `http://127.0.0.1:8000/docs`.

### Treinar os modelos

Consulte [backend/ml/README.md](backend/ml/README.md) para o contrato do dataset e o comando de treinamento. O repositório ainda não contém uma série histórica preparada; portanto, os modelos ainda não foram treinados e a API não retorna previsões reais.

## Previsão de expansão urbana (em desenvolvimento)

O GeoViewer está evoluindo para uma plataforma experimental de inteligência geográfica. O objetivo é estimar a probabilidade de células territoriais não urbanizadas se tornarem urbanizadas em um horizonte de cinco anos, comparando Random Forest e XGBoost.

### Arquitetura

- **Frontend:** React, TypeScript e Leaflet.
- **API:** Python e FastAPI.
- **Machine Learning:** scikit-learn e XGBoost.
- **Geoprocessamento:** GeoPandas, Rasterio e Shapely.
- **Banco geográfico:** PostgreSQL + PostGIS (integração futura).

### Situação atual

- [x] Estrutura inicial da API e contratos de requisição/resposta.
- [x] Pipeline experimental para comparar Random Forest e XGBoost.
- [x] Métricas de avaliação e validação por grupos espaciais.
- [x] Documentação do contrato de dados e prevenção de vazamento temporal.
- [ ] Inspecionar e converter a base cartográfica municipal.
- [x] Criar integração de coleta da série oficial MapBiomas Collection 11 via Google Earth Engine, recortada pelo limite municipal do IBGE.
- [ ] Executar a coleta autenticada e exportar os rasters anuais para montar as amostras por célula.
- [ ] Construir grade territorial e variáveis explicativas.
- [ ] Treinar, validar e calibrar os modelos com dados reais e comparação temporal/espacial com o MapBiomas.
- [ ] Integrar probabilidades ao mapa e implementar o simulador de cenários.

**Importante:** probabilidades e cenários serão estimativas experimentais, não previsões oficiais ou garantias de ocupação. A divulgação da base cartográfica municipal depende da verificação das condições de uso e licença.

### Coleta e comparação com dados oficiais

A coleta automatizada está documentada em [backend/data_sources/README.md](backend/data_sources/README.md). O script consulta a série MapBiomas Collection 11 (1985-2025, classe urbana 24, resolução de 30 m) pelo Google Earth Engine e utiliza o limite municipal do IBGE para Ibiporã. A execução requer autenticação e um projeto Google Earth Engine configurado pelo usuário.

A comparação dos algoritmos será feita no mesmo período histórico reservado para teste. O pipeline prioriza holdout temporal e espacial quando o CSV contém `observation_year` e `spatial_group`. O repositório contém a integração, mas os dados ainda precisam ser efetivamente coletados e os modelos treinados; portanto, ainda não há métricas nem previsões reais.
