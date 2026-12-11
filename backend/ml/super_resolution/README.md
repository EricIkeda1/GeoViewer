# Super-resolução Sentinel-2 com IA

O GeoViewer usa o preset **SEN2-SR** do projeto ESA OpenSR para produzir uma
versão reconstruída em grade de 2,5 m a partir das quatro bandas Sentinel-2
de 10 m: B04, B03, B02 e B08 (RGB + infravermelho próximo).

> A saída não é uma nova observação de 2,5 m. É uma reconstrução por IA.
> Não use a saída super-resolvida como evidência de telhados, lotes ou ruas
> individuais sem validação com ortofoto independente.

## 1. Instalar dependências

Na pasta `backend`, com o ambiente virtual ativado:

```powershell
pip install -r requirements-super-resolution.txt
```

Instale uma versão do PyTorch compatível com o hardware (CPU ou CUDA), seguindo
o seletor oficial: https://pytorch.org/get-started/locally/.

## 2. Exportar a cena anual

O arquivo `.env` do backend precisa conter `EE_PROJECT_ID` e a autenticação
do Earth Engine deve estar configurada.

```powershell
python data_sources/export_sentinel2_superresolution.py --year 2021
```

Acompanhe a tarefa no Google Earth Engine/Google Drive. Baixe o GeoTIFF
`sentinel2_2021_rgbnir.tif` da pasta `GeoViewer_SuperResolution` para:

```
backend/data/raw/super_resolution/sentinel2_2021_rgbnir.tif
```

O modelo publicado é destinado ao Sentinel-2 SR; por isso o fluxo aceita
somente anos de 2017 a 2025. O raster de entrada deve conter exatamente as
bandas necessárias nas quatro primeiras posições, em ordem B04/B03/B02/B08,
com valores digitais SR (DN).

## 3. Processar

```powershell
python ml/super_resolution/process_sentinel2.py --input data/raw/super_resolution/sentinel2_2021_rgbnir.tif --output data/processed/super_resolution/sentinel2_2021_sr.tif --device auto
```

O processamento usa janelas com sobreposição, mantém CRS e limites geográficos
e grava um GeoTIFF de quatro bandas com quatro vezes mais pixels em cada eixo.

## 4. Publicação no mapa

Quando existir o arquivo
`backend/data/processed/super_resolution/sentinel2_<ano>_sr.tif`, a API
disponibiliza tiles XYZ em:

`/timeline/<ano>/super-resolution/{z}/{x}/{y}.png`

A camada só deve ser habilitada quando o endpoint de status indicar
`available: true`. O mapa deve manter a imagem original como alternativa.

## Limitações

- O preset foi treinado e avaliado em dados Sentinel-2/NAIP dos EUA. A
  transferência para Ibiporã precisa ser validada visualmente e por métricas.
- Não se aplica diretamente a Landsat, MapBiomas ou ortofotos.
- Aumentar o número de pixels não equivale a aumentar a resolução física
  observada pelo sensor.
- Para anos anteriores a 2017, a aplicação exigiria outro modelo e validação
  específica; não se deve aplicar este checkpoint automaticamente.
