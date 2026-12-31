import {useEffect,useLayoutEffect,useRef,useState} from 'react';
import {api} from './api';
import {roleName,useAuth} from './auth';
import {SupportIcon} from './support';

export const utilityTitles = {
 '/help': 'Help & Getting Started',
 '/feedback': 'Feedback & Support',
};
type UtilityPath = keyof typeof utilityTitles;

function HeaderUtilities({route,go}:{route:string;go:(path:string)=>boolean}){
 const [tip,setTip]=useState<UtilityPath|null>(null);
 useEffect(()=>{
  if(!tip)return;
  function dismiss(event:KeyboardEvent){if(event.key==='Escape')setTip(null);}
  document.addEventListener('keydown',dismiss);
  return ()=>document.removeEventListener('keydown',dismiss);
 },[tip]);

 return <div className="header-utilities">
  {(['/help','/feedback'] as const).map(path=>{
   const label=utilityTitles[path];
   return <div key={path} className="header-utility"
    onPointerEnter={event=>{if(event.pointerType!=='touch')setTip(path);}}
    onPointerLeave={event=>{if(!event.currentTarget.querySelector(':focus-visible'))setTip(null);}}>
    <button type="button" aria-label={label} aria-current={route===path?'page':undefined}
     onFocus={()=>setTip(path)} onBlur={()=>setTip(null)}
     onClick={()=>{setTip(null);if(route!==path)go(path);}}>
     <SupportIcon index={path==='/help'?10:11}/>
    </button>
    {tip===path&&<span role="tooltip" className="utility-tooltip">{label}</span>}
   </div>;
  })}
 </div>;
}

type Category='projects'|'suppliers'|'evaluations'|'reports';
type Result={name:string;reference:string;project_name?:string;project_id:string;record_id:string};
type Results=Record<Category,Result[]>;
type Panel='search'|'workspace'|null;
const categories: {key:Category;label:string}[]=[
 {key:'projects',label:'Purchasing Projects'},
 {key:'suppliers',label:'Suppliers'},
 {key:'evaluations',label:'Evaluations'},
 {key:'reports',label:'Reports'},
];

