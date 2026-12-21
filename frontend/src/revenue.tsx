import {useEffect,useState} from 'react';
import {api} from './api';
import {Transactions,date,money,type Payment} from './billing';

type Report={
  customers:number; free:number; paying:number; active:number; cancelled:number; expired:number;
  mrr:number; arr:number; successful:number; total:number; conversion:number; real_revenue:number;
  monthly:{month:string;amount:number;payments:number}[];
  distribution:{name:string;customers:number}[];
  recent:Payment[]; inquiries:{contact:string;message:string;created_at:string}[];
};

export function Revenue(){
  const [report,setReport]=useState<Report>(),[error,setError]=useState('');
  const [status,setStatus]=useState(''),[month,setMonth]=useState(''),[attempt,setAttempt]=useState(0);
  useEffect(()=>{
    let active=true;
    setError('');
    api<Report>('/api/billing/revenue').then(data=>{if(active)setReport(data)}).catch(e=>{if(active)setError(e.message)});
    return ()=>{active=false};
  },[attempt]);
  if(error)return <p className="error">{error} <button onClick={()=>setAttempt(attempt+1)}>Try again</button></p>;
  if(!report)return <p role="status">Calculating metrics…</p>;
  const r=report;
  const metrics={
    'Simulated MRR':money(r.mrr),'Simulated ARR':money(r.arr),'Successful payments':r.successful,
    'Simulated receipts':money(r.total),'Free-to-paid conversion':r.conversion+'%',
    'Registered customers':r.customers,'Free customers':r.free,'Paying customers':r.paying,
    'Active subscriptions':r.active,'Cancelled':r.cancelled,'Expired':r.expired,
    'Real revenue':money(r.real_revenue),
  };
  return <>
    <div className="metric-grid">{Object.entries(metrics).map(([label,value])=>
      <article key={label}>{label}<strong>{value}</strong></article>)}</div>
    <p>Each customer is one workspace. Conversion counts customers who ever paid. Cancelled plans retain paid access until expiry and contribute no MRR.</p>
    <div className="billing-grid">
      <article><h2>Subscription distribution</h2>
        {r.distribution.map(d=><div className="bar" key={d.name}>{d.name}<progress max={r.customers||1} value={d.customers}/>{d.customers}</div>)}
      </article>
      <article><h2>Successful payments by month</h2>
        {r.monthly.map(d=><div className="bar" key={d.month}>{d.month} ({d.payments})<progress max={Math.max(...r.monthly.map(x=>x.amount))} value={d.amount}/>{money(d.amount)}</div>)}
        {!r.monthly.length&&<p>No successful payments yet.</p>}
      </article>
    </div>
    <div className="billing-actions"><h2>Recent transactions</h2>
      <select aria-label="Payment status" value={status} onChange={e=>setStatus(e.target.value)}>
        <option value="">All statuses</option>{['successful','pending','failed','cancelled'].map(s=><option key={s}>{s}</option>)}
      </select>
      <label>Month (UTC) <input type="month" value={month} onChange={e=>setMonth(e.target.value)}/></label>
      <button className="secondary" onClick={()=>setAttempt(attempt+1)}>Refresh metrics</button>
    </div>
    <Transactions admin rows={r.recent.filter(t=>(!status||t.status===status)&&new Date(t.completed_at||t.created_at).toISOString().startsWith(month))}/>
    <article><h2>Enterprise inquiries</h2>
      {r.inquiries.map((item,i)=><p key={i}><strong>{item.contact}</strong> · {date(item.created_at)}<br/>{item.message}</p>)}
      {!r.inquiries.length&&<p>No inquiries yet.</p>}
    </article>
  </>
}
