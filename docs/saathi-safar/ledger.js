// All figures are fictional whole rupees. No persistence or network I/O.
const SaathiLedger = (() => {
  const recorded = Object.freeze({available: 2000, asOf: 24, due: 30, emi: 4300})
  const initial = () => ({days:[true,true,false,true,true], pay:1000, cost:250, other:1200})
  const clone = p => ({...p, days:p.days.slice()})
  const fields = ['pay','cost','other']
  const max = [3000,3000,10000]
  const valid = p => Array.isArray(p.days) && p.days.length === recorded.due-recorded.asOf-1 &&
    p.days.every(v=>typeof v==='boolean') &&
    fields.every((key,i)=>Number.isInteger(p[key]) && p[key]>=0 && p[key]<=max[i])
  function sum(p) {
    if (!valid(p)) throw new RangeError('Invalid plan')
    const days = p.days.filter(Boolean).length
    const daily = p.pay-p.cost
    const income = days*p.pay
    const costs = days*p.cost
    const before = recorded.available + income - costs - p.other
    return {days, daily, income, costs, before, after:before-recorded.emi}
  }
  const same = (a,b)=>fields.every(k=>a[k]===b[k]) && a.days.every((d,i)=>d===b.days[i])
  // The ledger ends on Dec 24. Planned days never enter this series.
  const history = [
    [850,260],[910,320],[1120,290],[0,0],[740,190],[900,310],[1080,400],
    [770,300],[840,220],[1100,250],[0,0],[1210,310],[940,240],[1060,300],
    [680,210],[800,220],[970,320],[1020,230],[730,240],[0,0],[850,260],
    [1200,290],[1080,330],[810,260],[990,290],[0,0],[820,270],[1150,310],
    [910,190],[1000,250]
  ].map(([earn,cost],i)=>({earn,cost,net:earn-cost,day:i<6?25+i:i-5,month:i<6?11:12}))
  function totals(period) {
    const rows=history.slice(-period)
    const earn=rows.reduce((acc,v)=>acc+v.earn,0)
    const cost=rows.reduce((acc,v)=>acc+v.cost,0)
    return {rows,earn,cost,net:earn-cost}
  }
  return {recorded,initial,clone,fields,max,valid,sum,same,history,totals}
})()
