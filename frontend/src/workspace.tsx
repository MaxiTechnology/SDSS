import {usePageRead} from './page-reads';
import {useEffect,useId,useLayoutEffect,useRef,useState,type FocusEventHandler,type ReactNode,type Ref} from 'react';
import {usePlan,Upgrade} from './billing';
import {api} from './api';
import {useAuth} from './auth';
import {WORKFLOW_STATUSES} from './dashboard';

type Project={id:string;name:string;reference:string;currency:string;updated_at:string;supplier_count:number;criteria_revision:number;weight_revision:number;weights_approved:boolean;weight_method:string|null;criteria_count:number};
type Supplier={id:string;project_id:string;name:string;location:string;description:string;updated_at:string;project_name:string;reference:string};
type Criterion={id:string;name:string;unit:string;direction:string;selected:boolean;minimum:string|null;maximum:string|null};
type Configuration={criteria:Criterion[];mandatory_checks:{id:string;name:string;requirement:string}[];maximum_price:string|null};
type Template={id:string;name:string;notes:string;currency:string;configuration:Configuration;weights:Record<string,string>|null;source_project_id:string;source_revision:number;version:number;active:boolean;actor:string;created_at:string;updated_at:string};
type Preview={project_id:string;project_name:string;project_updated_at:string;criteria_revision:number;weight_revision:number;template:Template};
const go=(path:string)=>{location.hash=path;};
const text=(value:unknown)=>String(value??'').toLowerCase();
const date=(value:string)=>new Date(value).toLocaleString();
const method=(value:string|null)=>({manual:'Manual',ahp:'AHP',ai:'AI-assisted'}[value??'']??'Not assigned');

const useWorkspace=usePageRead;
function Frame({state,children}:{state:{data:unknown;loading:boolean;error:string;reload:()=>Promise<void>};children:ReactNode}){return <section className="workspace-section"><button className="secondary" disabled={state.loading} onClick={()=>void state.reload()}>Refresh this page</button>{state.error?<p role="alert" className="error">{state.error} <button onClick={()=>void state.reload()}>Try again</button></p>:state.loading&&!state.data?<p role="status">Loading workspace data…</p>:<>{state.loading&&<p role="status" className="info">Refreshing workspace data…</p>}{children}</>}</section>;}
function Pager({count,page,setPage}:{count:number;page:number;setPage:(n:number)=>void}){const pages=Math.max(1,Math.ceil(count/20));useEffect(()=>{if(page>pages)setPage(pages);},[page,pages]);return <div className="pagination"><span>{count} result{count===1?'':'s'}</span><div><button className="secondary" disabled={page<=1} onClick={()=>setPage(page-1)}>Previous</button> <span>{Math.min(page,pages)} / {pages}</span> <button className="secondary" disabled={page>=pages} onClick={()=>setPage(page+1)}>Next</button></div></div>;}
function Table({name,headers,children,scrollRef,description,onFocus}:{name:string;headers:string[];children:ReactNode;scrollRef?:Ref<HTMLDivElement>;description?:string;onFocus?:FocusEventHandler<HTMLDivElement>}){return <div ref={scrollRef} className="table-card table-scroll" role="region" aria-label={name} aria-describedby={description} tabIndex={0} onFocus={onFocus}><table><thead><tr>{headers.map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>{children}</tbody></table></div>;}
function useTableOverflow(visible:boolean){
 const tableRef=useRef<HTMLDivElement>(null),[overflows,setOverflows]=useState(false);
 useLayoutEffect(()=>{
  const region=tableRef.current;if(!region)return;
  const table=region.querySelector('table');if(!table)return;
  const update=()=>setOverflows(region.scrollWidth>region.clientWidth);
  const resize=new ResizeObserver(update),content=new MutationObserver(update);
  resize.observe(region);resize.observe(table);content.observe(table,{childList:true,subtree:true,characterData:true});
  update();return ()=>{resize.disconnect();content.disconnect();};
 },[visible]);
 return {tableRef,overflows};
}
const revealStickyAction:FocusEventHandler<HTMLDivElement>=event=>{
 if(!(event.target instanceof HTMLButtonElement))return;
 const firstCell=event.target.closest('tr')?.querySelector('td');if(!firstCell)return;
 const region=event.currentTarget,button=event.target.getBoundingClientRect(),left=firstCell.getBoundingClientRect().right+4,right=region.getBoundingClientRect().right-4;
 if(button.right>right)region.scrollLeft+=button.right-right;
 else if(button.left<left)region.scrollLeft-=left-button.left;
};
function SupplierDialog({copy,busy,error,opener,onClose,onSubmit,children}:{copy:boolean;busy:boolean;error:string;opener:HTMLButtonElement|null;onClose:()=>void;onSubmit:(event:React.SubmitEvent<HTMLFormElement>)=>void;children:ReactNode}){
 const ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{
  const dialog=ref.current;if(!dialog)return;
  dialog.showModal();dialog.querySelector<HTMLButtonElement>('.dialog-heading button')?.focus();
  return ()=>{dialog.close();if(opener?.isConnected&&!opener.disabled)opener.focus();};
 },[opener]);
 useEffect(()=>{if(busy)ref.current?.focus();else if(error)ref.current?.querySelector<HTMLElement>('[role="alert"]')?.focus();},[busy,error]);
 function containFocus(event:React.KeyboardEvent<HTMLDialogElement>){
  if(event.key!=='Tab'||!ref.current)return;
  const controls=ref.current.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled)');
  const first=controls[0],last=controls[controls.length-1];
  if(!first||!last){event.preventDefault();ref.current.focus();return;}
  if(document.activeElement===ref.current){event.preventDefault();(event.shiftKey?last:first).focus();}
  else if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
  else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
 }
 const title=copy?'Copy supplier to a project':'Add a supplier';
 return <dialog ref={ref} className={copy?'copy-supplier-dialog':'add-global-supplier-dialog'} aria-label={title} onKeyDown={containFocus} onCancel={event=>{event.preventDefault();if(!busy)onClose();}}>
  <form onSubmit={onSubmit}>
   <div className="dialog-heading"><h2>{title}</h2><button type="button" aria-label="Close dialog" disabled={busy} onClick={onClose}>×</button></div>
   <div className="dialog-body" onFocus={copy?undefined:event=>{if(event.target instanceof HTMLInputElement||event.target instanceof HTMLSelectElement||event.target instanceof HTMLTextAreaElement)event.target.scrollIntoView({block:'nearest'});}}><p className="info">Each project has its own supplier entry. Reviews and evidence are not copied. Adding a supplier may require eligibility review and recalculation.</p>{error&&<p className="error" role="alert" tabIndex={-1}>{error}</p>}<fieldset disabled={busy}>{children}</fieldset></div>
   <div className="dialog-footer"><button type="button" className="secondary" disabled={busy} onClick={onClose}>Cancel</button><button type="submit" className="primary" disabled={busy}>{busy?'Saving…':'Save Supplier Entry'}</button></div>
  </form>
 </dialog>;
}

