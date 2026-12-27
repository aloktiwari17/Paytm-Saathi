/* Adapted from Bencho Magnetic Select (Lorenzo Cabra, MIT).
   The measured centres work for both the desktop row and wrapped phone labels.
   See bencho-LICENSE. */
import { useLayoutEffect, useRef, useState } from 'react'
import { motion, useReducedMotion } from 'motion/react'
import { Counter } from './counter'

const zeta = 0.9 - 0.48 * 0.32
const swing = (k, mass, delay) => ({
  type: 'spring',
  stiffness: k,
  damping: 2 * Math.sqrt(k * mass) * zeta,
  mass,
  delay,
})

export default function MagneticFilters({ options, selected, onSelect, label }) {
  const ref = useRef(null)
  const still = useReducedMotion()
  const [pts, layout] = useState([])
  useLayoutEffect(() => {
    const root = ref.current
    const measure = () =>
      layout(
        [...root.children].map((el) => [
          el.offsetLeft + el.offsetWidth / 2,
          el.offsetTop + el.offsetHeight / 2,
        ]),
      )
    measure()
    const observer = new ResizeObserver(measure)
    observer.observe(root)
    for (const el of root.children) observer.observe(el)
    return () => observer.disconnect()
  }, [])
  const at = options.findIndex((o) => o.key === selected)
  return (
    <div ref={ref} role="group" aria-label={label} className="tabs magnetic">
      {options.map(({ key, text, count }, i) => {
        const [px, py] = pts[i] || [0, 0],
          [ax, ay] = pts[at] || [0, 0]
        const dx = px - ax,
          dy = py - ay,
          gap = Math.hypot(dx, dy)
        const on = at === i,
          far = gap / 100
        const fall = on ? 0 : Math.exp(-(far - 1) / 2)
        const push = on || still ? 0 : 2.3 * fall
        const ux = gap ? dx / gap : 0,
          uy = gap ? dy / gap : 0
        const k = 300 + 280 * (1 - Math.min(far, 3) / 4)
        const wait = far * 0.022
        return (
          <motion.button
            key={key}
            aria-pressed={on}
            initial={false}
            onClick={() => onSelect(key)}
            animate={{ x: ux * push, y: uy * push, scale: still ? 1 : on ? 1.035 : 1 - 0.012 * fall }}
            transition={
              still
                ? { duration: 0 }
                : { x: swing(k, 0.9, wait), y: swing(k, 0.9, wait), scale: swing(k * 1.24, 0.8, wait) }
            }
          >
            {text}
            <Counter color={on ? 'primary' : 'neutral'}>{count}</Counter>
          </motion.button>
        )
      })}
    </div>
  )
}
