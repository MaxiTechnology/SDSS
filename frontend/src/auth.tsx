import {createContext,useContext,useEffect,useLayoutEffect,useRef,useState,type ReactNode} from 'react';
import {api,ApiError,setCsrfToken} from './api';
export type User={id:string;owner?:boolean;demo?:boolean;registration?:boolean;workspace_id?:string;username:string;display_name:string;role:'administrator'|'officer'|'approver';active:boolean;must_change:boolean;updated_at:string;photo_version?:string|null};
type Session={user:User|null;csrf_token:string|null;setup_required:boolean;registration?:boolean};
type Access={user:User;refresh:()=>Promise<void>;signOut:()=>Promise<void>;changePassword:()=>void;updateUser:(user:User)=>void;setPhotoVersion:(userId:string,version:string|null)=>void};
const Context=createContext<Access|null>(null);
export function useAuth(){const value=useContext(Context);if(!value)throw Error('Sign-in context unavailable');return value;}
export const roleName=(role:User['role'])=>({administrator:'Administrator',officer:'Procurement Officer',approver:'Approver'}[role]);

function PasswordForm({onSuccess,onCancel,required}:{onSuccess:(s:Session)=>void;onCancel:()=>void;required:boolean}){
 const [current,setCurrent]=useState(''),[next,setNext]=useState(''),[confirm,setConfirm]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('');
 useLayoutEffect(()=>{window.scrollTo({top:0,behavior:'instant'});},[]);
 async function save(e:React.SubmitEvent<HTMLFormElement>){e.preventDefault();if(next!==confirm){setError('The new passwords do not match.');return;}setBusy(true);setError('');try{const data=await api<Session>('/api/auth/change-password',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({current_password:current,new_password:next})});setCurrent('');setNext('');setConfirm('');onSuccess(data);}catch(e){setError((e as Error).message);}finally{setBusy(false);}}
 return <main className="auth-page"><form className="project-form" onSubmit={save}><h1>Change password</h1><p>{required?'Replace your initial password before continuing.':'Changing your password ends your other signed-in sessions.'}</p>{error&&<p role="alert" className="error">{error}</p>}<fieldset disabled={busy}><label>Current password<input type="password" autoComplete="current-password" required maxLength={128} value={current} onChange={e=>setCurrent(e.target.value)}/></label><label>New password<input type="password" autoComplete="new-password" required minLength={15} maxLength={128} value={next} onChange={e=>setNext(e.target.value)}/></label><p>Use 15–128 characters. Spaces are allowed.</p><label>Confirm new password<input type="password" autoComplete="new-password" required minLength={15} maxLength={128} value={confirm} onChange={e=>setConfirm(e.target.value)}/></label><div className="actions"><button className="primary">{busy?'Saving…':'Change Password'}</button><button type="button" className="secondary" onClick={onCancel}>{required?'Sign out':'Cancel'}</button></div></fieldset></form></main>;
}

