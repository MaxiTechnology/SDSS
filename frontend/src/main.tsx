import {SupplierDirectory,CriteriaLibrary,EvaluationOverview,ReportLibrary} from './workspace';
import {PageReads,usePagePreload} from './page-reads';
import {AuthBoundary,useAuth,type User} from './auth';
import {Billing,billingTitles,PlanContext,Upgrade,useBilling} from './billing';
import {Accounts} from './accounts';
import {TeamManagement} from './team';
import {AccountMenu,ProfilePage} from './profile';
import {TopNavigation} from './top-navigation';
import {FeedbackForm,FeedbackManagement,GettingStarted,SupportIcon} from './support';
import {confirmHeaderNavigation} from './unsaved-changes';
import { Dashboard, WORKFLOW_STATUSES } from './dashboard';
import { AIWeighting } from './ai';
import { AhpWeighting } from './ahp';
import { DecisionReport } from './report';
import { FinalDecision } from './decision';
import { Sensitivity } from './sensitivity';
import { Rankings } from './rankings';
import { EvaluationMatrix } from './matrix';
import { Eligibility } from './eligibility';
import { ManualWeighting } from './weighting';
import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "./style.css";
import { api } from "./api";
import { Suppliers } from "./suppliers";
import { Criteria } from "./criteria";
type Project = {
  id: string;
  reference: string;
  name: string;
  category: string;
  currency: string;
  estimated_budget: string | null;
  target_date: string | null;
  description: string;
  status: string;
  updated_at: string;
  supplier_count?: number;
  workflow_status?: string;
  workflow_stage?: string;
  resume_path?: string;
  last_activity_at?: string;
  decision_id?: string | null;
};
const empty = {
  name: "",
  category: "",
  currency: "USD",
  estimated_budget: "",
  target_date: "",
  description: "",
};
function Icon({ n, list = false }: { n: number; list?: boolean }) {
  return (
    <span className="icon">
      <img alt="" src={`/assets/${list ? "list-" : ""}imgIcon${n || ""}.svg`} />
    </span>
  );
}
function readSidebarPreference() {
  try {
    return localStorage.getItem("ssdss-sidebar-collapsed") === "true";
  } catch (error) {
    console.warn("Could not read the sidebar preference.", error);
    return false;
  }
}
function App() {
  const preload=usePagePreload();
  const {user,setPhotoVersion}=useAuth();
  const canPrepare=user.role!=="approver",canManage=user.role==="administrator";
  const [route, setRoute] = useState(location.hash.slice(1));
  const [sidebarCollapsed, setSidebarCollapsed] = useState(readSidebarPreference);
  const [accountMenu, setAccountMenu] = useState<"header"|"sidebar"|null>(null);
  const [headerPanel, setHeaderPanel] = useState<"search"|"workspace"|null>(null);
  const [searchNavigation, setSearchNavigation] = useState<{path:string;category:string}|null>(null);
  const [profileError, setProfileError] = useState("");
  const [profileLoading, setProfileLoading] = useState(true);
  const [profileAttempt, setProfileAttempt] = useState(0);
  const billingView=Object.hasOwn(billingTitles,route);
  const billing=useBilling(!!user.workspace_id||billingView,route);
  const plan=billing.data?.subscription;
  const accountView=route==="/accounts";
  const profileView=route==="/profile"||route==="/profile/photo"||route==="/profile/security";
  const workspaceInfo:Record<string,{title:string;subtitle:string}>= {
    '/feedback':{title:'Feedback & Support',subtitle:'Send a question, report a problem or suggest an improvement.'},
    '/help':{title:'Help & Getting Started',subtitle:'Follow a supplier comparison from the first quote to the final decision.'},
    '/feedback-management':{title:'Feedback Management',subtitle:'Review submissions from all workspaces and track their status.'},
    '/team':{title:'Team Management',subtitle:'Invite colleagues and manage access to this workspace.'},
    '/suppliers':{title:'Suppliers',subtitle:'Find and manage supplier entries across purchasing projects.'},
    '/criteria':{title:'Criteria & Weighting',subtitle:'Review project setups and reuse criteria templates with fresh approval.'},
    '/evaluations':{title:'Evaluations',subtitle:'Track evaluation readiness, calculations and next steps across projects.'},
    '/reports':{title:'Reports',subtitle:'Search saved decision versions and download their reports.'},
  };
  const workspaceView=Object.prototype.hasOwnProperty.call(workspaceInfo,route);
  const navPaths=['/dashboard','/','/suppliers','/criteria','/evaluations','/reports','/accounts','/subscription','/revenue','/team','/help','/feedback','/feedback-management'];
  const [items, setItems] = useState<Project[]>([]);
  const [hasList, setHasList] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const listRequest = useRef<Promise<Project[]> | null>(null);
  const loadVersion = useRef(0);
  const projectRequests = useRef(new Map<string,Promise<Project>>());
  const [project, setProject] = useState<Project | null>(null);
  const [form, setForm] = useState({ ...empty });
  const [id, setId] = useState(crypto.randomUUID());
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [statusFilter,setStatusFilter]=useState("All");
  const dashboardView=route==="/dashboard";
  const fresh = route === "/new",
    detail = route.startsWith("/projects/"),
    formView = fresh || detail;
  const supplierView = detail && route.endsWith("/suppliers");
  const criteriaView = detail && route.endsWith("/criteria");
  const aiView = detail && route.endsWith("/weights/ai");
  const ahpView = detail && route.endsWith("/weights/ahp");
  const weightingView = detail && route.endsWith("/weights/manual");
  const eligibilityView = detail && route.endsWith("/eligibility");
  const reportView = detail && route.split("/")[3] === "reports";
  const decisionView = detail && route.endsWith("/decision");
  const sensitivityView = detail && route.endsWith("/sensitivity");
  const rankingsView = detail && route.endsWith("/rankings");
  const matrixView = detail && route.endsWith("/matrix");
  const routeProjectId = detail ? route.split("/")[2] : "";
  const nestedView = supplierView || criteriaView || aiView || ahpView || weightingView || eligibilityView || reportView || decisionView || sensitivityView || rankingsView || matrixView;
  const stage = reportView || decisionView || sensitivityView || rankingsView || matrixView || eligibilityView ? 3 : criteriaView || weightingView || ahpView || aiView ? 2 : supplierView ? 1 : 0;
  const restricted=plan&&((ahpView&&!plan.features.includes('ahp'))||(aiView&&!plan.features.includes('ai'))||(sensitivityView&&!plan.features.includes('sensitivity')));
  const full=fresh&&plan?.projects&&billing.data!.usage.projects>=plan.projects;
  const pageTitle = billingView?billingTitles[route]:formView
    ? detail
      ? reportView ? "Saved Decision Report" : decisionView ? "Final Purchasing Decision" : sensitivityView ? "Sensitivity Analysis" : rankingsView ? "Supplier Rankings" : matrixView ? "Supplier Evaluation Matrix" : eligibilityView ? "Supplier Eligibility Review" : aiView ? "AI Weight Suggestions" : ahpView ? "AHP Weighting" : weightingView ? "Manual Weighting" : criteriaView ? "Evaluation Criteria" : supplierView ? "Add Suppliers" : "Purchasing Project Details"
      : "Create Purchasing Project"
    : profileView ? "My Profile" : workspaceView ? workspaceInfo[route].title : accountView ? "User Accounts" : dashboardView ? "Dashboard" : "Purchasing Projects";
  function go(path: string) {
    setSearchNavigation(null);
    location.hash = path;
  }
  function goFromHeader(path: string,category?:string) {
    if (!confirmHeaderNavigation()) return false;
    go(path);
    if (category) setSearchNavigation({path,category});
    return true;
  }
  function navigationActive(index:number) {
    if (searchNavigation?.path===route) {
      const categories:Record<string,number>={projects:1,suppliers:2,evaluations:4,reports:5};
      return index===(categories[searchNavigation.category]??-1);
    }
    if(billingView)return index===(route==="/revenue"?8:7);
    return index===1?(!workspaceView&&!dashboardView&&!accountView&&!profileView):route===navPaths[index];
  }
  function openAccount(value:"header"|"sidebar"|null) {
    if (value) setHeaderPanel(null);
    setAccountMenu(value);
  }
  function toggleSidebar() {
    const next = !sidebarCollapsed;
    setSidebarCollapsed(next);
    try {
      localStorage.setItem("ssdss-sidebar-collapsed", String(next));
    } catch (error) {
      console.warn("Could not save the sidebar preference.", error);
    }
  }
  useEffect(() => {
    const f = () => setRoute(location.hash.slice(1));
    window.addEventListener("hashchange", f);
    return () => window.removeEventListener("hashchange", f);
  }, []);
  useEffect(() => {
    let active=true;
    setProfileError("");
    setProfileLoading(true);
    void api<User>('/api/profile').then(value=>{if(active)setPhotoVersion(user.id,value.photo_version??null);}).catch(error=>{
      if(active)setProfileError(error instanceof Error?error.message:'Could not load your profile.');
    }).finally(()=>{if(active)setProfileLoading(false);});
    return ()=>{active=false;};
  }, [user.id,profileAttempt]);
  async function load() {
    const version = ++loadVersion.current;
    const keepList = !detail && !accountView && !workspaceView && !profileView && hasList;
    const keepProject = nestedView && project?.id === routeProjectId;
    setLoading(!keepList && !nestedView && !workspaceView && !profileView);
    setRefreshing(keepList);
    setError("");
    if (!keepProject) setProject(null);
    try {
      if (billingView || accountView || workspaceView || profileView) { setNotice(""); return; }
      if (keepProject) return;
      if (detail) {
        let pending = projectRequests.current.get(routeProjectId);
        if (!pending) {
          pending = api<Project>(`/api/projects/${routeProjectId}`);
          projectRequests.current.set(routeProjectId,pending);
          const clear = () => { if (projectRequests.current.get(routeProjectId) === pending) projectRequests.current.delete(routeProjectId); };
          void pending.then(clear,clear);
        }
        const p = await pending;
        if (version !== loadVersion.current) return;
        setProject(p);
        setForm({ ...p, estimated_budget: p.estimated_budget ?? "", target_date: p.target_date ?? "" });
      } else {
        // Share only an in-flight read in this signed-in App instance. Every
        // later navigation still asks the server for current data/permissions.
        let pending = listRequest.current;
        if (!pending) {
          pending = api<Project[]>("/api/projects");
          listRequest.current = pending;
          const clear = () => { if (listRequest.current === pending) listRequest.current = null; };
          void pending.then(clear, clear);
        }
        const next = await pending;
        if (version !== loadVersion.current) return;
        setItems(next);
        setHasList(true);
      }
    } catch (e) {
      if (version !== loadVersion.current) return;
      setError(e instanceof Error ? e.message : "Could not load projects. Please try again.");
    } finally {
      if (version === loadVersion.current) {
        setLoading(false);
        setRefreshing(false);
      }
    }
  }
  useEffect(() => {
    setEditing(false);
    if (fresh) {
      setForm({ ...empty });
      setId(crypto.randomUUID());
      setError("");
      setNotice("");
      setLoading(false);
      setRefreshing(false);
    } else void load();
    return () => { loadVersion.current++; };
  }, [route]);
  function update(key: keyof typeof empty, value: string) {
    setForm((f) => ({ ...f, [key]: value }));
  }
  async function save(e: React.SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const p = await api<Project>(editing && project ? `/api/projects/${project.id}` : "/api/projects", {
        method: editing ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...form,
          id,
          ...(editing && project ? { expected_updated_at: project.updated_at } : {}),
          name: form.name.trim(),
          estimated_budget: form.estimated_budget || null,
          target_date: form.target_date || null,
        }),
      });
      setNotice(editing ? "Project changes saved successfully." : "Project saved successfully.");
      if (editing) {
        setProject(p);
        setForm({ ...p, estimated_budget: p.estimated_budget ?? "", target_date: p.target_date ?? "" });
        setEditing(false);
      }
      go(`/projects/${p.id}`);
    } catch (e) {
      setError(
        e instanceof Error && e.name !== "TimeoutError"
          ? e.message
          : "Saving could not be confirmed. Your entries are kept. Try saving again.",
      );
    } finally {
      setBusy(false);
    }
  }
  const visible = items.filter((p) =>
    `${p.name} ${p.reference} ${p.category}`.toLowerCase().includes(search.toLowerCase()) && (statusFilter==="All"||(p.workflow_status||p.status)===statusFilter),
  );
  const pages = Math.max(1, Math.ceil(visible.length / 6));
  useEffect(()=>{setPage(current=>Math.min(current,pages));},[pages]);
  return (
    <PlanContext.Provider value={plan??null}><div className={`layout${sidebarCollapsed ? " sidebar-collapsed" : ""}`}>
      <aside className="app-sidebar" id="app-sidebar">
        <button type="button" className="brand" aria-label="SSDSS Dashboard" onClick={() => go("/dashboard")}>
          <b aria-hidden="true">SS</b>
          <span className="brand-label">
            SSDSS<small>SUPPLIER SELECTION</small>
          </span>
        </button>
        <p className="suite">PROCUREMENT SUITE</p>
        <nav className="main-navigation" aria-label="Main navigation">
          {[0,1,2,3,4,5,7,...(billing.data?.can_manage_team?[9]:[]),10,11,...(canManage?[8,12]:[]),6].map(i => {
            const v=["Dashboard","Purchasing Projects","Suppliers","Criteria & Weighting",
              "Evaluations","Reports","User Accounts","Plans & Billing","Revenue & Subscriptions","Team Management",
              "Help & Getting Started","Feedback & Support","Feedback Management"][i];
            return (
            <button
              aria-current={navigationActive(i)?"page":undefined}
              key={v}
              onPointerEnter={()=>{if(i>=2&&i<=6&&(i!==6||canManage))preload(i===6?'/api/auth/users':`/api/workspace/${['suppliers','templates','evaluations','reports'][i-2]}`);}}
              onFocus={()=>{if(i>=2&&i<=6&&(i!==6||canManage))preload(i===6?'/api/auth/users':`/api/workspace/${['suppliers','templates','evaluations','reports'][i-2]}`);}}
              disabled={i===6&&!canManage}
              aria-label={v}
              aria-describedby={sidebarCollapsed ? `nav-tooltip-${i}` : undefined}
              title={i===6&&!canManage?"Administrator access only":undefined}
              className={navigationActive(i)?"active":""}
              onClick={() => route==='/feedback'?goFromHeader(navPaths[i]):go(navPaths[i])}
            >
              {i>=10?<SupportIcon index={i}/>:i<7?<Icon n={14+i}/>:<span className="icon" aria-hidden="true"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">{i===9?<><circle cx="9" cy="8" r="3.5"/><path d="M2 21v-2a7 6 0 0 1 14 0v2M16 5a3.5 3.5 0 0 1 0 6.5M18 14a6 6 0 0 1 4 5v2"/></>:i===7?<><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20M6 15h5"/></>:<path d="M3 3v18h18M8 17v-6m5 6V5m5 12V8"/>}</svg></span>}
              <span className="nav-label">{v}</span>
              <span className="nav-tooltip" role="tooltip" id={`nav-tooltip-${i}`}>{i===6&&!canManage ? `${v} — Administrator access only` : v}</span>
            </button>
          )})}
        </nav>
        <AccountMenu location="sidebar" open={accountMenu} setOpen={openAccount} go={go} collapsed={sidebarCollapsed}/>
      </aside>
      <div className="workspace">
        <header>
          <button type="button" className="sidebar-toggle" aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"} aria-expanded={!sidebarCollapsed} aria-controls="app-sidebar" onClick={toggleSidebar}>
            <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <rect x="3" y="4" width="18" height="16" rx="2" /><path d="M9 4v16" /><path d={sidebarCollapsed ? "m13 9 3 3-3 3" : "m16 9-3 3 3 3"} />
            </svg>
          </button>
          <TopNavigation panel={headerPanel} setPanel={setHeaderPanel} closeAccounts={()=>setAccountMenu(null)} go={goFromHeader}/>
          <AccountMenu location="header" open={accountMenu} setOpen={openAccount} go={go} collapsed={false}/>
        </header>
        <main className={formView ? "form-page" : "list-page"}>
          <nav className="breadcrumbs" aria-label="Breadcrumb">
            <ol>
              <li>{dashboardView ? <span aria-current="page">Dashboard</span> : <button type="button" onClick={() => go("/dashboard")}>Dashboard</button>}</li>
              {!dashboardView && <>
                <li aria-hidden="true">/</li>
                <li>{formView ? <button type="button" className="breadcrumb" onClick={() => go("/")}>Purchasing Projects</button> : <span aria-current="page">{pageTitle}</span>}</li>
                {formView && <>
                  {detail && nestedView && <><li aria-hidden="true">/</li><li><button type="button" onClick={() => go(`/projects/${routeProjectId}`)}>{(project?.id === routeProjectId && project.reference) || "Project Details"}</button></li></>}
                  <li aria-hidden="true">/</li><li><span aria-current="page">{detail && !nestedView && project?.id === routeProjectId ? project.reference : pageTitle}</span></li>
                </>}
              </>}
            </ol>
          </nav>
          {formView ? (
            <>
              <h1>{pageTitle}</h1>
              <p className="subtitle">
                {detail
                  ? reportView ? "Review or download the report for a saved decision version." : decisionView ? "Record the human purchasing decision and its reasons." : sensitivityView ? "Compare rankings under different criterion weights." : rankingsView ? "Review calculated supplier scores." : matrixView ? "Enter supplier values for comparison." : eligibilityView ? "Review mandatory supplier requirements." : aiView ? "Request, review and approve advisory criterion weights." : ahpView ? "Compare criteria in pairs and review consistency." : weightingView ? "Assign and approve criterion importance." : criteriaView ? "Configure scoring criteria and mandatory requirements." : supplierView ? "Add the suppliers you want to compare for this project." : "Review your project details or continue to supplier setup."
                  : "Set up the basic details for your purchasing project to get started."}
              </p>
              <div className="stepper">
                {[
                  "Project Details",
                  "Add Suppliers",
                  "Criteria & Weights",
                  "Evaluate & Decide",
                ].map((v, i) => (
                  <div className={i === stage ? "current" : ""} key={v}>
                    <b>{i + 1}</b>
                    <span>
                      {i + 1}. {v}
                      <small>{i === stage ? "Active" : i < stage ? "Previous step" : "Upcoming"}</small>
                    </span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="list-heading">
              <div>
                <h1>{pageTitle}</h1>
                <p className="subtitle">
                  {billingView?(route==='/revenue'?'Monitor customer activity and simulated subscription revenue.':'Review workspace access, usage and billing.') :profileView?"Manage your personal account information.":workspaceView?workspaceInfo[route].subtitle:accountView?"Manage accounts and permissions for the shared workspace.":dashboardView?"Track saved projects, current approvals and work needing review.":"Manage multi-criteria supplier evaluation projects and decision workflows."}
                </p>
              </div>
              {!billingView&&!profileView&&!accountView&&!workspaceView&&<button className="primary" disabled={!canPrepare} onClick={() => go("/new")}>
                <Icon n={0} list />
                Create Project
              </button>}
            </div>
          )}
          {!canPrepare&&detail&&<nav className="review-links" aria-label="Review project"><p className="info">Review the shared project. Preparation controls are read-only for Approvers.</p>{[["","Project"],["/suppliers","Suppliers"],["/criteria","Criteria"],["/weights/manual","Weights"],["/eligibility","Eligibility"],["/matrix","Matrix"],["/rankings","Rankings"],["/sensitivity","Scenarios"],["/decision","Final Decision"]].map(([path,label])=><button key={path} className="secondary" onClick={()=>go(`/projects/${route.split("/")[2]}${path}`)}>{label}</button>)}</nav>}
          {refreshing && <p className="info" role="status">Refreshing saved projects…</p>}
          {notice && (
            <div className="success" role="status">
              {notice}
            </div>
          )}
          {error && (
            <div className="error" role="alert">
              {error}
              {!fresh && !editing && <button onClick={() => void load()}>Try again</button>}
            </div>
          )}
          {profileError&&<div role="alert" className="error">Profile information could not be loaded: {profileError}<button onClick={()=>setProfileAttempt(value=>value+1)}>Try again</button></div>}
          {route==='/feedback'?<FeedbackForm/>:route==='/help'?<GettingStarted/>:
          route==='/feedback-management'?(canManage?<FeedbackManagement/>:<p className="error" role="alert">System administrator access required.</p>):
          route==='/team'?<TeamManagement billing={billing}/>:billingView?<Billing key={route} route={route} state={billing}/>:
          restricted?<Upgrade message={pageTitle+' is available with Professional and Business.'}/>:
          full?<Upgrade message={'Your '+plan!.name+' project allowance is full. Existing projects remain available.'}/>:
          profileView ? profileLoading?<p role="status">Loading profile…</p>:profileError?null:<ProfilePage target={route.split('/')[2]||''}/> : workspaceView ? (route==='/suppliers'?<SupplierDirectory/>:route==='/criteria'?<CriteriaLibrary/>:route==='/evaluations'?<EvaluationOverview/>:<ReportLibrary/>) : accountView ? <Accounts/> : (loading && !nestedView) || (!formView && !hasList && !error) ? (
            <p role="status">Loading projects…</p>
          ) : error && !formView ? (<p role="status">Saved project data could not be refreshed. Use Try again above.</p>) : dashboardView ? (
            <Dashboard onRefresh={()=>void load()} projects={items} onFilter={status=>{setStatusFilter(status);setSearch("");setPage(1);go("/");}} onOpen={p=>{setNotice("");go(p.resume_path||`/projects/${p.id}`);}} onReport={p=>go(`/projects/${p.id}/reports/${p.decision_id}`)} />
          ) : reportView ? (
            <DecisionReport key={route} projectId={routeProjectId} decisionId={route.split("/")[4]} />
          ) : decisionView ? (
            <FinalDecision key={routeProjectId} projectId={routeProjectId} />
          ) : sensitivityView ? (
            <fieldset className="role-view" disabled={!canPrepare}>{!canPrepare&&<p className="info">Read-only review. A Procurement Officer or Administrator prepares these inputs.</p>}<Sensitivity key={routeProjectId} projectId={routeProjectId} /></fieldset>
          ) : rankingsView ? (
            <Rankings key={routeProjectId} projectId={routeProjectId}
              allowExplanation={!user.demo||(billing.data?.ai_mode==='cloudflare'&&(!plan||plan.features.includes('ai')))} />
          ) : matrixView ? (
            <fieldset className="role-view" disabled={!canPrepare}>{!canPrepare&&<p className="info">Read-only review. A Procurement Officer or Administrator prepares these inputs.</p>}<EvaluationMatrix key={routeProjectId} projectId={routeProjectId} /></fieldset>
          ) : eligibilityView ? (
            <Eligibility key={routeProjectId} projectId={routeProjectId} readOnly={!canPrepare} />
          ) : aiView ? (
              <fieldset className="role-view" disabled={!canPrepare}>{!canPrepare&&<p className="info">Read-only review. A Procurement Officer or Administrator prepares these inputs.</p>}<AIWeighting key={routeProjectId} projectId={routeProjectId} /></fieldset>
            ) : ahpView ? (
              <fieldset className="role-view" disabled={!canPrepare}>{!canPrepare&&<p className="info">Read-only review. A Procurement Officer or Administrator prepares these inputs.</p>}<AhpWeighting key={routeProjectId} projectId={routeProjectId} /></fieldset>
            ) : weightingView ? (
            <fieldset className="role-view" disabled={!canPrepare}>{!canPrepare&&<p className="info">Read-only review. A Procurement Officer or Administrator prepares these inputs.</p>}<ManualWeighting key={routeProjectId} projectId={routeProjectId} /></fieldset>
          ) : criteriaView ? (
            <fieldset className="role-view" disabled={!canPrepare}>{!canPrepare&&<p className="info">Read-only review. A Procurement Officer or Administrator prepares these inputs.</p>}<Criteria key={routeProjectId} projectId={routeProjectId} /></fieldset>
          ) : supplierView ? (
            <fieldset className="role-view" disabled={!canPrepare}>{!canPrepare&&<p className="info">Read-only review. A Procurement Officer or Administrator prepares these inputs.</p>}<Suppliers key={routeProjectId} projectId={routeProjectId} reference={project?.id === routeProjectId ? project.reference : ""} /></fieldset>
          ) : formView ? (
            (!detail || project) && (
              <form className="project-form" onSubmit={save}>
                <div className="card-heading">
                  <h2>
                    <Icon n={1} />
                    Project Details
                  </h2>
                  <small>* Required fields</small>
                </div>
                <fieldset disabled={!canPrepare || (detail && !editing) || busy}>
                  <div className="fields">
                    <label className="wide">
                      Project Name <em>*</em>
                      <input
                        required
                        maxLength={200}
                        placeholder="Enter project name"
                        value={form.name}
                        onChange={(e) => update("name", e.target.value)}
                      />
                    </label>
                    <label>
                      Purchasing Category <small>(Optional)</small>
                      <select
                        value={form.category}
                        onChange={(e) => update("category", e.target.value)}
                      >
                        <option value="">Select a category</option>
                        {[
                          "IT & Hardware",
                          "Cloud Services",
                          "Manufacturing & Raw Materials",
                          "Energy Storage",
                          "Logistics & Supply Chain",
                          "Security & Compliance",
                          "Other",
                        ].map((v) => (
                          <option key={v}>{v}</option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Currency <em>*</em>
                      <select
                        value={form.currency}
                        onChange={(e) => update("currency", e.target.value)}
                      >
                        {["USD", "EUR", "GBP", "RUB", "GHS"].map((v) => (
                          <option key={v}>{v}</option>
                        ))}
                      </select>
                    </label>
                    <div>
                      <label>
                        Estimated Budget <small>(Optional)</small>
                        <input
                          type="number"
                          min="0"
                          step="0.01"
                          max="99999999999999.99"
                          placeholder="0.00"
                          aria-describedby="estimated-budget-help"
                          value={form.estimated_budget}
                          onChange={(e) =>
                            update("estimated_budget", e.target.value)
                          }
                        />
                      </label>
                      <p id="estimated-budget-help" className="estimated-budget-help">
                        Budget in {form.currency} is for planning and does not exclude suppliers.
                        Set a mandatory maximum price later under Mandatory Requirements.
                      </p>
                    </div>
                    <label>
                      Target Completion Date <small>(Optional)</small>
                      <input
                        type="date"
                        value={form.target_date}
                        onChange={(e) => update("target_date", e.target.value)}
                      />
                    </label>
                    <label className="wide">
                      Project Description <small>(Optional)</small>
                      <textarea
                        maxLength={5000}
                        placeholder="Describe the purchasing project and what you want to compare."
                        value={form.description}
                        onChange={(e) => update("description", e.target.value)}
                      />
                    </label>
                  </div>
                </fieldset>
                {editing && project && form.currency !== project.currency && (
                  <p className="info" role="status">Currency changed. The budget number has not been converted. Please review the budget before saving.</p>
                )}
                <div className="info">
                  <Icon n={6} />
                  <div>
                    <strong>
                      {detail
                        ? `Saved as ${project?.reference} • Draft`
                        : "Save your project details"}
                    </strong>
                    <small>
                      {detail
                        ? "These details are stored in your cloud database."
                        : "After saving, you can add suppliers to this project."}
                    </small>
                  </div>
                </div>
                <footer>
                  <button
                    type="button"
                    className="secondary"
                    disabled={busy}
                    onClick={() => {
                      if (editing && project) {
                        setForm({ ...project, estimated_budget: project.estimated_budget ?? "", target_date: project.target_date ?? "" });
                        setEditing(false); setError(""); setNotice("");
                      } else go("/");
                    }}
                  >
                    {editing ? "Cancel Editing" : detail ? "← Back to Projects" : "Cancel"}
                  </button>
                  {canPrepare && detail && !editing && <div className="actions"><button type="button" className="secondary" onClick={() => { setEditing(true); setNotice(""); }}>Edit Project</button><button type="button" className="primary" onClick={() => {setNotice(""); go(`/projects/${project?.id}/suppliers`);}}>Continue to Add Suppliers →</button></div>}
                  {canPrepare && (!detail || editing) && (
                    <button className="primary" disabled={busy}>
                      {busy ? "Saving…" : editing ? "Save Changes" : "Create Project"}
                      <Icon n={9} />
                    </button>
                  )}
                </footer>
              </form>
            )
          ) : (
            <>
              <div className="toolbar">
                <label className="search">
                  <Icon n={1} list />
                  <input
                    aria-label="Search projects"
                    placeholder="Search by project name or reference…"
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value);
                      setPage(1);
                    }}
                  />
                </label>
                <label className="project-status-filter">Status<select aria-label="Filter projects by status" value={statusFilter} onChange={e=>{setStatusFilter(e.target.value);setPage(1);}}><option value="All">All ({items.length})</option>{WORKFLOW_STATUSES.map(status=><option key={status} value={status}>{status} ({items.filter(p=>(p.workflow_status||p.status)===status).length})</option>)}</select></label><button className="secondary" onClick={()=>{setSearch("");setStatusFilter("All");setPage(1);}}>Clear filters</button><button className="secondary" onClick={()=>void load()}>Refresh projects</button>
              </div>
              <section className="table-card">
                <div className="table-scroll projects-list-table" role="region" aria-label="Purchasing projects table" tabIndex={0}>
                  <table>
                    <thead>
                      <tr>
                        {[
                          "Project Name & Reference",
                          "Category",
                          "Suppliers",
                          "Status",
                          "Last Updated",
                          "Actions",
                        ].map((v) => (
                          <th key={v}>{v}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {visible
                        .slice(
                          (Math.min(page, pages) - 1) * 6,
                          Math.min(page, pages) * 6,
                        )
                        .map((p) => (
                          <tr key={p.id}>
                            <td>
                              <div className="project-name">
                                <span className="project-icon">
                                  <Icon n={3} list />
                                </span>
                                <div>
                                  <strong>{p.name}</strong>
                                  <small>{p.reference}</small>
                                </div>
                              </div>
                            </td>
                            <td>{p.category || "Not specified"}</td>
                            <td>{p.supplier_count ?? 0} Added</td>
                            <td>
                              <span className="chip" data-status={p.workflow_status||p.status}>{p.workflow_status||p.status}</span><small className="supplier-note">{p.workflow_stage}</small>
                            </td>
                            <td>
                              {new Date(p.last_activity_at||p.updated_at).toLocaleDateString(
                                undefined,
                                {
                                  month: "short",
                                  day: "numeric",
                                  year: "numeric",
                                },
                              )}
                            </td>
                            <td>
                              <div className="actions"><button
                                className="open-project"
                                onClick={() => {
                                  setNotice("");
                                  go(`/projects/${p.id}`);
                                }}
                              >
                                Open Project
                                <Icon n={5} list />
                              </button>{p.resume_path&&<button className="secondary" onClick={()=>go(p.resume_path!)}>Continue Workflow</button>}</div>
                            </td>
                          </tr>
                        ))}
                    </tbody>
                  </table>
                </div>
                {!visible.length && (
                  <div className="empty">
                    <h2>
                      {items.length
                        ? "No matching projects"
                        : "No purchasing projects yet"}
                    </h2>
                    <p>
                      {items.length
                        ? "Try another project name, reference, category or status filter."
                        : "Create your first purchasing project to get started."}
                    </p>
                    {!items.length && (
                      <button className="primary" disabled={!canPrepare} onClick={() => go("/new")}>
                        Create Project
                      </button>
                    )}
                  </div>
                )}
                <div className="pagination">
                  <span>
                    {visible.length} project{visible.length === 1 ? "" : "s"}
                  </span>
                  <div>
                    <button
                      disabled={page <= 1}
                      onClick={() => setPage(page - 1)}
                    >
                      Previous
                    </button>
                    <span>
                      {Math.min(page, pages)} / {pages}
                    </span>
                    <button
                      disabled={page >= pages}
                      onClick={() => setPage(page + 1)}
                    >
                      Next
                    </button>
                  </div>
                </div>
              </section>
            </>
          )}
        </main>
      </div>
    </div></PlanContext.Provider>
  );
}
createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <AuthBoundary><PageReads><App /></PageReads></AuthBoundary>
  </React.StrictMode>,
);