function SupplierEntryForm({source,projects,opener,onClose,onSaved}:{source:Supplier|null;projects:Project[];opener:HTMLButtonElement|null;onClose:()=>void;onSaved:(projectId:string)=>void}){
 const [target,setTarget]=useState(''),[name,setName]=useState(source?.name??''),[location,setLocation]=useState(source?.location??''),[description,setDescription]=useState(source?.description??''),[busy,setBusy]=useState(false),[error,setError]=useState('');const [id,setId]=useState(()=>crypto.randomUUID());
 function changed(){setId(crypto.randomUUID());}
 async function save(e:React.SubmitEvent<HTMLFormElement>){e.preventDefault();setBusy(true);setError('');try{await api(`/api/projects/${target}/suppliers`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id,name,location,description})});onSaved(target);}catch(e){setError((e as Error).message);}finally{setBusy(false);}}
 const destination=<label>Destination project<select aria-label="Destination project" required value={target} onChange={e=>{setTarget(e.target.value);changed();}}><option value="">Select a project</option>{projects.map(p=><option value={p.id} key={p.id}>{p.reference} — {p.name}</option>)}</select></label>;
 const details=<><label>Supplier name<input required maxLength={200} value={name} onChange={e=>{setName(e.target.value);changed();}}/></label><label>Supplier location<input maxLength={200} value={location} onChange={e=>{setLocation(e.target.value);changed();}}/></label><label>Supplier description<textarea aria-label="Supplier description" maxLength={5000} value={description} onChange={e=>{setDescription(e.target.value);changed();}}/></label></>;
 return <SupplierDialog copy={!!source} busy={busy} error={error} opener={opener} onClose={onClose} onSubmit={save}>{source?<><fieldset className="copy-group"><legend>Project</legend>{destination}</fieldset><fieldset className="copy-group"><legend>Supplier details</legend>{details}</fieldset></>:<>{destination}{details}</>}</SupplierDialog>;
}
export function SupplierDirectory(){
 const state=useWorkspace<{projects:Project[];suppliers:Supplier[]}>('/api/workspace/suppliers'),prepare=useAuth().user.role!=='approver';const [search,setSearch]=useState(''),[project,setProject]=useState(''),[page,setPage]=useState(1),[form,setForm]=useState<{source:Supplier|null}|null>(null),[notice,setNotice]=useState(''),[savedProject,setSavedProject]=useState('');const rows=(state.data?.suppliers??[]).filter(s=>(!project||s.project_id===project)&&text(`${s.name} ${s.location} ${s.description} ${s.project_name} ${s.reference}`).includes(text(search)));
 const {tableRef,overflows}=useTableOverflow(!!state.data&&!state.error),copyOpener=useRef<HTMLButtonElement|null>(null),addOpener=useRef<HTMLButtonElement|null>(null);
 return <Frame state={state}>{state.data&&<div className="suppliers-page">
  <p>Search supplier entries across the shared workspace. Entries with the same name remain separate project records.</p>
  {notice&&<p role="status" className="success">{notice} <button onClick={()=>go(`/projects/${savedProject}/suppliers`)}>Open project suppliers</button></p>}
  <div className="toolbar"><label>Search suppliers<input aria-label="Search suppliers" value={search} onChange={e=>{setSearch(e.target.value);setPage(1);}}/></label><label>Project<select aria-label="Filter suppliers by project" value={project} onChange={e=>{setProject(e.target.value);setPage(1);}}><option value="">All projects</option>{state.data.projects.map(p=><option value={p.id} key={p.id}>{p.reference} — {p.name}</option>)}</select></label>{prepare&&<button className="primary" disabled={!state.data.projects.length} onClick={event=>{addOpener.current=event.currentTarget;setForm({source:null});}}>Add Supplier</button>}</div>
  {!state.data.projects.length&&<p className="info">Create a purchasing project before adding supplier entries.</p>}
  {overflows&&<p id="suppliers-scroll-hint" className="suppliers-scroll-hint">Scroll horizontally to see more supplier details and actions.</p>}
  <Table name="Workspace suppliers table" headers={['Supplier','Location','Project','Actions']} scrollRef={tableRef} description={overflows?'suppliers-scroll-hint':undefined} onFocus={revealStickyAction}>{rows.slice((page-1)*20,page*20).map(s=><tr key={s.id}><td><strong>{s.name}</strong><details><summary>Details</summary><p>{s.description||'No description recorded.'}</p><p>Updated {date(s.updated_at)}</p></details></td><td>{s.location||'Not recorded'}</td><td>{s.project_name}<small className="supplier-note">{s.reference}</small></td><td><div className="actions"><button className="secondary" onClick={()=>go(`/projects/${s.project_id}/suppliers`)}>{prepare?'Manage in Project':'View in Project'}</button>{prepare&&<button className="secondary" onClick={event=>{copyOpener.current=event.currentTarget;setForm({source:s});}}>Copy to Project</button>}</div></td></tr>)}</Table>
  {!rows.length&&<p>No supplier entries match these filters.</p>}<Pager count={rows.length} page={page} setPage={setPage}/>
  {form&&<SupplierEntryForm source={form.source} projects={state.data.projects} opener={form.source?copyOpener.current:addOpener.current} onClose={()=>setForm(null)} onSaved={pid=>{setForm(null);setSavedProject(pid);setNotice('Supplier entry saved.');void state.reload();}}/>}
 </div>}</Frame>;
}

