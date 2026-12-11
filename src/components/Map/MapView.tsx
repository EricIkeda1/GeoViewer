import { useMemo } from 'react'
import { GeoJSON, MapContainer, TileLayer, ZoomControl } from 'react-leaflet'
import type { Layer } from 'leaflet'
import type { MapData } from '../../types/geojson'
import MapControls from './MapControls'

type Props = {
  data: MapData | null
  onLocate: () => void
}

export default function MapView({ data, onLocate }: Props) {
  const geoJsonKey = useMemo(() => JSON.stringify(data), [data])

  return (
    <div className="map-shell">
      <MapContainer
        center={[-23.269, -51.048]}
        zoom={13}
        minZoom={3}
        maxZoom={20}
        zoomControl={false}
        scrollWheelZoom
        className="leaflet-map"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {data && data.features.length > 0 && (
          <GeoJSON
            key={geoJsonKey}
            data={data}
            style={() => ({ color: '#2563eb', weight: 2, fillColor: '#60a5fa', fillOpacity: 0.22 })}
            onEachFeature={(feature, layer: Layer) => {
              const properties = feature.properties ?? {}
              const content = Object.entries(properties)
                .map(([key, value]) => `<div><strong>${key}:</strong> ${String(value ?? '—')}</div>`)
                .join('')
              layer.bindPopup(content || 'Elemento cartográfico')
            }}
          />
        )}
        <MapControls onLocate={onLocate} />
        <ZoomControl position="bottomright" />
      </MapContainer>
      <div className="map-attribution-note">Mapa-base © OpenStreetMap</div>
    </div>
  )
}