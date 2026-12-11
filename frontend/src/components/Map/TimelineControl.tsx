import { useMemo } from 'react'
import { CalendarRange, Home, TrendingUp } from 'lucide-react'

type Props = {
  year: number
  onYearChange: (year: number) => void
  layerAvailable: boolean
  loading: boolean
  forecastAvailable: boolean
  houseCount: number
}

const FIRST_YEAR = 1985
const LAST_YEAR = 2030
const LAST_OBSERVED_YEAR = 2025

export default function TimelineControl({ year, onYearChange, layerAvailable, loading, forecastAvailable, houseCount }: Props) {
  const periodLabel = useMemo(
    () => year <= LAST_OBSERVED_YEAR ? 'Período histórico' : 'Cenário futuro',
    [year],
  )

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
      <input className="timeline-range" type="range" min={FIRST_YEAR} max={LAST_YEAR} step={1} value={year}
        onChange={(event) => onYearChange(Number(event.target.value))} aria-label="Selecionar ano da evolução urbana" />
      <div className="timeline-years"><span>1985</span><span>2000</span><span>2015</span><span>2025</span><span>2030</span></div>

      <div className="timeline-metrics">
        <span><Home size={13} /> {houseCount.toLocaleString('pt-BR')} símbolos ilustrativos</span>
        <span>{loading ? 'Carregando camada…' : layerAvailable ? 'Área urbana carregada' : 'Camada não disponível'}</span>
      </div>
      <div className="timeline-status">
        <TrendingUp size={15} />
        <p>
          {year > LAST_OBSERVED_YEAR
            ? forecastAvailable
              ? 'Cenário experimental de expansão. Não representa edificações reais.'
              : 'Sem projeção disponível: o modelo ainda precisa ser treinado e validado.'
            : layerAvailable
              ? 'As casinhas representam pontos ilustrativos distribuídos dentro das áreas urbanizadas do MapBiomas; não são imóveis individuais.'
              : 'Aguardando o GeoJSON anual processado do MapBiomas. Nenhuma construção fictícia será exibida.'}
        </p>
      </div>
    </section>
  )
}
