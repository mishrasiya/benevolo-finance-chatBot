export default function ResearchCard({ type, data }) {
  if (!data) return null
  if (type === 'equity_thesis')    return <EquityCard data={data} />
  if (type === 'pair_trade')       return <PairCard data={data} />
  if (type === 'catalyst_forecast') return <CatalystCard data={data} />
  return null
}

/* ── Equity Thesis ── */
function EquityCard({ data }) {
  return (
    <div className="rcard">
      <div className="rcard-head">
        <span className="rcard-title">📊 Equity Thesis</span>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <span className="ticker-badge">{data.ticker}</span>
          <span className={`rec rec-${data.recommendation}`}>{data.recommendation}</span>
        </div>
      </div>
      <div className="rcard-body">
        <div style={{ marginBottom: 10 }}>
          <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--t1)', marginBottom: 2 }}>{data.company_name}</div>
          <div style={{ fontSize: 11, color: 'var(--t3)' }}>{data.sector} · {data.investment_horizon}</div>
        </div>

        <div className="two-col">
          <div className="case-box bull">
            <div className="case-lbl">Bull Case</div>
            <div className="case-sum">{data.bull_case?.summary}</div>
            <div className="case-tgt">↑ {data.bull_case?.upside_target} · {data.bull_case?.probability}</div>
          </div>
          <div className="case-box bear">
            <div className="case-lbl">Bear Case</div>
            <div className="case-sum">{data.bear_case?.summary}</div>
            <div className="case-tgt">↓ {data.bear_case?.downside_target} · {data.bear_case?.probability}</div>
          </div>
        </div>

        <div className="case-box base" style={{ marginBottom: 12 }}>
          <div className="case-lbl">Base Case</div>
          <div className="case-sum">{data.base_case?.summary}</div>
          <div className="case-tgt">Target: {data.base_case?.price_target}</div>
        </div>

        {data.catalysts?.length > 0 && (
          <>
            <div className="sec-lbl" style={{ color: 'var(--t3)' }}>Key Catalysts</div>
            <div className="tags">
              {data.catalysts.map((c, i) => <span key={i} className="tag">{c}</span>)}
            </div>
          </>
        )}

        <div className="divider" />
        <div style={{ fontSize: 12, color: 'var(--t3)' }}>
          Conviction: <strong style={{ color: 'var(--t2)' }}>{data.conviction_level}</strong>
          &nbsp;·&nbsp;{data.current_price_context}
        </div>
      </div>
    </div>
  )
}

/* ── Pair Trade ── */
function PairCard({ data }) {
  return (
    <div className="rcard">
      <div className="rcard-head">
        <span className="rcard-title">↕ Pair Trade</span>
        <span style={{ fontSize: 11, color: 'var(--t3)' }}>{data.expected_duration}</span>
      </div>
      <div className="rcard-body">
        <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 12 }}>{data.theme}</div>

        <div className="two-col">
          <div className="leg long">
            <div className="leg-lbl">Long</div>
            <div className="leg-ticker">{data.long_leg?.ticker}</div>
            <div className="leg-name">{data.long_leg?.name}</div>
            <div className="leg-rat">{data.long_leg?.rationale}</div>
          </div>
          <div className="leg short">
            <div className="leg-lbl">Short</div>
            <div className="leg-ticker">{data.short_leg?.ticker}</div>
            <div className="leg-name">{data.short_leg?.name}</div>
            <div className="leg-rat">{data.short_leg?.rationale}</div>
          </div>
        </div>

        <div style={{ fontSize: 12, color: 'var(--t2)', lineHeight: 1.5, marginBottom: 10 }}>
          {data.spread_rationale}
        </div>

        {data.entry_triggers?.length > 0 && (
          <>
            <div className="sec-lbl" style={{ color: 'var(--green)' }}>Entry Triggers</div>
            <div className="tags">
              {data.entry_triggers.map((t, i) => <span key={i} className="tag">{t}</span>)}
            </div>
          </>
        )}

        {data.risk_factors?.length > 0 && (
          <>
            <div className="sec-lbl" style={{ color: 'var(--red)', marginTop: 6 }}>Risk Factors</div>
            <div className="tags">
              {data.risk_factors.map((r, i) => <span key={i} className="tag">{r}</span>)}
            </div>
          </>
        )}
      </div>
    </div>
  )
}

/* ── Catalyst Forecast ── */
function CatalystCard({ data }) {
  const sentimentColor = data.sentiment === 'BULLISH' ? 'var(--green)' : data.sentiment === 'BEARISH' ? 'var(--red)' : 'var(--t3)'

  return (
    <div className="rcard">
      <div className="rcard-head">
        <span className="rcard-title">⚡ Catalyst Forecast</span>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <span className="ticker-badge">{data.ticker}</span>
          <span style={{ fontSize: 11, fontWeight: 700, color: sentimentColor }}>{data.sentiment}</span>
        </div>
      </div>
      <div className="rcard-body">
        <div style={{ fontSize: 11, color: 'var(--t3)', marginBottom: 12 }}>
          {data.company_name} · {data.time_horizon}
        </div>

        <div className="cat-list">
          {data.catalysts?.map((c, i) => (
            <div key={i} className="cat-item">
              <div>
                <div className="cat-name">{c.name}</div>
                <div className="cat-det">{c.details}</div>
              </div>
              <div className="cat-meta">
                <span className="cat-date">{c.date_estimate}</span>
                <span className="cat-prob">{c.probability}</span>
                <span className={`impact impact-${c.expected_impact}`}>
                  {c.expected_impact?.replace(/_/g, ' ')}
                </span>
              </div>
            </div>
          ))}
        </div>

        {data.key_risks?.length > 0 && (
          <>
            <div className="divider" />
            <div className="sec-lbl" style={{ color: 'var(--red)' }}>Key Risks</div>
            <div className="tags">
              {data.key_risks.map((r, i) => <span key={i} className="tag">{r}</span>)}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
