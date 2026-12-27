import { createContext, useContext, useEffect, useState, useRef } from 'react'
import { Mic, Square, Volume2, X, ArrowRight, CheckCircle2 } from 'lucide-react'
import { Dialog, DialogTitle, DialogContent, DialogClose } from './ui/dialog'

export const AppContext = createContext(null)
export const useApp = () => useContext(AppContext)
export const locales = ['en-IN', 'hi-IN', 'mr-IN', 'en-IN']
export const langNames = ['English', 'हिन्दी', 'मराठी', 'Hinglish']
export const tr = (i) => (s) => s.split('|')[i] || s.split('|')[0]
import { useReducedMotion } from 'motion/react'
import CountUp from './ui/CountUp'
export const rs = (n) =>
  (n < 0 ? '−' : '') + '₹' + Math.abs(n).toLocaleString('en-IN', { maximumFractionDigits: 2 })

export function Amount({ value }) {
  const still = useReducedMotion()
  if (still) return rs(value)
  return (
    <span className="amount">
      <span className="sr-only">{rs(value)}</span>
      <span aria-hidden="true">
        <CountUp
          trigger="load"
          from={value}
          to={value}
          duration={0.32}
          decimals={0}
          separator=","
          prefix="₹"
        />
      </span>
    </span>
  )
}
export const today = () => {
  const d = new Date()
  return new Date(d.getFullYear(), d.getMonth(), d.getDate(), 12)
}
export function dayOffset(n = 0, base = today()) {
  const d = new Date(base)
  d.setDate(d.getDate() + n)
  return d
}
export function iso(d) {
  return [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, '0'),
    String(d.getDate()).padStart(2, '0'),
  ].join('-')
}
export const when = (d, lang, options = { day: 'numeric', month: 'short' }) =>
  new Date(d).toLocaleDateString(locales[lang], options)
export const income = [
  700, 860, 740, 980, 750, 830, 920, 680, 860, 790, 1030, 950, 640, 750, 970, 750, 650, 780, 860, 800, 900,
  710, 720, 580, 900, 730, 1120, 770, 820, 1030,
]
export const expenses = [
  410, 500, 460, 520, 380, 430, 400, 350, 410, 520, 410, 420, 390, 460, 520, 430, 370, 540, 450, 510, 420,
  380, 410, 300, 490, 400, 550, 370, 490, 550,
]
export const sum = (a) => a.reduce((n, v) => n + v, 0)
export const avg = (a, n) => Math.round(sum(a.slice(-n)) / n)
export const emi = 2700
export const projected = (p) =>
  Number(p.balance) + Number(p.days) * (Number(p.daily) - Number(p.cost)) - Number(p.extra)
