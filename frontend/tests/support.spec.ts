import {test,expect} from './fixtures';

const id='3477bc7a-f09b-403e-976a-16222e659b91';
const row={id,subject:'Synthetic question',category:'Question',status:'New',rating:4,username:'synthetic',
  message:'<b>What changed?</b>',workspace_id:id,created_at:'2026-12-30T12:00:00Z',updated_at:'2026-12-30T12:00:00Z'};
const summary={total:1,new:1,reviewed:0,resolved:0,average:4,rated:1};

test('feedback validates, retains the draft and sends a single idempotent retry',async({page})=>{
  const attempts:any[]=[];
  let release!:()=>void;
  const gate=new Promise<void>(resolve=>release=resolve);
  await page.route('**/api/feedback',async route=>{
    attempts.push(route.request().postDataJSON());
    if(attempts.length===1){await gate;return route.fulfill({status:503,json:{detail:'Storage unavailable'}});}
    await route.fulfill({status:201,json:{id}});
  });
  await page.goto('/#/feedback');
  const submit=page.getByRole('button',{name:'Submit feedback'});
  const error=page.getByRole('alert');
  await submit.click();await expect(error).toContainText('category');
  await page.getByLabel('Category *').selectOption('Question');
  await submit.click();await expect(error).toContainText('Subject');
  await page.getByLabel('Subject *').fill(row.subject);
  await submit.click();await expect(error).toContainText('Message');
  const message=page.getByLabel('Message *');
  await message.fill(row.message);
  await page.getByRole('radio',{name:'4'}).check();
  await page.getByRole('button',{name:'Clear rating'}).click();
  await page.locator('.support-form').evaluate((form:HTMLFormElement)=>{form.requestSubmit();form.requestSubmit();});
  await expect(page.getByRole('button',{name:'Sending…'})).toBeDisabled();
  await expect.poll(()=>attempts.length).toBe(1);
  release();await expect(error).toHaveText('Storage unavailable');
  await expect(message).toHaveValue(row.message);await submit.click();
  await expect(page.getByRole('status')).toContainText(id);
  expect(attempts).toHaveLength(2);expect(attempts[0]).toEqual(attempts[1]);
  expect(attempts[0].rating).toBeNull();
  await page.getByRole('button',{name:'Send more feedback'}).click();
  await expect(message).toHaveValue('');
});

test('management handles loading, failure, empty results and filter changes',async({page})=>{
  let unavailable=true,release!:()=>void;
  const gate=new Promise<void>(resolve=>release=resolve);
  await page.route('**/api/admin/feedback?*',async route=>{
    if(unavailable){await gate;return route.fulfill({status:503,json:{detail:'Retry later'}});}
    const query=new URL(route.request().url()).searchParams;
    if(query.get('category')==='Question'&&query.get('status')==='New'&&query.get('q')==='synthetic')
      return route.fulfill({json:{summary,items:[row],count:1,page:1,size:10}});
    return route.fulfill({json:{summary:{...summary,total:0,new:0,average:null,rated:0},items:[],count:0,page:1,size:10}});
  });
  await page.goto('/#/feedback-management');
  await expect(page.getByText('Loading submissions…')).toBeVisible();release();
  await expect(page.getByRole('alert')).toContainText('Retry later');
  unavailable=false;
  await page.getByRole('button',{name:'Retry'}).click();
  await expect(page.getByText('No feedback yet.')).toBeVisible();
  await page.getByLabel('Search feedback').fill('synthetic');
  await page.getByRole('combobox',{name:'Category',exact:true}).selectOption('Question');
  await page.getByRole('combobox',{name:'Status',exact:true}).selectOption('New');
  await page.getByRole('button',{name:'Search',exact:true}).click();
  await expect(page.getByText(row.subject)).toBeVisible();
});

test('administrator can page through the queue and reset filters',async({page})=>{
  await page.route('**/api/admin/feedback?*',route=>{
    const n=Number(new URL(route.request().url()).searchParams.get('page'));
    return route.fulfill({json:{summary:{...summary,total:11},items:[{...row,subject:'Page '+n+' question'}],count:11,size:10,page:n}});
  });
  await page.goto('/#/feedback-management');
  await page.getByRole('button',{name:'Next',exact:true}).click();
  await expect(page.getByText('Page 2 question')).toBeVisible();
  await expect(page.getByRole('button',{name:'Next',exact:true})).toBeDisabled();
  await page.getByRole('button',{name:'Reset',exact:true}).click();
  await expect(page.getByText('Page 1 question')).toBeVisible();
});

for(const width of [1440,768,375,320])test('guide, feedback and review fit '+width+'px',async({page})=>{
  await page.setViewportSize({width,height:900});
  let status='New';
  await page.route('**/api/admin/feedback?*',route=>route.fulfill({json:{summary,items:[{...row,status}],count:1,size:10,page:1}}));
  await page.route('**/api/admin/feedback/'+id,route=>{
    if(route.request().method()==='PATCH')status=route.request().postDataJSON().status;
    return route.fulfill({json:{...row,status}});
  });
  const button=(name:string)=>page.getByRole('button',{name,exact:true});
  async function fits(name:string){
    await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBeLessThanOrEqual(1);
    if(width!==320)await page.screenshot({path:'test-results/support/'+name+'-'+width+'.png',fullPage:true});
  }
  await page.goto('/#/help');
  const images=page.locator('.support-guide img');
  await expect(images).toHaveCount(2);
  await expect.poll(()=>images.evaluateAll((els:HTMLImageElement[])=>els.every(img=>img.naturalWidth>0&&img.alt.length>10))).toBe(true);
  await fits('guide');
  await button('Feedback & Support').click();
  await expect(page.getByLabel('Category *')).toBeVisible();
  await expect(button('Feedback & Support')).toHaveAttribute('aria-current','page');
  await fits('form');
  await button('Feedback Management').click();
  await expect(button(row.subject)).toBeVisible();await fits('queue');
  await button(row.subject).click();
  const dialog=page.getByRole('dialog');
  await expect(dialog.getByText(row.message)).toBeVisible();
  await expect(dialog.locator('.review-text b')).toHaveCount(0);
  await expect.poll(()=>dialog.evaluate(el=>el.scrollWidth-el.clientWidth)).toBeLessThanOrEqual(1);
  await dialog.getByLabel('Update status').selectOption('Under Review');
  await button('Save status').click();
  await expect(page.locator('.support-status')).toHaveText('Under Review');
});
