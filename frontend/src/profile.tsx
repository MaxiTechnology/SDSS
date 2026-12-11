import {useEffect,useLayoutEffect,useRef,useState} from 'react';
import {createPortal} from 'react-dom';
import {api} from './api';
import {roleName,useAuth,type User} from './auth';

type MenuLocation='header'|'sidebar';

export function ProfileAvatar({user,preview,large=false}:{user:User;preview?:string;large?:boolean}){
 const [failed,setFailed]=useState(false);
 const source=preview||(user.photo_version?`/api/profile/photo?v=${encodeURIComponent(user.photo_version)}`:'');
 useEffect(()=>setFailed(false),[source,user.id]);
 return <span className={`profile-avatar${large?' profile-avatar-large':''}`}>
  {source&&!failed?<img src={source} alt={`${user.display_name}'s profile photograph`} onError={()=>{setFailed(true);console.warn('Could not load the profile photograph.');}}/>:<span aria-label={`${user.display_name} initials`}>{user.display_name.slice(0,2).toUpperCase()}</span>}
 </span>;
}

export function AccountMenu({location,open,setOpen,go,collapsed}:{location:MenuLocation;open:MenuLocation|null;setOpen:(value:MenuLocation|null)=>void;go:(path:string)=>void;collapsed:boolean}){
 const {user,changePassword,signOut}=useAuth();
 const trigger=useRef<HTMLButtonElement>(null),menu=useRef<HTMLDivElement>(null);
 const [position,setPosition]=useState<{left:number;top:number}|null>(null);
 const isOpen=open===location;
 function close(){setOpen(null);}
 useLayoutEffect(()=>{
  if(!isOpen)return;
  function place(){
   const anchor=trigger.current?.getBoundingClientRect(),panel=menu.current;
   if(!anchor||!panel)return;
   const width=panel.offsetWidth,height=panel.offsetHeight;
   const left=Math.max(8,Math.min(location==='header'?anchor.right-width:anchor.left,window.innerWidth-width-8));
   const top=location==='header'?Math.min(anchor.bottom+8,window.innerHeight-height-8):Math.max(8,anchor.top-height-8);
   setPosition({left,top:Math.max(8,top)});
  }
  place();
  window.addEventListener('resize',place);window.addEventListener('scroll',place,true);
  return ()=>{window.removeEventListener('resize',place);window.removeEventListener('scroll',place,true);};
 },[isOpen,location]);
 useLayoutEffect(()=>{
  if(isOpen&&position)menu.current?.querySelector<HTMLButtonElement>('button')?.focus();
 },[isOpen,!!position]);
 useEffect(()=>{
  if(!isOpen){setPosition(null);return;}
  function outside(event:PointerEvent){if(!menu.current?.contains(event.target as Node)&&!trigger.current?.contains(event.target as Node))setOpen(null);}
  function escape(event:KeyboardEvent){if(event.key==='Escape'){event.preventDefault();setOpen(null);trigger.current?.focus();}}
  document.addEventListener('pointerdown',outside);
  document.addEventListener('keydown',escape);
  return ()=>{document.removeEventListener('pointerdown',outside);document.removeEventListener('keydown',escape);};
 },[isOpen,setOpen]);
 function keys(event:React.KeyboardEvent<HTMLDivElement>){
  if(!['ArrowDown','ArrowUp','Home','End'].includes(event.key))return;
  event.preventDefault();
  const buttons=Array.from(menu.current?.querySelectorAll<HTMLButtonElement>('button')||[]);
  const index=buttons.findIndex(button=>button===document.activeElement);
  const next=event.key==='Home'?0:event.key==='End'?buttons.length-1:event.key==='ArrowDown'?(index+1)%buttons.length:(index-1+buttons.length)%buttons.length;
  buttons[next]?.focus();
 }
 function navigate(path:string){close();go(path);}
 return <>
  <button ref={trigger} type="button" className={`account-control account-control-${location}`} aria-label={location==='header'?'Account menu':'Sidebar account menu'} aria-describedby={location==='sidebar'&&collapsed?'sidebar-account-tooltip':undefined} aria-haspopup="menu" aria-expanded={isOpen} aria-controls={isOpen?`account-menu-${location}`:undefined} onClick={()=>setOpen(isOpen?null:location)}>
   <ProfileAvatar user={user}/><span className="account-control-name">{user.display_name}<small>{roleName(user.role)}</small></span><span className="account-chevron" aria-hidden="true">⌄</span>
   {location==='sidebar'&&collapsed&&<span id="sidebar-account-tooltip" className="account-tooltip" role="tooltip">Account menu</span>}
  </button>
  {isOpen&&createPortal(<div ref={menu} id={`account-menu-${location}`} className="account-menu" role="menu" aria-label="Account options" onKeyDown={keys} style={{left:position?.left??0,top:position?.top??0,visibility:position?'visible':'hidden'}}>
   <div className="account-menu-identity"><ProfileAvatar user={user}/><span>{user.display_name}<small>{roleName(user.role)}</small></span></div>
   <button role="menuitem" type="button" onClick={()=>navigate('/profile')}>My Profile</button>
   <button role="menuitem" type="button" onClick={()=>navigate('/profile/photo')}>Change Profile Photo</button>
   <button role="menuitem" type="button" onClick={()=>navigate('/profile/security')}>Account Settings</button>
   <button role="menuitem" type="button" onClick={()=>{close();changePassword();}}>Change Password</button>
   <button role="menuitem" type="button" onClick={()=>{close();void signOut();}}>Sign Out</button>
  </div>,document.body)}
 </>;
}

