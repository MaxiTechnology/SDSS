import {test, expect} from './fixtures';

test('review stays modal and returns to a retained row or the filter after removal',async({page})=>{
  const id='3477bc7a-f09b-403e-976a-16222e659b91';
  const item={id,subject:'Test question',category:'Question',status:'New',rating:4,username:'synthetic',
    message:'A synthetic question',workspace_id:id,created_at:'2026-12-30T12:00:00Z',updated_at:'2026-12-30T12:00:00Z'};
  const summary={total:1,new:1,reviewed:0,resolved:0,average:4,rated:1};
  let fail=true;
  await page.route('**/api/admin/feedback?*',route=>{
    const items=item.status==='Closed'?[]:[item];
    return route.fulfill({json:{summary,items,count:items.length,page:1,size:10}});
  });
  await page.route('**/api/admin/feedback/'+id,route=>{
    if(route.request().method()==='PATCH'){
      if(fail){fail=false;return route.fulfill({status:503,json:{detail:'Try again'}});}
      item.status=route.request().postDataJSON().status;
    }
    return route.fulfill({json:item});
  });
  await page.goto('/#/feedback-management');
  const open=page.getByRole('button',{name:item.subject});
  const modal=page.getByRole('dialog');
  const select=modal.locator('select');
  await open.focus();
  for(const key of ['Escape','Enter']){
    await page.keyboard.press('Enter');
    await expect(select).toBeVisible();
    await expect(modal.locator('h2')).toBeFocused();
    await page.keyboard.press('Tab');
    await expect(select).toBeFocused();
    await page.keyboard.press('Shift+Tab');
    await expect(modal.getByText('Close',{exact:true})).toBeFocused();
    await page.keyboard.press(key);
    await expect(open).toBeFocused();
  }
  await page.keyboard.press('Enter');
  await expect(select).toBeVisible();
  await page.keyboard.press('Tab');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Tab');
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');
  await expect(modal.getByRole('alert')).toHaveText('Try again');
  await expect(modal.locator('h2')).toBeFocused();
  await page.keyboard.press('Shift+Tab');
  await page.keyboard.press('Enter');
  await expect(open).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(select).toBeVisible();
  await page.keyboard.press('Tab');
  await page.keyboard.press('End');
  await page.keyboard.press('Tab');
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');
  await expect(open).toHaveCount(0);
  await expect(page.getByLabel('Search feedback')).toBeFocused();
});

for (const width of [320,375,390,768,1024,1440,1920]) {
  test('matrix figures stay clear of labels at '+width,async({page})=>{
    await page.setViewportSize({width,height:900});
    const price='99999999999999.1234';
    const project={id:'p1',name:'Synthetic project',category:'IT',reference:'PRJ-T',currency:'USD',status:'Draft'};
    const criteria=['Price','Quality','Delivery'].map(id=>({id,name:id+' for the complete supplier quotation',selected:true,
      direction:id==='Quality'?'benefit':'cost',unit:'units',minimum:'0',maximum:null}));
    const data={entries:{s1:{Price:price,Quality:'90',Delivery:'20'}},suppliers:[{id:'s1',name:'Synthetic Supplier A'}],
      criteria,context:'x'.repeat(64),revision:1,needs_review:false,ready:true};
    await page.route('**/api/projects**',route=>route.fulfill({json:route.request().url().endsWith('/matrix')?data:project}));
    await page.goto('/#/projects/p1/matrix');
    const table=page.getByRole('region',{name:'Evaluation matrix table'});
    const input=table.locator('input').first();
    await expect(input).toHaveValue(price);
    await table.focus();
    await page.keyboard.press('ArrowRight');
    if(await table.evaluate(el=>el.scrollWidth>el.clientWidth))
      await expect.poll(()=>table.evaluate(el=>el.scrollLeft)).toBeGreaterThan(0);
    await page.evaluate(()=>document.fonts.ready);
    await expect.poll(()=>table.evaluate(el=>{
      const cells=el.querySelectorAll('tbody td');
      const boundary=cells[0].getBoundingClientRect().right;
      return [...cells].slice(1).every(cell=>{
        const rect=cell.getBoundingClientRect();
        return rect.right<=boundary+1 || rect.left>=boundary-1;
      });
    })).toBe(true);
    await input.focus();
    await expect.poll(()=>input.evaluate(el=>{
      const first=el.closest('tr')!.cells[0].getBoundingClientRect();
      const box=el.getBoundingClientRect();
      return first.right<=box.left && box.right<=el.closest('.matrix-table')!.getBoundingClientRect().right+1;
    })).toBe(true);
    await expect.poll(()=>input.evaluate(el=>el.scrollWidth<=el.clientWidth+1)).toBe(true);
    await expect(input).toHaveValue(price);
    await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBe(0);
    if(process.env.SSDSS_QA_SCREENS)await page.screenshot({path:process.env.SSDSS_QA_SCREENS+'/price-'+width+'.png',fullPage:true});
    await input.fill('9876543210'+price);
    await expect(table.locator('.full-amount')).toContainText('9876543210'+price);
    await expect.poll(()=>table.locator('.full-amount').evaluate(el=>el.scrollWidth<=el.clientWidth+1)).toBe(true);
  });
}
