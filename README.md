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