const photoTypes=['image/jpeg','image/png','image/webp'];
const maxPhotoBytes=2*1024*1024;
export function ProfilePage({target}:{target:string}){
 const {user,updateUser,changePassword}=useAuth();
 const [name,setName]=useState(user.display_name),[file,setFile]=useState<File|null>(null),[preview,setPreview]=useState('');
 const [error,setError]=useState(''),[notice,setNotice]=useState(''),[busy,setBusy]=useState(false);
 const photoHeading=useRef<HTMLHeadingElement>(null),securityHeading=useRef<HTMLHeadingElement>(null),input=useRef<HTMLInputElement>(null);
 useEffect(()=>setName(user.display_name),[user.display_name]);
 useEffect(()=>{
  if(!file){setPreview('');return;}
  const url=URL.createObjectURL(file);setPreview(url);
  return ()=>URL.revokeObjectURL(url);
 },[file]);
 useEffect(()=>{
  const heading=target==='photo'?photoHeading.current:target==='security'?securityHeading.current:null;
  if(heading){heading.scrollIntoView({block:'start'});heading.focus({preventScroll:true});}
 },[target]);
 function selectPhoto(event:React.ChangeEvent<HTMLInputElement>){
  const selected=event.target.files?.[0];event.target.value='';
  setError('');setNotice('');
  if(!selected)return;
  if(!photoTypes.includes(selected.type)){setFile(null);setError('Select a JPG, PNG or WebP image.');return;}
  if(selected.size>maxPhotoBytes){setFile(null);setError('The image must not exceed 2 MB.');return;}
  setFile(selected);
 }
 async function savePhoto(){
  if(!file||busy)return;
  setBusy(true);setError('');setNotice('');
  try{const updated=await api<User>('/api/profile/photo',{method:'PUT',headers:{'Content-Type':file.type},body:file});updateUser(updated);setFile(null);setNotice('Profile photograph saved.');}
  catch(e){setError(e instanceof Error?e.message:'Unable to upload the photograph. Please try again.');}
  finally{setBusy(false);}
 }
 async function removePhoto(){
  if(busy)return;setBusy(true);setError('');setNotice('');
  try{updateUser(await api<User>('/api/profile/photo',{method:'DELETE'}));setFile(null);setNotice('Profile photograph removed.');}
  catch(e){setError(e instanceof Error?e.message:'Unable to remove the photograph. Please try again.');}
  finally{setBusy(false);}
 }
 async function saveName(event:React.FormEvent<HTMLFormElement>){
  event.preventDefault();if(busy)return;setBusy(true);setError('');setNotice('');
  try{const updated=await api<User>('/api/profile',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({display_name:name,expected_updated_at:user.updated_at})});updateUser(updated);setName(updated.display_name);setNotice('Profile updated successfully.');}
  catch(e){setError(e instanceof Error?e.message:'Unable to update your profile. Please try again.');}
  finally{setBusy(false);}
 }
 return <div className="profile-page">
  {error&&<p role="alert" className="error">{error}</p>}{notice&&<p role="status" className="success">{notice}</p>}
  <section className="profile-card" aria-labelledby="profile-photo-heading">
   <h2 id="profile-photo-heading" ref={photoHeading} tabIndex={-1}>Profile Photograph</h2>
   <div className="profile-photo-content"><ProfileAvatar user={user} preview={preview} large/><div>
    <p>JPG, PNG or WebP. Maximum 2 MB.</p>
    <input ref={input} id="profile-photo-input" type="file" accept="image/jpeg,image/png,image/webp" className="profile-file" aria-label="Select profile photograph" tabIndex={-1} onChange={selectPhoto}/>
    <div className="profile-actions">
     {!file&&<button type="button" className="secondary" disabled={busy} onClick={()=>input.current?.click()}>{user.photo_version?'Change Photo':'Upload Photo'}</button>}
     {!file&&user.photo_version&&<button type="button" className="secondary" disabled={busy} onClick={()=>void removePhoto()}>Remove Photo</button>}
     {file&&<><button type="button" className="primary" disabled={busy} onClick={()=>void savePhoto()}>Save Photo</button><button type="button" className="secondary" disabled={busy} onClick={()=>{setFile(null);setError('');}}>Cancel Photo</button></>}
    </div>
    {file&&<p>Preview: {file.name}</p>}
   </div></div>
  </section>
  <section className="profile-card"><h2>Personal Information</h2>
   <form onSubmit={saveName}><fieldset disabled={busy}><div className="profile-fields">
    <label>Display name<input value={name} onChange={event=>setName(event.target.value)} required maxLength={100}/></label>
    <label>Username <small>(read-only)</small><input value={user.username} readOnly/></label>
    <label>Account role <small>(read-only)</small><input value={roleName(user.role)} readOnly/></label>
    <label>Account status <small>(read-only)</small><input value={user.active?'Active':'Disabled'} readOnly/></label>
   </div><div className="profile-actions"><button className="primary" disabled={!name.trim()||name.trim()===user.display_name}>Save Changes</button><button type="button" className="secondary" onClick={()=>{setName(user.display_name);setError('');}}>Cancel</button></div></fieldset></form>
  </section>
  <section className="profile-card"><h2 ref={securityHeading} tabIndex={-1}>Account Security</h2><p>{user.username} · {roleName(user.role)}</p><button type="button" className="secondary" onClick={changePassword}>Change Password</button></section>
 </div>;
}
