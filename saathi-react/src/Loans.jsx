import { useState } from 'react'
import { CalendarDays, Landmark, CheckCircle2, AlertTriangle, ArrowRight, RotateCcw } from 'lucide-react'
import {
  useApp,
  Action,
  Line,
  Listen,
  labels,
  when,
  emi,
  rs,
  projected,
  income,
  expenses,
  avg,
  defaultPlan,
  Modal,
} from './core'
import { Print } from './Art'
import { Amount } from './core'

const fields = {
  balance: 'Set aside today|अभी अलग रखी रकम|आज बाजूला ठेवलेली रक्कम|Abhi bacha kar rakhe',
  days: 'Workdays before EMI|किस्त तक काम के दिन|हप्त्यापूर्वीचे कामाचे दिवस|EMI se pehle kaam ke din',
  daily: 'Earnings per workday|रोज़ की कमाई|दिवसाची कमाई|Din ki kamaai',
  cost: 'Cost per workday|रोज़ का खर्च|दिवसाचा खर्च|Din ka kharcha',
  extra: 'Other costs before EMI|किस्त से पहले अन्य खर्च|हप्त्याआधी इतर खर्च|EMI se pehle aur kharche',
}
const total = 'Total repayment|कुल चुकौती|एकूण परतफेड|Kul chukana hai'
const terms = 'Loan details|लोन का विवरण|कर्जाचा तपशील|Loan details'
const quiz = 'Check my understanding|अपनी समझ जाँचें|समज तपासा|Meri samajh check karo'
function schedule(date, i) {
  const d = new Date(date + 'T12:00')
  d.setMonth(d.getMonth() + i)
  return d
}
const dateStyle = { day: 'numeric', month: 'long', year: 'numeric' }
function Quiz({ close }) {
  const { data, lang, t } = useApp()
  const [answers, set] = useState([]),
    [result, show] = useState(false)
  const questions = [
    [
      'How much will you pay in total?|कुल कितना चुकाएँगे?|एकूण किती फेडाल?|Kul kitna chukaoge?',
      [rs(emi), rs(emi * 4), rs(emi * 5)],
      1,
    ],
    [
      'When is the first EMI due?|पहली किस्त कब है?|पहिला हप्ता कधी आहे?|Pehli EMI kab hai?',
      [0, 1, 2].map((i) => when(schedule(data.due, i), lang, dateStyle)),
      0,
    ],
  ]
  const correct = questions.every((q, i) => answers[i] === q[2])
  return (
    <Modal title={t(quiz)} close={close}>
      <div className="stack">
        {questions.map(([q, opts, key], i) => (
          <div className="stack tight" key={i}>
            <h3>{t(q)}</h3>
            <div className="choices">
              {opts.map((v, j) => (
                <button
                  key={j}
                  disabled={result}
                  aria-pressed={answers[i] === j}
                  onClick={() => {
                    const next = [...answers]
                    next[i] = j
                    set(next)
                  }}
                >
                  {v}
                </button>
              ))}
            </div>
            {result && answers[i] !== key && (
              <p>
                {t('Correct answer|सही जवाब|बरोबर उत्तर|Sahi jawab')} · {opts[key]}
              </p>
            )}
          </div>
        ))}
        {result && (
          <p role="status">
            {t(
              correct
                ? 'Both answers are correct.|दोनों जवाब सही हैं।|दोन्ही उत्तरे बरोबर आहेत.|Dono sahi hain.'
                : 'Four equal payments of ₹2,700 add up to ₹10,800.|₹2,700 की चार किस्तों का कुल ₹10,800 है।|₹2,700 चे चार हप्ते म्हणजे ₹10,800.|₹2,700 ki chaar EMI ka total ₹10,800 hai.',
            )}
          </p>
        )}
        <Action
          disabled={answers[0] == null || answers[1] == null}
          onClick={() => {
            if (!result) show(true)
            else if (correct) close()
            else {
              show(false)
              set([])
            }
          }}
        >
          {t(
            !result
              ? 'Check answers|जवाब जाँचें|उत्तरे तपासा|Jawab dekho'
              : correct
                ? labels.close
                : 'Try again|फिर कोशिश करें|पुन्हा प्रयत्न करा|Phir se',
          )}
        </Action>
      </div>
    </Modal>
  )
}
export default function Loans() {
  const { data, record, id, go, t, lang, save, notify } = useApp()
  const [plan, set] = useState(record?.data || data.plan)
  const [modal, open] = useState('')
  const edit = id === 'plan' || !!record
  const cash = projected(plan),
    left = cash - emi
  const due = when(schedule(data.due, 0), lang, dateStyle)
  const remaining = Math.max(0, Math.ceil((schedule(data.due, 0) - new Date()) / 86400000))
  const valid = Object.keys(fields).every(
    (k) =>
      plan[k] !== '' &&
      Number.isInteger(+plan[k]) &&
      +plan[k] >= 0 &&
      +plan[k] <= (k === 'days' ? remaining : 1000000),
  )
  const current = t(
    'Estimated balance before EMI|किस्त से पहले अनुमानित रकम|हप्त्यापूर्वी अंदाजित शिल्लक|EMI se pehle andazaa',
  )
  const after = t(
    left >= 0
      ? 'Left after EMI|किस्त के बाद शेष|हप्त्यानंतर शिल्लक|EMI ke baad'
      : 'Estimated shortfall|अनुमानित कमी|अंदाजित तूट|Itna kam padega',
  )
  const note = t(
    'This plan uses your estimates. Include rest days and other payments in other costs.|यह आपके अनुमान पर आधारित है। छुट्टी का खर्च और अन्य भुगतान भी जोड़ें।|हे तुमचे अंदाज आहेत. सुट्टीचा खर्च व इतर देणी समाविष्ट करा.|Yeh andaaza hai. Chhutti aur baaki payments ko aur kharchon mein jodo.',
  )
  const summary =
    t(
      'You pay ₹2,700 each month for four months. The first payment is due on |चार महीने तक ₹2,700 हर महीने। पहली किस्त की तारीख है |चार महिने दरमहा ₹2,700. पहिला हप्ता आहे |Chaar mahine har mahine ₹2,700. Pehli EMI hai ',
    ) +
    due +
    '.'
  return (
    <>
      <nav className="tabs">
        <button aria-pressed={!edit} onClick={() => go('loans')}>
          {t(terms)}
        </button>
        <button aria-pressed={edit} onClick={() => go('loans', 'plan')}>
          {t(labels.scenario)}
        </button>
      </nav>
      {edit && (
        <div className="phoneForecast" aria-live="polite">
          {after} · {valid ? rs(Math.abs(left)) : '—'}
        </div>
      )}
      {!edit ? (
        <div className="split">
          <section className="paper panel stack">
            <div className="row between">
              <h2>{t('Repayment schedule|किस्तों की तारीखें|हप्त्यांचे वेळापत्रक|EMI dates')}</h2>
              <Listen text={summary} />
            </div>
            <p>{summary}</p>
            <div>
              {[0, 1, 2, 3].map((i) => (
                <Line
                  key={i}
                  label={
                    <span className="row">
                      <CalendarDays size={18} />
                      {when(schedule(data.due, i), lang, dateStyle)}
                    </span>
                  }
                >
                  {rs(emi)}
                </Line>
              ))}
            </div>
            <Action onClick={() => open('quiz')} secondary>
              {t(quiz)}
            </Action>
          </section>
          <section className="paper panel stack">
            <h2 className="row">
              <Landmark />
              {t('Sample loan|नमूना लोन|नमुना कर्ज|Sample loan')}
            </h2>
            <div>
              <Line label={t('Loan amount|लोन राशि|कर्जाची रक्कम|Loan amount')}>{rs(10800)}</Line>
              <Line label={t('Annual interest|सालाना ब्याज|वार्षिक व्याज|Saalana byaaj')}>0%</Line>
              <Line label={t('Processing fee|प्रक्रिया शुल्क|प्रक्रिया शुल्क|Processing fee')}>
                {rs(0)}
              </Line>
              <Line label={t(total)}>{rs(10800)}</Line>
            </div>
            <p className="muted">
              {t(
                'Late fees are not specified. Check the lender’s terms.|देरी का शुल्क नहीं बताया गया है। शर्तें जाँचें।|विलंब शुल्क दिलेले नाही. अटी तपासा.|Late fee nahi di gayi hai. Terms dekho.',
              )}
            </p>
            <Action onClick={() => go('loans', 'plan')} arrow>
              {t(labels.scenario)}
            </Action>
          </section>
        </div>
      ) : (
        <div className="split">
          <section className="paper panel stack">
            <div className="row between">
              <h2>
                {t('What if my income changes?|कमाई बदल जाए तो?|कमाई बदलली तर?|Kamaai badal gayi toh?')}
              </h2>
              <button
                className="iconbtn"
                aria-label={t('Reset|फिर से|पूर्ववत|Reset')}
                onClick={() => set(defaultPlan)}
              >
                <RotateCcw size={18} />
              </button>
            </div>
            <div className="choices">
              <button onClick={() => set({ ...plan, extra: 1200 })}>
                {t('₹1,200 extra cost|₹1,200 अतिरिक्त खर्च|₹1,200 जादा खर्च|₹1,200 aur kharcha')}
              </button>
              <button onClick={() => set({ ...plan, days: Math.max(0, Number(plan.days) - 2) })}>
                {t('2 fewer workdays|2 दिन कम काम|2 दिवस कमी काम|2 din kam')}
              </button>
              {[7, 30].map((n) => (
                <button
                  key={n}
                  onClick={() => set({ ...plan, daily: avg(income, n), cost: avg(expenses, n) })}
                >
                  {t('#-day average|# दिन का औसत|# दिवसांची सरासरी|# din ka average').replace('#', n)}
                </button>
              ))}
            </div>
            {Object.entries(fields).map(([key, s]) => {
              const max = key === 'days' ? remaining : key === 'balance' ? 10000 : 3000
              return (
                <div key={key} className="slider">
                  <label className="row between">
                    {t(s)}
                    <span>
                      {key !== 'days' && '₹'}
                      <input
                        inputMode="numeric"
                        value={plan[key]}
                        onChange={(e) => {
                          if (/^\d{0,7}$/.test(e.target.value)) set({ ...plan, [key]: e.target.value })
                        }}
                      />
                    </span>
                  </label>
                  <input
                    type="range"
                    aria-label={t(s)}
                    min={0}
                    max={max}
                    step={key === 'days' ? 1 : 10}
                    value={Math.min(max, +plan[key])}
                    onChange={(e) => set({ ...plan, [key]: +e.target.value })}
                  />
                </div>
              )
            })}
            <small>{note}</small>
          </section>
          <aside className="stack">
            <div className="payment calc">
              <Print />
              <div className="row">
                {left >= 0 ? <CheckCircle2 /> : <AlertTriangle />}
                {after}
              </div>
              <div className="bigNumber" aria-live="polite">
                {valid ? <Amount key={left < 0 ? 'loss' : 'gain'} value={Math.abs(left)} /> : '—'}
              </div>
              <div>
                {current} · {valid ? rs(cash) : '—'}
              </div>
              <div className="row between">
                {due}
                <b>−{rs(emi)}</b>
              </div>

              <button className="btn white" disabled={!valid} onClick={() => open('review')}>
                {t('Review this plan|योजना जाँचें|योजना तपासा|Plan dekho')}
                <ArrowRight size={18} />
              </button>
              {!valid && (
                <span>
                  {t(
                    'Check the amounts and remaining days.|रकम और बचे दिन जाँचें।|रक्कम व उरलेले दिवस तपासा.|Rakam aur din dekho.',
                  )}
                </span>
              )}
            </div>
            <section className="paper panel">
              <h3>{t('Daily averages|दैनिक औसत|रोजची सरासरी|Roz ka average')}</h3>
              {[7, 30].map((n) => (
                <Line key={n} label={t('# days|# दिन|# दिवस|# din').replace('#', n)}>
                  {rs(avg(income, n))} / {rs(avg(expenses, n))}
                </Line>
              ))}
              <small>
                {t(labels.earnings)} / {t(labels.expenses)}
              </small>
            </section>
          </aside>
        </div>
      )}
      {modal === 'quiz' && <Quiz close={() => open('')} />}
      {modal === 'review' && (
        <Modal title={t(labels.review)} close={() => open('')}>
          <div>
            {Object.keys(fields).map((k) => (
              <Line key={k} label={t(fields[k])}>
                {k === 'days' ? plan[k] : rs(+plan[k])}
              </Line>
            ))}
            <Line label={current}>{rs(cash)}</Line>
            <Line label={after}>{rs(Math.abs(left))}</Line>
          </div>
          <p>
            {t(
              'Saving changes your Home forecast only.|सहेजने से सिर्फ़ होम का अनुमान बदलेगा।|फक्त मुख्यपृष्ठाचा अंदाज बदलेल.|Sirf Home ka estimate badlega.',
            )}
          </p>
          <Action
            onClick={() => {
              save('loans', plan, 'saved')
              go('home')
              notify(t(labels.saved))
            }}
          >
            {t('Save plan|योजना सहेजें|योजना जतन करा|Plan save karo')}
          </Action>
        </Modal>
      )}
    </>
  )
}
