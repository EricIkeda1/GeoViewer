# Dados geoespaciais

Os dados brutos e derivados não devem ser versionados neste repositório sem verificar licença, autorização de uso, tamanho e procedência.

## Organização prevista

- `raw/`: arquivos originais e metadados de origem (não versionar dados restritos).
- `interim/`: dados convertidos e reprojetados.
- `processed/`: grades, variáveis explicativas e dataset de treinamento.

## Preparação para o modelo

1. Inspecionar a base cartográfica municipal e confirmar CRS, escala, data e licença.
2. Obter séries históricas de uso e cobertura do solo para identificar transições urbanas.
3. Definir uma grade regular e um tamanho de célula adequado à resolução das fontes.
4. Construir janelas históricas de cinco anos, com variáveis disponíveis somente no início de cada janela.
5. Calcular variáveis de distância, vizinhança, terreno e cobertura do solo.
6. Criar o alvo binário a partir da mudança observada de não urbano para urbano.
7. Separar grupos espaciais para validação e documentar fontes, datas e transformações.

Não use os dados cartográficos atuais como se fossem uma série histórica: uma única fotografia do território não permite aprender a evolução urbana.

## Coleta automatizada de referência oficial

O script `backend/data_sources/fetch_mapbiomas.py` consulta a série anual de áreas urbanizadas do MapBiomas Collection 11 (classe 24, 30 m), recortada pelo limite municipal de Ibiporã obtido da malha do IBGE. Consulte [backend/data_sources/README.md](../backend/data_sources/README.md) para autenticação, comandos e fontes.

A tabela anual agregada é útil para comparar a evolução da área urbana observada. Para treinar e validar espacialmente os modelos, também são necessários os rasters anuais exportados pelo Earth Engine. O comparativo final deverá confrontar a previsão de cada modelo com um período oficial que ficou fora do treinamento.
