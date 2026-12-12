import { useMemo, useState } from 'react'
import { CalendarRange, TrendingUp, ChevronDown, ChevronUp } from 'lucide-react'

type Props = {
  year: number
  onYearChange: (year: number) => void
  layerAvailable: boolean
  waterAvailable: boolean
  waterFeatureCount: number
  urbanFeatureCount: number
  previousUrbanCount: number | null
  previousWaterCount: number | null
  roadsAvailable: boolean
  roadFeatureCount: number
  loading: boolean
  forecastAvailable: boolean
  forecastScenario: 'controlled' | 'trend' | 'accelerated'
  onForecastScenarioChange: (scenario: 'controlled' | 'trend' | 'accelerated') => void
  loadError: string
}

const FIRST_YEAR = 1985
const LAST_YEAR = 2030
const LAST_OBSERVED_YEAR = 2025

function difference(current: number, previous: number | null): string {
  if (previous === null) return 'comparação indisponível'
  const delta = current - previous
  return `${delta > 0 ? '+' : ''}${delta} em relação à consulta anterior`
}

export default function TimelineControl({
  year,
  onYearChange,
  layerAvailable,
  waterAvailable,
  waterFeatureCount,
  urbanFeatureCount,
  previousUrbanCount,
  previousWaterCount,
  roadsAvailable,
  roadFeatureCount,
  loading,
  forecastAvailable,
  forecastScenario,
  onForecastScenarioChange,
  loadError,
}: Props) {
  const periodLabel = useMemo(
    () => year <= LAST_OBSERVED_YEAR ? 'Período histórico' : 'Cenário futuro',
    [year],
  )
  const hasAnyLayer = layerAvailable || waterAvailable || roadsAvailable
  const [drawerOpen, setDrawerOpen] = useState(true)

  return (
    <section className={`timeline-control timeline-drawer ${drawerOpen ? 'is-open' : 'is-collapsed'}`} aria-label="Linha do tempo da expansão urbana">
      <button className="timeline-drawer-handle" type="button" onClick={() => setDrawerOpen((open) => !open)} aria-expanded={drawerOpen} aria-label={drawerOpen ? "Recolher evolução urbana" : "Expandir evolução urbana"}>
        <span className="timeline-drawer-grip" />
        <span className="timeline-drawer-hint">{drawerOpen ? "Evolução urbana" : "Explorar evolução urbana"}</span>
        {drawerOpen ? <ChevronDown size={17} /> : <ChevronUp size={17} />}
      </button>
      <div className="timeline-heading">
        <div className="timeline-title">
          <span className="timeline-icon"><CalendarRange size={17} /></span>
          <div><strong>Evolução urbana</strong><small>Ibiporã · Paraná</small></div>
        </div>
        <div className="timeline-heading-actions">
          <div className={year <= LAST_OBSERVED_YEAR ? 'timeline-period historical' : 'timeline-period forecast'}><span />{periodLabel}</div>
        </div>
      </div>

      <div className="timeline-year-row"><span>ANO SELECIONADO</span><strong>{year}</strong></div>
      <input
        className="timeline-range"
        type="range"
        min={FIRST_YEAR}
        max={LAST_YEAR}
        step={1}
        value={year}
        onInput={(event) => onYearChange(Number(event.currentTarget.value))}
        onChange={(event) => onYearChange(Number(event.currentTarget.value))}
        aria-label="Selecionar ano da evolução urbana"
      />
      <div className="timeline-years"><span>1985</span><span>2000</span><span>2015</span><span>2025</span><span>2030</span></div>

      <div className="timeline-metrics">
        <span>{loading ? `Consultando backend para ${year}…` : loadError ? 'Falha ao consultar API' : `Ano aplicado ao mapa: ${year}`}</span>
        <span>{hasAnyLayer ? 'Dados do período disponíveis' : 'Dados deste ano não encontrados'}</span>
      </div>
      <div className="timeline-layer-summary">
        <span className={layerAvailable ? 'available' : ''}>● Ocupação urbana ({urbanFeatureCount.toLocaleString('pt-BR')})</span>
        <span className={waterAvailable ? 'available water' : ''}>● Água ({waterFeatureCount.toLocaleString('pt-BR')})</span>
        <span className={roadsAvailable ? 'available roads' : ''}>● Ruas OSM ({roadFeatureCount.toLocaleString('pt-BR')})</span>
      </div>

      <div className="timeline-drawer-content">
        {year > LAST_OBSERVED_YEAR && <label className="timeline-scenario-picker">CENÁRIO DE EXPANSÃO
          <select value={forecastScenario} onChange={(event) => onForecastScenarioChange(event.target.value as 'controlled' | 'trend' | 'accelerated')}>
            <option value="controlled">Crescimento controlado</option>
            <option value="trend">Tendência histórica</option>
            <option value="accelerated">Crescimento acelerado</option>
          </select>
        </label>}
        <div className="timeline-comparison">
          <div><span>URBANIZAÇÃO</span><strong>{difference(urbanFeatureCount, previousUrbanCount)}</strong></div>
          <div><span>ÁGUA</span><strong>{difference(waterFeatureCount, previousWaterCount)}</strong></div>
          <small>Diferença em relação ao ano consultado imediatamente antes; quantidade de feições, não área territorial.</small>
        </div>
        <div className="timeline-status">
          <TrendingUp size={15} />
          <p>
            {loadError
              ? 'Não foi possível consultar os dados no backend. Confira se a API está em execução.'
              : year > LAST_OBSERVED_YEAR
                ? forecastAvailable
                  ? 'Cenário experimental de expansão; não representa edificações reais.'
                  : 'Sem projeção disponível: o modelo ainda precisa ser treinado e validado.'
                : hasAnyLayer
                  ? 'As camadas exibidas correspondem ao ano selecionado. Ruas e mapa-base atuais não representam esse período histórico.'
                  : 'O ano selecionado mudou, mas não há GeoJSON publicado para uma ou mais camadas deste período.'}
          </p>
        </div>
      </div>
    </section>
  )
}
