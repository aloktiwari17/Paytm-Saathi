import { useState } from 'react'
import { ArrowRight, Send } from 'lucide-react'
import { Orb } from './Art'
import {
  useApp,
  Modal,
  VoiceField,
  Listen,
  labels,
  emi,
  rs,
  when,
  projected,
  avg,
  income,
  expenses,
} from './core'
const topics = [
  [
    'fraud',
    /fraud|scam|1930|unknown|lost|धोख|फसव|ठग|कट|पैसे गेले|chori|thag|चोरी|debit|stolen|otp|pin/i,
    labels.report,
  ],
  ['check', /message|sms|link|मैसेज|संदेश|लिंक/i, labels.check],
  ['cases', /status|case|ticket|स्थिति|प्रकरण|मामल|दर्जा|तक्रार|खबर/i, labels.cases],
  [
    'insurance',
    /insurance|claim|bima|beema|accident|बीमा|विमा|दावा|अपघात|चोट|दुर्घटना|injur/i,
    labels.insuranceTitle,
  ],
  ['income', /income|work|expense|earn|kharch|kamai|kamaai|कमाई|आय|खर्च|उत्पन्न|salary/i, labels.earnings],
  ['loans', /emi|loan|pay|लोन|किस्त|हप्ता|कर्ज|ईएमआई|क़िस्त|karz|hafta|kist/i, labels.loanTitle],
]
export default function Assistant({ close }) {
  const { lang, t, data, go, route } = useApp()
  const [text, set] = useState(''),
    [messages, update] = useState([])
  const claim = data.cases.find((r) => r.kind === 'insurance' && r.status === 'draft')
  const left = projected(data.plan) - emi
  const responses = {
    fraud: [
      t(
        'Contact your bank immediately. For financial cyber fraud, call 1930. Never share an OTP or PIN.|तुरंत बैंक से संपर्क करें। साइबर वित्तीय धोखाधड़ी के लिए 1930 पर कॉल करें। ओटीपी या पिन न बताएँ।|लगेच बँकेशी संपर्क करा. आर्थिक सायबर फसवणुकीसाठी 1930 वर फोन करा. ओटीपी किंवा पिन देऊ नका.|Bank ko abhi batao. Financial cyber fraud ke liye 1930 par call karo. OTP aur PIN mat batao.',
      ),
      'fraud',
      'new',
      labels.fraud,
    ],
    check: [
      t(
        'Remove private details before checking a message.|संदेश जाँचने से पहले निजी जानकारी हटाएँ।|संदेश तपासण्यापूर्वी खासगी माहिती काढा.|Private details hata kar message check karo.',
      ),
      'fraud',
      'check',
      labels.check,
    ],
    cases: [
      t('Latest case|नया मामला|नवीन प्रकरण|Latest case') +
        ' · #' +
        data.cases[0].id +
        ' · ' +
        t(labels[data.cases[0].status]),
      'cases',
      '',
      labels.cases,
    ],
    insurance: [
      t(
        'For an accident claim, add the date, place, what happened and the damage. You can save it and return later.|दावे के लिए तारीख, जगह, घटना और नुकसान बताएँ। इसे बाद में भी पूरा कर सकते हैं।|दाव्यासाठी तारीख, ठिकाण, घटना आणि नुकसान सांगा. नंतरही पूर्ण करता येईल.|Date, jagah, kya hua aur nuksaan batao. Baad mein bhi poora kar sakte ho.',
      ),
      'insurance',
      claim?.id || 'new',
      claim ? labels.insuranceTitle : labels.claim,
    ],
    income: [
      [7, 30]
        .map(
          (n) =>
            t(
              '#-day daily average|# दिन का दैनिक औसत|# दिवसांची रोजची सरासरी|# din ka daily average',
            ).replace('#', n) +
            ' · ' +
            t(labels.earnings) +
            ' ' +
            rs(avg(income, n)) +
            ' · ' +
            t(labels.expenses) +
            ' ' +
            rs(avg(expenses, n)),
        )
        .join('\n'),
      'loans',
      'plan',
      labels.scenario,
    ],
    loans: [
      t(labels.due) +
        ' · ' +
        rs(emi) +
        ' · ' +
        when(data.due + 'T12:00', lang) +
        '\n' +
        t(
          'Estimated balance after EMI|किस्त के बाद अनुमानित रकम|हप्त्यानंतर अंदाजित शिल्लक|EMI ke baad andazaa',
        ) +
        ' ' +
        rs(left),
      'loans',
      'plan',
      labels.scenario,
    ],
  }
  function ask(q, key) {
    const intent = key || topics.find(([, re]) => re.test(q))?.[0]
    const reply = responses[intent] || [
      t(
        'Choose a topic below. I can explain a plan or take you to a form.|नीचे विषय चुनें। मैं योजना समझा सकता हूँ या फ़ॉर्म खोल सकता हूँ।|खाली विषय निवडा. मी योजना समजावू शकतो किंवा फॉर्म उघडू शकतो.|Neeche topic chuno. Main plan samjha ya form khol sakta hoon.',
      ),
    ]
    update([...messages, { q, reply }])
    set('')
    requestAnimationFrame(() => {
      const log = document.querySelector('.chatlog')
      if (log) log.scrollTop = log.scrollHeight
    })
  }
  const greeting = t(
    'Hi Arjun, what can I help you with?|नमस्ते अर्जुन, क्या मदद चाहिए?|नमस्कार अर्जुन, काय मदत हवी आहे?|Namaste Arjun, kya madad chahiye?',
  )
  return (
    <Modal
      title={
        <span className="row">
          <Orb live />
          {t(labels.ask)}
        </span>
      }
      close={close}
      className="assistant"
    >
      <div className="chatlog" role="log">
        <p>
          {greeting}
          <Listen text={greeting} />
        </p>
        {messages.map(({ q, reply: [answer, path, id, label] }, i) => (
          <div key={i}>
            <p className="question">{q}</p>
            <div className="reply">
              <p>
                {answer}
                <Listen text={answer} />
              </p>
              {path && (
                <button
                  className="link"
                  onClick={() => {
                    close()
                    go(path, id)
                  }}
                >
                  {t(label)}
                  <ArrowRight size={17} />
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
      <div className="choices">
        {[...topics]
          .sort((a, b) => Number(b[0] === route) - Number(a[0] === route))
          .map(([key, , title]) => (
            <button key={key} onClick={() => ask(t(title), key)}>
              {t(title)}
            </button>
          ))}
      </div>
      <form
        className="row chatinput"
        onSubmit={(e) => {
          e.preventDefault()
          if (text.trim()) ask(text.trim())
        }}
      >
        <VoiceField
          label={t(labels.ask)}
          placeholder={t('Speak or type…|बोलें या लिखें…|बोला किंवा लिहा…|Bolo ya likho…')}
          value={text}
          onChange={set}
        />
        <button className="btn primary" aria-label={t('Send|भेजें|पाठवा|Bhejo')} disabled={!text.trim()}>
          <Send size={19} />
        </button>
      </form>
      <small>
        {t(labels.safe)}{' '}
        {t(
          'Voice uses your browser’s speech service.|आवाज़ के लिए ब्राउज़र की सेवा उपयोग होती है।|आवाजासाठी ब्राउझरची सेवा वापरली जाते.|Voice browser service se chalti hai.',
        )}
      </small>
    </Modal>
  )
}
