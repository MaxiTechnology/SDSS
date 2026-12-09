import {test,expect} from './fixtures';

const project={id:'p1',reference:'PRJ-TEST',name:'Synthetic project',currency:'USD',category:'IT',estimated_budget:null,target_date:null,description:'',status:'Draft',updated_at:'2026-11-19T00:00:00Z'};
const destinations=[
  ['Dashboard','/dashboard'],['Purchasing Projects','/'],['Suppliers','/suppliers'],
  ['Criteria & Weighting','/criteria'],['Evaluations','/evaluations'],['Reports','/reports'],['User Accounts','/accounts'],
] as const;

test.beforeEach(async({page})=>{
  await page.route('**/api/projects**',route=>{
    const path=new URL(route.request().url()).pathname;
    if(path==='/api/projects')return route.fulfill({json:[project]});
    if(path.endsWith('/suppliers'))return route.fulfill({json:[]});
    return route.fulfill({json:project});
  });
  await page.route('**/api/workspace/**',route=>route.fulfill({json:{projects:[],suppliers:[],templates:[],reports:[]}}));
  await page.route('**/api/auth/users',route=>route.fulfill({json:{users:[]}}));
});

test('desktop sidebar toggles, shows keyboard tooltips, persists and keeps navigation functional',async({page})=>{
  await page.goto('/#/dashboard');
  const nav=page.getByRole('navigation',{name:'Main navigation'});
  const toggle=page.getByRole('button',{name:'Collapse sidebar'});
  await expect(toggle).toHaveAttribute('aria-expanded','true');
  await expect(page.getByRole('combobox',{name:'Search SSDSS'})).toBeVisible();
  expect(await toggle.evaluate(el=>el.nextElementSibling?.className)).toBe('top-search');
  const expanded=await page.locator('.workspace').boundingBox();
  await toggle.click();
  await expect(page.getByRole('button',{name:'Expand sidebar'})).toHaveAttribute('aria-expanded','false');
  const collapsed=await page.locator('.workspace').boundingBox();
  expect(collapsed!.width).toBeGreaterThan(expanded!.width);
  expect(collapsed!.x).toBeLessThan(expanded!.x);
  const suppliers=nav.getByRole('button',{name:'Suppliers',exact:true});
  await nav.getByRole('button',{name:'Dashboard',exact:true}).focus();
  await page.keyboard.press('Tab');await page.keyboard.press('Tab');
  await expect(suppliers).toBeFocused();
  const tooltip=page.locator('#nav-tooltip-2');
  await expect(tooltip).toBeVisible();
  await expect(tooltip).toHaveText('Suppliers');
  await expect(suppliers).toHaveAttribute('aria-describedby',await tooltip.getAttribute('id') as string);
  const tooltipBox=await tooltip.boundingBox();
  expect(tooltipBox!.x).toBeGreaterThanOrEqual(72);
  expect(tooltipBox!.x+tooltipBox!.width).toBeLessThanOrEqual(1440);
  await nav.getByRole('button',{name:'Reports',exact:true}).hover();
  await expect(page.locator('#nav-tooltip-5')).toBeVisible();
  await page.reload();
  await expect(page.getByRole('button',{name:'Expand sidebar'})).toBeVisible();
  await page.setViewportSize({width:375,height:850});
  await expect(nav.getByRole('button',{name:'Suppliers',exact:true})).toBeVisible();
  await page.setViewportSize({width:1440,height:1000});
  await expect(page.getByRole('button',{name:'Expand sidebar'})).toBeVisible();
  for(const [name,path] of destinations){
    await nav.getByRole('button',{name,exact:true}).click();
    await expect(page).toHaveURL(new RegExp(`#${path.replace('/','\\/')}$`));
    await expect(nav.getByRole('button',{name,exact:true})).toHaveAttribute('aria-current','page');
    await expect(nav.locator('[aria-current="page"]')).toHaveCount(1);
  }
  await page.getByRole('button',{name:'SSDSS Dashboard'}).click();
  await expect(page).toHaveURL(/#\/dashboard$/);
  await page.getByRole('button',{name:'Expand sidebar'}).click();
  await page.reload();
  await expect(page.getByRole('button',{name:'Collapse sidebar'})).toBeVisible();
});

test('breadcrumbs follow project routes and navigate to their ancestors',async({page})=>{
  await page.goto('/#/projects/p1/suppliers');
  const crumbs=page.getByRole('navigation',{name:'Breadcrumb'});
  const nav=page.getByRole('navigation',{name:'Main navigation'});
  await expect(crumbs.getByRole('button',{name:'PRJ-TEST'})).toBeVisible();
  await expect(crumbs.locator('[aria-current="page"]')).toHaveText('Add Suppliers');
  await expect(nav.getByRole('button',{name:'Purchasing Projects'})).toHaveAttribute('aria-current','page');
  await crumbs.getByRole('button',{name:'PRJ-TEST'}).click();
  await expect(page).toHaveURL(/#\/projects\/p1$/);
  await expect(crumbs.locator('[aria-current="page"]')).toHaveText('PRJ-TEST');
  await crumbs.getByRole('button',{name:'Purchasing Projects'}).click();
  await expect(page).toHaveURL(/#\/$/);
  await crumbs.getByRole('button',{name:'Dashboard'}).click();
  await expect(page).toHaveURL(/#\/dashboard$/);
  await expect(crumbs.locator('[aria-current="page"]')).toHaveText('Dashboard');
});

for(const width of [768,375,320])test(`navigation remains usable at ${width}px`,async({page})=>{
  await page.setViewportSize({width,height:850});
  await page.goto('/#/dashboard');
  const nav=page.getByRole('navigation',{name:'Main navigation'});
  if(width>700)await page.getByRole('button',{name:'Collapse sidebar'}).click();
  else await expect(page.getByRole('button',{name:'Collapse sidebar'})).toBeHidden();
  for(const [name] of destinations){
    await nav.getByRole('button',{name,exact:true}).click();
    await expect(nav.getByRole('button',{name,exact:true})).toHaveAttribute('aria-current','page');
    await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBeLessThanOrEqual(1);
  }
  await page.getByRole('button',{name:'SSDSS Dashboard'}).click();
  await expect(page).toHaveURL(/#\/dashboard$/);
});

for(const role of ['officer','approver'])test(`${role} cannot use account management from the sidebar`,async({page})=>{
  await page.route('**/api/auth/session',route=>route.fulfill({json:{user:{id:'u1',username:'synthetic',display_name:'Synthetic User',role,active:true,must_change:false,updated_at:project.updated_at},csrf_token:'a'.repeat(64),setup_required:false}}));
  await page.goto('/#/dashboard');
  const accounts=page.getByRole('navigation',{name:'Main navigation'}).getByRole('button',{name:'User Accounts'});
  await expect(accounts).toBeDisabled();
  await page.getByRole('button',{name:'Collapse sidebar'}).click();
  await expect(accounts).toBeDisabled();
  await expect(accounts).toHaveAttribute('title','Administrator access only');
  if(role==='approver')await expect(page.getByRole('button',{name:'Create Project'})).toBeDisabled();
});
