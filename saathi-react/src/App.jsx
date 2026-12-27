import { useState, useRef, useEffect } from 'react'
import { animate, stagger } from 'animejs'
import {
  ChevronDown,
  Check,
  Globe2,
  Bell,
  House,
  Landmark,
  ShieldPlus,
  ShieldAlert,
  Files,
  ChevronLeft,
  Moon,
  Sun,
  RotateCcw,
  CalendarDays,
  FileText,
  ArrowRight,
} from 'lucide-react'
import * as Popover from '@radix-ui/react-popover'
import { Switch } from './ui/switch'
import {
  AppContext,
  useApp,
  tr,
  labels,
  langNames,
  locales,
  storageKey,
  seed,
  Action,
  Modal,
  titles,
  when,
} from './core'
import Home, { Records } from './Home'
import Loans from './Loans'
import Cases from './Cases'
import Assistant from './Assistant'
import { Mark, Avatar, Orb } from './Art'
import './app.css'
import './responsive.css'

const navigation = { home: House, loans: Landmark, insurance: ShieldPlus, fraud: ShieldAlert, cases: Files }
function load() {
  try {
    const v = JSON.parse(localStorage.getItem(storageKey))
    if (v?.cases?.length && v.plan && langNames[v.lang] && v.due) return v
  } catch {}
  return seed()
}
function current() {
  const [p, id = ''] = location.hash.slice(1).split('/')
  return { route: Object.hasOwn(navigation, p) ? p : 'home', id }
}
function Menu({ trigger, title, children, style }) {
  return (
    <Popover.Root>
      <Popover.Trigger className={'menuTrigger ' + style} aria-label={title}>
        {trigger}
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content align="end" className={'popup ' + style} sideOffset={12} collisionPadding={12}>
          {children}
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  )
}
function Header({ setData, reset }) {
  const { t, lang, data, route, go, openChat } = useApp()
  const [scrolled, setScrolled] = useState(false)
  useEffect(() => {
    const onScroll = () => setScrolled(scrollY > 140)
    onScroll()
    addEventListener('scroll', onScroll, { passive: true })
    return () => removeEventListener('scroll', onScroll)
  }, [])
  const read = data.read

  const update = (patch) => setData((v) => ({ ...v, ...patch }))
  return (
    <header>
      <div className="wrapWidth head">
        <button className="brand" onClick={() => go('home')}>
          <Mark />
          {t(labels.brand)}
        </button>
        <nav className="mainnav">
          {Object.entries(navigation).map(([key, Icon]) => (
            <a key={key} href={'#' + key} aria-current={key === route ? 'page' : undefined}>
              <Icon size={21} />
              <span>
                {key === 'fraud' ? (
                  <>
                    <span className="long">{t(labels.fraud)}</span>
                    <span className="short">{t('Fraud|मदद|मदत|Fraud')}</span>
                  </>
                ) : (
                  t(labels[key])
                )}
              </span>
            </a>
          ))}
        </nav>
        <div className="row utilities">
          {(route !== 'home' || scrolled) && (
            <button className="mobileAsk" onClick={openChat} aria-label={t(labels.ask)}>
              <Orb />
            </button>
          )}
          <Menu
            title={t('Language|भाषा|भाषा|Language')}
            style="languages"
            trigger={
              <>
                <Globe2 size={19} />
                <span>{langNames[lang]}</span>
                <ChevronDown size={14} />
              </>
            }
          >
            {langNames.map((name, i) => (
              <Popover.Close key={i} aria-pressed={lang === i} onClick={() => update({ lang: i })}>
                {name}
                {lang === i && <Check size={17} />}
              </Popover.Close>
            ))}
          </Menu>
          <Menu
            title={t('Notifications|सूचनाएँ|सूचना|Notifications')}
            style="bell"
            trigger={
              <>
                <Bell size={22} />
                {!read && <i />}
              </>
            }
          >
            <div className="row between">
              <h3>{t('Notifications|सूचनाएँ|सूचना|Notifications')}</h3>
              {!read && (
                <button className="link" onClick={() => update({ read: true })}>
                  {t('Mark read|पढ़ लिया|वाचले|Padh liya')}
                </button>
              )}
            </div>
            <Popover.Close
              onClick={() => {
                update({ read: true })
                go('loans')
              }}
            >
              <CalendarDays size={18} />
              {t(labels.due)} · {when(data.due + 'T12:00', lang)}
            </Popover.Close>
            {data.cases.slice(0, 2).map((r) => (
              <Popover.Close
                key={r.id}
                onClick={() => {
                  update({ read: true })
                  go(r.kind, r.id)
                }}
              >
                <FileText size={18} />
                {t(labels[titles[r.kind]])} · {t(labels[r.status])}
              </Popover.Close>
            ))}
          </Menu>
          <Menu
            title={t('Profile|प्रोफ़ाइल|प्रोफाइल|Profile')}
            style="profile"
            trigger={
              <>
                <Avatar />
                <ChevronDown size={15} />
              </>
            }
          >
            <div className="row">
              <Avatar />
              <strong>{t('Arjun Patil|अर्जुन पाटिल|अर्जुन पाटील|Arjun Patil')}</strong>
            </div>
            <label className="row">
              {data.dark ? <Moon size={18} /> : <Sun size={18} />}
              {t('Dark mode|डार्क मोड|गडद रंग|Dark mode')}
              <Switch
                aria-label={t('Dark mode|डार्क मोड|गडद रंग|Dark mode')}
                checked={data.dark}
                onCheckedChange={(v) => update({ dark: v })}
              />
            </label>
            <Popover.Close onClick={reset}>
              <RotateCcw size={17} />
              {t('Reset demo|डेमो रीसेट करें|डेमो पुन्हा सुरू करा|Demo reset karo')}
            </Popover.Close>
            <small>{t(labels.simulate)}</small>
          </Menu>
        </div>
      </div>
      {route === 'home' && scrolled && (
        <button className="floating row" onClick={openChat}>
          <Orb />
          <span>{t(labels.ask)}</span>
        </button>
      )}
    </header>
  )
}
export default function App() {
  const [data, setData] = useState(load),
    [{ route, id }, setRoute] = useState(current),
    [hidden, setHidden] = useState(false)
  const [chat, open] = useState(false),
    [reset, confirm] = useState(false),
    [toast, say] = useState(''),
    [failed, fail] = useState(false)
  const main = useRef(null),
    timer = useRef(0),
    counter = useRef(0)
  const lang = data.lang,
    t = tr(lang)
  const record = data.cases.find((r) => r.kind === route && r.id === id)
  const go = (p, v = '') => {
    location.hash = p + (v ? '/' + v : '')
  }
  function notify(txt) {
    say(txt)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => say(''), 3800)
  }
  function save(kind, values, status, existing) {
    const time = new Date().toISOString()
    const key =
      existing ||
      { loans: 'L', insurance: 'C', fraud: 'F' }[kind] + String(Date.now() + counter.current++).slice(-8)
    setData((d) => {
      const prev = d.cases.find((r) => r.id === key)
      const item = {
        id: key,
        time,
        kind,
        status,
        data: values,
        events: [...(prev?.events || []), { status, time }],
      }
      return {
        ...d,
        plan: kind === 'loans' ? values : d.plan,
        cases: [item, ...d.cases.filter((r) => r.id !== key)],
        read: false,
      }
    })
    return key
  }
  useEffect(() => {
    const onChange = () => {
      open(false)
      setRoute(current())
      window.scrollTo(0, 0)
      main.current?.focus({ preventScroll: true })
    }
    addEventListener('hashchange', onChange)
    return () => removeEventListener('hashchange', onChange)
  }, [])
  useEffect(() => {
    document.documentElement.lang = locales[lang]
    document.documentElement.dataset.theme = data.dark ? 'dark' : 'light'
    document.title = t(labels[route]) + ' · ' + t(labels.brand)
    try {
      localStorage.setItem(storageKey, JSON.stringify(data))
      fail(false)
    } catch {
      fail(true)
    }
  }, [data, route])
  useEffect(() => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const items = main.current.querySelectorAll(
      '.greet,.bento>section,.actions,.records,.pageTitle,.split>*,.tile',
    )
    const a = animate(items, {
      opacity: [0, 1],
      translateY: [9, 0],
      duration: 400,
      delay: stagger(35),
      ease: 'outCubic',
    })
    return () => {
      a.cancel()
      items.forEach((el) => {
        el.style.removeProperty('transform')
        el.style.removeProperty('opacity')
      })
    }
  }, [route, id])
  const notFound =
    id &&
    !record &&
    !(
      (route === 'loans' && id === 'plan') ||
      (['fraud', 'insurance'].includes(route) && id === 'new') ||
      (route === 'fraud' && id === 'check')
    )
  return (
    <AppContext.Provider
      value={{
        data,
        record,
        t,
        lang,
        hidden,
        setHidden,
        route,
        id,
        go,
        save,
        notify,
        openChat: () => open(true),
      }}
    >
      <Header setData={setData} reset={() => confirm(true)} />
      <main ref={main} tabIndex="-1" className="wrapWidth">
        {route !== 'home' && (
          <div className="pageTitle row between">
            <div className="row">
              <button
                className="iconbtn"
                aria-label={t(labels.back)}
                onClick={() => go(id ? route : 'home')}
              >
                <ChevronLeft />
              </button>
              <h1>{t(labels[route])}</h1>
              <span className="badge saved">{t(labels.demo)}</span>
            </div>
          </div>
        )}
        {failed && (
          <p role="alert">
            {t(
              'Local storage unavailable. Changes last until reload.|सहेजना संभव नहीं। बदलाव रीलोड तक रहेंगे।|जतन झाले नाही. बदल पुन्हा लोड करेपर्यंत राहतील.|Save nahi hua. Reload tak hi rahega.',
            )}
          </p>
        )}
        {notFound ? (
          <Action onClick={() => go('cases')}>{t(labels.cases)}</Action>
        ) : route === 'home' ? (
          <Home />
        ) : route === 'cases' ? (
          <Records />
        ) : route === 'loans' ? (
          <Loans key={id} />
        ) : (
          <Cases key={route + id} fraud={route === 'fraud'} />
        )}
        <footer>
          {t(
            'Sample data · Saved on this device|नमूना डेटा · इस डिवाइस पर सहेजा गया|नमुना माहिती · या उपकरणावर जतन केली|Sample data · Is device par saved',
          )}
        </footer>
      </main>
      {route !== 'home' && (
        <button aria-label={t(labels.ask)} className="floating row" onClick={() => open(true)}>
          <Orb />
          <span>{t(labels.ask)}</span>
        </button>
      )}
      {chat && <Assistant close={() => open(false)} />}
      {reset && (
        <Modal
          title={t('Reset demo?|डेमो रीसेट करें?|डेमो पुन्हा सुरू करायचा?|Demo reset karein?')}
          close={() => confirm(false)}
        >
          <p>
            {t(
              'Your saved plans, cases and drafts in this browser will be replaced with the original examples.|इस ब्राउज़र में सहेजी योजनाओं और मामलों की जगह पुराने नमूने आ जाएँगे।|या ब्राउझरमधील योजना व प्रकरणे मूळ नमुन्यांनी बदलतील.|Is browser ke plans aur cases ki jagah original samples aa jayenge.',
            )}
          </p>
          <Action
            onClick={() => {
              setData({ ...seed(), lang, dark: data.dark })
              setHidden(false)
              confirm(false)
              go('home')
            }}
          >
            {t('Reset|रीसेट|पुन्हा सुरू करा|Reset')}
          </Action>
        </Modal>
      )}
      {toast && (
        <div role="status" className="toast">
          {toast}
        </div>
      )}
    </AppContext.Provider>
  )
}
