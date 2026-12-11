import { useEffect, useRef, useState } from 'react'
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

type TimelineResponse = {
  year: number
  source: string
  urban: MapData | null
  water: MapData | null
  counts: { urban: number; water: number }
  available: { urban: boolean; water: boolean }
}

const API_BASE = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

export default function MapView({ data, onLocate, year, onYearChange }: Props) {
  const [urbanData, setUrbanData] = useState<MapData | null>(null)
  const [waterData, setWaterData] = useState<MapData | null>(null)
  const [loadingYear, setLoadingYear] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [updatedNotice, setUpdatedNotice] = useState(false)
  const [previousCounts, setPreviousCounts] = useState<{ urban: number; water: number } | null>(null)
  const lastCounts = useRef<{ urban: number; water: number } | null>(null)
  const [forecastAvailable, setForecastAvailable] = useState(false)
  const [showReferenceMap, setShowReferenceMap] = useState(true)

  useEffect(() => {
    const controller = new AbortController()
    setUrbanData(null)
    setWaterData(null)
    setForecastAvailable(false)
    setLoadError('')
    setUpdatedNotice(false)
    setLoadingYear(true)

    fetch(`${API_BASE}/timeline/${year}`, { signal: controller.signal, cache: 'no-store' })
      .then(async (response) => {
        if (!response.ok) {
          const body = await response.json().catch(() => null)
          throw new Error(body?.detail || `Falha ao carregar o ano ${year} (HTTP ${response.status})`)
        }
        return response.json() as Promise<TimelineResponse>
      })
      .then((result) => {
        if (controller.signal.aborted) return
        if (lastCounts.current) setPreviousCounts(lastCounts.current)
        setUrbanData(result.urban)
        setWaterData(result.water)
        setForecastAvailable(year > 2025 && Boolean(result.urban?.features.length))
        lastCounts.current = result.counts
        setUpdatedNotice(true)
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name !== 'AbortError') {
          setLoadError(error.message)
          console.error(`Não foi possível carregar as camadas de ${year}:`, error)
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingYear(false)
      })

    return () => controller.abort()
  }, [year])

  useEffect(() => {
    if (!updatedNotice) return
    const timeout = window.setTimeout(() => setUpdatedNotice(false), 3200)
    return () => window.clearTimeout(timeout)
  }, [updatedNotice, year])

  const urbanAvailable = Boolean(urbanData?.features.length)
  const waterAvailable = Boolean(waterData?.features.length)
  const urbanCount = urbanData?.features.length ?? 0
  const waterCount = waterData?.features.length ?? 0

  return (
    <div className="map-shell">
      <MapContainer center={[-23.269, -51.048]} zoom={13} minZoom={3} maxZoom={20} zoomControl={false} scrollWheelZoom className="leaflet-map">
        {showReferenceMap && (
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            subdomains="abc"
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
        <small>{loadingYear ? 'Atualizando mapa…' : loadError ? 'Falha na atualização' : urbanAvailable || waterAvailable ? 'Camadas do período carregadas' : 'Sem dados cartográficos deste ano'}</small>
      </div>

      {(loadingYear || updatedNotice || loadError) && (
        <div className={`timeline-feedback ${loadError ? 'error' : updatedNotice ? 'success' : 'loading'}`} role="status" aria-live="polite">
          <span className="timeline-feedback-icon">{loadingYear ? '◌' : loadError ? '!' : '✓'}</span>
          <div>
            <strong>{loadingYear ? `Atualizando território para ${year}…` : loadError ? 'Não foi possível atualizar o mapa' : `Mapa atualizado — ${year}`}</strong>
            <small>{loadingYear ? 'Consultando as camadas históricas no backend' : loadError || `${urbanCount} áreas urbanas · ${waterCount} feições de água`}</small>
          </div>
        </div>
      )}

      <TimelineControl
        year={year}
        onYearChange={onYearChange}
        layerAvailable={urbanAvailable}
        waterAvailable={waterAvailable}
        waterFeatureCount={waterCount}
        urbanFeatureCount={urbanCount}
        previousUrbanCount={previousCounts?.urban ?? null}
        previousWaterCount={previousCounts?.water ?? null}
        roadsAvailable={false}
        roadFeatureCount={0}
        loading={loadingYear}
        forecastAvailable={forecastAvailable}
        loadError={loadError}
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
