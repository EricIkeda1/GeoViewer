import { useMemo } from 'react'
import { CalendarRange, TrendingUp } from 'lucide-react'

type Props = {
  year: number
  onYearChange: (year: number) => void
  layerAvailable: boolean
  waterAvailable: boolean
  waterFeatureCount: number
  roadsAvailable: boolean
  roadFeatureCount: number
  loading: boolean
  forecastAvailable: boolean
}

const FIRST_YEAR = 1985
const LAST_YEAR = 2030
const LAST_OBSERVED_YEAR = 2025

export default function TimelineControl({
  year,
  onYearChange,
  layerAvailable,
  waterAvailable,
  waterFeatureCount,
  roadsAvailable,
  roadFeatureCount,
  loading,
  forecastAvailable,
}: Props) {
  const periodLabel = useMemo(
    () => year <= LAST_OBSERVED_YEAR ? 'Período histórico' : 'Cenário futuro',
    [year],
  )
  const hasAnyLayer = layerAvailable || waterAvailable || roadsAvailable

  return (
    <section className="timeline-control" aria-label="Linha do tempo da expansão urbana">
      <div className="timeline-heading">
        <div className="timeline-title">
          <span className="timeline-icon"><CalendarRange size={17} /></span>
          <div><strong>Evolução urbana</strong><small>Ibiporã · Paraná</small></div>
        </div>
        <div className={year <= LAST_OBSERVED_YEAR ? 'timeline-period historical' : 'timeline-period forecast'}><span />{periodLabel}</div>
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
        <span>{loading ? 'Atualizando o mapa…' : `Ano aplicado ao mapa: ${year}`}</span>
        <span>{hasAnyLayer ? 'Dados do período disponíveis' : 'Dados deste ano não encontrados'}</span>
      </div>
      <div className="timeline-layer-summary">
        <span className={layerAvailable ? 'available' : ''}>● Ocupação urbana</span>
        <span className={waterAvailable ? 'available water' : ''}>● Água ({waterFeatureCount.toLocaleString('pt-BR')})</span>
        <span className={roadsAvailable ? 'available roads' : ''}>● Ruas OSM ({roadFeatureCount.toLocaleString('pt-BR')})</span>
      </div>
      <div className="timeline-status">
        <TrendingUp size={15} />
        <p>
          {year > LAST_OBSERVED_YEAR
            ? forecastAvailable
              ? 'Cenário experimental de expansão; não representa edificações reais.'
              : 'Sem projeção disponível: o modelo ainda precisa ser treinado e validado.'
            : hasAnyLayer
              ? 'As camadas exibidas correspondem ao ano selecionado. Ruas OSM representam registros históricos da base, não um cadastro oficial completo.'
              : 'O ano selecionado mudou, mas os GeoJSONs desse período ainda não estão publicados em frontend/public/data. O mapa não inventa ruas, lagos ou edificações.'}
        </p>
      </div>
    </section>
  )
}