export const defaultPlan = { balance: 1400, days: 5, daily: 850, cost: 450, extra: 0 }
export const labels = {
  home: 'Home|होम|मुख्यपृष्ठ|Home',
  loans: 'Loans|लोन|कर्ज|Loan',
  insurance: 'Insurance|बीमा|विमा|Bima',
  fraud: 'Fraud help|धोखाधड़ी में मदद|फसवणूक मदत|Fraud help',
  cases: 'My cases|मेरे मामले|माझी प्रकरणे|Mere cases',
  ask: 'Ask Saathi|साथी से पूछें|साथीला विचारा|Saathi se poochho',
  brand: 'Saathi|साथी|साथी|Saathi',
  name: 'Arjun|अर्जुन|अर्जुन|Arjun',
  close: 'Close|बंद करें|बंद करा|Band karo',
  next: 'Continue|आगे बढ़ें|पुढे जा|Aage badho',
  back: 'Back|पीछे|मागे|Peechhe',
  draft: 'Draft|अधूरा|मसुदा|Draft',
  sent: 'Under review|जाँच जारी|तपासणी सुरू|Review mein',
  more: 'Information needed|जानकारी चाहिए|माहिती हवी|Jaankari chahiye',
  proposed: 'Response ready|जवाब आया|उत्तर आले|Jawab aaya',
  done: 'Closed|पूरा हुआ|पूर्ण|Poora hua',
  saved: 'Saved|सहेजा गया|जतन केले|Saved',
  escalated: 'Escalated|ऊपर भेजा गया|वर पाठवले|Aage bheja',
  loanTitle: 'EMI plan|किस्त की योजना|हप्त्याची योजना|EMI plan',
  insuranceTitle: 'Accident claim|दुर्घटना का दावा|अपघाताचा दावा|Accident claim',
  fraudTitle: 'Fraud report|धोखाधड़ी की रिपोर्ट|फसवणुकीची तक्रार|Fraud report',
  earnings: 'Earnings|कमाई|कमाई|Kamaai',
  expenses: 'Expenses|खर्च|खर्च|Kharcha',
  due: 'Next EMI|अगली किस्त|पुढचा हप्ता|Agli EMI',
  scenario: 'Try a what-if|बदलकर देखें|बदल करून पाहा|Badal kar dekho',
  simulate:
    'Demo only. Nothing is sent to a bank, insurer or the police.|यह अभ्यास है। बैंक, बीमा कंपनी या पुलिस को कुछ नहीं भेजा जाएगा।|हा सराव आहे. बँक, विमा कंपनी किंवा पोलिसांना काहीही पाठवले जाणार नाही.|Sirf demo hai. Bank, insurer ya police ko kuch nahi bheja jayega.',
  demo: 'Demo|डेमो|डेमो|Demo',
  view: 'View all|सभी देखें|सर्व पहा|Sab dekho',
  review: 'Review|जाँचें|तपासा|Review',
  edit: 'Edit|बदलें|बदला|Badlo',
  details: 'View details|विवरण देखें|तपशील पहा|Details dekho',
  safe: 'Use sample details only. Never enter a PIN, password, card number or OTP.|सिर्फ़ नमूना जानकारी दें। पिन, पासवर्ड, कार्ड नंबर या ओटीपी न डालें।|फक्त नमुना माहिती द्या. पिन, पासवर्ड, कार्ड क्रमांक किंवा ओटीपी देऊ नका.|Sirf sample dein. PIN, password, card number aur OTP mat daalo.',
  story: 'What happened?|क्या हुआ था?|काय झाले?|Kya hua tha?',
  date: 'When did it happen?|घटना कब हुई?|घटना कधी झाली?|Kab hua?',
  place: 'Where did it happen?|घटना कहाँ हुई?|घटना कुठे झाली?|Kahaan hua?',
  impact: 'Injury or damage|चोट या नुकसान|दुखापत किंवा नुकसान|Chot ya nuksaan',
  check: 'Check a message|संदेश जाँचें|संदेश तपासा|Message check karo',
  report: 'Report fraud|शिकायत दर्ज करें|तक्रार करा|Fraud report karo',
  claim: 'File a claim|दावा करें|दावा करा|Claim karo',
}
export const titles = { loans: 'loanTitle', insurance: 'insuranceTitle', fraud: 'fraudTitle' }
export const storageKey = 'saathi.review.v1'
export const demoClaim = {
  place: 'Pune|पुणे|पुणे|Pune',
  story:
    'My scooter slipped in the rain during a delivery.|डिलीवरी के दौरान बारिश में मेरी स्कूटी फिसल गई।|डिलिव्हरी करताना पावसात माझी स्कूटर घसरली.|Delivery karte waqt baarish mein meri scooter phisal gayi.',
}
export function seed() {
  const d = today()
  const due = new Date(d.getFullYear(), d.getMonth() + 1, 10, 12)
  const stamp = (i) => dayOffset(i).toISOString()
  return {
    lang: 0,
    dark: false,
    read: false,
    due: iso(due),
    plan: defaultPlan,
    cases: [
      {
        id: 'C1042',
        kind: 'insurance',
        status: 'draft',
        data: { sample: true },
        time: stamp(0),
        events: [],
      },
      { id: 'L1038', kind: 'loans', status: 'saved', data: defaultPlan, time: stamp(-1), events: [] },
      {
        id: 'F1029',
        kind: 'fraud',
        status: 'done',
        data: { channel: 0, category: 1, resolution: 0 },
        time: stamp(-4),
        events: [
          { status: 'sent', time: stamp(-6) },
          { status: 'done', time: stamp(-4) },
        ],
      },
    ],
  }
}
export const claimData = (r, t) =>
  r?.data.sample ? { place: t(demoClaim.place), story: t(demoClaim.story), ...r.data } : r?.data || {}
