import { useState } from 'react'
import {
  Phone,
  ShieldCheck,
  ExternalLink,
  ShieldAlert,
  FileText,
  Plus,
  Download,
  CalendarDays,
  ArrowRight,
  Check,
  CircleCheck,
  ChevronRight,
  ClipboardCheck,
  LockKeyhole,
} from 'lucide-react'
import {
  useApp,
  labels,
  titles,
  Listen,
  VoiceField,
  Action,
  Status,
  Line,
  claimData,
  today,
  dayOffset,
  iso,
  when,
  rs,
} from './core'
import { Art } from './Art'

const choices = {
  category: [
    'Unknown debit|अनजान कटौती|अनोळखी व्यवहार|Anjaan debit',
    'Suspicious call or message|संदिग्ध कॉल या संदेश|संशयास्पद कॉल किंवा संदेश|Shak wala call ya message',
    'Paid a scammer|ठग को भुगतान|फसवणूक करणाऱ्याला पैसे दिले|Scammer ko paise diye',
    'Other|अन्य|इतर|Aur kuch',
  ],
  channel: [
    'UPI|यूपीआई|यूपीआय|UPI',
    'Card|कार्ड|कार्ड|Card',
    'Bank transfer|बैंक ट्रांसफ़र|बँक हस्तांतरण|Bank transfer',
    'No payment|भुगतान नहीं|पैसे दिले नाहीत|Payment nahi',
    'Unsure|पता नहीं|माहीत नाही|Pata nahi',
  ],
  resolution: [
    'Investigate|जाँच करें|तपास करा|Jaanch karo',
    'Request refund|पैसे वापस माँगें|परतावा मागा|Refund maango',
    'Correct an error|गलती सुधारें|चूक दुरुस्त करा|Galti sudhaaro',
  ],
}
const fields = {
  ...labels,
  channel: 'Payment method|भुगतान का तरीका|पैसे कसे दिले|Payment kaise kiya',
  resolution: 'Requested help|क्या मदद चाहिए|काय मदत हवी|Kya madad chahiye',
  category: 'Incident type|घटना का प्रकार|घटनेचा प्रकार|Kya hua',
  amount: 'Amount lost|कितना नुकसान हुआ|किती नुकसान झाले|Kitna nuksaan',
  photo: 'Accident photo|दुर्घटना की तस्वीर|अपघाताचा फोटो|Accident photo',
  bill: 'Medical bill|इलाज का बिल|उपचाराचे बिल|Medical bill',
  note: 'Additional details|अतिरिक्त विवरण|अधिक तपशील|Aur jaankari',
}
const claimKeys = ['story', 'date', 'place', 'impact']
const fraudKeys = ['category', 'channel', 'amount', 'date', 'story', 'resolution']
const docs = ['photo', 'bill']
const docLabel = 'Sample documents|नमूना दस्तावेज़|नमुना कागदपत्रे|Sample documents'
const support =
  'Contact your bank immediately through its official app or the number on your card. For financial cyber fraud, call 1930 and report it on the national portal.|अपने बैंक के ऐप या कार्ड पर दिए नंबर से तुरंत बैंक से संपर्क करें। ऑनलाइन वित्तीय धोखाधड़ी के लिए 1930 पर कॉल करें और राष्ट्रीय पोर्टल पर रिपोर्ट करें।|बँकेच्या अधिकृत ॲपमधून किंवा कार्डवरील क्रमांकावर त्वरित संपर्क करा. आर्थिक सायबर फसवणुकीसाठी 1930 वर फोन करा आणि राष्ट्रीय पोर्टलवर तक्रार करा.|Turant bank ke official app ya card par diye number se sampark karo. Online financial fraud ke liye 1930 par call aur national portal par report karo.'
const sampleSMS =
  'Urgent! Your KYC expires today. Share your OTP to avoid account suspension.|ज़रूरी! आज केवाईसी बंद हो जाएगी। खाता चालू रखने के लिए ओटीपी भेजें।|तातडीचे! आज केवायसी संपेल. खाते सुरू ठेवण्यासाठी ओटीपी पाठवा.|Urgent! Aaj KYC khatam. Account chalu rakhne ke liye OTP bhejo.'
const sample = 'Use example|उदाहरण भरें|उदाहरण वापरा|Example lo'
const progress = 'Case history|मामले का इतिहास|प्रकरणाचा इतिहास|Case history'
const noData = 'Skipped|छोड़ा गया|वगळले|Chhoda'
const optional = 'Optional|वैकल्पिक|ऐच्छिक|Optional'
const invalidSecrets = (v) =>
  /(\d[ \-]?){12,}|(?:otp|pin|ओटीपी|पिन|password|पासवर्ड)\s*[:=\-]?\s*[\d०-९]{3,}/i.test(v)
