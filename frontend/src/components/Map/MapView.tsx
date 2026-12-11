import { useEffect, useState } from 'react'
import type { Layer } from 'leaflet'
import { GeoJSON, MapContainer, TileLayer } from 'react-leaflet'
import type { MapData } from '../../types/geojson'
import MapControls from './MapControls'
import TimelineControl from './TimelineControl'

type Props = {
  data: MapData | null
  onLocate: () => void
  year: number
  onYearChange: (year: number) => void
}

async function loadGeoJson(path: string, signal: AbortSignal): Promise<MapData | null> {
  const response = await fetch(path, { signal, cache: 'no-store' })
  if (response.status === 404) return null
  if (!response.ok) throw new Error(`Falha ao carregar ${path}: HTTP ${response.status}`)
  const json: unknown = await response.json()
  if (
    !json ||
    typeof json !== 'object' ||
    !('type' in json) ||
    json.type !== 'FeatureCollection' ||
    !('features' in json) ||
    !Array.isArray(json.features)
  ) {
    throw new Error(`GeoJSON inválido: ${path}`)
  }
  return json as MapData
}

export default function MapView({ data, onLocate, year, onYearChange }: Props) {
  const [urbanData, setUrbanData] = useState<MapData | null>(null)
  const [waterData, setWaterData] = useState<MapData | null>(null)
  const [loadingYear, setLoadingYear] = useState(false)
  const [forecastAvailable, setForecastAvailable] = useState(false)
  const [showReferenceMap, setShowReferenceMap] = useState(true)

  useEffect(() => {
    const controller = new AbortController()
    const isForecast = year > 2025
    const urbanPath = isForecast
      ? `/data/urban/forecast/urban_${year}.geojson`
      : `/data/urban/urban_${year}.geojson`

    // Limpa imediatamente o ano anterior para nunca misturar períodos.
    setUrbanData(null)
    setWaterData(null)
    setForecastAvailable(false)
    setLoadingYear(true)

    Promise.all([
      loadGeoJson(urbanPath, controller.signal),
      loadGeoJson(`/data/water/water_${year}.geojson`, controller.signal),
    ])
      .then(([urban, water]) => {
        if (controller.signal.aborted) return
        setUrbanData(urban)
        setWaterData(water)
        setForecastAvailable(isForecast && Boolean(urban?.features.length))
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name !== 'AbortError') {
          console.error(`Não foi possível carregar as camadas de ${year}:`, error)
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingYear(false)
      })

    return () => controller.abort()
  }, [year])

  const urbanAvailable = Boolean(urbanData?.features.length)
  const waterAvailable = Boolean(waterData?.features.length)

  return (
    <div className="map-shell">
      <MapContainer center={[-23.269, -51.048]} zoom={13} minZoom={3} maxZoom={20} zoomControl={false} scrollWheelZoom className="leaflet-map">
        {showReferenceMap && (
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'
            url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
            subdomains="abcd"
            maxZoom={20}
          />
        )}
        {data && data.features.length > 0 && (
          <GeoJSON data={data} style={() => ({ color: '#2563eb', weight: 2, fillColor: '#60a5fa', fillOpacity: 0.12 })}
            onEachFeature={(feature, layer: Layer) => {
              const properties = feature.properties ?? {}
              const content = Object.entries(properties).map(([key, value]) => `<div><strong>${key}:</strong> ${String(value ?? '—')}</div>`).join('')
              layer.bindPopup(content || 'Elemento cartográfico')
            }} />
        )}
        {waterData && waterAvailable && (
          <GeoJSON key={`water-${year}`} data={waterData} style={() => ({
            color: '#2389c9',
            weight: 1.4,
            fillColor: '#45b7e8',
            fillOpacity: 0.42,
          })} />
        )}
        {urbanData && urbanAvailable && (
          <GeoJSON key={`urban-${year}`} data={urbanData} style={() => ({
            color: year > 2025 ? '#d97706' : '#4c9b79',
            weight: 1,
            fillColor: year > 2025 ? '#f59e0b' : '#55b98a',
            fillOpacity: 0.24,
          })} />
        )}
        <MapControls onLocate={onLocate} />
      </MapContainer>

      <div className="map-year-indicator" aria-live="polite">
        <span>ANO EXIBIDO</span>
        <strong>{year}</strong>
        <small>{loadingYear ? 'Atualizando mapa…' : urbanAvailable || waterAvailable ? 'Camadas do período carregadas' : 'Sem dados cartográficos deste ano'}</small>
      </div>

      <TimelineControl
        year={year}
        onYearChange={onYearChange}
        layerAvailable={urbanAvailable}
        waterAvailable={waterAvailable}
        waterFeatureCount={waterData?.features.length ?? 0}
        roadsAvailable={false}
        roadFeatureCount={0}
        loading={loadingYear}
        forecastAvailable={forecastAvailable}
      />
      <button
        type="button"
        className="map-reference-toggle"
        onClick={() => setShowReferenceMap((visible) => !visible)}
        aria-pressed={showReferenceMap}
      >
        {showReferenceMap ? 'Ocultar mapa de referência' : 'Mostrar mapa de referência'}
      </button>
      <div className="map-attribution-note">
        {showReferenceMap
          ? 'Mapa-base atual para orientação — ruas e água não representam o ano selecionado'
          : 'Fundo neutro — somente camadas históricas disponíveis'}
      </div>
    </div>
  )
}
