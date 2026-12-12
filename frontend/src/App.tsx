import { useEffect, useMemo, useRef, useState } from 'react'
import { MapPin, Layers3, Search, Upload, PanelLeftClose, PanelLeftOpen, Database, FileJson, X, Check, Menu, Github, ExternalLink, Trash2, Eye, Table2, FileUp, Map, ChevronRight } from 'lucide-react'
import type { MapData } from './types/geojson'
import MapView from './components/Map/MapView'

const INITIAL_CENTER: [number, number] = [-23.269, -51.048]

function App() {
  const [data, setData] = useState<MapData | null>(null)
  const [selectedYear, setSelectedYear] = useState(2025)
  const [fileName, setFileName] = useState('')
  const [sidebarOpen, setSidebarOpen] = useState(() => !window.matchMedia('(max-width: 760px)').matches)
  const [search, setSearch] = useState('')
  const [activeTab, setActiveTab] = useState<'layers' | 'data'>('layers')
  const [message, setMessage] = useState('')
  const [dragging, setDragging] = useState(false)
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
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        fileInput.current?.click()
      }
      if (event.key === 'Escape') setSidebarOpen(false)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  const featureCount = data?.features.length ?? 0
  const properties = data?.features[0]?.properties ?? {}
  const propertyKeys = Object.keys(properties)
  const filteredFeatures = useMemo(() => {
    if (!data || !search.trim()) return featureCount
    const term = search.toLocaleLowerCase('pt-BR')
    return data.features.filter((feature) =>
      Object.entries(feature.properties ?? {}).some(([key, value]) =>
        key.toLocaleLowerCase('pt-BR').includes(term) || String(value ?? '').toLocaleLowerCase('pt-BR').includes(term),
      ),
    ).length
  }, [data, featureCount, search])

  const handleFile = async (file?: File) => {
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.geojson') && !file.name.toLowerCase().endsWith('.json')) {
      setMessage('Formato não suportado. Selecione um arquivo GeoJSON.')
      return
    }
    try {
      const parsed: unknown = JSON.parse(await file.text())
      if (!parsed || typeof parsed !== 'object' || !('type' in parsed) || parsed.type !== 'FeatureCollection' || !('features' in parsed) || !Array.isArray(parsed.features)) {
        throw new Error('Formato inválido')
      }
      setData(parsed as MapData)
      setFileName(file.name)
      setSearch('')
      setActiveTab('layers')
      setMessage(`${file.name} foi carregado no mapa.`)
    } catch {
      setMessage('Não foi possível ler o arquivo. Verifique se o GeoJSON é uma FeatureCollection válida.')
    }
    if (fileInput.current) fileInput.current.value = ''
  }

  const locate = () => window.dispatchEvent(new CustomEvent('geoviewer:locate', { detail: INITIAL_CENTER }))
  const clearLayer = () => {
    setData(null)
    setFileName('')
    setSearch('')
    setMessage('Camada removida. O mapa-base e o limite municipal continuam disponíveis.')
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

      <section className={`workspace ${sidebarOpen ? 'sidebar-is-open' : 'sidebar-is-closed'}`}>
        <aside className={`sidebar ${sidebarOpen ? 'sidebar-visible' : 'sidebar-hidden'}`} aria-hidden={!sidebarOpen} style={!sidebarOpen && window.matchMedia('(max-width: 760px)').matches ? { display: 'none' } : undefined}>
          <div className="sidebar-heading">
            <div><span className="eyebrow">ÁREA DE TRABALHO</span><h1>Explorar mapa</h1><p className="workspace-subtitle">Gerencie camadas e inspecione atributos.</p></div>
            <button className="icon-button collapse-button" onClick={() => setSidebarOpen(false)} aria-label="Recolher painel"><PanelLeftClose size={18} /></button>
          </div>

          <div className="workspace-location">
            <div className="location-icon"><MapPin size={17} /></div>
            <div><strong>Ibiporã, Paraná</strong><span>Projeto cartográfico municipal</span></div>
            <span className="location-tag">PR</span>
          </div>

          <div className="workspace-tabs" role="tablist" aria-label="Painel de exploração">
            <button role="tab" aria-selected={activeTab === 'layers'} className={activeTab === 'layers' ? 'workspace-tab active' : 'workspace-tab'} onClick={() => setActiveTab('layers')}><Layers3 size={15} /> Camadas <span>{data ? 1 : 0}</span></button>
            <button role="tab" aria-selected={activeTab === 'data'} className={activeTab === 'data' ? 'workspace-tab active' : 'workspace-tab'} onClick={() => setActiveTab('data')}><Table2 size={15} /> Atributos</button>
          </div>

          {activeTab === 'layers' ? <div className="workspace-panel">
            <div className="panel-heading"><div><span className="eyebrow">CONTEÚDO DO MAPA</span><h2>Camadas carregadas</h2></div><span className="panel-count">{data ? '01' : '00'}</span></div>
            {data ? <article className="managed-layer">
              <div className="managed-layer-top"><span className="managed-layer-icon"><FileJson size={17} /></span><span className="layer-active-dot" title="Camada ativa" /><button className="layer-remove" onClick={clearLayer} title="Remover camada" aria-label="Remover camada"><Trash2 size={15} /></button></div>
              <strong className="managed-layer-name">{fileName}</strong>
              <span className="managed-layer-meta">GeoJSON · {featureCount.toLocaleString('pt-BR')} feições</span>
              <div className="layer-metrics"><span><Eye size={13} /> Visível no mapa</span><span>{propertyKeys.length} campos</span></div>
            </article> : <div className="workspace-empty"><span><Layers3 size={22} /></span><strong>Nenhuma camada carregada</strong><p>Importe um arquivo GeoJSON para adicionar dados vetoriais ao mapa.</p></div>}
            <button className="workspace-import" onClick={() => fileInput.current?.click()}><FileUp size={16} /> Importar GeoJSON</button>
            <div className={`drop-zone ${dragging ? 'dragging' : ''}`} onDragOver={(event) => { event.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); void handleFile(event.dataTransfer.files?.[0]) }}>
              <Upload size={17} /><strong>Arraste um arquivo para cá</strong><span>Somente .geojson ou .json</span>
            </div>
            <div className="workspace-tip"><Database size={15} /><p>Os dados importados são processados localmente no navegador e exibidos como camada vetorial.</p></div>
          </div> : <div className="workspace-panel attributes-panel">
            <div className="panel-heading"><div><span className="eyebrow">TABELA DE ATRIBUTOS</span><h2>Inspecionar dados</h2></div><span className="panel-count">{propertyKeys.length.toString().padStart(2, '0')}</span></div>
            {data ? <>
              <div className="attribute-summary"><strong>{featureCount.toLocaleString('pt-BR')}</strong><span>feições disponíveis em {fileName}</span></div>
              <label className="attribute-search"><Search size={15} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Buscar campo ou valor..." /><kbd>⌘K</kbd>{search && <button onClick={() => setSearch('')} aria-label="Limpar busca"><X size={14} /></button>}</label>
              <div className="attribute-result">{filteredFeatures.toLocaleString('pt-BR')} feições correspondem à busca</div>
              <div className="attribute-list">{propertyKeys.length ? propertyKeys.filter((key) => !search || key.toLocaleLowerCase('pt-BR').includes(search.toLocaleLowerCase('pt-BR')) || String(properties[key] ?? '').toLocaleLowerCase('pt-BR').includes(search.toLocaleLowerCase('pt-BR'))).map((key) => <div className="attribute-row" key={key}><span>{key}</span><strong>{String(properties[key] ?? '—')}</strong></div>) : <p className="no-attributes">A primeira feição não possui atributos.</p>}</div>
            </> : <div className="workspace-empty"><span><Table2 size={22} /></span><strong>Sem dados para inspecionar</strong><p>Carregue uma camada para visualizar os campos e atributos disponíveis.</p><button className="text-action" onClick={() => fileInput.current?.click()}>Selecionar arquivo <ChevronRight size={14} /></button></div>}
          </div>}

          <div className="workspace-footer"><div><Map size={14} /><span>Mapa de referência</span><strong>Ibiporã · PR</strong></div><small>GeoViewer · Ambiente de exploração</small></div>
        </aside>

        <input ref={fileInput} type="file" accept=".geojson,.json,application/geo+json,application/json" hidden onChange={(event) => void handleFile(event.target.files?.[0])} />

        <section className="map-area">
          {!sidebarOpen && <button className="reopen-sidebar" onClick={() => setSidebarOpen(true)} aria-label="Abrir painel"><PanelLeftOpen size={18} /><span>Explorar mapa</span></button>}
          <div className="map-toolbar">
            <div className="breadcrumb"><span>Mapa</span><span className="breadcrumb-slash">/</span><strong>Visão geral</strong></div>
            <div className="map-toolbar-right"><span className="map-live"><i /> MAPA ATIVO</span><button className="toolbar-button" onClick={locate}><MapPin size={15} /> <span>Centralizar Ibiporã</span></button></div>
          </div>
          <MapView data={data} onLocate={locate} year={selectedYear} onYearChange={setSelectedYear} />
          <div className="map-legend" aria-label="Legenda do mapa">
            <span className="legend-item"><span className="legend-swatch" />Camada vetorial ativa</span>
            <span className="legend-item"><span className="legend-boundary-swatch" />Limite municipal IBGE</span>
          </div>
          <div className="map-info"><span>FEIÇÕES</span><strong>{filteredFeatures.toLocaleString('pt-BR')}</strong><span className="map-info-divider" /><span>CAMADAS</span><strong>{data ? 1 : 0}</strong></div>
          {message && <div className="toast" role="status"><Check size={16} />{message}<button onClick={() => setMessage('')} aria-label="Fechar aviso"><X size={15} /></button></div>}
        </section>
      </section>
    </main>
  )
}

export default App