function Guidance() {
  const { t } = useApp()
  return (
    <section className="paper panel stack emergency">
      <div className="row between">
        <h2 className="row">
          <ShieldAlert />
          {t('Money taken?|पैसे कट गए?|पैसे गेले का?|Paise kat gaye?')}
        </h2>
        <Listen text={t(support)} />
      </div>
      <p>{t(support)}</p>
      <div className="row wrap">
        <a className="btn emergencyTel" href="tel:1930">
          <Phone size={17} />
          {t('Call 1930|1930 पर कॉल करें|1930 वर फोन करा|1930 par call')}
        </a>
        <a className="link" target="_blank" rel="noreferrer" href="https://www.cybercrime.gov.in/">
          {t('National portal|राष्ट्रीय पोर्टल|राष्ट्रीय पोर्टल|National portal')}
          <ExternalLink size={15} />
        </a>
      </div>
    </section>
  )
}
function Checker() {
  const { t, go } = useApp(),
    [text, set] = useState(''),
    [checked, check] = useState(false)
  const flags = [
    [
      /otp|pin|password|पासवर्ड|पिन|ओटीपी|cvv/i,
      'Requests for secrets|गुप्त जानकारी|गुप्त माहिती|Secret details',
    ],
    [
      /urgent|expires?|block|suspend|today|बंद|आज|तातडी|ज़रूरी|turant|aaj|तुरंत/i,
      'Time pressure|जल्दबाज़ी का दबाव|घाईचा दबाव|Jaldi ka pressure',
    ],
    [/https?:|www\.|\.in\b|\.com|bit\.ly|link|लिंक/i, 'External link|बाहरी लिंक|बाहेरील दुवा|Baahari link'],
    [
      /reward|prize|cashback|lottery|इनाम|बक्षीस|जीत|लॉटरी|इनाम|jeet/i,
      'Prize offer|इनाम का लालच|बक्षिसाचे आमिष|Inaam ka laalach',
    ],
  ].filter(([re]) => re.test(text))
  return (
    <section className="paper panel stack">
      <h2>{t(labels.check)}</h2>
      <p className="muted">{t(labels.safe)}</p>
      <VoiceField
        multi
        label={t('Message|संदेश|संदेश|Message')}
        value={text}
        onChange={(v) => {
          set(v)
          check(false)
        }}
      />
      <div className="row between wrap">
        <button
          className="link"
          onClick={() => {
            set(t(sampleSMS))
            check(false)
          }}
        >
          {t(sample)}
        </button>
        <Action disabled={!text.trim()} onClick={() => check(true)}>
          {t('Scan for warning signs|संकेत जाँचें|धोक्याचे संकेत तपासा|Warning signs dekho')}
        </Action>
      </div>
      {checked && (
        <div role="status" className="note stack">
          <h3>
            {t(
              flags.length
                ? 'Warning signs found|खतरे के संकेत मिले|धोक्याचे संकेत सापडले|Warning signs mile'
                : 'Safety unknown|सुरक्षा अज्ञात है|सुरक्षितता माहीत नाही|Safety pata nahi',
            )}
          </h3>
          {flags.length > 0 && <b>{flags.map((f) => t(f[1])).join(' · ')}</b>}
          <p>
            {t(
              'A keyword scan cannot verify the sender. Avoid links and verify independently with the bank.|शब्दों से पहचान तय नहीं होती। लिंक न खोलें और सीधे बैंक से जाँचें।|शब्दांवरून खात्री होत नाही. लिंक उघडू नका. बँकेकडे थेट चौकशी करा.|Words se sender verify nahi hota. Link mat kholo. Bank se directly check karo.',
            )}
          </p>
          <button className="link" onClick={() => go('fraud', 'new')}>
            {t(labels.report)}
            <ArrowRight size={16} />
          </button>
        </div>
      )}
    </section>
  )
}
function Lines({ d, fraud }) {
  const { t, lang } = useApp()
  return (
    <div>
      {[...(fraud ? fraudKeys : [...claimKeys, ...docs]), ...(d.note ? ['note'] : [])].map((k) => {
        const v = d[k]
        const show =
          v == null || v === ''
            ? t(noData)
            : choices[k]
              ? t(choices[k][v])
              : k === 'amount'
                ? rs(+v)
                : k === 'date'
                  ? when(v + 'T12:00', lang, { day: 'numeric', month: 'short', year: 'numeric' })
                  : docs.includes(k)
                    ? t('Sample attached|नमूना जुड़ा|नमुना जोडला|Sample laga')
                    : v
        return (
          <Line key={k} label={t(fields[k])}>
            {show}
          </Line>
        )
      })}
    </div>
  )
}