export function AuthBoundary({children}:{children:ReactNode}){
 const [register,setRegister]=useState(false),[displayName,setDisplayName]=useState('');
 const [session,setSession]=useState<Session|null>(null),[loading,setLoading]=useState(true),[error,setError]=useState(''),[username,setUsername]=useState(''),[password,setPassword]=useState(''),[busy,setBusy]=useState(false),[changing,setChanging]=useState(false),[showPassword,setShowPassword]=useState(false);const sequence=useRef(0),signInInProgress=useRef(false);
 function apply(data:Session){setRegister(false);setDisplayName('');setCsrfToken(data.csrf_token);setSession(data);setChanging(false);setError('');}
 function invalidate(){sequence.current++;setCsrfToken(null);setSession({user:null,csrf_token:null,setup_required:false});setChanging(false);setError('Your session ended. Sign in to continue.');}
 async function refresh(){const request=++sequence.current;setLoading(true);setError('');try{const data=await api<Session>('/api/auth/session');if(request===sequence.current)apply(data);}catch(e){if(request===sequence.current){setCsrfToken(null);setSession(null);setError((e as Error).message);}}finally{if(request===sequence.current)setLoading(false);}}
 useEffect(()=>{void refresh();window.addEventListener('sdss-auth-required',invalidate);return()=>{sequence.current++;window.removeEventListener('sdss-auth-required',invalidate);};},[]);
 async function signIn(e:React.SubmitEvent<HTMLFormElement>){e.preventDefault();if(signInInProgress.current)return;if(!username.trim()){setError('Enter your username.');return;}if(!password){setError('Enter your password.');return;}signInInProgress.current=true;sequence.current++;setBusy(true);setError('');try{const data=await api<Session>(register?'/api/auth/register':'/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username,password,...(register?{display_name:displayName}:{})})});setPassword('');setShowPassword(false);apply(data);}catch(e){setError((e as Error).message);if(e instanceof ApiError&&e.status===401){setPassword('');setShowPassword(false);}}finally{signInInProgress.current=false;setBusy(false);}}
 async function signOut(){setError('');try{await api('/api/auth/logout',{method:'POST'});sequence.current++;setCsrfToken(null);setSession({user:null,csrf_token:null,setup_required:false,registration:session?.user?.registration??session?.user?.demo});setChanging(false);}catch(e){setError((e as Error).message);}}
 if(loading)return <main className="auth-page"><p role="status">Checking sign-in…</p></main>;
 if(session?.user){const access={user:session.user,refresh,signOut,changePassword:()=>setChanging(true),updateUser:(user:User)=>setSession(current=>current?.user?.id===user.id?{...current,user:{...current.user,...user}}:current),setPhotoVersion:(userId:string,version:string|null)=>setSession(current=>current?.user?.id===userId?{...current,user:{...current.user,photo_version:version}}:current)};return <Context.Provider value={access}>{error&&<p role="alert" className="error">{error}</p>}{session.user.must_change||changing?<PasswordForm required={session.user.must_change} onSuccess={apply} onCancel={()=>session.user?.must_change?void signOut():setChanging(false)}/>:children}</Context.Provider>;}
 const usernameError=error==='Enter your username.',passwordError=error==='Enter your password.';
 return <main className="auth-page sign-in-page">
  <section className="sign-in-panel" aria-label="Sign in">
   <div className="sign-in-content">
    <div className="sign-in-brand"><b aria-hidden="true">SS</b><span><strong>SSDSS</strong><small>SUPPLIER SELECTION</small></span></div>
    <h1>{register?'Create Free workspace':'Sign in'}</h1>
    <p className="sign-in-instruction">{register?'Local demo only. Use fictional details and a unique password of 15–128 characters.':'Enter your credentials to access your workspace.'}</p>
    {error&&<p id="sign-in-error" role="alert" className="error sign-in-error">{error}</p>}
    {!session?<button type="button" className="primary sign-in-submit" onClick={()=>void refresh()}>Try again</button>:session.setup_required?<><h2 className="sign-in-setup-heading">Create the first administrator</h2><p>Open <strong>Create administrator.cmd</strong> in your SSDSS project folder. Enter your username and password privately in that window, then return here.</p><button type="button" className="primary sign-in-submit" onClick={()=>void refresh()}>Check Account Setup</button></>:<form className="sign-in-form" noValidate onSubmit={signIn} aria-busy={busy}>
     <fieldset disabled={busy}>
      <div className="sign-in-field">
       {register&&<><label htmlFor="registration-name">Display name</label><input id="registration-name" value={displayName} maxLength={100} onChange={e=>setDisplayName(e.target.value)}/></>}
       <label htmlFor="sign-in-username">Username</label>
       <input id="sign-in-username" autoComplete="username" placeholder="Enter your username" required maxLength={80} value={username} aria-invalid={usernameError||undefined} aria-describedby={usernameError?'sign-in-error':undefined} onChange={e=>{setUsername(e.target.value);setError('');}}/>
      </div>
      <div className="sign-in-field">
       <label htmlFor="sign-in-password">Password</label>
       <div className="sign-in-password-field">
        <input id="sign-in-password" type={showPassword?'text':'password'} autoComplete={register?'new-password':'current-password'} placeholder="Enter your password" required maxLength={128} value={password} aria-invalid={passwordError||undefined} aria-describedby={passwordError?'sign-in-error':undefined} onChange={e=>{setPassword(e.target.value);setError('');}}/>
        <button type="button" className="sign-in-password-toggle" aria-label={showPassword?'Hide password':'Show password'} aria-pressed={showPassword} aria-controls="sign-in-password" onClick={()=>setShowPassword(value=>!value)}>
         {showPassword?<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="m3 3 18 18"/><path d="M10.6 10.6a2 2 0 0 0 2.8 2.8"/><path d="M9.9 5.2A10.8 10.8 0 0 1 12 5c5.5 0 9.5 7 9.5 7a16 16 0 0 1-3.1 3.8"/><path d="M6.2 6.2C3.9 7.7 2.5 12 2.5 12s3.5 7 9.5 7a10 10 0 0 0 3-.5"/></svg>:<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M2.5 12s3.5-7 9.5-7 9.5 7 9.5 7-3.5 7-9.5 7-9.5-7-9.5-7Z"/><circle cx="12" cy="12" r="3"/></svg>}
        </button>
       </div>
      </div>
      <button type="submit" className="primary sign-in-submit">{busy?(register?'Creating workspace…':'Signing in...'):register?'Create workspace':'Sign in'}</button>
     </fieldset>
    </form>}
    {session?.registration&&<button type="button" className="secondary sign-in-submit" disabled={busy} onClick={()=>{setRegister(!register);setPassword('');setShowPassword(false);setError('')}}>{register?'Back to sign in':'Register for Free'}</button>}
    <footer className="sign-in-footer">SSDSS · Supplier Selection Decision Support System</footer>
   </div>
  </section>
  <aside className="sign-in-welcome" aria-label="Welcome">
   <div className="sign-in-welcome-content"><h2>Welcome back!</h2><p>Supplier Selection Decision Support System</p></div>
  </aside>
 </main>;
}
