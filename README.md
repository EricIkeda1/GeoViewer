# GeoViewer

Visualizador web de dados cartográficos e geoespaciais, desenvolvido com React, TypeScript, Vite e Leaflet.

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
