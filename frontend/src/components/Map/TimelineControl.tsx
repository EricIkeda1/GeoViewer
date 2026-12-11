import { useMemo } from 'react'
import { CalendarRange, TrendingUp } from 'lucide-react'

type Props = {
  year: number
  onYearChange: (year: number) => void
  layerAvailable: boolean
}

const FIRST_YEAR = 1985
const LAST_YEAR = 2030
const LAST_OBSERVED_YEAR = 2025

export default function TimelineControl({ year, onYearChange, layerAvailable }: Props) {
  const periodLabel = useMemo(
    () => year <= LAST_OBSERVED_YEAR ? 'Período histórico' : 'Cenário futuro',
    [year],
  )

  return (
    <section className="timeline-control" aria-label="Linha do tempo da expansão urbana">
      <div className="timeline-heading">
        <div className="timeline-title">
          <span className="timeline-icon"><CalendarRange size={17} /></span>
          <div>
            <strong>Evolução urbana</strong>
            <small>Ibiporã · Paraná</small>
          </div>
        </div>
        <div className={year <= LAST_OBSERVED_YEAR ? 'timeline-period historical' : 'timeline-period forecast'}>
          <span />{periodLabel}
        </div>
      </div>

      <div className="timeline-year-row">
        <span>ANO SELECIONADO</span>
        <strong>{year}</strong>
      </div>

      <input
        className="timeline-range"
        type="range"
        min={FIRST_YEAR}
        max={LAST_YEAR}
        step={1}
        value={year}
        onChange={(event) => onYearChange(Number(event.target.value))}
        aria-label="Selecionar ano da evolução urbana"
      />

      <div className="timeline-years">
        <span>1985</span>
        <span>2000</span>
        <span>2015</span>
        <span>2025</span>
        <span>2030</span>
      </div>

      <div className="timeline-status">
        <TrendingUp size={15} />
        <p>
          {year > LAST_OBSERVED_YEAR
            ? 'Ano futuro selecionado. A projeção de expansão urbana será exibida quando o modelo estiver treinado e validado.'
            : layerAvailable
              ? 'Camada histórica carregada para este ano.'
              : 'A camada cartográfica deste ano ainda não foi processada. Nenhuma expansão fictícia será desenhada.'}
        </p>
      </div>
    </section>
  )
}