function TemplateDetails({template}:{template:Template}){const {tableRef,overflows}=useTableOverflow(true),hintId=useId();return <div className="template-details"><p>{template.notes||'No template notes.'}</p><p>Currency: {template.currency} · Source criteria revision: {template.source_revision}</p>{overflows&&<p id={hintId} className="template-details-scroll-hint">Scroll horizontally to see all criteria.</p>}<Table name={`Criteria in ${template.name}`} headers={['Criterion','Unit','Preference','Weight']} scrollRef={tableRef} description={overflows?hintId:undefined}>{template.configuration.criteria.filter(c=>c.selected).map(c=><tr key={c.id}><td>{c.name}<small className="supplier-note">Bounds: {c.minimum??'None'} to {c.maximum??'None'}</small></td><td>{c.unit}</td><td>{c.direction==='cost'?'Lower is better':'Higher is better'}</td><td>{template.weights?`${template.weights[c.id]}%`:'Not included'}</td></tr>)}</Table><p>Maximum acceptable price: {template.configuration.maximum_price??'Not enabled'} {template.configuration.maximum_price!==null?template.currency:''}</p><h4>Mandatory checks</h4>{template.configuration.mandatory_checks.length?<ul>{template.configuration.mandatory_checks.map(c=><li key={c.id}><strong>{c.name}</strong>: {c.requirement}</li>)}</ul>:<p>No mandatory checks.</p>}<p>Saved by {template.actor} · {date(template.created_at)}</p></div>;}
function TemplateEditor({template,opener,onClose,onSaved}:{template:Template;opener:HTMLButtonElement|null;onClose:()=>void;onSaved:()=>void}){
 const [name,setName]=useState(template.name),[notes,setNotes]=useState(template.notes),[active,setActive]=useState(template.active),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{
  const dialog=ref.current;if(!dialog)return;
  dialog.showModal();dialog.querySelector<HTMLButtonElement>('.dialog-heading button')?.focus();
  return ()=>{dialog.close();if(opener?.isConnected&&!opener.disabled)opener.focus();};
 },[opener]);
 useEffect(()=>{if(busy)ref.current?.focus();else if(error)ref.current?.querySelector<HTMLElement>('[role="alert"]')?.focus();},[busy,error]);
 function containFocus(event:React.KeyboardEvent<HTMLDialogElement>){
  if(event.key!=='Tab'||!ref.current)return;
  const controls=ref.current.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), textarea:not(:disabled)');
  const first=controls[0],last=controls[controls.length-1];
  if(!first||!last){event.preventDefault();ref.current.focus();return;}
  if(document.activeElement===ref.current){event.preventDefault();(event.shiftKey?last:first).focus();}
  else if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
  else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
 }
 async function save(e:React.SubmitEvent<HTMLFormElement>){e.preventDefault();setBusy(true);setError('');try{await api(`/api/workspace/templates/${template.id}`,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,notes,active,expected_version:template.version})});onSaved();}catch(e){setError((e as Error).message);}finally{setBusy(false);}}
 return <dialog ref={ref} className="template-editor-dialog" aria-label="Edit template details" onKeyDown={containFocus} onCancel={event=>{event.preventDefault();if(!busy)onClose();}}>
  <form onSubmit={save}>
   <div className="dialog-heading"><h2>Edit template details</h2><button type="button" aria-label="Close dialog" disabled={busy} onClick={onClose}>×</button></div>
   <div className="dialog-body" onFocus={event=>{if(event.target instanceof HTMLInputElement||event.target instanceof HTMLTextAreaElement)event.target.scrollIntoView({block:'nearest'});}}>
    <p>The saved configuration is fixed. To change criteria or weights, update a project and save a new template.</p>{error&&<p className="error" role="alert" tabIndex={-1}>{error}</p>}
    <fieldset disabled={busy}><label>Template name<input required maxLength={100} value={name} onChange={e=>setName(e.target.value)}/></label><label>Template notes<textarea aria-label="Template notes" maxLength={2000} value={notes} onChange={e=>setNotes(e.target.value)}/></label><label className="inline-check"><input type="checkbox" checked={active} onChange={e=>setActive(e.target.checked)}/>Available for new applications</label></fieldset>
   </div>
   <div className="dialog-footer"><button className="secondary" type="button" disabled={busy} onClick={onClose}>Cancel</button><button className="primary" type="submit" disabled={busy}>Save Template Details</button></div>
  </form>
 </dialog>;
}
function ApplyTemplate({template,projects,opener,onClose,onApplied}:{template:Template;projects:Project[];opener:HTMLButtonElement|null;onClose:()=>void;onApplied:(pid:string)=>void}){
 const [target,setTarget]=useState(''),[preview,setPreview]=useState<Preview|null>(null),[confirmed,setConfirmed]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(''),[id,setId]=useState(()=>crypto.randomUUID());
 const ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{
  const dialog=ref.current;if(!dialog)return;
  dialog.showModal();dialog.querySelector<HTMLButtonElement>('.dialog-heading button')?.focus();
  return ()=>{dialog.close();if(opener?.isConnected&&!opener.disabled)opener.focus();};
 },[opener]);
 useEffect(()=>{if(busy)ref.current?.focus();else if(error)ref.current?.querySelector<HTMLElement>('[role="alert"]')?.focus();},[busy,error]);
 function containFocus(event:React.KeyboardEvent<HTMLDialogElement>){
  if(event.key!=='Tab'||!ref.current)return;
  const controls=ref.current.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex="0"]');
  const first=controls[0],last=controls[controls.length-1];
  if(!first||!last){event.preventDefault();ref.current.focus();return;}
  if(document.activeElement===ref.current){event.preventDefault();(event.shiftKey?last:first).focus();}
  else if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
  else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
 }
 async function inspect(){setBusy(true);setError('');setPreview(null);setConfirmed(false);try{setPreview(await api<Preview>(`/api/workspace/templates/${template.id}/preview?project_id=${target}`));setId(crypto.randomUUID());}catch(e){setError((e as Error).message);}finally{setBusy(false);}}
 async function apply(){if(!preview)return;setBusy(true);setError('');try{await api(`/api/workspace/templates/${template.id}/apply`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id,project_id:preview.project_id,expected_project_updated_at:preview.project_updated_at,expected_criteria_revision:preview.criteria_revision,expected_weight_revision:preview.weight_revision,expected_template_version:preview.template.version,confirmed})});onApplied(preview.project_id);}catch(e){setError((e as Error).message);}finally{setBusy(false);}}
 return <dialog ref={ref} className="template-application-dialog" aria-label="Preview template application" onKeyDown={containFocus} onCancel={event=>{event.preventDefault();if(!busy)onClose();}}>
  <div className="dialog-heading"><h2>Preview template application</h2><button aria-label="Close dialog" disabled={busy} onClick={onClose}>×</button></div>
  <div className="dialog-body workspace-form">
   <div className="template-application-target"><label>Target project<select aria-label="Target project" disabled={busy} value={target} onChange={e=>{setTarget(e.target.value);setPreview(null);setConfirmed(false);setError('');}}><option value="">Select a project</option>{projects.map(p=><option value={p.id} key={p.id}>{p.reference} — {p.name} ({p.currency})</option>)}</select></label><button className="secondary" disabled={!target||busy} onClick={()=>void inspect()}>Load Application Preview</button></div>
   {error&&<p className="error" role="alert" tabIndex={-1}>{error}</p>}
   {preview&&<><div className="template-application-details"><h3>{preview.template.name} → {preview.project_name}</h3><TemplateDetails template={preview.template}/></div><div className="template-application-confirmation"><p className="info">This replaces the project's criteria and saves unapproved manual weights. Review weights and supplier eligibility again, then recalculate rankings. Templates without weights start with zero values. Saved decision reports remain unchanged.</p><label className="inline-check"><input type="checkbox" disabled={busy} checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/>I reviewed this preview and want to replace this project's criteria and draft weights.</label></div></>}
  </div>
  <div className="dialog-footer"><button className="secondary" disabled={busy} onClick={onClose}>Cancel</button>{preview&&<button className="primary" disabled={!confirmed||busy} onClick={()=>void apply()}>{busy?'Applying…':'Apply as Draft'}</button>}</div>
 </dialog>;
}
export function CriteriaLibrary(){
 const state=useWorkspace<{projects:Project[];templates:Template[]}>('/api/workspace/templates'),prepare=useAuth().user.role!=='approver';const [search,setSearch]=useState(''),[archived,setArchived]=useState(false),[currency,setCurrency]=useState(''),[source,setSource]=useState(''),[name,setName]=useState(''),[notes,setNotes]=useState(''),[includeWeights,setIncludeWeights]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState(''),[applied,setApplied]=useState(''),[editing,setEditing]=useState<Template|null>(null),[applying,setApplying]=useState<Template|null>(null),[id,setId]=useState(()=>crypto.randomUUID());
 const sources=state.data?.projects.filter(p=>p.criteria_revision>0&&p.supplier_count>=2)??[],selected=sources.find(p=>p.id===source),rows=(state.data?.templates??[]).filter(t=>(archived||t.active)&&(!currency||t.currency===currency)&&text(`${t.name} ${t.notes} ${t.currency}`).includes(text(search)));
 const {tableRef,overflows}=useTableOverflow(!!state.data&&!state.error);
 const applyOpener=useRef<HTMLButtonElement|null>(null),editOpener=useRef<HTMLButtonElement|null>(null);
 useEffect(()=>{if(!selected?.weights_approved)setIncludeWeights(false);},[selected?.weights_approved,source]);
 function change(){setId(crypto.randomUUID());}
 async function save(e:React.SubmitEvent<HTMLFormElement>){e.preventDefault();if(!selected)return;setBusy(true);setError('');setNotice('');try{await api('/api/workspace/templates',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id,name,notes,source_project_id:source,expected_source_updated_at:selected.updated_at,expected_criteria_revision:selected.criteria_revision,expected_weight_revision:selected.weight_revision,include_weights:includeWeights})});setName('');setNotes('');setIncludeWeights(false);change();setNotice('Reusable template saved. Applying it always creates unapproved draft weights.');await state.reload();}catch(e){setError((e as Error).message);}finally{setBusy(false);}}
 return <Frame state={state}>{state.data&&<><p>Reuse a saved project configuration without carrying over approvals, supplier reviews or decisions.</p>{notice&&<p className="success" role="status">{notice}{applied&&<button onClick={()=>go(`/projects/${applied}/weights/manual`)}>Open draft weights</button>}</p>}<div className="criteria-overview"><h2>Project criteria and weighting</h2>
 {overflows&&<p id="criteria-overview-hint" className="criteria-overview-hint">Scroll horizontally to see more criteria and weighting details and actions.</p>}
 <Table name="Project criteria overview" headers={['Project','Criteria','Weighting','Actions']} scrollRef={tableRef} description={overflows?'criteria-overview-hint':undefined} onFocus={revealStickyAction}>{state.data.projects.map(p=><tr key={p.id}><td><strong>{p.name}</strong><small className="supplier-note">{p.reference} · {p.currency}</small></td><td className="criteria-overview-value">{p.criteria_revision?<><span>{`${p.criteria_count} selected `}</span><span>{`· revision ${p.criteria_revision}`}</span></>:'Not saved'}</td><td className="criteria-overview-value"><span>{method(p.weight_method)}{' '}</span><span>· {p.weights_approved?'Approved values':'Draft or not current'}</span></td><td><div className="actions"><button className="secondary" disabled={p.supplier_count<2} onClick={()=>go(`/projects/${p.id}/criteria`)}>Open Criteria</button><button className="secondary" disabled={!p.criteria_revision||p.supplier_count<2} onClick={()=>go(`/projects/${p.id}/weights/${p.weight_method==='ai'?'ai':p.weight_method==='ahp'?'ahp':'manual'}`)}>Open Weighting</button></div>{p.supplier_count<2&&<small>Add at least two suppliers first.</small>}</td></tr>)}</Table></div>
 <h2>Reusable templates</h2><div className="toolbar"><label>Search templates<input aria-label="Search templates" value={search} onChange={e=>setSearch(e.target.value)}/></label><label>Currency<select aria-label="Filter templates by currency" value={currency} onChange={e=>setCurrency(e.target.value)}><option value="">All currencies</option>{['USD','EUR','GBP','RUB','GHS'].map(c=><option key={c}>{c}</option>)}</select></label><label className="inline-check"><input type="checkbox" checked={archived} onChange={e=>setArchived(e.target.checked)}/>Include archived templates</label></div><div className="template-grid">{rows.map(t=><article className="project-form template-card" key={t.id}><h3>{t.name}</h3><p>{t.currency} · Version {t.version} · {t.active?'Available':'Archived'}</p><details><summary>View template configuration</summary><TemplateDetails template={t}/></details>{prepare&&<div className="actions"><button className="primary" disabled={!t.active} onClick={event=>{applyOpener.current=event.currentTarget;setApplying(t);}}>Preview and Apply</button><button className="secondary" onClick={event=>{editOpener.current=event.currentTarget;setEditing(t);}}>Edit Template Details</button></div>}</article>)}</div>{!rows.length&&<p>No templates match these filters. Saved project configurations can be turned into templates below.</p>}
 {prepare&&<form className="project-form workspace-form template-create" onSubmit={save}><h2>Save a reusable template</h2>{error&&<p className="error" role="alert">{error}</p>}<fieldset disabled={busy}>
  <fieldset className="template-create-group"><legend>Template details</legend>
   <label>Source project<select aria-label="Source project" required value={source} onChange={e=>{setSource(e.target.value);setIncludeWeights(false);change();}}><option value="">Select a project with saved criteria</option>{sources.map(p=><option value={p.id} key={p.id}>{p.reference} — {p.name}</option>)}</select></label>
   {selected&&<p className="template-source-selection" aria-hidden="true">{selected.reference} — {selected.name}</p>}
   {!sources.length&&<p>Save criteria in a project with at least two suppliers first.</p>}
   <label>New template name<input required maxLength={100} value={name} onChange={e=>{setName(e.target.value);change();}}/></label>
   <label>New template notes<textarea aria-label="New template notes" maxLength={2000} value={notes} onChange={e=>{setNotes(e.target.value);change();}}/></label>
  </fieldset>
  <fieldset className="template-create-group"><legend>Suggested weights</legend>
   <label className="inline-check"><input type="checkbox" disabled={!selected?.weights_approved} checked={includeWeights} onChange={e=>{setIncludeWeights(e.target.checked);change();}}/>Include the source project's currently approved weight values</label>
   <p className="template-weights-help">Values are copied as suggestions for the next project. They will require fresh approval.</p>
  </fieldset>
  <div className="actions template-create-actions"><button className="primary" disabled={!selected}>{busy?'Saving…':'Save Reusable Template'}</button><button type="button" className="secondary" onClick={()=>{setSource('');setName('');setNotes('');setIncludeWeights(false);setError('');change();}}>Reset Template Form</button></div>
 </fieldset></form>}
 {editing&&<TemplateEditor template={editing} opener={editOpener.current} onClose={()=>setEditing(null)} onSaved={()=>{setEditing(null);setNotice('Template details saved.');void state.reload();}}/>}{applying&&<ApplyTemplate template={applying} projects={state.data.projects} opener={applyOpener.current} onClose={()=>setApplying(null)} onApplied={pid=>{setApplying(null);setApplied(pid);setNotice('Template applied as a draft. Review weights and eligibility before recalculating.');void state.reload();}}/>}</>}</Frame>;
}

