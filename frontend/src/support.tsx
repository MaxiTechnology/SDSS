import {useEffect, useLayoutEffect, useRef, useState, type FormEvent} from 'react';
import {api} from './api';
import {confirmHeaderNavigation,useUnsavedChanges} from './unsaved-changes';
import './support.css';

const categories = ['Suggestion','Bug Report','Question','Feature Request','General Feedback'];
const statuses = ['New','Under Review','Resolved','Closed'];
const queue = '/api/admin/feedback';
const timestamp = (iso:string) => new Date(iso).toLocaleString('en-GB',{dateStyle:'medium',timeStyle:'short'});
const reason = (error:unknown) => error instanceof Error ? error.message : 'Please try again.';

export function SupportIcon({index}:{index:number}){
  return <span aria-hidden="true" className="icon"><svg width="20" height="20" viewBox="0 0 24 24"
    fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
    {index===10 ? <><circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4 3c-1 .4-1 1-1 2m0 3h.01"/></> :
      index===11 ? <path d="M4 4h16v13H9l-5 4zM8 9h8m-8 4h5"/> :
      <path d="M8 5H4v16h16V5h-4M8 3h8v4H8zM8 14l3 3 5-6"/>}
  </svg></span>;
}

export function FeedbackForm(){
  const [category,setCategory]=useState(''), [subject,setSubject]=useState('');
  const [message,setMessage]=useState(''), [rating,setRating]=useState('');
  const [receipt,setReceipt]=useState(''), [error,setError]=useState('');
  const [busy,setBusy]=useState(false);
  const sending=useRef(false);
  const last=useRef<{payload:string,id:string}|null>(null);
  useUnsavedChanges(!receipt && !!(category||subject||message||rating));

  async function submit(event:FormEvent<HTMLFormElement>){
    event.preventDefault();
    if(sending.current)return;
    const data={category,subject:subject.trim(),message:message.trim(),rating:rating?Number(rating):null};
    if(!category)return setError('Select a category.');
    if(Array.from(data.subject).length<3)return setError('Enter at least 3 characters in Subject.');
    if(Array.from(data.message).length<10)return setError('Enter at least 10 characters in Message.');
    const payload=JSON.stringify(data);
    if(last.current?.payload!==payload)last.current={payload,id:crypto.randomUUID()};
    sending.current=true;
    setBusy(true);
    setError('');
    try{
      const response=await api<{id:string}>('/api/feedback',{method:'POST',
        headers:{'Content-Type':'application/json'},body:JSON.stringify({...data,request_id:last.current.id})});
      setReceipt(response.id);
      setCategory('');setSubject('');setMessage('');setRating('');last.current=null;
    }catch(e){setError(reason(e));}
    finally{sending.current=false;setBusy(false);}
  }
  if(receipt)return <section className="support-card receipt">
    <div role="status"><h2>Feedback received</h2><p>Keep this reference for your records.</p><strong>{receipt}</strong></div>
    <button className="secondary" onClick={()=>setReceipt('')}>Send more feedback</button>
  </section>;
  return <div className="support-layout">
    <form className="support-card support-form" onSubmit={submit} noValidate aria-busy={busy}
      onChange={()=>setError('')}>
      <h2>Share your feedback</h2>
      <p className="support-note">Fields marked * are required.</p>
      <label>Category *<select required value={category} disabled={busy} onChange={e=>setCategory(e.target.value)}>
        <option value="">Select a category</option>{categories.map(c=><option key={c}>{c}</option>)}
      </select></label>
      <label>Subject *<input required minLength={3} maxLength={120} value={subject} disabled={busy}
        placeholder="What is this about?" aria-describedby="subject-length" onChange={e=>setSubject(e.target.value)}/></label>
      <small id="subject-length">3–120 characters</small>
      <label>Message *<textarea required minLength={10} maxLength={4000} value={message} disabled={busy}
        rows={6} placeholder="Describe what happened or what you would like to see."
        aria-describedby="message-length" onChange={e=>setMessage(e.target.value)}/></label>
      <small id="message-length">Minimum 10 characters · {message.length.toLocaleString('en-US')} / 4,000</small>
      <fieldset disabled={busy}><legend>Satisfaction rating (optional)</legend>
        <div className="rating-options">{[1,2,3,4,5].map(n=><label key={n}>
          <input type="radio" name="rating" value={n} checked={rating===String(n)} onChange={e=>setRating(e.target.value)}/>
          <span>{n}</span></label>)}</div>
        <div className="rating-caption"><span>Very dissatisfied</span><span>Very satisfied</span></div>
        {rating&&<button type="button" className="support-link" onClick={()=>setRating('')}>Clear rating</button>}
      </fieldset>
      {error&&<div role="alert" className="error">{error}</div>}
      <button className="primary" disabled={busy}>{busy?'Sending…':'Submit feedback'}</button>
    </form>
    <section className="support-card support-tip">
      <SupportIcon index={11}/><h2>Who reads this?</h2>
      <p>System administrators review your message. Your account and workspace are included automatically.</p>
      <p>Leave out passwords, personal details and confidential supplier data.</p>
      <a href="#/help" onClick={e=>{if(!confirmHeaderNavigation())e.preventDefault();}}>Explore the getting started guide</a>
    </section>
  </div>;
}