export function Modal({ title, children, close, className = '' }) {
  const { t } = useApp()
  return (
    <Dialog
      open
      onOpenChange={(v) => {
        if (!v) close()
      }}
    >
      <DialogContent aria-describedby={undefined} showCloseButton={false} className={'modal ' + className}>
        <div className="row between">
          <DialogTitle>{title}</DialogTitle>
          <DialogClose className="iconbtn" aria-label={t(labels.close)}>
            <X />
          </DialogClose>
        </div>
        {children}
      </DialogContent>
    </Dialog>
  )
}
export function Action({ children, onClick, secondary = false, arrow = false, ...rest }) {
  return (
    <button type="button" className={secondary ? 'btn second' : 'btn primary'} onClick={onClick} {...rest}>
      {children}
      {arrow && <ArrowRight size={18} />}
    </button>
  )
}
export function Listen({ text }) {
  const { lang, t, notify } = useApp()
  useEffect(() => () => window.speechSynthesis?.cancel(), [lang])
  return (
    <button
      className="iconbtn"
      type="button"
      aria-label={t('Listen|सुनें|ऐका|Suno')}
      onClick={() => {
        const warn = () =>
          notify(t('Audio unavailable|आवाज़ उपलब्ध नहीं है|आवाज उपलब्ध नाही|Audio nahi mila'))
        if (!window.speechSynthesis) return warn()
        if (speechSynthesis.speaking) {
          speechSynthesis.cancel()
          return
        }
        const u = new SpeechSynthesisUtterance(text)
        u.lang = lang === 3 ? 'hi-IN' : locales[lang]
        u.onerror = (e) => {
          if (!['canceled', 'interrupted'].includes(e.error)) warn()
        }
        speechSynthesis.speak(u)
      }}
    >
      <Volume2 size={19} />
    </button>
  )
}
export function MicInput({ onResult }) {
  const { t, lang, notify } = useApp()
  const speech = useRef(null)
  const [listening, set] = useState(false)
  useEffect(
    () => () => {
      const r = speech.current
      if (r) {
        r.onresult = r.onerror = r.onend = null
        r.abort()
      }
    },
    [lang],
  )
  function start() {
    if (listening) {
      speech.current?.stop()
      return
    }
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition
    const warn = () => {
      set(false)
      notify(
        t(
          'Voice input unavailable. Allow the microphone or type instead.|आवाज़ उपलब्ध नहीं। माइक की अनुमति दें या लिखें।|आवाज उपलब्ध नाही. माइकला परवानगी द्या किंवा लिहा.|Mic ki permission do ya type karo.',
        ),
      )
    }
    if (!Recognition) return warn()
    try {
      const r = (speech.current = new Recognition())
      r.lang = lang === 3 ? 'hi-IN' : locales[lang]
      r.continuous = true
      let transcript = ''
      r.onresult = (e) => {
        transcript = Array.from(e.results, (v) => v[0].transcript)
          .join(' ')
          .trim()
        onResult(transcript)
      }
      r.onerror = (e) => {
        if (e.error !== 'aborted' && !transcript) warn()
      }
      r.onend = () => set(false)
      r.start()
      set(true)
    } catch {
      warn()
    }
  }
  const title = t(
    listening
      ? 'Stop listening|रोकें|थांबा|Roko'
      : 'Speak using your browser|ब्राउज़र से बोलें|ब्राउझरवर बोला|Browser se bolo',
  )
  return (
    <button
      type="button"
      className={'mic iconbtn ' + (listening ? 'recording' : '')}
      title={title}
      aria-label={title}
      aria-pressed={listening}
      onClick={start}
    >
      {listening ? <Square size={17} fill="currentColor" /> : <Mic size={20} />}
    </button>
  )
}
export function VoiceField({ value = '', onChange, label, multi = false, placeholder = '' }) {
  const Tag = multi ? 'textarea' : 'input'
  return (
    <div className="field">
      {label}
      <div className="voicefield">
        <Tag
          maxLength={900}
          autoComplete="off"
          aria-label={label}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
        />
        <MicInput onResult={(v) => onChange(v.slice(0, 900))} />
      </div>
    </div>
  )
}
export function Line({ label, children }) {
  return (
    <div className="row between line">
      <span>{label}</span>
      <strong>{children}</strong>
    </div>
  )
}
export function Status({ value }) {
  const { t } = useApp()
  return (
    <span className={'badge ' + value}>
      {value === 'done' && <CheckCircle2 size={14} />}
      {t(labels[value])}
    </span>
  )
}