type Evaluation={id:string;name:string;reference:string;currency:string;workflow_status:string;workflow_stage:string;resume_path:string;last_activity_at:string;evaluation_current:boolean;calculation:{id:string;created_at:string;rows:{id:string;name:string;rank:number;score:string}[]}|null};
export function EvaluationOverview(){const state=useWorkspace<{projects:Evaluation[]}>('/api/workspace/evaluations');const [search,setSearch]=useState(''),[status,setStatus]=useState(''),[calculated,setCalculated]=useState(''),[page,setPage]=useState(1);const rows=(state.data?.projects??[]).filter(p=>text(`${p.name} ${p.reference}`).includes(text(search))&&(!status||p.workflow_status===status)&&(!calculated||Boolean(p.calculation)===(calculated==='yes')));return <Frame state={state}>{state.data&&<div className="evaluations-page"><p>Review evaluation readiness and continue the correct project stage. Scores compare suppliers only within the same project's inputs and weights.</p><div className="toolbar"><label>Search evaluations<input value={search} onChange={e=>{setSearch(e.target.value);setPage(1);}}/></label><label>Status<select aria-label="Filter evaluations by status" value={status} onChange={e=>{setStatus(e.target.value);setPage(1);}}><option value="">All statuses</option>{WORKFLOW_STATUSES.map(s=><option key={s}>{s}</option>)}</select></label><label>Calculation<select aria-label="Filter evaluations by calculation" value={calculated} onChange={e=>{setCalculated(e.target.value);setPage(1);}}><option value="">All projects</option><option value="yes">Has saved rankings</option><option value="no">No rankings yet</option></select></label></div><p className="evaluations-scroll-hint">Scroll horizontally to see more evaluation details and actions.</p><Table name="Workspace evaluations table" headers={['Project','Workflow','Latest calculation','Highest-ranked suppliers','Actions']}>{rows.slice((page-1)*20,page*20).map(p=><tr key={p.id}><td><strong>{p.name}</strong><small className="supplier-note">{p.reference}</small></td><td><span className="chip" data-status={p.workflow_status}>{p.workflow_status}</span><p>{p.workflow_stage}</p></td><td>{p.calculation?<>{date(p.calculation.created_at)}<p className={p.evaluation_current?'success-text':'warning-text'}>{p.evaluation_current?'Current calculation':'Needs recalculation'}</p></>:'Not calculated'}</td><td>{p.calculation?.rows.filter(r=>r.rank===1).map(r=><p key={r.id}>{r.name} · {Number(r.score).toFixed(6)}</p>)??'Not available'}</td><td><div className="actions"><button className="primary" onClick={()=>go(p.resume_path)}>Continue Workflow</button>{p.calculation&&<><button className="secondary" onClick={()=>go(`/projects/${p.id}/rankings`)}>View Rankings</button><button className="secondary" onClick={()=>go(`/projects/${p.id}/decision`)}>View Decision</button></>}</div></td></tr>)}</Table>{!rows.length&&<p>No projects match these evaluation filters.</p>}<Pager count={rows.length} page={page} setPage={setPage}/></div>}</Frame>;}

type SavedReport={id:string;project_id:string;project_name:string;reference:string;version:number;actor:string;created_at:string;action:string;selected_supplier:string|null;reason:string;latest_saved:boolean};
export function ReportLibrary(){const state=useWorkspace<{projects:Project[];reports:SavedReport[]}>('/api/workspace/reports');const [search,setSearch]=useState(''),[project,setProject]=useState(''),[action,setAction]=useState(''),[latest,setLatest]=useState(true),[page,setPage]=useState(1),[busy,setBusy]=useState(''),[error,setError]=useState('');const rows=(state.data?.reports??[]).filter(r=>(!project||r.project_id===project)&&(!action||r.action===action)&&(!latest||r.latest_saved)&&text(`${r.project_name} ${r.reference} ${r.actor} ${r.selected_supplier} ${r.reason}`).includes(text(search)));
 const plan=usePlan();
 async function download(r:SavedReport){if(plan&&!plan.features.includes('pdf')){setError('Advanced PDF reporting requires Professional or Business.');return;}setBusy(r.id);setError('');try{const response=await fetch(`/api/projects/${r.project_id}/decisions/${r.id}/report.pdf`,{credentials:'same-origin',signal:AbortSignal.timeout(60000)});if(!response.ok){if(response.status===401)window.dispatchEvent(new Event('sdss-auth-required'));const body=await response.json().catch(()=>({}));throw Error(typeof body.detail==='string'?body.detail:'PDF download failed. Try again.');}if(!response.headers.get('Content-Type')?.includes('application/pdf'))throw Error('The response was not a PDF. Try again.');const url=URL.createObjectURL(await response.blob()),link=document.createElement('a');link.href=url;link.download=`SSDSS-decision-${r.id}-v${r.version}.pdf`;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);}catch(e){setError((e as Error).message);}finally{setBusy('');}}
 return <Frame state={state}>{state.data&&<div className="reports-page">{plan&&!plan.features.includes('pdf')&&<Upgrade message="Advanced PDF reporting requires Professional or Business."/>}<p>Saved decision reports reproduce the version confirmed at that time. Latest saved does not certify that current inputs are unchanged; open the project to review its current state.</p>{error&&<p className="error" role="alert">{error}</p>}<div className="toolbar"><label>Search reports<input value={search} onChange={e=>{setSearch(e.target.value);setPage(1);}}/></label><label>Project<select aria-label="Filter reports by project" value={project} onChange={e=>{setProject(e.target.value);setPage(1);}}><option value="">All projects</option>{state.data.projects.map(p=><option value={p.id} key={p.id}>{p.reference} — {p.name}</option>)}</select></label><label>Decision<select aria-label="Filter reports by decision" value={action} onChange={e=>{setAction(e.target.value);setPage(1);}}><option value="">All decisions</option><option value="approve">Recommended supplier approved</option><option value="alternative">Alternative supplier approved</option><option value="defer">Purchase deferred</option></select></label><label className="inline-check"><input type="checkbox" checked={latest} onChange={e=>{setLatest(e.target.checked);setPage(1);}}/>Latest saved version per project</label></div><p className="reports-scroll-hint">Scroll horizontally to see more report details and actions.</p><Table name="Workspace reports table" headers={['Project','Saved decision','Confirmed by','Actions']}>{rows.slice((page-1)*20,page*20).map(r=><tr key={r.id}><td><strong>{r.project_name}</strong><small className="supplier-note">{r.reference}</small></td><td><div className="reports-outcome"><strong>Version {r.version}</strong><span> · {r.action==='defer'?'Deferred':r.action==='alternative'?'Alternative approved':'Recommended supplier approved'}</span></div><p>{r.selected_supplier??'No supplier awarded'}</p><small>{date(r.created_at)}</small></td><td>{r.actor}</td><td><div className="actions"><button className="primary" onClick={()=>go(`/projects/${r.project_id}/reports/${r.id}`)}>Open Saved Report</button><button className="secondary" disabled={!!busy} onClick={()=>void download(r)}>{busy===r.id?'Preparing PDF…':'Download PDF'}</button><button className="secondary" onClick={()=>go(`/projects/${r.project_id}/decision`)}>Review Project</button></div></td></tr>)}</Table>{!rows.length&&<p>No saved reports match these filters.</p>}<Pager count={rows.length} page={page} setPage={setPage}/></div>}</Frame>;
}
