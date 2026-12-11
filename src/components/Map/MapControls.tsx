import { LocateFixed, Maximize2, Minus, Plus } from 'lucide-react'
import { useMap } from 'react-leaflet'

type Props = {
  onLocate: () => void
}

export default function MapControls({ onLocate }: Props) {
  const map = useMap()

  const handleLocate = () => {
    map.setView([-23.269, -51.048], 13)
    onLocate()
  }

  const toggleFullscreen = async () => {
    const element = document.querySelector('.map-shell')
    if (!document.fullscreenElement && element instanceof HTMLElement) {
      await element.requestFullscreen?.()
    } else if (document.fullscreenElement) {
      await document.exitFullscreen?.()
    }
  }

  return (
    <div className="map-controls" aria-label="Controles do mapa">
      <button title="Aproximar" aria-label="Aproximar" onClick={() => map.zoomIn()}><Plus size={17} /></button>
      <button title="Afastar" aria-label="Afastar" onClick={() => map.zoomOut()}><Minus size={17} /></button>
      <span className="control-divider" />
      <button title="Centralizar mapa" aria-label="Centralizar mapa" onClick={handleLocate}><LocateFixed size={17} /></button>
      <button title="Tela cheia" aria-label="Tela cheia" onClick={() => void toggleFullscreen()}><Maximize2 size={16} /></button>
    </div>
  )
}