type Item={id:string;category:string;subject:string;username:string;created_at:string;rating:number|null;status:string};
type Detail=Item & {message:string;workspace_id:string;updated_at:string;reviewed_at:string|null;reviewer:string|null};
type Inbox={summary:{total:number;new:number;reviewed:number;resolved:number;average:string|number|null;rated:number};
  items:Item[];page:number;size:number;count:number};

function ReviewDialog({id,close}:{id:string;close:(saved:boolean)=>void}){
  const dialog=useRef<HTMLDialogElement>(null);
  const title=useRef<HTMLHeadingElement>(null);
  const [item,setItem]=useState<Detail|null>(null), [next,setNext]=useState('');
  const [error,setError]=useState(''), [busy,setBusy]=useState(false);
  useLayoutEffect(()=>{
    const el=dialog.current!;
    el.showModal();
    title.current?.focus();
    return ()=>el.close();
  },[]);
  useEffect(()=>{
    let active=true;
    api<Detail>(queue+'/'+id).then(data=>{
      if(active){setItem(data);setNext(data.status);}
    }).catch(e=>{if(active)setError(reason(e));});
    return ()=>{active=false;};
  },[id]);
  async function save(){
    if(!item||busy)return;
    title.current?.focus();
    setBusy(true);setError('');
    try{
      await api(queue+'/'+id,{method:'PATCH',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({status:next,expected_updated_at:item.updated_at})});
      close(true);
    }catch(e){setError(reason(e));setBusy(false);}
  }
  return <dialog ref={dialog} className="support-card review-dialog" aria-labelledby="review-title" aria-busy={busy}
    onKeyDown={e=>{
      if(e.key!=='Tab')return;
      const controls=Array.from(e.currentTarget.querySelectorAll<HTMLElement>('.review-text,select:enabled,button:enabled'))
        .filter(el=>!el.matches('.review-text')||el.scrollHeight>el.clientHeight);
      const index=controls.indexOf(document.activeElement as HTMLElement);
      e.preventDefault();
      const nextIndex=index<0 ? (e.shiftKey?controls.length-1:0)
        : (index+controls.length+(e.shiftKey?-1:1))%controls.length;
      (controls[nextIndex]??title.current)?.focus();
    }}
    onCancel={e=>{e.preventDefault();if(!busy)close(false);}}>
    <h2 ref={title} tabIndex={-1} id="review-title">Feedback details</h2>
    {!item&&!error&&<p role="status">Loading feedback…</p>}
    {item&&<>
      <p className="support-note">{item.category} · {timestamp(item.created_at)} · {item.username}</p>
      <h3>{item.subject}</h3><p className="review-text" tabIndex={-1}>{item.message}</p>
      <p>Rating · {item.rating===null?'Unrated':item.rating+' / 5'}</p>
      <p className="support-note">Reference · {id}<br/>Workspace · {item.workspace_id}</p>
      {item.reviewed_at&&<p>Last review by {item.reviewer} · {timestamp(item.reviewed_at)}</p>}
      <label>Update status<select value={next} disabled={busy} onChange={e=>setNext(e.target.value)}>
        {statuses.map(s=><option key={s}>{s}</option>)}</select></label>
    </>}
    {error&&<p role="alert" className="error">{error}</p>}
    <div className="support-actions"><button className="secondary" disabled={busy} onClick={()=>close(false)}>Close</button>
      {item&&<button className="primary" disabled={busy||next===item.status} onClick={save}>{busy?'Saving…':'Save status'}</button>}
    </div>
  </dialog>;
}