function Policy() {
  const { t } = useApp()
  return (
    <div className="paper panel stack">
      <div className="row">
        <Art type={1} />
        <div>
          <small>{t('Sample policy|नमूना पॉलिसी|नमुना पॉलिसी|Sample policy')} · 2841</small>
          <h2>{t('Personal accident|व्यक्तिगत दुर्घटना|वैयक्तिक अपघात|Personal accident')}</h2>
        </div>
      </div>
      <p>
        {t(
          'Keep the incident date, location, photos and medical bills handy. This demo uses sample documents.|तारीख, जगह, तस्वीर और इलाज का बिल तैयार रखें। यहाँ नमूना दस्तावेज़ लगेंगे।|तारीख, ठिकाण, फोटो आणि उपचाराचे बिल जवळ ठेवा. येथे नमुना कागदपत्रे वापरली जातील.|Date, jagah, photo aur bill ready rakho. Demo mein sample documents lagenge.',
        )}
      </p>
    </div>
  )
}

function Form({ fraud }) {
  const { t, go, record, save, notify, lang } = useApp(),
    kind = fraud ? 'fraud' : 'insurance'
  const [d, set] = useState(() => claimData(record, t))
  const [review, show] = useState(false),
    [consent, agree] = useState(false)
  const update = (patch) => {
    set((prev) => ({ ...prev, ...patch }))
    agree(false)
  }
  const missing = claimKeys.filter((k) => !d[k]?.trim())
  const sensitive = [d.story, d.place, d.impact].some((v) => invalidSecrets(v || ''))
  const validDate = !d.date || d.date <= iso(today())
  const validAmount = !d.amount || (/^\d{1,8}(\.\d{1,2})?$/.test(d.amount) && d.channel !== 3)
  const ready =
    validDate &&
    !sensitive &&
    (fraud
      ? d.category != null && d.channel != null && d.resolution != null && validAmount
      : !missing.length && docs.every((k) => d[k]))
  const takeSample = () =>
    update(
      fraud
        ? {
            category: 0,
            channel: 0,
            amount: '1200',
            resolution: 0,
            date: iso(dayOffset(-1)),
            story: t(
              'I saw a payment I did not make.|मैंने यह भुगतान नहीं किया।|मी हा व्यवहार केला नाही.|Maine yeh payment nahi kiya.',
            ),
          }
        : {
            date: iso(dayOffset(-2)),
            ...(!d.place && { place: t('Pune|पुणे|पुणे|Pune') }),
            ...(!d.story && {
              story: t(
                'I slipped while delivering an order.|डिलीवरी करते समय फिसल गया।|डिलिव्हरी करताना घसरलो.|Delivery ke waqt phisal gaya.',
              ),
            }),
            ...(!d.impact && {
              impact: t(
                'Injured my left wrist.|बाईं कलाई में चोट लगी।|डाव्या मनगटाला दुखापत झाली.|Baayi kalai par chot lagi.',
              ),
            }),
          },
    )
  const finish = (status) => {
    const next = save(kind, d, status, record?.id)
    go(status === 'draft' ? 'cases' : kind, status === 'draft' ? '' : next)
    notify(
      t(
        status === 'draft'
          ? labels.saved
          : 'Demo case created|डेमो मामला बना|डेमो प्रकरण तयार झाले|Demo case bana',
      ),
    )
  }
  return (
    <section className="paper panel stack">
      <div className="row between wrap">
        <h2>{t(review ? labels.review : fraud ? labels.report : labels.claim)}</h2>
        {!review && (
          <button className="link" onClick={takeSample}>
            {t(sample)}
          </button>
        )}
      </div>
      {review ? (
        <>
          <Lines d={d} fraud={fraud} />
          <label className="consent">
            <input type="checkbox" checked={consent} onChange={(e) => agree(e.target.checked)} />
            {t(
              'I reviewed the details. |मैंने जानकारी जाँच ली है। |मी तपशील तपासले आहेत. |Maine details check kar li. ',
            )}
            {t(labels.simulate)}
          </label>
          <div className="row between wrap">
            <Action
              secondary
              onClick={() => {
                show(false)
                agree(false)
              }}
            >
              {t(labels.edit)}
            </Action>
            <Action disabled={!consent || !ready} onClick={() => finish('sent')}>
              {t('Submit demo|डेमो जमा करें|डेमो सादर करा|Demo submit karo')}
            </Action>
          </div>
        </>
      ) : (
        <>
          <small>{t(labels.safe)}</small>
          {!fraud && (
            <div className="note stack tight">
              <b>
                {4 - missing.length}/4 · {t(missing.length ? fields[missing[0]] : docLabel)}
              </b>
              <progress value={4 - missing.length} max={4} />
            </div>
          )}
          {(fraud ? fraudKeys : claimKeys).map((k) => {
            const label =
              t(fields[k]) + (fraud && ['date', 'story', 'amount'].includes(k) ? ' · ' + t(optional) : '')
            if (choices[k])
              return (
                <fieldset key={k}>
                  <legend>{label}</legend>
                  <div className="choices">
                    {choices[k].map((s, i) => (
                      <button
                        key={i}
                        aria-pressed={d[k] === i}
                        onClick={() =>
                          update({ [k]: i, ...(k === 'channel' && i === 3 ? { amount: '' } : {}) })
                        }
                      >
                        {t(s)}
                      </button>
                    ))}
                  </div>
                </fieldset>
              )
            if (k === 'date')
              return (
                <label className="field" key={k}>
                  {label}
                  <input
                    type="date"
                    max={iso(today())}
                    value={d.date || ''}
                    onChange={(e) => update({ date: e.target.value })}
                  />
                </label>
              )
            if (k === 'amount')
              return d.channel === 3 ? null : (
                <label className="field" key={k}>
                  {label}
                  <input
                    placeholder="₹"
                    inputMode="decimal"
                    value={d.amount || ''}
                    onChange={(e) => update({ amount: e.target.value })}
                  />
                </label>
              )
            return (
              <VoiceField
                key={k}
                label={label}
                value={d[k]}
                multi={k === 'story'}
                onChange={(v) => update({ [k]: v })}
              />
            )
          })}
          {!fraud && (
            <fieldset>
              <legend>{t(docLabel)}</legend>
              <div className="choices">
                {docs.map((k) => (
                  <button key={k} aria-pressed={!!d[k]} onClick={() => update({ [k]: !d[k] })}>
                    {d[k] ? <Check size={16} /> : <Plus size={16} />}
                    {t(fields[k])}
                  </button>
                ))}
              </div>
            </fieldset>
          )}
          {sensitive && <small className="error">{t(labels.safe)}</small>}
          {(!validDate || !validAmount) && (
            <small className="error">
              {t(
                'Use a past or current date and a valid amount.|आज या पिछली तारीख और सही रकम दें।|आजची किंवा मागील तारीख आणि योग्य रक्कम द्या.|Sahi date aur amount daalo.',
              )}
            </small>
          )}
          <div className="row between wrap">
            <Action
              secondary
              disabled={sensitive || !validDate || !validAmount}
              onClick={() => finish('draft')}
            >
              {t('Save draft|मसौदा सहेजें|मसुदा जतन करा|Draft save karo')}
            </Action>
            <Action
              disabled={!ready}
              arrow
              onClick={() => {
                show(true)
                window.scrollTo(0, 0)
              }}
            >
              {t(labels.review)}
            </Action>
          </div>
        </>
      )}
    </section>
  )
}