export function TopNavigation({route,panel,setPanel,closeAccounts,go}:{route:string;panel:Panel;setPanel:(value:Panel)=>void;closeAccounts:()=>void;go:(path:string,category?:Category)=>boolean}){
 const {user}=useAuth();
 const [query,setQuery]=useState(''),[results,setResults]=useState<Results|null>(null);
 const [loading,setLoading]=useState(false),[error,setError]=useState(false),[attempt,setAttempt]=useState(0),[highlight,setHighlight]=useState(-1);
 const [mobileSearch,setMobileSearch]=useState(false);
 const [workspacePosition,setWorkspacePosition]=useState<{left:number;top:number}|null>(null);
 const search=useRef<HTMLDivElement>(null),input=useRef<HTMLInputElement>(null),mobileButton=useRef<HTMLButtonElement>(null);
 const workspace=useRef<HTMLDivElement>(null),workspaceButton=useRef<HTMLButtonElement>(null),workspaceMenu=useRef<HTMLDivElement>(null),sequence=useRef(0);
 const term=query.trim();
 const matches=categories.flatMap(category=>(results?.[category.key]??[]).map(result=>({category:category.key,result})));
 useEffect(()=>{
  const request=++sequence.current;
  setResults(null);setError(false);setHighlight(-1);
  if(term.length<2){setLoading(false);return;}
  setLoading(true);
  const controller=new AbortController();
  const timer=window.setTimeout(()=>{
   void api<Results>(`/api/search?q=${encodeURIComponent(term)}`,{signal:controller.signal})
    .then(data=>{if(sequence.current===request)setResults(data);})
    .catch(reason=>{if(sequence.current===request&&!(reason instanceof Error&&reason.name==='AbortError'))setError(true);})
    .finally(()=>{if(sequence.current===request)setLoading(false);});
  },300);
  return ()=>{window.clearTimeout(timer);controller.abort();};
 },[query,attempt]);
 useLayoutEffect(()=>{
  if(panel!=='workspace'){setWorkspacePosition(null);return;}
  function place(){
   const anchor=workspaceButton.current?.getBoundingClientRect(),menu=workspaceMenu.current;
   if(!anchor||!menu)return;
   setWorkspacePosition({
    left:Math.max(8,Math.min(anchor.right-menu.offsetWidth,window.innerWidth-menu.offsetWidth-8)),
    top:Math.max(8,Math.min(anchor.bottom+8,window.innerHeight-menu.offsetHeight-8)),
   });
  }
  place();window.addEventListener('resize',place);window.addEventListener('scroll',place,true);
  return ()=>{window.removeEventListener('resize',place);window.removeEventListener('scroll',place,true);};
 },[panel]);
 useLayoutEffect(()=>{
  if(panel==='workspace'&&workspacePosition)workspaceMenu.current?.querySelector<HTMLButtonElement>('[role="menuitem"]')?.focus();
 },[panel,!!workspacePosition]);
 useEffect(()=>{
  if(!panel)return;
  function outside(event:PointerEvent){
   const root=panel==='search'?search.current:workspace.current;
   if(!root?.contains(event.target as Node))setPanel(null);
  }
  function escape(event:KeyboardEvent){
   if(event.key!=='Escape')return;
   event.preventDefault();setPanel(null);
   if(panel==='search')input.current?.focus();else workspaceButton.current?.focus();
  }
  document.addEventListener('pointerdown',outside);document.addEventListener('keydown',escape);
  return ()=>{document.removeEventListener('pointerdown',outside);document.removeEventListener('keydown',escape);};
 },[panel,setPanel]);
 function openSearch(){closeAccounts();setPanel('search');}
 function change(value:string){sequence.current++;setQuery(value);setResults(null);setError(false);setHighlight(-1);openSearch();}
 function select(category:Category,result:Result){
  const base=`/projects/${result.project_id}`;
  const path=category==='suppliers'?`${base}/suppliers`:category==='evaluations'?`${base}/rankings`:category==='reports'?`${base}/reports/${result.record_id}`:base;
  if(go(path,category)){sequence.current++;setQuery('');setResults(null);setPanel(null);setMobileSearch(false);}
 }
 function searchKeys(event:React.KeyboardEvent){
  if(event.key==='ArrowDown'||event.key==='ArrowUp'){
   if(!matches.length)return;
   event.preventDefault();openSearch();
   setHighlight(current=>event.key==='ArrowDown'?(current+1)%matches.length:(current<=0?matches.length-1:current-1));
  }else if(event.key==='Enter'&&highlight>=0&&matches[highlight]){
   event.preventDefault();select(matches[highlight].category,matches[highlight].result);
  }
 }
 function workspaceKeys(event:React.KeyboardEvent<HTMLDivElement>){
  if(!['ArrowDown','ArrowUp','Home','End'].includes(event.key))return;
  event.preventDefault();
  const buttons=Array.from(workspace.current?.querySelectorAll<HTMLButtonElement>('[role="menuitem"]')??[]);
  const current=buttons.findIndex(button=>button===document.activeElement);
  const next=event.key==='Home'?0:event.key==='End'?buttons.length-1:event.key==='ArrowDown'?(current+1)%buttons.length:(current<=0?buttons.length-1:current-1);
  buttons[next]?.focus();
 }
 function shortcut(path:string){if(go(path)){setPanel(null);workspaceButton.current?.focus();}}
 return <>
  <div ref={search} className={`top-search${mobileSearch?' mobile-search-open':''}`}
   onBlur={event=>{
    if(event.relatedTarget&&!event.currentTarget.contains(event.relatedTarget)){
     setMobileSearch(false);
     if(panel==='search')setPanel(null);
    }
   }}>
   <button ref={mobileButton} type="button" className="mobile-search-trigger" aria-label="Open search" onClick={()=>{setMobileSearch(true);openSearch();setTimeout(()=>input.current?.focus(),0);}}>⌕</button>
   <div className="global-search">
    <span aria-hidden="true" className="search-symbol">⌕</span>
    <input ref={input} aria-label="Search SSDSS" placeholder="Search SSDSS..." maxLength={100} value={query} role="combobox" aria-expanded={panel==='search'&&term.length>=2} aria-controls="global-search-results" aria-activedescendant={panel==='search'&&highlight>=0?`search-result-${highlight}`:undefined} autoComplete="off" onFocus={openSearch} onChange={event=>change(event.target.value)} onKeyDown={searchKeys}/>
    {query&&<button type="button" className="search-clear" aria-label="Clear search" onClick={()=>{change('');input.current?.focus();}}>×</button>}
    <button type="button" className="mobile-search-close" aria-label="Close search" onClick={()=>{setMobileSearch(false);setPanel(null);mobileButton.current?.focus();}}>×</button>
   </div>
   {panel==='search'&&term.length>=2&&<div id="global-search-results" className="search-results" role="listbox" aria-label="Search results" onKeyDown={searchKeys}>
    {loading&&<p role="status">Searching...</p>}
    {error&&<p role="alert">Search could not be completed. Please try again. <button type="button" onClick={()=>setAttempt(value=>value+1)}>Retry</button></p>}
    {!loading&&!error&&results&&!matches.length&&<p role="status">No matching records found.</p>}
    {!loading&&!error&&results&&categories.map(category=>results[category.key].length>0&&<section key={category.key} role="group" aria-label={category.label}>
     <h2>{category.label}</h2>
     {results[category.key].map(result=>{
      const index=matches.findIndex(item=>item.category===category.key&&item.result.record_id===result.record_id);
      return <button id={`search-result-${index}`} key={result.record_id} type="button" role="option" aria-selected={index===highlight} className={index===highlight?'highlighted':''} onMouseEnter={()=>setHighlight(index)} onFocus={()=>setHighlight(index)} onClick={()=>select(category.key,result)}><span aria-hidden="true">↗</span><span><strong>{result.name}</strong><small>{category.label} · {result.project_name?`${result.project_name} · `:''}{result.reference}</small></span></button>;
     })}
    </section>)}
   </div>}
  </div>
  <div ref={workspace} className="workspace-control"
   onBlur={event=>{if(panel==='workspace'&&!event.currentTarget.contains(event.relatedTarget))setPanel(null);}}>
   <button ref={workspaceButton} type="button" className="workspace-trigger" aria-label="Shared Workspace" aria-haspopup="menu" aria-expanded={panel==='workspace'} onClick={()=>{closeAccounts();setPanel(panel==='workspace'?null:'workspace');}}><span><span className="workspace-prefix">Shared </span>Workspace</span> <span aria-hidden="true">⌄</span></button>
   {panel==='workspace'&&<div ref={workspaceMenu} className="workspace-menu account-menu" role="menu" aria-label="Shared Workspace options" onKeyDown={workspaceKeys} style={{left:workspacePosition?.left??0,top:workspacePosition?.top??0,visibility:workspacePosition?'visible':'hidden'}}>
    <div className="account-menu-identity"><b className="workspace-logo" aria-hidden="true">SS</b><span><strong>SSDSS</strong><small>Shared Workspace</small><small>{user.display_name} · {roleName(user.role)}</small></span></div>
    <button type="button" role="menuitem" onClick={()=>shortcut('/dashboard')}>Dashboard</button>
    <button type="button" role="menuitem" onClick={()=>shortcut('/')}>Purchasing Projects</button>
    {user.role==='administrator'&&<button type="button" role="menuitem" onClick={()=>shortcut('/accounts')}>User Accounts</button>}
   </div>}
  </div>
  <HeaderUtilities route={route} go={go}/>
 </>;
}
