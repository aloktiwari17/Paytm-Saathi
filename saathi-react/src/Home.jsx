import { useEffect, useState, useRef } from 'react'
import {
  ArrowRight,
  ArrowUpRight,
  CalendarDays,
  ChevronDown,
  ChevronRight,
  CircleCheck,
  AlertCircle,
  ShieldCheck,
  Landmark,
  ShieldAlert,
  Sun,
  Eye,
  EyeOff,
  FileText,
  Moon,
} from 'lucide-react'
import { animate, stagger } from 'animejs'
import {
  useApp,
  labels,
  titles,
  today,
  dayOffset,
  when,
  rs,
  emi,
  projected,
  income,
  expenses,
  sum,
  Status,
} from './core'
import { Print, Art, Orb } from './Art'
import MagneticFilters from './ui/MagneticFilters'
import { Amount } from './core'

const paths = { insurance: ShieldCheck, loans: Landmark, fraud: ShieldAlert }
export function Records({ home = false }) {
  const { data, go, lang, t, hidden } = useApp()
  const [filter, set] = useState('all')
  const records = data.cases.filter((r) => filter === 'all' || r.kind === filter)
  return (
    <section className="records">
      <div className="row between sectionHead">
        {home ? (
          <>
            <h2>{t('Recent activity|हाल की गतिविधि|अलीकडील हालचाली|Recent activity')}</h2>
            <button className="link" onClick={() => go('cases')}>
              {t(labels.view)}
              <ArrowRight size={17} />
            </button>
          </>
        ) : (
          <MagneticFilters
            label={t(labels.cases)}
            selected={filter}
            onSelect={set}
            options={['all', 'loans', 'insurance', 'fraud'].map((k) => ({
              key: k,
              text: t(labels[k] || 'All|सभी|सर्व|Sab'),
              count: k === 'all' ? data.cases.length : data.cases.filter((r) => r.kind === k).length,
            }))}
          />
        )}
      </div>
      <div className="paper list">
        {records.slice(0, home ? 3 : undefined).map((r) => {
          const Icon = paths[r.kind]
          return (
            <button className="record" key={r.id} onClick={() => go(r.kind, r.id)}>
              <span className={'symbol ' + r.kind}>
                <Icon size={21} />
              </span>
              <span className="recordName">
                {t(labels[titles[r.kind]])}
                <small>{r.kind === 'loans' ? (hidden ? '••••' : rs(emi)) : ' #' + r.id}</small>
              </span>
              <span className="recordTime">
                {when(r.time, lang, { day: 'numeric', month: 'short', year: 'numeric' })}
              </span>
              <Status value={r.status} />
              <ChevronRight size={18} />
            </button>
          )
        })}
        {!records.length && (
          <p className="empty">
            {t('Nothing here yet|अभी कोई मामला नहीं|अजून काही नाही|Abhi kuch nahi hai')}
          </p>
        )}
      </div>
    </section>
  )
}

