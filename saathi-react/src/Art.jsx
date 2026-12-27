import { memo, useId } from 'react'
import { AnimatedGradient } from './ui/animated-gradient'
export function Mark() {
  return (
    <svg aria-hidden="true" width="38" height="40" viewBox="0 0 40 42">
      <path fill="#1b5aff" d="M1 21C1 10 9 1 20 1h18l-5 7c-2 3-5 4-9 4h-6c-5 0-9 2-12 6l-5 6Z" />
      <path fill="#00b5f2" d="M39 21c0 11-8 20-19 20H2l5-7c2-3 5-4 9-4h6c5 0 9-2 12-6l5-6Z" />
      <path fill="#1041cf" d="M1 28l6-8c2-3 6-5 9-5h22l-6 8c-2 3-6 5-9 5Z" />
    </svg>
  )
}
export function Avatar() {
  return (
    <svg width="40" height="40" viewBox="0 0 48 48" aria-hidden="true">
      <circle cx="24" cy="24" r="24" fill="#ffdcac" />
      <clipPath id="face">
        <circle cx="24" cy="24" r="24" />
      </clipPath>
      <g clipPath="url(#face)">
        <path fill="#194e85" d="M2 50Q6 36 21 35H30Q43 35 45 50" />
        <path fill="#b86339" d="M19 30h11v8q-6 6-11 0Z" />
        <path fill="#291e22" d="M12 23Q8 11 16 9Q24 2 32 9Q39 10 35 22" />
        <ellipse cx="24" cy="22" rx="11" ry="13" fill="#e8925a" />
        <path
          fill="#2f2022"
          d="M13 22L10 14Q12 8 20 8Q32 3 36 12L35 22L31 14Q22 19 16 16ZM14 23Q17 28 20 28Q25 25 29 28Q32 27 34 22Q35 35 24 36Q14 35 14 23"
        />
        <path stroke="#341f20" strokeLinecap="round" strokeWidth="2" d="M20 22v.6m9-.6v.6" />
        <path stroke="white" fill="none" strokeLinecap="round" d="M22 30q2 2 5 0" />
      </g>
    </svg>
  )
}
const liquid = {
  preset: 'custom',
  color1: '#142fff',
  color2: '#00cdf9',
  color3: '#eaedff',
  rotation: 30,
  speed: 19,
  shape: 'Edge',
  scale: 0.7,
  swirl: 67,
  distortion: 55,
  softness: 66,
  swirlIterations: 5,
  proportion: 53,
}
export const Orb = memo(function Orb({ live = false }) {
  return (
    <span className="orb" aria-hidden="true">
      {live && !matchMedia('(prefers-reduced-motion: reduce)').matches && (
        <AnimatedGradient config={liquid} className="liquid" radius="100%" />
      )}
    </span>
  )
})
export const Print = memo(function Print() {
  // Two sets of interleaved petals like the engraved rosettes on a banknote.
  return (
    <svg
      className="engraving"
      viewBox="-185 -185 370 370"
      aria-hidden="true"
      fill="none"
      stroke="currentColor"
    >
      {Array.from({ length: 96 }, (_, i) => (
        <ellipse
          key={i}
          rx="47"
          ry="108"
          cy="-62"
          transform={'rotate(' + i * 3.75 + ')'}
          strokeWidth=".68"
          opacity={i % 3 ? '.52' : '.94'}
        />
      ))}
      {Array.from({ length: 32 }, (_, i) => (
        <path
          key={i}
          d="M0 -180Q-40 -144 0 -80Q40 -144 0 -180ZM0 -115Q-23 -100 0 -60Q23 -100 0 -115"
          transform={'rotate(' + i * 11.25 + ')'}
          strokeWidth=".8"
        />
      ))}
      {[34, 36, 60, 85, 90, 172, 175].map((r) => (
        <circle
          key={r}
          r={r}
          strokeDasharray={r === 90 ? '1.7 4' : 'none'}
          strokeWidth={r === 90 ? 4 : 1}
        />
      ))}
    </svg>
  )
})
export function Art({ type }) {
  const id = useId().replaceAll(':', '')
  const [a, b, c] = [
    ['#8fcaff', '#336dfb', '#122bba'],
    ['#8ef6e5', '#1ec7b0', '#037483'],
    ['#ffe198', '#ffae39', '#e26a11'],
    ['#ffb2a3', '#ff5c5c', '#bb1547'],
  ][type]
  const paint = 'url(#' + id + ')',
    light = 'url(#l' + id + ')'
  return (
    <svg className="art" aria-hidden="true" viewBox="0 0 68 68">
      <defs>
        <linearGradient id={id} x1="0" x2=".75" y1="0" y2="1">
          <stop stopColor={a} />
          <stop offset=".54" stopColor={b} />
          <stop offset="1" stopColor={c} />
        </linearGradient>
        <linearGradient id={'l' + id} x1="0" y1=".3" x2="1" y2=".8">
          <stop stopColor="#fff" />
          <stop offset="1" stopColor={a} />
        </linearGradient>
      </defs>
      {type === 0 ? (
        <g>
          <g transform="rotate(12 36 30)">
            <rect x="19" y="7" width="35" height="44" rx="7" fill={a} />
            <path d="M27 16H46M27 23H46" stroke="white" strokeWidth="3" strokeLinecap="round" />
          </g>
          <g transform="rotate(-10 26 36)">
            <rect x="9" y="15" width="36" height="44" rx="7" fill={c} />
            <rect x="9" y="13" width="36" height="44" rx="7" fill={paint} />
            <rect x="14" y="18" width="26" height="11" rx="3" fill={light} />
            {[0, 1, 2, 3, 4, 5].map((i) => (
              <rect
                key={i}
                x={15 + (i % 3) * 9}
                y={33 + Math.floor(i / 3) * 10}
                width="6"
                height="6"
                rx="2"
                fill="white"
                opacity=".88"
              />
            ))}
          </g>
          <circle cx="48" cy="45" r="14" fill="#e7880a" />
          <circle cx="47" cy="43" r="14" fill="#ffc344" stroke="#ffe6a2" strokeWidth="2" />
          <path
            d="M42 36h11m-11 4h11m-7-4q8 7-3 9l7 6"
            stroke="#a95600"
            strokeWidth="2"
            fill="none"
            strokeLinecap="round"
          />
        </g>
      ) : type === 1 ? (
        <g>
          <g transform="rotate(12 35 34)">
            <rect x="22" y="9" width="33" height="44" rx="6" fill={a} />
            <rect x="20" y="6" width="33" height="44" rx="6" fill={light} stroke={a} />
            <path d="M27 15h19m-19 6h11" stroke={b} strokeWidth="3" strokeLinecap="round" />
          </g>
          <path d="M30 16Q41 23 51 23V36Q51 53 30 62Q10 54 10 36V23Q20 23 30 16" fill={c} />
          <path d="M28 13Q39 20 49 20V34Q49 51 28 59Q8 51 8 34V20Q18 20 28 13" fill={paint} stroke={a} />
          <path
            d="M19 35l6 6 13-14"
            stroke="white"
            strokeWidth="5"
            strokeLinecap="round"
            strokeLinejoin="round"
            fill="none"
          />
        </g>
      ) : type === 2 ? (
        <g>
          <g transform="rotate(-8 30 34)">
            <path d="M7 21Q7 12 16 12H45Q54 12 54 21V37Q54 46 45 46H24L12 54V45Q7 43 7 37Z" fill={paint} />
            <path d="M17 23H43M17 31H31" stroke="#fff8e9" strokeWidth="4" strokeLinecap="round" />
          </g>
          <path d="M45 46l12 13" stroke="#58321f" strokeLinecap="round" strokeWidth="8" />
          <circle cx="40" cy="40" r="13" fill={light} stroke="#895137" strokeWidth="5" />
          <circle cx="39" cy="38" r="13" fill="none" stroke="white" strokeWidth="4" />
        </g>
      ) : (
        <g>
          <path d="M8 40Q8 24 19 21Q28 7 49 19V44H8" fill="#ffc2bf" />
          <path d="M33 7Q36 7 39 12L61 49Q65 58 54 58H13Q4 58 7 49L27 12Q29 7 33 7" fill={c} />
          <path
            d="M31 6Q35 6 38 11L59 47Q63 55 53 55H12Q3 55 6 47L26 11Q28 6 31 6"
            fill={paint}
            stroke={a}
          />
          <path d="M32 22V35" stroke="white" strokeWidth="6" strokeLinecap="round" />
          <circle cx="32" cy="44" r="3.4" fill="white" />
        </g>
      )}
    </svg>
  )
}
