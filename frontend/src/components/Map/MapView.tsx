import { useEffect, useMemo, useState } from 'react'
import { divIcon, type Layer, type LatLngExpression } from 'leaflet'
import { GeoJSON, MapContainer, Marker, TileLayer } from 'react-leaflet'
import type { Geometry, Polygon, MultiPolygon, Position } from 'geojson'
import type { MapData } from '../../types/geojson'
import MapControls from './MapControls'
import TimelineControl from './TimelineControl'

type Props = {
  data: MapData | null
  onLocate: () => void
  year: number
  onYearChange: (year: number) => void
}

type HousePoint = { id: string; position: LatLngExpression }

const HOUSE_ICON = divIcon({
  className: 'urban-house-marker',
  html: '<span class="urban-house-glyph" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M3 10.8 12 3l9 7.8v9.7a.5.5 0 0 1-.5.5h-17a.5.5 0 0 1-.5-.5z" fill="#f6c76d" stroke="#744c24" stroke-width="1.3" stroke-linejoin="round"/><path d="M9 21v-6.5h6V21" fill="#fff1ce" stroke="#744c24" stroke-width="1.1"/><path d="M2 11 12 2l10 9" fill="none" stroke="#744c24" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>',
  iconSize: [22, 22],
  iconAnchor: [11, 18],
})

const HOUSE_EXIT_ICON = divIcon({
  className: 'urban-house-marker urban-house-exit',
  html: '<span class="urban-house-glyph" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M3 10.8 12 3l9 7.8v9.7a.5.5 0 0 1-.5.5h-17a.5.5 0 0 1-.5-.5z" fill="#f6c76d" stroke="#744c24" stroke-width="1.3" stroke-linejoin="round"/><path d="M9 21v-6.5h6V21" fill="#fff1ce" stroke="#744c24" stroke-width="1.1"/><path d="M2 11 12 2l10 9" fill="none" stroke="#744c24" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>',
  iconSize: [22, 22],
  iconAnchor: [11, 18],
})

function pointInRing(point: [number, number], ring: Position[]): boolean {
  const [x, y] = point
  let inside = false
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const xi = ring[i][0], yi = ring[i][1]
    const xj = ring[j][0], yj = ring[j][1]
    const intersects = ((yi > y) !== (yj > y)) && (x < ((xj - xi) * (y - yi)) / ((yj - yi) || Number.EPSILON) + xi)
    if (intersects) inside = !inside
  }
  return inside
}

function pointInPolygon(point: [number, number], rings: Position[][]): boolean {
  return rings.length > 0 && pointInRing(point, rings[0]) && !rings.slice(1).some((ring) => pointInRing(point, ring))
}

function createHousePoints(data: MapData | null): HousePoint[] {
  if (!data?.features.length) return []
  const points: HousePoint[] = []
  const maxPoints = 420
  const step = 0.0022

  data.features.forEach((feature, featureIndex) => {
    if (points.length >= maxPoints) return
    if (!feature.geometry) return
    const geometry = feature.geometry as Geometry
    const polygons: Position[][][] = geometry.type === 'Polygon'
      ? [(geometry as Polygon).coordinates]
      : geometry.type === 'MultiPolygon'
        ? (geometry as MultiPolygon).coordinates
        : []

    polygons.forEach((rings) => {
      if (points.length >= maxPoints || !rings[0]?.length) return
      const outer = rings[0]
      const longitudes = outer.map((p) => p[0])
      const latitudes = outer.map((p) => p[1])
      const minLon = Math.min(...longitudes), maxLon = Math.max(...longitudes)
      const minLat = Math.min(...latitudes), maxLat = Math.max(...latitudes)
      const latitudeStep = step
      const longitudeStep = step / Math.max(0.35, Math.cos(((minLat + maxLat) / 2) * Math.PI / 180))
      let localIndex = 0

      for (let lat = minLat + latitudeStep / 2; lat < maxLat && points.length < maxPoints; lat += latitudeStep) {
        for (let lon = minLon + longitudeStep / 2; lon < maxLon && points.length < maxPoints; lon += longitudeStep) {
          if (pointInPolygon([lon, lat], rings)) {
            points.push({
              id: `${featureIndex}-${localIndex++}`,
              position: [lat, lon],
            })
          }
        }
      }
    })
  })
  return points
}

