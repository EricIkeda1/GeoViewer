import { useEffect, useRef, useState } from 'react'
import L, { type Layer } from 'leaflet'
import { GeoJSON, MapContainer, TileLayer, useMap } from 'react-leaflet'
import type { MapData } from '../../types/geojson'
import MapControls from './MapControls'
import TimelineControl from './TimelineControl'

type Props = {
  data: MapData | null
  onLocate: () => void
  year: number
  onYearChange: (year: number) => void
}

type SatelliteResponse = { year: number; available: boolean; tile_url?: string; source?: string; resolution_m?: number; image_count?: number }

type TimelineResponse = {
  year: number
  source: string
  urban: MapData | null
  water: MapData | null
  counts: { urban: number; water: number }
  available: { urban: boolean; water: boolean }
}

const API_BASE = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

const IBIPORA_ORTHO_EXPORT =
  'https://paranainterativo.pr.gov.br/interativo2/rest/services/Base_Cartografica/Base_Cartografica_Municipal_Ortofotos/MapServer/export'

/**
 * Ortofoto municipal de Ibiporã, agosto/2021, resolução nominal de 15 cm.
 * O serviço ArcGIS exporta somente a área visível em alta densidade de pixels.
 */
function IbiporaOrthoLayer() {
  const map = useMap()

  useEffect(() => {
    let overlay: L.ImageOverlay | null = null

    const refresh = () => {
      const bounds = map.getBounds()
      const size = map.getSize()
      const southWest = L.CRS.EPSG3857.project(bounds.getSouthWest())
      const northEast = L.CRS.EPSG3857.project(bounds.getNorthEast())
      const scale = Math.min(2, 4096 / Math.max(size.x, 1), 4096 / Math.max(size.y, 1))
      const width = Math.max(256, Math.floor(size.x * scale))
      const height = Math.max(256, Math.floor(size.y * scale))

      const params = new URLSearchParams({
        bbox: [southWest.x, southWest.y, northEast.x, northEast.y].join(','),
        bboxSR: '3857',
        imageSR: '3857',
        size: `${width},${height}`,
        format: 'jpg',
        transparent: 'false',
        dpi: '192',
        layers: 'show:82',
        f: 'image',
      })

      const imageUrl = `${IBIPORA_ORTHO_EXPORT}?${params.toString()}`
      const imageBounds = L.latLngBounds(bounds.getSouthWest(), bounds.getNorthEast())

      if (overlay) {
        overlay.setUrl(imageUrl)
        overlay.setBounds(imageBounds)
      } else {
        overlay = L.imageOverlay(imageUrl, imageBounds, {
          opacity: 1,
          interactive: false,
          attribution: 'Ortofoto Ibiporã ago/2021 · Base Cartográfica Municipal do Paraná · 15 cm',
        }).addTo(map)
      }
    }

    refresh()
    map.on('moveend zoomend resize', refresh)

    return () => {
      map.off('moveend zoomend resize', refresh)
      if (overlay) map.removeLayer(overlay)
    }
  }, [map])

  return null
}

function DynamicZoomLimit({ maxZoom }: { maxZoom: number }) {
  const map = useMap()
  useEffect(() => {
    map.setMaxZoom(maxZoom)
    if (map.getZoom() > maxZoom) map.setZoom(maxZoom)
  }, [map, maxZoom])
  return null
}

