import {createContext,useContext,useEffect,useState,type FormEvent} from 'react';
import {api} from './api';
import {useAuth} from './auth';
import {Revenue} from './revenue';
import './billing.css';

export type Plan = {
  code:string; name:string; amount:number; interval_unit:string; features:string[];
  projects:number|null; suppliers:number|null; members:number|null; fair_use:boolean; self_service:boolean;
};
type Subscription = Plan & {plan:string; status:string; renew_at:string|null; expires_at:string|null};
export type Payment = {
  id:string; plan:string; amount:number; kind:string; status:string; created_at:string;
  completed_at:string|null; number?:number;
};
type Summary = {
  ai_mode:'cloudflare'|'offline'; plans:Plan[]; owner:boolean; can_manage_team:boolean; demo:boolean; subscription:Subscription|null;
  transactions:Payment[]; members:{id:string;display_name:string;role:string}[];
  usage:{projects:number;largest:number};
};

export const billingTitles:Record<string,string> = {
  '/pricing':'Pricing and Plans','/subscription':'My Subscription','/checkout':'Checkout',
  '/billing':'Billing History','/revenue':'Revenue & Subscriptions',
};
const labels:Record<string,string> = {
  manual:'Manual weighting',topsis:'TOPSIS ranking',results:'Results and explanations',
  ahp:'AHP pairwise weighting',ai:'AI-assisted weighting',sensitivity:'Sensitivity analysis',
  scenarios:'Saved scenarios',pdf:'Advanced PDF reports',team:'Role-based collaboration',
  history:'Decision history',priority:'Priority support designation',
};
export function money(amount:number){
  const remainder=amount%100;
  return '$'+Math.trunc(amount/100).toLocaleString('en-US')+(remainder?'.'+String(remainder).padStart(2,'0'):'');
}
export const date=(iso:string)=>new Date(iso).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'});
export const PlanContext=createContext<Subscription|null>(null);
export const usePlan=()=>useContext(PlanContext);
export function useBilling(enabled:boolean,route:string){
  const [data,setData]=useState<Summary|null>(null),[error,setError]=useState('');
  const [revision,setRevision]=useState(0);
  function refresh(){setRevision(v=>v+1)}
  useEffect(()=>{
    if(!enabled)return;
    let active=true;
    api<Summary>('/api/billing').then(summary=>{if(active){setData(summary);setError('')}})
      .catch(e=>{if(active)setError(e.message)});
    window.addEventListener('focus',refresh);
    return ()=>{active=false;window.removeEventListener('focus',refresh)};
  },[enabled,route,revision]);
  return {data,error,refresh};
}

export function Upgrade({message}:{message:string}){
  return <section className="info billing-upgrade" role="status">{message}
    <button className="primary" onClick={()=>location.hash='/pricing'}>Upgrade Plan</button></section>
}

export function Transactions({rows,admin=false}:{rows:Payment[];admin?:boolean}){
  return rows.length?<div className="table-scroll"><table>
    <thead><tr><th>Transaction reference</th><th>Plan</th><th>Amount</th><th>Date</th><th>Status</th>{!admin&&<th>Demo invoice</th>}</tr></thead>
    <tbody>{rows.map(t=><tr key={t.id}>
      <td><code>{t.id}</code></td><td className="capitalize">{t.plan}</td><td>{money(t.amount)}</td>
      <td>{date(t.completed_at||t.created_at)}</td><td className={'capitalize '+t.status}>{t.status}</td>
      {!admin&&<td>{t.number?<a href={'/api/billing/invoices/'+t.number} download>Download DEMO-{t.number}</a>:
        t.status==='pending'?<button className="secondary" onClick={()=>location.hash='/checkout'}>Resume checkout</button>:'—'}</td>}
    </tr>)}</tbody></table></div>:<p>No transactions to display.</p>
}

