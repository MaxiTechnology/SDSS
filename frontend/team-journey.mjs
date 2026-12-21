// Called only by the filled, disposable presentation in the billing browser journey.
import {expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';

export async function verifyTeam({page,browser,base,button,capture,submit,logout}){
  const path='/api/billing/members';
  const nav=page.getByRole('navigation',{name:'Main navigation'});
  const team=nav.getByRole('button',{name:'Team Management',exact:true});
  const denied='Team Management is available to Business workspace owners and authorized team managers only.';
  for(const name of ['demo-free','demo-professional','demo-admin']){
    await submit(name);
    await page.goto('/#/team');
    await expect(page.getByText(denied)).toBeVisible();
    await expect(team).toHaveCount(0);
    expect((await page.request.get(path)).status()).toBe(name==='demo-admin'?403:402);
    if(name==='demo-admin'){
      await button('User Accounts').click();
      await expect(page.getByRole('heading',{name:'Existing accounts'})).toBeVisible();
      expect((await page.request.get('/api/auth/users')).status()).toBe(200);
    }
    await logout();
  }
  console.log('Free and Professional denied. Global administrator retains User Accounts.');
  await submit('demo-business');
  await expect(button('User Accounts')).toBeDisabled();
  await team.click();
  await expect(page).toHaveURL(base+'/#/team');
  await expect(page.getByText('1 / 10')).toBeVisible();
  await expect(page.getByText('demo-business',{exact:true}).first()).toBeVisible();
  await capture('team-owner');
  const password=randomUUID(),replacement=randomUUID();
  await button('Invite Member').click();
  await capture('team-invite');
  const field=(label,p=page)=>p.getByLabel(label,{exact:true});
  await field('Display name').fill('Casey Morgan');
  await field('Username').fill('casey.morgan');
  await page.getByRole('combobox',{name:'Role'}).selectOption('approver');
  await field('Temporary password').fill(password);
  await field('Confirm temporary password').fill(password);
  await button('Create invitation').click();
  await expect(page.getByText('Invited',{exact:true})).toBeVisible();
  await expect(page.getByText('Approver',{exact:true})).toBeVisible();
  const colleague=await browser.newPage({baseURL:base});
  const login=async secret=>{
    await colleague.goto('/#/team');
    await field('Username',colleague).fill('casey.morgan');
    await field('Password',colleague).fill(secret);
    await colleague.getByRole('button',{name:'Sign in',exact:true}).click();
  };
  await login(password);
  await field('Current password',colleague).fill(password);
  await field('New password',colleague).fill(replacement);
  await field('Confirm new password',colleague).fill(replacement);
  await colleague.getByRole('button',{name:'Change Password'}).click();
  await expect(colleague.getByText(denied)).toBeVisible();
  expect((await colleague.request.get(path)).status()).toBe(403);
  await button('Refresh').click();
  await expect(page.getByText('Invited',{exact:true})).toHaveCount(0);
  await button('Edit casey.morgan').click();
  await page.getByRole('combobox',{name:'Role'}).selectOption('officer');
  await field('Team manager').check();
  await capture('team-permissions');
  await button('Save changes').click();
  await expect(page.getByText('Manager',{exact:true})).toBeVisible();
  expect((await colleague.request.get(path)).status()).toBe(401);
  await colleague.reload();
  await login(replacement);
  await expect(colleague.getByRole('button',{name:'Invite Member'})).toBeEnabled();
  await expect(colleague.getByRole('button',{name:'Edit demo-business'})).toHaveCount(0);
  expect((await colleague.request.get('/api/auth/users')).status()).toBe(403);
  const headers=async p=>({'Origin':base,'X-CSRF-Token':(await (await p.request.get('/api/auth/session')).json()).csrf_token});
  const invite=async(p,username,display_name)=>p.request.post(path,{
    headers:await headers(p),data:{username,display_name,role:'approver',password:randomUUID()}
  });
  const result=await invite(colleague,'drew.lee','Drew Lee');
  expect(result.status()).toBe(201);
  const drew=(await result.json()).id;
  await page.reload();
  await expect(page.getByText('3 / 10')).toBeVisible();
  await capture('team');
  for(const width of [768,390]){
    await page.setViewportSize({width,height:900});
    await capture('team-'+width);
  }
  await page.setViewportSize({width:1440,height:1000});
  expect((await colleague.request.delete(path+'/'+drew,{headers:await headers(colleague)})).status()).toBe(204);
  await button('Remove casey.morgan').click();
  await button('Remove member').click();
  await expect(page.getByText('1 / 10')).toBeVisible();
  expect((await colleague.request.get(path)).status()).toBe(401);
  await colleague.close();
  console.log('Invitation, mandatory change, member denial, manager delegation, invitation and removal passed.');
  for(let i=1;i<=9;i++)expect((await invite(page,'seat-'+i,'Colleague '+i)).status()).toBe(201);
  await button('Refresh').click();
  await expect(page.getByText('10 / 10')).toBeVisible();
  await expect(button('Invite Member')).toBeDisabled();
  expect((await invite(page,'overflow','Overflow')).status()).toBe(402);
  await button('Remove seat-1').click();
  await button('Remove member').click();
  await expect(page.getByText('9 / 10')).toBeVisible();
  await expect(button('Invite Member')).toBeEnabled();
  await logout();
  console.log('Business ten-seat cap enforced, seat released.');
}