export default function MapView({ data, onLocate, year, onYearChange }: Props) {
  const [temporalData, setTemporalData] = useState<MapData | null>(null)
  const [waterData, setWaterData] = useState<MapData | null>(null)
  const [roadData, setRoadData] = useState<MapData | null>(null)
  const [loadingYear, setLoadingYear] = useState(false)
  const [forecastAvailable, setForecastAvailable] = useState(false)
  const [visibleHousePoints, setVisibleHousePoints] = useState<HousePoint[]>([])
  const [housesExiting, setHousesExiting] = useState(false)
  const geoJsonKey = useMemo(() => JSON.stringify(data), [data])
  const temporalKey = useMemo(() => JSON.stringify(temporalData), [temporalData])
  const waterKey = useMemo(() => JSON.stringify(waterData), [waterData])
  const roadKey = useMemo(() => JSON.stringify(roadData), [roadData])
  const housePoints = useMemo(() => createHousePoints(temporalData), [temporalData])

  useEffect(() => {
    if (visibleHousePoints.length === 0 && housePoints.length === 0) return
    setHousesExiting(true)
    const transition = window.setTimeout(() => {
      setVisibleHousePoints(housePoints)
      setHousesExiting(false)
    }, 220)
    return () => window.clearTimeout(transition)
  }, [housePoints])

  useEffect(() => {
    const controller = new AbortController()
    setForecastAvailable(false)
    setLoadingYear(true)
    const isForecast = year > 2025
    const path = isForecast
      ? `/data/urban/forecast/urban_${year}.geojson`
      : `/data/urban/urban_${year}.geojson`
    const waterPath = `/data/water/water_${year}.geojson`
    const roadPath = `/data/roads/roads_${year}.geojson`

    fetch(waterPath, { signal: controller.signal })
      .then((response) => response.ok ? response.json() as Promise<MapData> : null)
      .then((json) => {
        if (json?.type === 'FeatureCollection' && Array.isArray(json.features)) setWaterData(json)
        else setWaterData(null)
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name !== 'AbortError') console.error('Não foi possível carregar a hidrografia histórica:', error)
      })

    fetch(roadPath, { signal: controller.signal })
      .then((response) => response.ok ? response.json() as Promise<MapData> : null)
      .then((json) => {
        if (json?.type === 'FeatureCollection' && Array.isArray(json.features)) setRoadData(json)
        else setRoadData(null)
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name !== 'AbortError') console.error('Não foi possível carregar as ruas históricas:', error)
      })

    fetch(path, { signal: controller.signal })
      .then((response) => response.ok ? response.json() as Promise<MapData> : null)
      .then((json) => {
        if (json?.type === 'FeatureCollection' && Array.isArray(json.features)) {
          setTemporalData(json)
          setForecastAvailable(isForecast && json.features.length > 0)
        } else {
          setTemporalData(null)
        }
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name !== 'AbortError') {
          console.error('Não foi possível carregar a camada temporal:', error)
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingYear(false)
      })

    return () => controller.abort()
  }, [year])

  return (
    <div className="map-shell">
      <MapContainer center={[-23.269, -51.048]} zoom={13} minZoom={3} maxZoom={20} zoomControl={false} scrollWheelZoom className="leaflet-map">
        <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" opacity={0.24} />
        {data && data.features.length > 0 && (
          <GeoJSON key={geoJsonKey} data={data} style={() => ({ color: '#2563eb', weight: 2, fillColor: '#60a5fa', fillOpacity: 0.12 })}
            onEachFeature={(feature, layer: Layer) => {
              const properties = feature.properties ?? {}
              const content = Object.entries(properties).map(([key, value]) => `<div><strong>${key}:</strong> ${String(value ?? '—')}</div>`).join('')
              layer.bindPopup(content || 'Elemento cartográfico')
            }} />
        )}
        {roadData && roadData.features.length > 0 && (
          <GeoJSON key={roadKey} data={roadData} style={() => ({
            color: '#f0a34a',
            weight: 2.2,
            opacity: 0.92,
          })} />
        )}
        {waterData && waterData.features.length > 0 && (
          <GeoJSON key={waterKey} data={waterData} style={() => ({
            color: '#2389c9',
            weight: 1.4,
            fillColor: '#45b7e8',
            fillOpacity: 0.42,
          })} />
        )}
        {temporalData && temporalData.features.length > 0 && (
          <GeoJSON key={temporalKey} data={temporalData} style={() => ({
            color: year > 2025 ? '#d97706' : '#4c9b79',
            weight: 1,
            fillColor: year > 2025 ? '#f59e0b' : '#55b98a',
            fillOpacity: 0.24,
          })} />
        )}
        {visibleHousePoints.map((house) => (
          <Marker key={house.id} position={house.position} icon={housesExiting ? HOUSE_EXIT_ICON : HOUSE_ICON} />
        ))}
        <MapControls onLocate={onLocate} />
      </MapContainer>
      <TimelineControl
        year={year}
        onYearChange={onYearChange}
        layerAvailable={Boolean(temporalData?.features.length)}
        waterAvailable={Boolean(waterData?.features.length)}
        waterFeatureCount={waterData?.features.length ?? 0}
        roadsAvailable={Boolean(roadData?.features.length)}
        roadFeatureCount={roadData?.features.length ?? 0}
        loading={loadingYear}
        forecastAvailable={forecastAvailable}
        houseCount={housePoints.length}
      />
      <div className="map-attribution-note">Base atual © OpenStreetMap · camadas coloridas históricas</div>
    </div>
  )
}
