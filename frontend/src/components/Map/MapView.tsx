import { useEffect, useMemo, useState } from 'react'
import { GeoJSON, MapContainer, TileLayer } from 'react-leaflet'
import type { Layer } from 'leaflet'
import type { MapData } from '../../types/geojson'
import MapControls from './MapControls'
import TimelineControl from './TimelineControl'

type Props = {
  data: MapData | null
  onLocate: () => void
  year: number
}

export default function MapView({ data, onLocate, year }: Props) {
  const [temporalData, setTemporalData] = useState<MapData | null>(null)
  const geoJsonKey = useMemo(() => JSON.stringify(data), [data])
  const temporalKey = useMemo(() => JSON.stringify(temporalData), [temporalData])

  useEffect(() => {
    if (year > 2025) {
      setTemporalData(null)
      return
    }

    const controller = new AbortController()
    setTemporalData(null)

    fetch(`/data/urban/urban_${year}.geojson`, { signal: controller.signal })
      .then((response) => response.ok ? response.json() as Promise<MapData> : null)
      .then((json) => {
        if (json?.type === 'FeatureCollection' && Array.isArray(json.features)) {
          setTemporalData(json)
        }
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name !== 'AbortError') {
          console.error('Não foi possível carregar a camada temporal:', error)
        }
      })

    return () => controller.abort()
  }, [year])

  return (
    <div className="map-shell">
      <MapContainer center={[-23.269, -51.048]} zoom={13} minZoom={3} maxZoom={20} zoomControl={false} scrollWheelZoom className="leaflet-map">
        <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
        {data && data.features.length > 0 && (
          <GeoJSON key={geoJsonKey} data={data} style={() => ({ color: '#2563eb', weight: 2, fillColor: '#60a5fa', fillOpacity: 0.12 })}
            onEachFeature={(feature, layer: Layer) => {
              const properties = feature.properties ?? {}
              const content = Object.entries(properties).map(([key, value]) => `<div><strong>${key}:</strong> ${String(value ?? '—')}</div>`).join('')
              layer.bindPopup(content || 'Elemento cartográfico')
            }} />
        )}
        {temporalData && temporalData.features.length > 0 && (
          <GeoJSON key={temporalKey} data={temporalData} style={() => ({ color: '#d97706', weight: 1, fillColor: '#f59e0b', fillOpacity: 0.55 })}
            onEachFeature={(feature, layer: Layer) => {
              const properties = feature.properties ?? {}
              const content = Object.entries(properties).map(([key, value]) => `<div><strong>${key}:</strong> ${String(value ?? '—')}</div>`).join('')
              layer.bindPopup(content || 'Área urbanizada')
            }} />
        )}
        <MapControls onLocate={onLocate} />
      </MapContainer>
      <TimelineControl year={year} onYearChange={(nextYear) => window.dispatchEvent(new CustomEvent('geoviewer:year-change', { detail: nextYear }))} layerAvailable={Boolean(temporalData?.features.length)} />
      <div className="map-attribution-note">Mapa-base © OpenStreetMap</div>
    </div>
  )
}
