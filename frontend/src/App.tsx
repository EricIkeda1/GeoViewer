import { useEffect, useMemo, useRef, useState } from 'react'
import { MapPin, Layers3, Search, Upload, PanelLeftClose, PanelLeftOpen, ChevronDown, Database, FileJson, Info, X, Check, Menu, Github, ExternalLink, SlidersHorizontal } from 'lucide-react'
import type { MapData } from './types/geojson'
import MapView from './components/Map/MapView'

const INITIAL_CENTER: [number, number] = [-23.269, -51.048]

function App() {
  const [data, setData] = useState<MapData | null>(null)
  const [selectedYear, setSelectedYear] = useState(2025)
  const [fileName, setFileName] = useState('')
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [search, setSearch] = useState('')
  const [activeTab, setActiveTab] = useState<'layers' | 'data'>('layers')
  const [message, setMessage] = useState('')
  const fileInput = useRef<HTMLInputElement>(null)

  useEffect(() => {
    fetch('/data/ibipora.geojson')
      .then((response) => response.ok ? response.json() as Promise<MapData> : Promise.reject())
      .then((json) => {
        if (json?.type === 'FeatureCollection' && Array.isArray(json.features) && json.features.length) {
          setData(json)
          setFileName('ibipora.geojson')
        }
      })
      .catch(() => undefined)
  }, [])

  useEffect(() => {
    const handleYearChange = (event: Event) => {
      const customEvent = event as CustomEvent<number>
      if (Number.isInteger(customEvent.detail) && customEvent.detail >= 1985 && customEvent.detail <= 2030) {
        setSelectedYear(customEvent.detail)
      }
    }
    window.addEventListener('geoviewer:year-change', handleYearChange)
    return () => window.removeEventListener('geoviewer:year-change', handleYearChange)
  }, [])

  const featureCount = data?.features.length ?? 0
  const filteredFeatures = useMemo(() => {
    if (!data || !search.trim()) return featureCount
    const term = search.toLocaleLowerCase('pt-BR')
    return data.features.filter((feature) =>
      Object.values(feature.properties ?? {}).some((value) => String(value ?? '').toLocaleLowerCase('pt-BR').includes(term)),
    ).length
  }, [data, featureCount, search])

  const handleFile = async (file?: File) => {
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.geojson') && !file.name.toLowerCase().endsWith('.json')) {
      setMessage('Selecione um arquivo GeoJSON ou JSON.')
      return
    }
    try {
      const parsed: unknown = JSON.parse(await file.text())
      if (!parsed || typeof parsed !== 'object' || !('type' in parsed) || parsed.type !== 'FeatureCollection' || !('features' in parsed) || !Array.isArray(parsed.features)) {
        throw new Error('Formato inválido')
      }
      setData(parsed as MapData)
      setFileName(file.name)
      setMessage('Arquivo cartográfico carregado com sucesso.')
    } catch {
      setMessage('Não foi possível ler o arquivo. Verifique se o GeoJSON está válido.')
    }
  }

  const locate = () => {
    const event = new CustomEvent('geoviewer:locate', { detail: INITIAL_CENTER })
    window.dispatchEvent(event)
  }

  return (
    <main className="app">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark"><Layers3 size={20} strokeWidth={2.2} /></div>
          <div><strong>Geo<span>Viewer</span></strong><small>PLATAFORMA CARTOGRÁFICA</small></div>
        </div>
        <div className="topbar-center"><span className="status-dot" /> Visualizador geoespacial <span className="topbar-separator">/</span> <span className="muted">Projeto de mapas</span></div>
        <div className="topbar-actions">
          <a className="github-link" href="https://github.com/EricIkeda1/GeoViewer" target="_blank" rel="noreferrer"><Github size={16} /> <span>GitHub</span><ExternalLink size={12} /></a>
          <button className="icon-button mobile-menu" onClick={() => setSidebarOpen(!sidebarOpen)} aria-label="Alternar painel"><Menu size={19} /></button>
        </div>
      </header>

      <section className="workspace">
        {sidebarOpen && <aside className="sidebar">
          <div className="sidebar-heading">
            <div><span className="eyebrow">ÁREA DE TRABALHO</span><h1>Explorar mapa</h1></div>
            <button className="icon-button collapse-button" onClick={() => setSidebarOpen(false)} aria-label="Recolher painel"><PanelLeftClose size={18} /></button>
          </div>

          <div className="location-card">
            <div className="location-icon"><MapPin size={18} /></div>
            <div><strong>Ibiporã, Paraná</strong><span>Brasil · Região Norte do Paraná</span></div>
            <span className="location-tag">BASE</span>
          </div>

          <div className="search-box">
            <Search size={17} />
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Buscar nos atributos..." aria-label="Buscar nos atributos" />
            {search && <button onClick={() => setSearch('')} aria-label="Limpar busca"><X size={15} /></button>}
            <kbd>⌘ K</kbd>
          </div>

          <input ref={fileInput} type="file" accept=".geojson,.json,application/geo+json,application/json" hidden onChange={(event) => void handleFile(event.target.files?.[0])} />

          <div className="tabs">
            <button className={activeTab === 'layers' ? 'tab active' : 'tab'} onClick={() => setActiveTab('layers')}><Layers3 size={15} /> Camadas</button>
            <button className={activeTab === 'data' ? 'tab active' : 'tab'} onClick={() => setActiveTab('data')}><Database size={15} /> Dados</button>
          </div>

          {activeTab === 'layers' ? <div className="panel-content">
            <div className="section-label"><span>CAMADAS DO PROJETO</span><span className="count-pill">{data ? 1 : 0}</span></div>
            <div className="empty-layer">
              <div className="layer-symbol"><Layers3 size={18} /></div>
              <div className="layer-copy"><strong>{fileName || 'Base cartográfica'}</strong><span>{data ? `${featureCount} elementos carregados` : 'Aguardando arquivo GeoJSON'}</span></div>
              <span className={data ? 'layer-state loaded' : 'layer-state'}>{data ? <Check size={13} /> : '—'}</span>
            </div>
            <button className="upload-button" onClick={() => fileInput.current?.click()}><Upload size={16} /> Importar camada <span>GeoJSON</span></button>
            <div className="helper-card"><Info size={16} /><p>Adicione arquivos <strong>.geojson</strong> para visualizar feições, geometrias e atributos no mapa.</p></div>
          </div> : <div className="panel-content">
            <div className="section-label"><span>FONTE DE DADOS</span></div>
            <div className="data-source"><FileJson size={20} /><div><strong>{fileName || 'Nenhum arquivo importado'}</strong><span>{data ? 'GeoJSON · FeatureCollection' : 'Importe uma base para começar'}</span></div></div>
            <button className="upload-button" onClick={() => fileInput.current?.click()}><Upload size={16} /> Selecionar arquivo</button>
          </div>}

          <div className="sidebar-bottom">
            <div className="coordinate-preview"><span>REFERÊNCIA DO MAPA</span><strong>23°16'08.4"S</strong><strong>51°02'52.8"W</strong></div>
            <div className="sidebar-footer"><span>GeoViewer <b>v1.0.0</b></span><span>Desenvolvido para dados geográficos</span></div>
          </div>
        </aside>}

        <section className="map-area">
          {!sidebarOpen && <button className="reopen-sidebar" onClick={() => setSidebarOpen(true)} aria-label="Abrir painel"><PanelLeftOpen size={18} /></button>}
          <div className="map-toolbar">
            <div className="breadcrumb"><span>Mapa</span><ChevronDown size={14} /><strong>Visão geral</strong></div>
            <div className="map-toolbar-right"><span className="map-live"><i /> MAPA ATIVO</span><button className="toolbar-button" onClick={() => setMessage('Ajustes de visualização estarão disponíveis em breve.')}><SlidersHorizontal size={15} /> <span>Visualização</span></button></div>
          </div>
          <MapView data={data} onLocate={locate} year={selectedYear} />
          <div className="map-legend"><span className="legend-swatch" /> <span>Dados cartográficos</span><span className="legend-divider" /><span>Base OpenStreetMap</span></div>
          <div className="map-info"><span>FEIÇÕES</span><strong>{filteredFeatures.toLocaleString('pt-BR')}</strong><span className="map-info-divider" /><span>CAMADAS</span><strong>{data ? 1 : 0}</strong></div>
          {message && <div className="toast" role="status"><Info size={16} />{message}<button onClick={() => setMessage('')} aria-label="Fechar aviso"><X size={15} /></button></div>}
        </section>
      </section>
    </main>
  )
}

export default App