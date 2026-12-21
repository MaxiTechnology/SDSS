import {useEffect,useRef,useState,type FormEvent} from 'react';
import {api} from './api';
import {roleName,useAuth} from './auth';
import type {useBilling} from './billing';
import {usePageRead} from './page-reads';
import './team.css';

type Member = {
  id:string; username:string; display_name:string; role:'officer'|'approver';
  status:'Active'|'Invited'; owner:boolean; manage_team:boolean; editable:boolean; updated_at:string;
};
type Roster = {owner:boolean; limit:number; members:Member[]};
type Action = {type:'invite'} | {type:'edit'|'remove'; member:Member};
const path='/api/billing/members';

export function TeamManagement({billing}:{billing:ReturnType<typeof useBilling>}){
  const {user}=useAuth();
  const allowed=!!billing.data?.can_manage_team;
  const {data,loading,error,reload}=usePageRead<Roster>(path,allowed);
  const [action,setAction]=useState<Action|null>(null);
  const [notice,setNotice]=useState('');
  function refresh(){billing.refresh();void reload()}
  function open(next:Action){setNotice('');setAction(next)}
  if(billing.error)return <p className="error" role="alert">{billing.error}<button onClick={billing.refresh}>Try again</button></p>;
  if(!billing.data)return <p role="status">Checking workspace access…</p>;
  if(!allowed)return <p className="error" role="alert">Team Management is available to Business workspace owners and authorized team managers only.</p>;
  if(error)return <p className="error" role="alert">{error}<button onClick={refresh}>Try again</button></p>;
  if(!data||loading)return <p role="status">Loading workspace members…</p>;

  const {members,limit}=data;
  const available=Math.max(0,limit-members.length);
  const invited=members.filter(m=>m.status==='Invited').length;
  return <section className="team" aria-label="Team Management">
    {notice&&<p className="success" role="status">{notice}</p>}
    <div className="table-card team-summary">
      <div>
        <h2>Workspace seats</h2>
        <div className="team-count"><strong>{members.length} / {limit}</strong>
          <span>{available===0?'All seats assigned':available+' seat'+(available===1?'':'s')+' available'}</span>
        </div>
        <progress value={members.length} max={limit} aria-label="Seats assigned"/>
        <p>{invited?invited+' pending invitation'+(invited===1?'':'s')+' · ':''}The owner and invited members each use a seat.</p>
      </div>
      <button className="primary" disabled={!available} onClick={()=>open({type:'invite'})}>
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="9" cy="8" r="4"/><path d="M2 21a7 7 0 0 1 14 0M19 7v8m-4-4h8"/></svg>
        Invite Member
      </button>
    </div>
    <div className="table-card team-roster">
      <div className="team-bar"><h2>Workspace members</h2><button className="secondary" onClick={()=>{setNotice('');refresh()}}>Refresh</button></div>
      <table aria-label="Workspace members">
        <thead><tr><th>Member</th><th>Role</th><th>Team access</th><th>Status</th><th>Actions</th></tr></thead>
        <tbody>{members.map(m=><tr key={m.id}>
          <td><div className="team-person">
            <span aria-hidden="true">{m.display_name.split(/\s+/).slice(0,2).map(w=>w[0]).join('').toUpperCase()}</span>
            <div><strong>{m.display_name}{m.id===user.id?' (you)':''}</strong><small>{m.username}</small></div>
          </div></td>
          <td data-label="Role"><span className={'team-role '+m.role}>{roleName(m.role)}</span></td>
          <td data-label="Team access">{m.owner?'Owner':m.manage_team?'Manager':'Member'}</td>
          <td data-label="Status"><span className={'team-state '+m.status}>{m.status}</span></td>
          <td data-label="Actions">{m.editable?<div className="actions">
            <button aria-label={'Edit '+m.username} onClick={()=>open({type:'edit',member:m})}>Edit</button>
            <button aria-label={'Remove '+m.username} onClick={()=>open({type:'remove',member:m})}>Remove</button>
          </div>:<span className="team-protected">{m.owner?'Owner access':m.id===user.id?'Your account':'Owner only'}</span>}</td>
        </tr>)}</tbody>
      </table>
      {members.length<=1&&<p className="team-empty">No teammates yet. Select <strong>Invite Member</strong> to add the first person.</p>}
    </div>
    <p>Procurement Officers prepare evaluations. Approvers review decisions. {data.owner?'Only you can appoint team managers.':'You can manage members. Only the owner can manage other managers.'}</p>
    {action&&<MemberDialog action={action} owner={data.owner} close={()=>setAction(null)}
      saved={message=>{setAction(null);setNotice(message);refresh()}}/>}
  </section>
}

