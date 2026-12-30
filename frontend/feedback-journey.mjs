// Only backend/run_feedback_journey.py creates the isolated schema and supplies credentials.
import {chromium,expect} from '@playwright/test';
import {mkdir} from 'node:fs/promises';

const secret=process.env.SDSS_BROWSER_TEST_PASSWORD;
const action=process.argv[2];
if(!secret || !['submit','review'].includes(action))throw Error('Use the isolated feedback runner.');
const browser=await chromium.launch(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{channel:'chrome'});
const output='test-results/feedback';
await mkdir(output,{recursive:true});
try{
  const page=await browser.newPage({baseURL:'http://127.0.0.1:5176',viewport:{width:1440,height:1000}});
  const button=name=>page.getByRole('button',{name,exact:true});
  const capture=async name=>{
    await page.evaluate(()=>document.fonts.ready);
    await page.screenshot({path:output+'/'+name+'.png',fullPage:true});
    expect(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBeLessThanOrEqual(1);
  };
  async function login(name,register=false){
    await page.goto('/#/');
    if(register){
      await button('Register for Free').click();
      await page.getByLabel('Display name',{exact:true}).fill('Synthetic Tester');
    }
    await page.getByLabel('Username',{exact:true}).fill(name);
    await page.getByLabel('Password',{exact:true}).fill(secret);
    await button(register?'Create workspace':'Sign in').click();
    await expect(button('Feedback & Support')).toBeVisible();
  }
  async function logout(){
    await button('Account menu').click();
    await page.getByRole('menuitem',{name:'Sign Out',exact:true}).click();
    await expect(button('Register for Free')).toBeVisible();
  }
  const subject='Synthetic comparison question';
  if(action==='submit'){
    await login('synthetic-tester',true);
    expect((await (await page.request.get('/api/billing')).json()).subscription.plan).toBe('free');
    await logout();
    await login('synthetic-tester');
    await button('Feedback & Support').click();
    await page.getByLabel('Category *').selectOption('Question');
    await page.getByLabel('Subject *').fill(subject);
    await page.getByLabel('Message *').fill('Can I compare two saved supplier scenarios?');
    await page.getByRole('radio',{name:'4'}).check();
    await capture('form-desktop');
    await button('Submit feedback').click();
    await expect(page.getByText('Feedback received')).toBeVisible();
    await capture('receipt');
    await expect(button('Feedback Management')).toHaveCount(0);
    expect((await page.request.get('/api/admin/feedback')).status()).toBe(403);
    await page.goto('/#/feedback-management');
    await expect(page.getByText('System administrator access required.')).toBeVisible();
    await logout();
    console.log('Free signup, logout, login, feedback receipt and customer UI/API denial passed.');
  }else{
    await login('demo-admin');
    await button('Feedback Management').click();
    await page.getByLabel('Search feedback').fill('Synthetic comparison');
    await button('Search').click();
    await button(subject).click();
    const modal=page.getByRole('dialog');
    await expect(modal.getByText('Can I compare two saved supplier scenarios?')).toBeVisible();
    await modal.getByLabel('Update status').selectOption('Resolved');
    await capture('review');
    await button('Save status').click();
    await expect(page.getByText('Feedback status saved.')).toBeVisible();
    await page.reload();
    await expect(page.locator('.support-status')).toHaveText('Resolved');
    await capture('management');
    await logout();
    await login('demo-free');
    const project=(await (await page.request.get('/api/projects')).json())[0];
    await page.setViewportSize({width:1060,height:900});
    for(const [path,name] of [['matrix','Evaluation matrix table'],['rankings','Supplier rankings table']]){
      await page.goto('/#/projects/'+project.id+'/'+path);
      const table=page.getByRole('region',{name}).locator('table');
      await expect(table.getByText('Cedar Works',{exact:true})).toBeVisible();
      await page.evaluate(()=>document.fonts.ready);
      await table.screenshot({path:output+'/help-'+(path==='matrix'?'matrix':'ranking')+'.png'});
    }
    console.log('Administrator search, detail, update, reload and synthetic guide captures passed.');
  }
}finally{await browser.close();}
