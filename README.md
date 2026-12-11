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

## Como executar

Requisitos: Node.js 20 ou superior e npm.

```bash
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

O diretório `public/data` contém o arquivo inicial `ibipora.geojson`, preparado para receber a base cartográfica. Para visualizar dados, importe um arquivo GeoJSON pela opção **Importar camada** no painel.

### Fluxo recomendado para converter DWG

1. Abra o arquivo DWG no QGIS ou converta-o para DXF com uma ferramenta compatível.
2. Inspecione as camadas e confirme o sistema de referência de coordenadas (SRC/CRS).
3. Exporte as geometrias desejadas para GeoJSON em um CRS geográfico compatível com o mapa web, normalmente WGS 84 (EPSG:4326).
4. Importe o arquivo GeoJSON no GeoViewer.

> O projeto não converte DWG diretamente no navegador. A conversão e a validação do sistema de coordenadas fazem parte da preparação dos dados.

## Estrutura

```text
src/
  components/
    Map/
      MapControls.tsx
      MapView.tsx
  styles/
    global.css
  types/
    geojson.ts
  App.tsx
  main.tsx
public/
  data/
    ibipora.geojson
```

## Próximas evoluções

- Controle individual de visibilidade e estilo das camadas.
- Busca por endereço e localização.
- Ferramentas de medição de distância e área.
- Suporte a múltiplas fontes e formatos geoespaciais.
- Backend geoespacial com PostGIS, caso necessário.

## Licença

Defina a licença do projeto antes de distribuir ou reutilizar os dados cartográficos de terceiros.


## Previsão de expansão urbana (em desenvolvimento)

O GeoViewer está evoluindo para uma plataforma experimental de inteligência geográfica. O objetivo é estimar a probabilidade de células territoriais não urbanizadas se tornarem urbanizadas em um horizonte de cinco anos, comparando Random Forest e XGBoost.

### Arquitetura planejada

- **Frontend:** React, TypeScript, Leaflet.
- **API:** Python e FastAPI.
- **Machine Learning:** scikit-learn e XGBoost.
- **Geoprocessamento:** GeoPandas, Rasterio e Shapely (etapas de preparação de dados).
- **Banco geográfico:** PostgreSQL + PostGIS (integração futura).

### Executar a API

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

A comparação dos algoritmos será feita no mesmo período histórico reservado para teste. O pipeline agora prioriza holdout temporal e espacial quando o CSV contém `observation_year` e `spatial_group`. O repositório contém a integração, mas os dados ainda precisam ser efetivamente coletados e os modelos treinados; portanto, ainda não há métricas nem previsões reais.