export default function MapView({ data, onLocate, year, onYearChange }: Props) {
  const [urbanData, setUrbanData] = useState<MapData | null>(null)
  const [waterData, setWaterData] = useState<MapData | null>(null)
  const [loadingYear, setLoadingYear] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [updatedNotice, setUpdatedNotice] = useState(false)
  const [previousCounts, setPreviousCounts] = useState<{ urban: number; water: number } | null>(null)
  const lastCounts = useRef<{ urban: number; water: number } | null>(null)
  const [forecastAvailable, setForecastAvailable] = useState(false)
  const [forecastScenario, setForecastScenario] = useState<'controlled' | 'trend' | 'accelerated'>('trend')
  const [boundaryData, setBoundaryData] = useState<MapData | null>(null)
  const [boundaryError, setBoundaryError] = useState('')
  const [satelliteTileUrl, setSatelliteTileUrl] = useState<string | null>(null)
  const [satelliteStatus, setSatelliteStatus] = useState('Buscando imagem histórica…')
  const [superResolutionAvailable, setSuperResolutionAvailable] = useState(false)
  const [showSuperResolution, setShowSuperResolution] = useState(true)

  useEffect(() => {
    const controller = new AbortController()
    fetch(`${API_BASE}/boundary`, { signal: controller.signal, cache: 'no-store' })
      .then(async (response) => {
        if (!response.ok) {
          const body = await response.json().catch(() => null)
          throw new Error(body?.detail || `Limite IBGE indisponível (HTTP ${response.status})`)
        }
        return response.json() as Promise<MapData>
      })
      .then((boundary) => {
        if (!controller.signal.aborted) {
          setBoundaryData(boundary)
          setBoundaryError('')
        }
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name !== 'AbortError') {
          setBoundaryError(error.message)
          console.error('Falha ao carregar limite oficial do IBGE:', error)
        }
      })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    setSuperResolutionAvailable(false)
    if (year < 2017 || year > 2025 || year === 2021) return () => controller.abort()
    fetch(API_BASE + '/timeline/' + year + '/super-resolution/status', { signal: controller.signal, cache: 'no-store' })
      .then((response) => {
        if (!response.ok) throw new Error('Status da super-resolução indisponível')
        return response.json()
      })
      .then((status: { available: boolean }) => {
        if (!controller.signal.aborted) {
          setSuperResolutionAvailable(status.available)
          setShowSuperResolution(status.available)
        }
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name !== 'AbortError') console.warn('Super-resolução indisponível:', error.message)
      })
    return () => controller.abort()
  }, [year])
  useEffect(() => {
    const controller = new AbortController()
    setUrbanData(null)
    setWaterData(null)
    setForecastAvailable(false)
    setSatelliteTileUrl(null)
    setSatelliteStatus('Buscando imagem histórica…')
    setLoadError('')
    setUpdatedNotice(false)
    setLoadingYear(true)

    fetch(`${API_BASE}/timeline/${year}${year > 2025 ? `?scenario=${forecastScenario}` : ''}`, { signal: controller.signal, cache: 'no-store' })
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
        if (year === 2021) {
          setSatelliteStatus('Ortofoto municipal de 2021 · resolução nominal de 15 cm/pixel')
        } else if (year >= 1985 && year <= 2025) {
          fetch(`${API_BASE}/timeline/${year}/satellite`, { signal: controller.signal, cache: 'no-store' })
            .then(async (response) => {
              if (!response.ok) {
                const body = await response.json().catch(() => null)
                throw new Error(body?.detail || `Imagem histórica indisponível (HTTP ${response.status})`)
              }
              return response.json() as Promise<SatelliteResponse>
            })
            .then((satellite) => {
              if (controller.signal.aborted) return
              setSatelliteTileUrl(satellite.tile_url ?? null)
              setSatelliteStatus(satellite.available
                ? `${satellite.source?.includes('Sentinel') ? 'Sentinel-2' : 'Landsat'} · ${satellite.image_count ?? 0} cenas · resolução de ${satellite.resolution_m ?? '—'} m`
                : 'Imagem histórica não disponível')
            })
            .catch((error: unknown) => {
              if (error instanceof Error && error.name !== 'AbortError') {
                setSatelliteStatus('Imagem histórica indisponível; exibindo mapa de referência atual')
                console.warn(`Imagem Landsat de ${year} indisponível:`, error.message)
              }
            })
        } else {
          setSatelliteStatus('Imagens históricas disponíveis de 1985 a 2025')
        }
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
  }, [year, forecastScenario])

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
        {/* Base atual de referência: mantém o mapa visível mesmo sem previsão para anos futuros. */}
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution="© OpenStreetMap contributors · base atual de referência, não histórica"
          maxZoom={19}
        />
        <DynamicZoomLimit maxZoom={year === 2021 ? 20 : superResolutionAvailable && showSuperResolution ? 16 : year >= 2015 ? 14 : 12} />
        {year === 2021 && <IbiporaOrthoLayer />}
        {superResolutionAvailable && showSuperResolution && year !== 2021 && <TileLayer key={'super-resolution-' + year} url={API_BASE + '/timeline/' + year + '/super-resolution/{z}/{x}/{y}.png'} attribution='Reconstrução por IA: ESA OpenSR SEN2-SR · Sentinel-2' maxNativeZoom={16} maxZoom={20} opacity={1} />}
        {satelliteTileUrl && year !== 2021 && (!superResolutionAvailable || !showSuperResolution) && (
          <TileLayer
            key={`satellite-${year}`}
            url={satelliteTileUrl}
            attribution='Imagery: <a href="https://www.usgs.gov/landsat-missions/landsat-collection-2">USGS/NASA Landsat Collection 2</a>'
            maxNativeZoom={year >= 2015 ? 14 : 12}
            maxZoom={20}
            opacity={1}
          />
        )}
        {boundaryData && (
          <GeoJSON
            key="ibge-municipal-boundary"
            data={boundaryData}
            style={() => ({ color: '#f4a340', weight: 2.2, opacity: 0.95, fillOpacity: 0, dashArray: '6 4' })}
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
        forecastScenario={forecastScenario}
        onForecastScenarioChange={setForecastScenario}
        loadError={loadError}
      />
      <div className="map-reference-toggle" role={superResolutionAvailable && year !== 2021 ? 'group' : 'status'} aria-label="Modo de imagem histórica">
        {superResolutionAvailable && year !== 2021 ? (
          <>
            <button type="button" className={!showSuperResolution ? 'active' : ''} onClick={() => setShowSuperResolution(false)}>Original · 10 m</button>
            <button type="button" className={showSuperResolution ? 'active' : ''} onClick={() => setShowSuperResolution(true)}>IA · 2,5 m</button>
          </>
        ) : year === 2021 ? 'Ortofoto oficial de alta resolução ativa' : satelliteTileUrl ? 'Imagem histórica ativa · zoom limitado à resolução da fonte' : 'Imagem histórica indisponível'}
      </div>
      <div className="map-attribution-note">
        {boundaryError ? `Limite IBGE: ${boundaryError}` : 'Referência espacial única: limite municipal oficial do IBGE · EPSG:4326'} · {satelliteStatus}
      </div>
    </div>
  )
}
