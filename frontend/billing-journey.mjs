// Run via backend/run_billing_journey.py against a freshly seeded presentation.
import {chromium,expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';
import {verifyTeam} from './team-journey.mjs';
const base='http://127.0.0.1:5176';
const secret=process.env.SDSS_BROWSER_TEST_PASSWORD;
if(!secret)throw Error('Use the isolated billing runner.');
const browser=await chromium.launch(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{channel:'chrome'});
try{
  const page=await browser.newPage({baseURL:base,viewport:{width:1440,height:1000}});
  const button=name=>page.getByRole('button',{name,exact:true});
  const capture=async name=>{
    await page.evaluate(()=>document.fonts.ready);
    await page.screenshot({path:'test-results/billing/'+name+'.png',fullPage:true});
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  };
  const submit=async(name,register=false)=>{
    await page.goto('/#/');
    await expect(button('Register for Free')).toBeVisible();
    if(register){
      await button('Register for Free').click();
      await page.getByLabel('Display name',{exact:true}).fill('Maple Retail');
    }
    await page.getByLabel('Username',{exact:true}).fill(name);
    await page.getByLabel('Password',{exact:true}).fill(secret);
    await button(register?'Create workspace':'Sign in').click();
    await button('Plans & Billing').click();
  };
  const logout=async()=>{
    await button('Account menu').click();
    await page.getByRole('menuitem',{name:'Sign Out',exact:true}).click();
    await expect(button('Register for Free')).toBeVisible();
  };
  if(process.argv.includes('--resume')){
    await submit('demo-admin');
    await button('Revenue & Subscriptions').first().click();
    await expect(page.getByRole('heading',{name:'Revenue & Subscriptions'})).toBeVisible();
    await page.reload();
    await expect(page.getByRole('article').filter({hasText:'Simulated ARR'}).locator('strong')).toHaveText('$948');
    await expect(page.getByRole('heading',{name:'Subscription distribution'})).toBeVisible();
    for(const label of ['Simulated MRR','Simulated receipts']){
      await expect(page.getByRole('article').filter({hasText:label}).locator('strong')).toHaveText('$79');
    }
    await expect(page.getByText('Maple training request',{exact:false})).toBeVisible();
    await capture('revenue');
    await page.getByLabel('Payment status').selectOption('failed');
    await expect(page.locator('tbody tr')).toHaveCount(2);
    await logout();
    for(const plan of ['free','professional','business']){
      await submit('demo-'+plan);
      await expect(button('Revenue & Subscriptions')).toHaveCount(0);
      await page.goto('/#/revenue');
      await expect(page.getByText('Administrator access required.',{exact:true})).toBeVisible();
      await expect(page.getByText('Simulated MRR')).toHaveCount(0);
      for(const path of ['/api/billing/revenue','/api/auth/users']){
        expect((await page.request.get(path)).status()).toBe(403);
      }
      await logout();
    }
    await verifyTeam({page,browser,base,button,capture,submit,logout});
  }else{
    await submit('maple-'+randomUUID(),true);
    await expect(page.getByText('Free · $0 / month')).toBeVisible();
    await button('Compare plans').click();
    await expect(button('Upgrade to Professional')).toBeVisible();
    await capture('pricing');
    for(const width of [768,390]){
      await page.setViewportSize({width,height:900});
      await capture('pricing-'+width);
    }
    await page.setViewportSize({width:1440,height:1000});
    await button('Request Enterprise Plan').click();
    await page.getByLabel('Fictional contact').fill('maple@example.invalid');
    await page.locator('textarea').fill('Maple training request');
    await button('Submit inquiry').click();
    await expect(page.getByText('Inquiry saved for administrator review.')).toBeVisible();
    for(const [action,status] of [['Simulate failure','failed'],['Cancel checkout','cancelled'],['Confirm simulated payment','successful']]){
      await button('Upgrade to Professional').click();
      await expect(button(action)).toBeVisible();
      if(status==='successful')await capture('checkout');
      await button(action).click();
      await expect(page.getByText('Payment '+status,{exact:true})).toBeVisible();
      await button(status==='successful'?'View subscription':'Return to plans').click();
    }
    await page.reload();
    await expect(page.getByText('Professional · $15 / month')).toBeVisible();
    await capture('subscription');
    await button('Billing History').click();
    await expect(page.locator('tbody tr')).toHaveCount(3);
    await capture('history');
    const download=page.waitForEvent('download');
    await page.getByText('Download DEMO-',{exact:false}).click();
    expect((await download).suggestedFilename()).toMatch(/^DEMO-\d+\.txt$/);
    await logout();
    await submit('demo-free');
    const projects=await (await page.request.get('/api/projects')).json();
    await page.goto('/#/projects/'+projects[0].id+'/weights/ahp');
    await expect(button('Upgrade Plan')).toBeVisible();
    await capture('restriction');
  }
}finally{await browser.close()}