export function Billing({route,state}:{route:string;state:ReturnType<typeof useBilling>}){
  const {user}=useAuth();
  const {data,error,refresh}=state;
  const [busy,setBusy]=useState(false),[failure,setFailure]=useState(''),[notice,setNotice]=useState('');
  const [inquiry,setInquiry]=useState(false),[outcome,setOutcome]=useState('');
  const admin=user.role==='administrator';
  if(error)return <p className="error" role="alert">{error} <button onClick={refresh}>Try again</button></p>;
  if(!data)return <p role="status">Loading subscription…</p>;
  const {subscription:sub,transactions,owner,usage,members,plans}=data;
  const current=plans.find(p=>p.code===sub?.plan);
  const pending=transactions.find(t=>t.status==='pending');
  const checkoutPlan=plans.find(p=>p.code===pending?.plan);
  const free=plans.find(p=>p.code==='free')!;
  async function send(path:string,body?:object,method='POST',success=''){
    if(busy)return;
    setBusy(true);setFailure('');setNotice('');
    try{
      const response=await api<Payment>('/api/billing/'+path,{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
      setNotice(success);refresh();return response||true;
    }catch(e){setFailure((e as Error).message);return false}
    finally{setBusy(false)}
  }
  async function start(plan:string,kind='change'){
    if(await send('checkout',{request_id:crypto.randomUUID(),plan,kind}))location.hash='/checkout';
  }
  async function finish(action:string){
    const result=await send('checkout/'+pending!.id+'/'+action);
    if(result&&typeof result==='object')setOutcome(result.status);
  }
  function change(action:string){
    const warning=action==='cancel'?'Stop renewal and keep paid tools until the period ends?':
      'Switch to Free immediately? Existing data stays saved. Team access pauses and Free limits apply.';
    if(confirm(warning))void send('subscription/'+action,undefined,'POST','Subscription updated.');
  }
  async function submit(event:FormEvent<HTMLFormElement>){
    event.preventDefault();
    const form=event.currentTarget;
    if(await send('inquiries',Object.fromEntries(new FormData(form)),'POST','Inquiry saved for administrator review.')){
      form.reset();setInquiry(false);
    }
  }
  const limits=(p:Plan)=><ul>
    <li>{p.fair_use?'Unlimited projects · fair use '+p.projects:p.projects+' active projects'}</li>
    <li>{p.suppliers} suppliers per project</li><li>{p.members} workspace {p.members===1?'member':'members'}</li>
  </ul>;
  return <div className="billing">
    <nav aria-label="Subscription navigation">{Object.entries(billingTitles).map(([path,title])=>
      (path!=='/revenue'||admin)&&(path!=='/billing'||owner)&&(path!=='/checkout'||pending||path===route)&&
      <button key={path} aria-current={path===route?'page':undefined} onClick={()=>location.hash=path}>{title}</button>)}</nav>
    <p className="demo-strip">{data.demo?'Demonstration only · All payments and invoices are simulated. No money is collected.':'Payments and registration are disabled on this installation.'}</p>
    {busy&&<p role="status">Processing…</p>}
    {failure&&<p role="alert" className="error">{failure}</p>}
    {notice&&<p role="status" className="success">{notice}</p>}
    <fieldset disabled={busy}>
    {route==='/pricing'&&<>
      {!owner&&<p>{sub?'Only your workspace owner can change plans.':'Your existing shared workspace retains full access. Sign in as a demo customer to try checkout.'}</p>}
      <div className="plan-grid">{plans.map((p,i)=>{
        const selected=p.code===sub?.plan,enterprise=p.code==='enterprise';
        return <article className={selected?'selected':''} key={p.code}>
          <div className="plan-heading"><h2>{p.name}</h2>{selected&&<span>Current</span>}</div>
          <div className="price">{enterprise&&<small>From </small>}{money(p.amount)} <small>/ {p.interval_unit}</small></div>
          {enterprise?<><p>Custom agreement and usage limits</p><p>Discuss future options for private deployment, integrations, API access, tailored reports, dedicated support and onboarding.</p></>:
            <>{limits(p)}<strong>{i?'Everything in '+plans[i-1].name:'Core evaluation'}</strong>
            <ul>{p.features.filter(f=>!plans[i-1]?.features.includes(f)).map(f=><li key={f}>{labels[f]}</li>)}</ul></>}
          {owner&&!selected&&(enterprise?<button className="secondary" onClick={()=>setInquiry(!inquiry)}>Request Enterprise Plan</button>:
            <button className={p.amount>sub!.amount?'primary':'secondary'} onClick={()=>p.self_service?start(p.code):change('downgrade')}>
              {p.amount>sub!.amount?'Upgrade':'Downgrade'} to {p.name}</button>)}
        </article>})}</div>
      {inquiry&&<form onSubmit={submit}><h2>Request Enterprise Plan</h2>
        <label>Fictional contact<input name="contact" required minLength={3} maxLength={150}/></label>
        <label>Deployment, customization or training needs<textarea name="message" required minLength={5} maxLength={1500}/></label>
        <button className="primary">Submit inquiry</button></form>}
      <p>Paid changes start a fresh month immediately without proration or refunds. Free keeps saved work and pauses team access.</p>
      <p>Future offerings include AI credit packages, individual evaluations, premium reports, project passes and consulting. These are unavailable for purchase.</p>
    </>}
    {route==='/subscription'&&(sub&&current?<><div className="billing-grid">
      <article><h2>{sub.name} · {money(sub.amount)} / {sub.interval_unit}</h2>
        <p className="capitalize">{sub.status}{sub.status==='expired'?' · Free access restored':''}</p>
        <p>{sub.renew_at?'Renewal due '+date(sub.renew_at):sub.expires_at?(sub.status==='expired'?'Expired ':'Access ends ')+date(sub.expires_at):'No renewal required'}</p>
        <div className="billing-actions"><button className="primary" onClick={()=>location.hash='/pricing'}>Compare plans</button>
        {owner&&sub.renew_at&&<><button className="secondary" onClick={()=>start(sub.plan,'renew')}>Simulate renewal</button>
        <button className="secondary" onClick={()=>change('cancel')}>Cancel subscription</button></>}
        {owner&&sub.amount>0&&<><button className="secondary" onClick={()=>change('downgrade')}>Downgrade to Free</button>
        <button className="secondary" onClick={()=>change('expire')}>Simulate expiration</button></>}</div>
      </article>
      <article><h2>Project allowance</h2><p>{usage.projects} used · {Math.max(0,current.projects!-usage.projects)} remaining{current.fair_use?' under fair use':''}</p>
        <progress value={usage.projects} max={current.projects!}/>{limits(current)}
        {(usage.projects>=current.projects!||usage.largest>=current.suppliers!)&&<p>Saved work stays available. You can only add resources below the relevant limit.</p>}
      </article></div>
      <article><h2>Available features</h2><p>{sub.features.map(f=>labels[f]).join(' · ')}</p>
        {sub.features.includes('ai')&&data.demo&&<p>{data.ai_mode==='offline'?'Offline demo · AI weighting uses equal shares.':'Cloudflare Workers AI · Suggestions require your consent and review.'}</p>}
        {sub.amount>0&&<p>Free allows {free.projects} projects and {free.suppliers} suppliers per project. Returning to Free preserves existing records and pauses team access.</p>}
      </article>
      {data.can_manage_team&&<article><h2>Workspace members</h2>
        <p>You are the {owner?'owner':'team manager'}. {members.length+1} seats assigned.</p>
        <button className="secondary" onClick={()=>location.hash='/team'}>Team Management</button>
      </article>}</>:<article><h2>Existing shared workspace</h2><p>Full access under your existing role. No billing cycle.</p></article>)}
    {route==='/checkout'&&<article className="checkout">{outcome?<><h2 role="status">Payment {outcome}</h2>
      <p>{outcome==='successful'?'Your subscription is active. The demonstration invoice is available in Billing History.':'No payment was collected. Your plan has not changed.'}</p>
      <button className="primary" onClick={()=>location.hash=outcome==='successful'?'/subscription':'/pricing'}>{outcome==='successful'?'View subscription':'Return to plans'}</button></>:
      pending&&checkoutPlan?<><h2>{checkoutPlan.name} · {pending.kind==='renew'?'Renewal':'Plan change'}</h2>
        <p>One month · USD · Demo payment simulator</p><div className="price">Total {money(pending.amount)}</div>
        <p>{pending.kind==='renew'?'Extends the current period by one month.':'Starts immediately. No proration or refund of unused time.'} Renewals require manual confirmation in this demo.</p>
        <div className="billing-actions"><button className="primary" onClick={()=>finish('confirm')}>Confirm simulated payment</button>
          <button className="secondary" onClick={()=>finish('decline')}>Simulate failure</button>
          <button className="secondary" onClick={()=>finish('cancel')}>Cancel checkout</button></div></>:<p>No pending checkout. <a href="#/pricing">Choose a plan</a></p>}</article>}
    {route==='/billing'&&(owner?<Transactions rows={transactions}/>:<p>Only customer workspace owners can view transactions.</p>)}
    {route==='/revenue'&&(admin?<Revenue/>:<p role="alert">Administrator access required.</p>)}
    </fieldset>
  </div>
}