function MemberDialog({action,owner,close,saved}:{
  action:Action; owner:boolean; close:()=>void; saved:(message:string)=>void;
}){
  const dialog=useRef<HTMLDialogElement>(null);
  const [error,setError]=useState(''),[busy,setBusy]=useState(false);
  const member=action.type==='invite'?null:action.member;
  const removing=action.type==='remove';
  useEffect(()=>{
    const element=dialog.current!;
    element.showModal();
    return ()=>element.close();
  },[]);
  async function submit(event:FormEvent<HTMLFormElement>){
    event.preventDefault();
    if(busy)return;
    const fields=new FormData(event.currentTarget);
    if(!member&&fields.get('password')!==fields.get('confirmation')){
      setError('The temporary passwords do not match.');return;
    }
    fields.delete('confirmation');
    const body=removing?undefined:member?{
      role:fields.get('role'),manage_team:fields.has('manage_team'),expected_updated_at:member.updated_at,
    }:Object.fromEntries(fields);
    setBusy(true);setError('');
    try{
      await api(member?path+'/'+member.id:path,{
        method:removing?'DELETE':member?'PATCH':'POST',
        headers:{'Content-Type':'application/json'},body:JSON.stringify(body),
      });
      saved(removing?'Workspace access removed. The seat is available again.':
        member?'Permissions updated. The member must sign in again.':
        'Invitation created. Share the username and temporary password privately. No email was sent.');
    }catch(e){setError((e as Error).message);setBusy(false)}
  }
  return <dialog ref={dialog} className="team-dialog" aria-labelledby="team-action"
      onCancel={event=>{event.preventDefault();if(!busy)close()}}>
    <form onSubmit={submit}>
      <div className="dialog-heading"><h2 id="team-action">{removing?'Remove member':member?'Edit permissions':'Invite Member'}</h2></div>
      <fieldset disabled={busy}>
        <div className="dialog-body">
          {member?<strong>{member.display_name} ({member.username})</strong>:<>
            <p>Create a workspace account and share its credentials privately. The member must change the temporary password at first sign-in. No email is sent.</p>
            <label>Display name<input name="display_name" required maxLength={100} pattern=".*\S.*"/></label>
            <label>Username<input name="username" required minLength={3} maxLength={80} autoComplete="off"/></label>
          </>}
          {removing?<p>This ends their sessions and frees one seat. Their account is deactivated and the username stays reserved. Workspace records are preserved.</p>:<>
            <label>Role<select name="role" defaultValue={member?.role??'officer'}>
              <option value="officer">Procurement Officer</option><option value="approver">Approver</option>
            </select></label>
            {member?<>{owner&&<label className="team-grant"><input name="manage_team" type="checkbox" defaultChecked={member.manage_team}/>Team manager</label>}
              {owner&&<p>Managers can invite, edit and remove ordinary members. Billing and manager appointments stay with the owner.</p>}
              <p>Changing permissions ends this member’s current sessions.</p></>:<>
              <label>Temporary password<input name="password" type="password" required minLength={15} maxLength={128} autoComplete="new-password" aria-describedby="password-length"/></label>
              <small id="password-length">Use 15–128 characters.</small>
              <label>Confirm temporary password<input name="confirmation" type="password" required minLength={15} maxLength={128} autoComplete="new-password"/></label>
            </>}
          </>}
          {error&&<div role="alert" className="error">{error}</div>}
        </div>
        <div className="dialog-footer">
          <button type="button" className="secondary" onClick={close}>Cancel</button>
          <button className={removing?'primary team-remove':'primary'}>{busy?'Saving…':removing?'Remove member':member?'Save changes':'Create invitation'}</button>
        </div>
      </fieldset>
    </form>
  </dialog>
}