function curve(points) {
  return points.reduce((path, [x, y], i) => {
    if (!i) return 'M' + x + ' ' + y
    const [px, py] = points[i - 1],
      bend = (x - px) * 0.45
    return path + ' C' + (px + bend) + ' ' + py + ' ' + (x - bend) + ' ' + y + ' ' + x + ' ' + y
  }, '')
}
function Chart({ n }) {
  const { lang, t, hidden } = useApp()
  const [idx, setIdx] = useState(null)
  useEffect(() => {
    if (hidden) setIdx(null)
  }, [hidden])
  const ref = useRef(null)
  const width = 620,
    height = 164
  const series = [income.slice(-n), expenses.slice(-n)]
  const ticks =
    n === 7 ? [0, 1, 2, 3, 4, 5, 6] : n === 14 ? [0, 2, 4, 6, 8, 10, 13] : [0, 5, 10, 15, 20, 25, 29]
  const date = (i) => dayOffset(i - n + 1)
  const x = (i) => (i / (n - 1)) * width,
    y = (v) => height - (height * v) / 1200
  const point = idx ?? n - 1
  useEffect(() => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const a = animate(ref.current.querySelectorAll('.draw'), {
      strokeDashoffset: [1, 0],
      duration: 850,
      ease: 'outCubic',
      delay: stagger(70),
    })
    return () => a.cancel()
  }, [n])
  const description = (i) =>
    when(date(i), lang) +
    ' · ' +
    series.map((a, k) => t(k ? labels.expenses : labels.earnings) + ' ' + rs(a[i])).join(', ')
  return (
    <div className={'chart ' + (hidden ? 'private' : '')}>
      <div className="scale">
        {[1200, 900, 600, 300, 0].map((v) => (
          <span style={{ top: (y(v) / height) * 100 + '%' }} key={v}>
            {hidden ? '—' : rs(v)}
          </span>
        ))}
      </div>
      <div
        className="plot"
        tabIndex={hidden ? -1 : 0}
        ref={ref}
        role="slider"
        aria-label={t('Daily amounts|रोज़ की रकम|रोजची रक्कम|Roz ki rakam')}
        aria-valuemin={1}
        aria-valuemax={n}
        aria-valuenow={point + 1}
        aria-valuetext={hidden ? '—' : description(point)}
        onKeyDown={(e) => {
          if (['ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown', 'Home', 'End'].includes(e.key)) {
            e.preventDefault()
            setIdx(
              e.key === 'Home'
                ? 0
                : e.key === 'End'
                  ? n - 1
                  : Math.min(
                      n - 1,
                      Math.max(0, point + (['ArrowUp', 'ArrowRight'].includes(e.key) ? 1 : -1)),
                    ),
            )
          } else if (e.key === 'Escape') setIdx(null)
        }}
        onPointerMove={(e) => {
          const b = e.currentTarget.getBoundingClientRect()
          setIdx(Math.min(n - 1, Math.max(0, Math.round(((e.clientX - b.left) / b.width) * (n - 1)))))
        }}
        onClick={(e) => {
          if (e.detail) {
            const b = e.currentTarget.getBoundingClientRect()
            setIdx(Math.round(((e.clientX - b.left) / b.width) * (n - 1)))
          }
        }}
        onPointerLeave={(e) => {
          if (e.pointerType === 'mouse') setIdx(null)
        }}
        onBlur={() => setIdx(null)}
      >
        <svg viewBox="0 0 620 164" preserveAspectRatio="none" aria-hidden="true">
          <defs>
            {['#2365ff', '#ff973f'].map((c, k) => (
              <linearGradient key={k} id={'fill' + k} x2="0" y2="1">
                <stop stopColor={c} stopOpacity={k ? 0.17 : 0.24} />
                <stop offset="1" stopColor={c} stopOpacity=".01" />
              </linearGradient>
            ))}
          </defs>
          {[0, 1, 2, 3, 4].map((i) => (
            <path
              key={i}
              d={'M0 ' + i * 41 + 'H620'}
              stroke="var(--grid)"
              strokeDasharray={i === 4 ? 'none' : '4 5'}
            />
          ))}
          {series.map((a, k) => {
            const d = curve(a.map((v, i) => [x(i), y(v)]))
            return (
              <g key={k}>
                <path d={d + ' V164 H0 Z'} fill={'url(#fill' + k + ')'} />
                <path
                  className="draw"
                  d={d}
                  pathLength="1"
                  strokeDasharray="1"
                  fill="none"
                  stroke={k ? 'var(--orange)' : 'var(--blue)'}
                  vectorEffect="non-scaling-stroke"
                  strokeLinecap="round"
                  strokeWidth="2.8"
                />
              </g>
            )
          })}
        </svg>
        <div
          className={'hair ' + (idx !== null ? 'active' : '')}
          style={{ left: (x(point) / width) * 100 + '%' }}
        >
          {series.map((a, k) => (
            <i
              key={k}
              style={{
                top: (y(a[point]) / height) * 100 + '%',
                color: k ? 'var(--orange)' : 'var(--blue)',
              }}
            />
          ))}
        </div>
        {idx !== null && !hidden && (
          <div
            className="chartTip"
            style={{ left: 'clamp(48px,' + (x(point) / width) * 100 + '%,calc(100% - 50px))' }}
          >
            <strong>{when(date(point), lang)}</strong>
            {series.map((a, k) => (
              <span className="row" key={k}>
                <i className={k ? 'dot out' : 'dot'} />
                {rs(a[point])}
              </span>
            ))}
          </div>
        )}
        <div className={n === 7 ? 'axis' : 'axis dates'}>
          {ticks.map((i) => (
            <span key={i} style={{ left: (x(i) / width) * 100 + '%' }}>
              {when(date(i), lang, n === 7 ? { weekday: 'short' } : { day: 'numeric', month: 'short' })}
            </span>
          ))}
        </div>
      </div>
    </div>
  )
}
function Cash() {
  const { t, hidden, setHidden } = useApp()
  const [n, period] = useState(() => (matchMedia('(min-width: 980px)').matches ? 30 : 7))
  const EyeIcon = hidden ? EyeOff : Eye
  return (
    <section className="paper cash">
      <div className="row between">
        <div className="row">
          <h2>{t('Cash flow|पैसों का हिसाब|पैशांचा हिशेब|Paise ka hisaab')}</h2>
          <button
            className="eye"
            aria-pressed={hidden}
            aria-label={t(
              hidden
                ? 'Show amounts|रकम दिखाएँ|रक्कम दाखवा|Rakam dikhao'
                : 'Hide amounts|रकम छिपाएँ|रक्कम लपवा|Rakam chhupao',
            )}
            onClick={() => setHidden(!hidden)}
          >
            <EyeIcon size={18} />
          </button>
        </div>
        <label className="period">
          <CalendarDays size={16} />
          <select
            aria-label={t('Period|अवधि|कालावधी|Period')}
            value={n}
            onChange={(e) => period(+e.target.value)}
          >
            {[7, 14, 30].map((v) => (
              <option key={v} value={v}>
                {t('Last # days|पिछले # दिन|मागील # दिवस|Pichhle # din').replace('#', v)}
              </option>
            ))}
          </select>
          <ChevronDown size={15} />
        </label>
      </div>
      <div className="totals">
        {[income, expenses].map((a, k) => (
          <div key={k}>
            <span className="row muted">
              <i className={k ? 'dot out' : 'dot'} />
              {t(k ? labels.expenses : labels.earnings)}
            </span>
            <strong>{hidden ? '••••' : <Amount value={sum(a.slice(-n))} />}</strong>
          </div>
        ))}
      </div>
      <Chart key={n} n={n} />
    </section>
  )
}
function Payment() {
  const { t, lang, data, go, hidden } = useApp()
  const left = projected(data.plan) - emi
  const money = (v) => (hidden ? '••••' : rs(v))
  const Check = left >= 0 ? CircleCheck : AlertCircle
  return (
    <section className="payment">
      <Print />
      <div className="row between">
        <h2 className="row">
          <CalendarDays size={21} />
          {t(labels.due)}
        </h2>
        <button className="round" aria-label={t(labels.details)} onClick={() => go('loans')}>
          <ArrowUpRight />
        </button>
      </div>
      <div className="instalment">
        <div className="bigNumber">{money(emi)}</div>
        <div>
          {t('Due on|देय तिथि|देय तारीख|Due date')}{' '}
          {when(data.due + 'T12:00', lang, { day: 'numeric', month: 'long', year: 'numeric' })}
        </div>
      </div>
      <div className="outlook">
        <div className="row between">
          <span>{t('Projected balance|अनुमानित शेष|अंदाजित शिल्लक|Andazaa balance')}</span>
          <b>{money(projected(data.plan))}</b>
        </div>
        <div className="row">
          <Check size={18} color={left >= 0 ? '#71ffda' : '#ffda8e'} />
          {money(Math.abs(left))}{' '}
          {t(
            left >= 0
              ? 'left after EMI|किस्त के बाद बचेंगे|हप्त्यानंतर उरतील|EMI ke baad bachenge'
              : 'short of your EMI|कम पड़ेंगे|कमी पडतील|kam padenge',
          )}
        </div>
      </div>
      <button className="btn white" onClick={() => go('loans', 'plan')}>
        {t('Plan my EMI|किस्त की योजना बनाएँ|हप्त्याचे नियोजन करा|EMI plan karo')}
        <ArrowRight size={19} />
      </button>
    </section>
  )
}
export default function Home() {
  const { t, lang, go, openChat, data } = useApp()
  const hour = new Date().getHours()
  const greeting = t(
    hour < 5
      ? 'Welcome back|नमस्ते|नमस्कार|Namaste'
      : hour < 12
        ? 'Good morning|सुप्रभात|शुभ सकाळ|Good morning'
        : hour < 17
          ? 'Good afternoon|नमस्कार|नमस्कार|Namaste'
          : 'Good evening|शुभ संध्या|शुभ संध्याकाळ|Namaste',
  )
  const draft = data.cases.find((r) => r.kind === 'insurance' && r.status === 'draft')
  const actions = [
    ['Explain loan|लोन समझें|कर्ज समजून घ्या|Loan samjho', 'loans', ''],
    [
      draft ? 'Resume claim|दावा पूरा करें|दावा पूर्ण करा|Claim poora karo' : labels.claim,
      'insurance',
      draft?.id || 'new',
    ],
    [labels.check, 'fraud', 'check'],
    [labels.report, 'fraud', 'new'],
  ]
  return (
    <div className="dashboard">
      <div className="greet row between">
        <div>
          <h1>
            {greeting}, {t(labels.name)}{' '}
            {hour >= 19 || hour < 5 ? (
              <Moon className="sun" fill="#ffce60" />
            ) : (
              <Sun className="sun" fill="#ffcd41" />
            )}
          </h1>
          <p>
            {when(today(), lang, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}
            <span className="dataTag">{t(labels.demo)}</span>
          </p>
        </div>
        <button className="askbar" onClick={() => openChat()}>
          <Orb />
          <span>
            {t(
              'Ask Saathi anything…|साथी से कुछ भी पूछें…|साथीला काहीही विचारा…|Saathi se kuch bhi poochho…',
            )}
          </span>
          <span className="wave">
            {[8, 15, 25, 16, 21, 10].map((v, i) => (
              <i key={i} style={{ height: v, animationDelay: i * -0.16 + 's' }} />
            ))}
          </span>
        </button>
      </div>
      <div className="bento">
        <Cash />
        <Payment />
      </div>
      <section className="actions">
        <h2>{t('Quick actions|ज़रूरी काम|झटपट कामे|Quick actions')}</h2>
        <div className="actionsGrid">
          {actions.map(([label, view, id], i) => (
            <button key={i} className="paper tile" onClick={() => go(view, id)}>
              <Art type={i} />
              <span>{t(label)}</span>
              <ChevronRight size={18} />
            </button>
          ))}
        </div>
      </section>
      <Records home />
    </div>
  )
}