export function FeedbackManagement(){
  const [query,setQuery]=useState(''), [filters,setFilters]=useState({q:'',category:'',status:'',page:1});
  const [data,setData]=useState<Inbox|null>(null), [error,setError]=useState('');
  const [selected,setSelected]=useState(''), [notice,setNotice]=useState('');
  const returnTo=useRef('');
  const queueRegion=useRef<HTMLElement>(null);
  const search=useRef<HTMLInputElement>(null);
  useLayoutEffect(()=>{
    if(selected||!returnTo.current)return;
    const row=Array.from(queueRegion.current?.querySelectorAll<HTMLButtonElement>('[data-feedback-id]')??[])
      .find(button=>button.dataset.feedbackId===returnTo.current);
    if(!row&&!data&&!error){
      search.current?.focus();
      return;
    }
    if(document.activeElement===document.body||document.activeElement===search.current||row===document.activeElement)
      (row??search.current)?.focus();
    returnTo.current='';
  },[selected,data,error]);
  useEffect(()=>{
    const controller=new AbortController();
    const params=new URLSearchParams({page:String(filters.page)});
    if(filters.q)params.set('q',filters.q);
    if(filters.status)params.set('status',filters.status);
    if(filters.category)params.set('category',filters.category);
    setData(null);setError('');
    api<Inbox>(queue+'?'+params,{signal:controller.signal}).then(result=>{
      if(!controller.signal.aborted)setData(result);
    }).catch(e=>{if(!controller.signal.aborted)setError(reason(e));});
    return ()=>controller.abort();
  },[filters]);
  const summary=data?.summary;
  return <div className="feedback-management">
    {summary&&<section aria-label="All submissions" className="feedback-metrics">
      {Object.entries({Total:summary.total,New:summary.new,Reviewed:summary.reviewed,Resolved:summary.resolved,
        'Average rating':summary.average===null?'—':Number(summary.average).toFixed(1)+' / 5'}).map(([label,value])=>
        <div className="support-card" key={label}>{label}<strong>{value}</strong></div>)}
    </section>}
    <p className="support-note">Totals cover all submissions. Reviewed includes any status change. Unrated submissions are excluded from the average.</p>
    <section ref={queueRegion} className="support-card">
      <form className="feedback-filters" onSubmit={e=>{e.preventDefault();setFilters({...filters,q:query.trim(),page:1});}}>
        <label>Search feedback<input ref={search} type="search" value={query} maxLength={120} onChange={e=>setQuery(e.target.value)}
          placeholder="Subject, message, username or reference"/></label>
        <label>Category<select value={filters.category} onChange={e=>setFilters({...filters,category:e.target.value,page:1})}>
          <option value="">All categories</option>{categories.map(c=><option key={c}>{c}</option>)}</select></label>
        <label>Status<select value={filters.status} onChange={e=>setFilters({...filters,status:e.target.value,page:1})}>
          <option value="">All statuses</option>{statuses.map(s=><option key={s}>{s}</option>)}</select></label>
        <button className="primary">Search</button>
        <button type="button" className="secondary" onClick={()=>{setQuery('');setFilters({q:'',status:'',category:'',page:1});}}>Reset</button>
      </form>
      {notice&&<p role="status" className="success">{notice}</p>}
      {error?<p role="alert" className="error">{error} <button className="secondary" onClick={()=>setFilters({...filters})}>Retry</button></p>:
        !data?<p role="status">Loading submissions…</p>:<>
        <h2>Submissions ({data.count})</h2>
        {!data.items.length&&<p role="status">{data.summary.total?'No matching submissions.':'No feedback yet.'}</p>}
        {data.items.map(item=><div key={item.id} className="feedback-row">
          <div><button data-feedback-id={item.id} className="support-link" onClick={()=>{setNotice('');setSelected(item.id);}}>{item.subject}</button>
            <div className="support-note">{item.category} · {item.username} · {timestamp(item.created_at)}</div></div>
          <span>{item.rating===null?'Unrated':item.rating+' / 5'}</span><span className="support-status">{item.status}</span>
        </div>)}
        {(data.page>1||data.count>data.size)&&<div className="support-actions">
          <button className="secondary" disabled={data.page===1} onClick={()=>setFilters({...filters,page:data.page-1})}>Previous</button>
          Page {data.page}
          <button className="secondary" disabled={data.page*data.size>=data.count} onClick={()=>setFilters({...filters,page:data.page+1})}>Next</button>
        </div>}
      </>}
    </section>
    {selected&&<ReviewDialog id={selected} close={saved=>{
      returnTo.current=selected;
      setSelected('');
      if(saved){setData(null);setNotice('Feedback status saved.');setFilters({...filters,page:data?.items.length===1?1:filters.page});}
    }}/>}
  </div>;
}

