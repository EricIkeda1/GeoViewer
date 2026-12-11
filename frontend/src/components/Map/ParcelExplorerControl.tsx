import { useEffect, useRef, useState } from 'react'
import { Grip, Map, Minus, Plus, X } from 'lucide-react'
import { useMap } from 'react-leaflet'

const MIN_ZOOM = 11
const MAX_ZOOM = 20

export default function ParcelExplorerControl() {
  const map = useMap()
  const [zoom, setZoom] = useState(map.getZoom())
  const [expanded, setExpanded] = useState(false)
  const [position, setPosition] = useState({ x: 18, y: 78 })
  const drag = useRef<{ pointerX: number; pointerY: number; x: number; y: number } | null>(null)

  useEffect(() => {
    const syncZoom = () => setZoom(map.getZoom())
    map.on('zoomend', syncZoom)
    return () => { map.off('zoomend', syncZoom) }
  }, [map])

  useEffect(() => {
    const move = (event: PointerEvent) => {
      if (!drag.current) return
      const parent = document.querySelector('.map-shell')
      if (!(parent instanceof HTMLElement)) return
      const bounds = parent.getBoundingClientRect()
      const width = 270
      const height = expanded ? 190 : 46
      const nextX = drag.current.x + event.clientX - drag.current.pointerX
      const nextY = drag.current.y + event.clientY - drag.current.pointerY
      setPosition({
        x: Math.max(8, Math.min(nextX, bounds.width - width - 8)),
        y: Math.max(8, Math.min(nextY, bounds.height - height - 8)),
      })
    }
    const stop = () => { drag.current = null }
    window.addEventListener('pointermove', move)
    window.addEventListener('pointerup', stop)
    window.addEventListener('pointercancel', stop)
    return () => {
      window.removeEventListener('pointermove', move)
      window.removeEventListener('pointerup', stop)
      window.removeEventListener('pointercancel', stop)
    }
  }, [expanded])

  const startDrag = (event: React.PointerEvent<HTMLButtonElement>) => {
    if ((event.target as HTMLElement).closest('[data-no-drag]')) return
    drag.current = {
      pointerX: event.clientX,
      pointerY: event.clientY,
      x: position.x,
      y: position.y,
    }
    event.currentTarget.setPointerCapture(event.pointerId)
  }

  const changeZoom = (value: number) => {
    const next = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, value))
    setZoom(next)
    map.setZoom(next)
  }

  return (
    <div className="parcel-explorer" style={{ left: position.x, top: position.y }}>
      <div className="parcel-explorer-heading">
        <button className="parcel-drag-handle" onPointerDown={startDrag} aria-label="Arrastar controle" title="Arraste para mover">
          <Grip size={16} />
        </button>
        <button className="parcel-explorer-toggle" onClick={() => setExpanded((value) => !value)}>
          <Map size={16} />
          <span>Explorar detalhes</span>
        </button>
        {expanded && <button className="parcel-close" onClick={() => setExpanded(false)} aria-label="Fechar"><X size={15} /></button>}
      </div>
      {expanded && (
        <div className="parcel-explorer-body">
          <div className="parcel-zoom-label"><span>Aproximação do mapa</span><strong>Nível {zoom}</strong></div>
          <div className="parcel-zoom-row">
            <button onClick={() => changeZoom(zoom - 1)} aria-label="Afastar"><Minus size={14} /></button>
            <input
              aria-label="Nível de aproximação"
              type="range"
              min={MIN_ZOOM}
              max={MAX_ZOOM}
              step={1}
              value={Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, zoom))}
              onChange={(event) => changeZoom(Number(event.target.value))}
            />
            <button onClick={() => changeZoom(zoom + 1)} aria-label="Aproximar"><Plus size={14} /></button>
          </div>
          <p>Para visualizar limites reais de lotes, será necessário carregar uma camada cadastral oficial. O zoom sozinho não cria essas divisas.</p>
        </div>
      )}
    </div>
  )
}