function Receipt({ fraud }) {
  const { t, record: r, save, lang } = useApp()
  const [note, set] = useState(''),
    [confirm, agree] = useState(false)
  const advance = (status, d = r.data) => {
    save(r.kind, d, status, r.id)
    agree(false)
  }
  const download = () => {
    const blob = new Blob(
      [
        [
          t(labels.simulate),
          t(labels[titles[r.kind]]) + ' #' + r.id,
          ...r.events.map(
            (e) =>
              new Date(e.time).toLocaleString(['en-IN', 'hi-IN', 'mr-IN', 'en-IN'][lang]) +
              ' · ' +
              t(labels[e.status]),
          ),
        ].join('\n'),
      ],
      { type: 'text/plain;charset=utf-8' },
    )
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = r.id + '.txt'
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 2000)
  }
  return (
    <div className="paper panel stack">
      <div className="row between">
        <h2>#{r.id}</h2>
        <Status value={r.status} />
      </div>
      <p>{t(labels.simulate)}</p>
      <div className="note stack">
        {r.status === 'sent' &&
          (fraud ? (
            <>
              <Action onClick={() => advance('escalated')}>
                {t('Simulate escalation|आगे भेजने का अभ्यास|पुढे पाठवण्याचा सराव|Escalation demo')}
              </Action>
              <Action secondary onClick={() => advance('proposed')}>
                {t('Simulate response|जवाब का अभ्यास|उत्तराचा सराव|Response demo')}
              </Action>
            </>
          ) : r.data.note ? (
            <Action onClick={() => advance('done')}>
              {t('Simulate closure|मामला पूरा करने का अभ्यास|प्रकरण बंद करण्याचा सराव|Closure demo')}
            </Action>
          ) : (
            <Action onClick={() => advance('more')}>
              {t('Simulate follow-up|अगले सवाल का अभ्यास|पुढील प्रश्नाचा सराव|Follow-up demo')}
            </Action>
          ))}
        {r.status === 'more' && (
          <>
            <VoiceField
              label={t(
                'Where did you receive treatment?|इलाज कहाँ हुआ?|उपचार कुठे झाले?|Ilaaj kahaan hua?',
              )}
              value={note}
              onChange={set}
            />
            <Action
              disabled={!note.trim() || invalidSecrets(note)}
              onClick={() => advance('sent', { ...r.data, note })}
            >
              {t('Add to case|जानकारी जोड़ें|माहिती जोडा|Jaankari jodo')}
            </Action>
          </>
        )}
        {r.status === 'escalated' && (
          <Action onClick={() => advance('proposed')}>
            {t('Simulate response|जवाब का अभ्यास|उत्तराचा सराव|Response demo')}
          </Action>
        )}
        {r.status === 'proposed' && (
          <>
            <p>
              {t(
                'Sample response received. No refund has been issued. Reopen if you need more help.|नमूना उत्तर मिला। पैसे वापस नहीं आए। और मदद के लिए फिर खोलें।|नमुना उत्तर आले. परतावा मिळालेला नाही. मदतीसाठी पुन्हा उघडा.|Demo jawab mila. Refund nahi mila. Help ke liye phir kholo.',
              )}
            </p>
            <label className="consent">
              <input type="checkbox" checked={confirm} onChange={(e) => agree(e.target.checked)} />
              {t('I accept this response|मैं जवाब से सहमत हूँ|मी उत्तर स्वीकारतो|Jawab manzoor hai')}
            </label>
            <div className="row wrap">
              <Action disabled={!confirm} onClick={() => advance('done')}>
                {t('Close case|मामला बंद करें|प्रकरण बंद करा|Case band karo')}
              </Action>
              <Action secondary onClick={() => advance('sent')}>
                {t('Reopen|फिर खोलें|पुन्हा उघडा|Phir kholo')}
              </Action>
            </div>
          </>
        )}
        {r.status === 'done' && (
          <div className="row">
            <CircleCheck />
            {t(labels.done)}
          </div>
        )}
      </div>
      <h3>{t(progress)}</h3>
      <div className="timeline">
        {r.events.map((e, i) => (
          <div className="row between" key={i}>
            <b>{t(labels[e.status])}</b>
            <small>
              {when(e.time, lang, { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })}
            </small>
          </div>
        ))}
      </div>
      <details>
        <summary>{t(labels.details)}</summary>
        <Lines d={r.data} fraud={fraud} />
      </details>
      <Action secondary onClick={download}>
        <Download size={18} />
        {t(
          'Download demo receipt|डेमो रसीद डाउनलोड करें|डेमो पावती डाउनलोड करा|Demo receipt download karo',
        )}
      </Action>
    </div>
  )
}
export default function Cases({ fraud }) {
  const { t, go, id, record, data } = useApp()
  const kind = fraud ? 'fraud' : 'insurance',
    all = data.cases.filter((r) => r.kind === kind)
  const actions = fraud
    ? [
        [labels.check, 'check', 2],
        [labels.report, 'new', 3],
      ]
    : [[labels.claim, 'new', 1]]
  const intro = fraud ? <Guidance /> : <Policy />
  return (
    <div className="split journey">
      <aside className="stack">
        {intro}
        <section className="paper menu">
          {actions.map(([s, path, i]) => (
            <button
              key={path}
              aria-current={id === path ? 'page' : undefined}
              onClick={() => go(kind, path)}
            >
              <Art type={i} />
              {t(s)}
              <ChevronRight size={18} />
            </button>
          ))}
        </section>
      </aside>
      {!id ? (
        <section className="paper panel stack">
          <h2>{t(labels.cases)}</h2>
          {all.map((r) => (
            <button key={r.id} className="row miniRecord" onClick={() => go(kind, r.id)}>
              <FileText />
              <b>#{r.id}</b>
              <Status value={r.status} />
              <ChevronRight size={18} />
            </button>
          ))}
          {!all.length && <p>—</p>}
          <p className="muted">{t(labels.simulate)}</p>
        </section>
      ) : id === 'check' ? (
        <Checker />
      ) : record && record.status !== 'draft' ? (
        <Receipt fraud={fraud} />
      ) : (
        <Form fraud={fraud} />
      )}
    </div>
  )
}