export function GettingStarted(){
  return <div className="support-guide">
    <ol className="guide-flow" aria-label="Supplier selection workflow">
      {['Create a project','Add suppliers','Set weights','Compare offers','Record a decision'].map((step,i)=>
        <li key={step}><b>{i+1}</b>{step}</li>)}
    </ol>
    <div className="support-layout">
      <section className="support-card"><h2>Start with comparable offers</h2>
        <p>In Purchasing Projects, choose Create Project. Enter the name and currency, then add at least two suppliers quoting the same quantity and scope.</p>
        <p>Define criteria with units. Lower price is better for a cost criterion. Higher quality is better for a benefit. Set mandatory checks and review eligibility before scoring.</p>
        <h2>Choose how to set weights</h2>
        <dl><dt>Manual</dt><dd>Enter percentages that total exactly 100%. For example, give price and quality 50% each.</dd>
          <dt>AHP · pairwise comparison</dt><dd>Compare two criteria at a time. Review consistency and revise contradictory judgments before approval.</dd>
          <dt>AI-assisted</dt><dd>Review what will be shared with Cloudflare. Use non-confidential priorities, check the suggested percentages and adjust them before approval.</dd>
        </dl>
        <p className="support-note">Free includes manual weighting and TOPSIS. Professional and Business add AHP, AI assistance, sensitivity and PDF export.</p>
      </section>
      <section className="support-card"><h2>Read the results</h2>
        <p>Enter each eligible offer in the matrix using consistent units. Save the matrix and choose Calculate Rankings.</p>
        <figure><a href="/assets/help-matrix.png" target="_blank" rel="noreferrer"><img src="/assets/help-matrix.png"
          alt="Synthetic office chair quotes in the evaluation matrix with separate price and quality columns. Open full image."/></a>
          <figcaption>Example matrix · Three fictional suppliers</figcaption></figure>
        <figure><a href="/assets/help-ranking.png" target="_blank" rel="noreferrer"><img src="/assets/help-ranking.png"
          alt="TOPSIS results for three fictional suppliers ranked by closeness to the ideal offer. Open full image."/></a>
          <figcaption>Example ranking · Select either image to enlarge</figcaption></figure>
        <p>TOPSIS ranks offers by closeness to an ideal combination of scores. Cedar Works costs $5 more than Elm Design, but its higher quality puts it first with equal weights. The score measures closeness, not probability of success.</p>
        <p>Use sensitivity analysis to test a different balance, such as 70% price and 30% quality. Save the scenario and compare the order. An authorized decision maker can confirm a supplier or defer, explain why and reopen the saved report.</p>
      </section>
    </div>
    <section className="support-card guide-contact"><div><h2>Have a question?</h2>
      <p>In Feedback &amp; Support, choose a category, add a subject and message, and submit. Keep the reference shown on screen.</p></div>
      <a className="primary" href="#/feedback">Feedback &amp; Support</a></section>
  </div>;
}
