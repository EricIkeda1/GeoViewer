import type { FeatureCollection, Geometry } from 'geojson'

export type MapProperties = Record<string, string | number | boolean | null>

export type MapFeature = {
  type: 'Feature'
  geometry: Geometry
  properties: MapProperties
}

export type MapData = FeatureCollection<Geometry, MapProperties> & {
  name?: string
}

export type LayerItem = {
  id: string
  name: string
  description: string
  visible: boolean
  color: string
  count: number
}