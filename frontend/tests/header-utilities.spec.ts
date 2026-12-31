import {test,expect} from './fixtures';

const help='Help & Getting Started';
const feedback='Feedback & Support';

for(const width of [320,375,390,768,1024,1440,1920]){
  test('header utilities fit and support hover and keyboard at '+width,async({page})=>{
    await page.setViewportSize({width,height:900});
    await page.goto('/#/help');
    const header=page.getByRole('banner');
    const sidebar=page.getByRole('navigation',{name:'Main navigation'});
    const button=(name:string)=>header.getByRole('button',{name,exact:true});
    const tip=header.getByRole('tooltip');
    await expect(button(help)).toHaveAttribute('aria-current','page');
    await expect(sidebar.getByRole('button',{name:'Feedback Management'})).toBeVisible();
    await page.evaluate(()=>document.fonts.ready);
    const controls=header.locator('.sidebar-toggle:visible,.top-search,.workspace-trigger,.header-utility button,.account-control-header');
    const boxes=await controls.evaluateAll(elements=>elements.map(el=>el.getBoundingClientRect().toJSON()));
    expect(boxes).toHaveLength(width>700?6:5);
    for(const [index,box] of boxes.entries()){
      expect(box.left).toBeGreaterThanOrEqual(index?boxes[index-1].right:0);
      expect(box.right).toBeLessThanOrEqual(width);
    }
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    for(const name of [help,feedback]){
      await expect(sidebar.getByRole('button',{name,exact:true})).toHaveCount(0);
      const target=button(name);
      await expect(target.locator('svg')).toBeVisible();
      const bounds=(await target.boundingBox())!;
      expect(Math.min(bounds.width,bounds.height)).toBeGreaterThanOrEqual(44);
      await target.hover();
      await expect(tip).toHaveText(name);
      const rect=(await tip.boundingBox())!;
      expect(rect.x).toBeGreaterThanOrEqual(0);
      expect(rect.x+rect.width).toBeLessThanOrEqual(width);
      expect(rect.y).toBeGreaterThanOrEqual(Math.max(...boxes.map(b=>b.bottom)));
      await page.mouse.move(0,0);
      await expect(tip).toHaveCount(0);
    }
    await button('Shared Workspace').focus();
    for(const name of [help,feedback]){
      await page.keyboard.press('Tab');
      await expect(button(name)).toBeFocused();
      await expect(button(name)).toHaveCSS('outline-style','solid');
      await expect(tip).toHaveText(name);
      if(name===help){
        await page.keyboard.press('Escape');
        await expect(tip).toHaveCount(0);
        await expect(button(help)).toBeFocused();
      }
    }
    await page.keyboard.press('Tab');
    await expect(button('Account menu')).toBeFocused();
    await expect(tip).toHaveCount(0);
    await page.keyboard.press('Shift+Tab');
    await page.keyboard.press('Enter');
    await expect(page.getByRole('heading',{name:feedback})).toBeVisible();
    await expect(button(feedback)).toHaveAttribute('aria-current','page');
    await page.reload();
    await expect(page.getByLabel('Subject *')).toBeVisible();
    await page.goBack();
    await expect(page.getByRole('heading',{name:help})).toBeVisible();
    await page.goForward();
    await expect(page.getByLabel('Subject *')).toBeVisible();
  });
}

test('tabbing from the workspace menu reaches the utilities and account menu',async({page})=>{
  // A viewport change can move a sidebar preload target under the pointer.
  await page.route('**/api/workspace/**',route=>route.fulfill({json:{projects:[],suppliers:[],templates:[],reports:[]}}));
  await page.route('**/api/auth/users',route=>route.fulfill({json:{users:[]}}));
  await page.goto('/#/help');
  const button=(name:string)=>page.getByRole('banner').getByRole('button',{name,exact:true});
  for(const width of [320,768,1440]){
    await page.setViewportSize({width,height:900});
    await button('Shared Workspace').click();
    await expect(page.getByRole('menuitem',{name:'Dashboard'})).toBeFocused();
    await page.keyboard.press('End');
    await page.keyboard.press('Tab');
    await expect(button(help)).toBeFocused();
    await expect(page.getByRole('menu')).toHaveCount(0);
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');
    await page.keyboard.press('Enter');
    await expect(page.getByRole('menuitem',{name:'My Profile'})).toBeFocused();
    await page.keyboard.press('Escape');
    await expect(button('Account menu')).toBeFocused();
  }
});

test('tabbing out of mobile search clears the overlay before reaching Help',async({page})=>{
  await page.setViewportSize({width:320,height:844});
  await page.route('**/api/search?**',route=>route.fulfill({json:{projects:[],suppliers:[],evaluations:[],reports:[]}}));
  await page.goto('/#/help');
  await page.getByRole('button',{name:'Open search'}).click();
  await page.getByRole('combobox').fill('Synthetic');
  await expect(page.getByText('No matching records found.')).toBeVisible();
  await page.getByRole('button',{name:'Close search'}).focus();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('button',{name:'Shared Workspace',exact:true})).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('button',{name:help})).toBeFocused();
  await expect(page.getByRole('listbox')).toHaveCount(0);
  await expect(page.getByRole('combobox')).toBeHidden();
});

test('leaving a feedback draft requires confirmation via Help',async({page})=>{
  await page.goto('/#/feedback');
  const subject=page.getByLabel('Subject *');
  await subject.fill('Synthetic draft');
  const openHelp=page.getByRole('button',{name:help});
  const prompts:string[]=[];
  page.on('dialog',async dialog=>{
    prompts.push(dialog.message());
    if(prompts.length===1)await dialog.dismiss();else await dialog.accept();
  });
  await page.getByRole('button',{name:feedback}).click();
  expect(prompts).toEqual([]);
  await openHelp.click();
  await expect(subject).toHaveValue('Synthetic draft');
  await openHelp.click();
  await expect(page).toHaveURL(/#\/help$/);
  expect(prompts).toEqual(Array(2).fill('Discard your unsaved changes?'));
});

test.describe('customer touch navigation',()=>{
  test.use({hasTouch:true,viewport:{width:320,height:800}});
  for(const plan of ['free','professional','business','enterprise']){
    test(plan+' customers reach both pages without management access',async({page})=>{
      const user={id:'u1',username:'customer',display_name:'Synthetic customer',workspace_id:'w1',
        role:plan==='professional'?'approver':'officer',active:true,must_change:false,owner:plan==='business'};
      await page.route('**/api/auth/session',route=>route.fulfill({json:{user,setup_required:false}}));
      await page.route('**/api/billing',route=>route.fulfill({json:{subscription:{plan,features:[]},can_manage_team:user.owner}}));
      await page.goto('/#/feedback-management');
      await expect(page.getByRole('alert')).toHaveText('System administrator access required.');
      await expect(page.getByRole('button',{name:'Feedback Management'})).toHaveCount(0);
      for(const name of [help,feedback]){
        await page.getByRole('button',{name,exact:true}).tap();
        await expect(page.getByRole('heading',{name})).toBeVisible();
        await expect(page.getByRole('banner').getByRole('tooltip')).toHaveCount(0);
      }
      await expect(page.getByLabel('Message *')).toBeVisible();
    });
  }
});
