import {useEffect} from 'react';

const dirtyForms=new Set<symbol>();

export function useUnsavedChanges(dirty:boolean){
 useEffect(()=>{
  if(!dirty)return;
  const form=Symbol();
  const warn=(event:BeforeUnloadEvent)=>{event.preventDefault();event.returnValue='';};
  dirtyForms.add(form);
  window.addEventListener('beforeunload',warn);
  return ()=>{dirtyForms.delete(form);window.removeEventListener('beforeunload',warn);};
 },[dirty]);
}

export function confirmHeaderNavigation(){
 return dirtyForms.size===0||window.confirm('Discard your unsaved changes?');
}
