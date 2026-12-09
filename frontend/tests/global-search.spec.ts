import {test,expect} from './fixtures';

const project={id:'p1',reference:'PRJ-000001',name:'Synthetic project',currency:'USD',category:'IT',estimated_budget:null,target_date:null,description:'',status:'Draft',updated_at:'2026-11-19T00:00:00Z'};
const item={name:'Synthetic project',reference:project.reference,project_id:'p1',record_id:'p1'};
const results={
 projects:[item],
 suppliers:[{...item,name:'Synthetic supplier',project_name:project.name,record_id:'s1'}],
 evaluations:[{...item,record_id:'e1'}],
 reports:[{...item,name:'Decision report v1',project_name:project.name,record_id:'r1'}],
};

test.beforeEach(async({page})=>{
 await page.route('**/api/projects**',route=>{
  const path=new URL(route.request().url()).pathname;
  if(path==='/api/projects')return route.fulfill({json:[project]});
  if(path==='/api/projects/p1')return route.fulfill({json:project});
  if(path.endsWith('/suppliers'))return route.fulfill({json:[]});
  return route.fulfill({status:404,json:{detail:'Synthetic data unavailable'}});
 });
 await page.route('**/api/workspace/**',route=>route.fulfill({json:{projects:[],suppliers:[],templates:[],reports:[]}}));
 await page.route('**/api/auth/users',route=>route.fulfill({json:{users:[]}}));
});

test('debounces, groups results, navigates by keyboard and clears the query',async({page})=>{
 const requests:string[]=[];
 await page.route('**/api/search?**',route=>{requests.push(new URL(route.request().url()).searchParams.get('q')??'');return route.fulfill({json:results});});
 await page.goto('/#/dashboard');
 const input=page.getByRole('combobox',{name:'Search SSDSS'});
 await input.fill('s');await page.waitForTimeout(400);expect(requests).toEqual([]);
 await input.fill('syn');await input.fill('synthetic');
 await expect(page.getByRole('listbox',{name:'Search results'})).toBeVisible();
 await expect(page.getByRole('option')).toHaveCount(4);
 expect(requests).toEqual(['synthetic']);
 for(const name of ['Purchasing Projects','Suppliers','Evaluations','Reports'])await expect(page.getByRole('group',{name})).toBeVisible();
 await input.press('ArrowDown');await expect(page.getByRole('option').first()).toHaveAttribute('aria-selected','true');
 await input.press('Enter');await expect(page).toHaveURL(/#\/projects\/p1$/);await expect(input).toHaveValue('');
 await expect(page.getByRole('listbox')).toHaveCount(0);
});

test('failure, retry, empty results and clear remain distinct',async({page})=>{
 let fail=true;
 await page.route('**/api/search?**',route=>fail?route.fulfill({status:503,json:{detail:'private details'}}):route.fulfill({json:{projects:[],suppliers:[],evaluations:[],reports:[]}}));
 await page.goto('/#/dashboard');const input=page.getByRole('combobox',{name:'Search SSDSS'});
 await input.fill('none');await expect(page.getByRole('alert')).toHaveText(/Search could not be completed/);
 await expect(page.getByRole('alert')).not.toContainText('private details');
 fail=false;await page.getByRole('button',{name:'Retry'}).click();await expect(page.getByText('No matching records found.')).toBeVisible();
 await page.getByRole('button',{name:'Clear search'}).click();await expect(input).toHaveValue('');await expect(page.getByRole('listbox')).toHaveCount(0);
});

test('outdated responses do not replace newer results',async({page})=>{
 await page.route('**/api/search?**',async route=>{
  const term=new URL(route.request().url()).searchParams.get('q');
  if(term==='older')await new Promise(resolve=>setTimeout(resolve,900));
  await route.fulfill({json:term==='older'?{...results,projects:[{...item,name:'Old result'}]}:results}).catch(()=>{});
 });
 await page.goto('/#/dashboard');const input=page.getByRole('combobox',{name:'Search SSDSS'});
 await input.fill('older');await page.waitForTimeout(400);await input.fill('newer');
 await expect(page.getByRole('option',{name:/Synthetic project/}).first()).toBeVisible();
 await page.waitForTimeout(1000);await expect(page.getByText('Old result')).toHaveCount(0);
});

for(const [name,path,sidebar] of [
 ['Synthetic supplier','/projects/p1/suppliers','Suppliers'],
 ['Synthetic project','/projects/p1/rankings','Evaluations'],
 ['Decision report v1','/projects/p1/reports/r1','Reports'],
] as const)test(`search opens the ${sidebar} project context`,async({page})=>{
 await page.route('**/api/search?**',route=>route.fulfill({json:results}));
 await page.goto('/#/dashboard');await page.getByRole('combobox',{name:'Search SSDSS'}).fill('synthetic');
 const group=page.getByRole('group',{name:sidebar});
 await group.getByRole('option',{name:new RegExp(name)}).click();
 await expect(page).toHaveURL(new RegExp(`#${path}$`));
 await expect(page.getByRole('navigation',{name:'Main navigation'}).getByRole('button',{name:sidebar,exact:true})).toHaveAttribute('aria-current','page');
 await expect(page.getByRole('navigation',{name:'Breadcrumb'})).toContainText('Purchasing Projects');
});

test('search navigation preserves the existing unsaved criteria warning',async({page})=>{
 await page.route('**/api/projects/p1/criteria',route=>route.fulfill({json:{currency:'USD',revision:1,configuration:{criteria:[{id:'price',name:'Price',unit:'USD',direction:'cost',selected:true,minimum:null,maximum:null},{id:'quality',name:'Quality',unit:'points',direction:'benefit',selected:true,minimum:null,maximum:null}],mandatory_checks:[],maximum_price:null}}}));
 await page.route('**/api/search?**',route=>route.fulfill({json:results}));
 await page.goto('/#/projects/p1/criteria');await page.getByLabel('Criterion Name').fill('Changed');
 await expect(page.getByText('Unsaved changes.')).toBeVisible();
 page.once('dialog',dialog=>dialog.dismiss());
 await page.getByRole('combobox',{name:'Search SSDSS'}).fill('synthetic');
 await page.getByRole('group',{name:'Purchasing Projects'}).getByRole('option').click();
 await expect(page).toHaveURL(/#\/projects\/p1\/criteria$/);await expect(page.getByLabel('Criterion Name')).toHaveValue('Changed');
});

test('workspace and account menus are mutually exclusive and shortcuts respect roles',async({page})=>{
 await page.goto('/#/dashboard');
 const trigger=page.getByRole('button',{name:'Shared Workspace',exact:true});
 await trigger.click();const menu=page.getByRole('menu',{name:'Shared Workspace options'});
 await expect(menu).toContainText('Test Administrator');await expect(menu).toContainText('Administrator');
 await expect(menu.getByRole('menuitem',{name:'Dashboard'})).toBeFocused();
 await page.keyboard.press('ArrowDown');await expect(menu.getByRole('menuitem',{name:'Purchasing Projects'})).toBeFocused();
 await page.keyboard.press('Escape');await expect(trigger).toBeFocused();
 await trigger.click();await page.getByRole('button',{name:'Account menu',exact:true}).click();
 await expect(menu).toHaveCount(0);await expect(page.getByRole('menu',{name:'Account options'})).toBeVisible();
 await trigger.click();await expect(page.getByRole('menu',{name:'Account options'})).toHaveCount(0);
 await menu.getByRole('menuitem',{name:'User Accounts'}).click();await expect(page).toHaveURL(/#\/accounts$/);
});

test('officers do not see the account management shortcut',async({page})=>{
 await page.route('**/api/auth/session',route=>route.fulfill({json:{user:{id:'u1',username:'officer',display_name:'Synthetic Officer',role:'officer',active:true,must_change:false,updated_at:project.updated_at},csrf_token:'a'.repeat(64),setup_required:false}}));
 await page.goto('/#/dashboard');await page.getByRole('button',{name:'Shared Workspace',exact:true}).click();
 await expect(page.getByRole('menuitem',{name:'User Accounts'})).toHaveCount(0);
 await expect(page.getByRole('menu',{name:'Shared Workspace options'})).toContainText('Synthetic Officer');
});

for(const width of [1440,1024,768,375,320])test(`search and workspace fit ${width}px`,async({page})=>{
 await page.setViewportSize({width,height:850});await page.route('**/api/search?**',route=>route.fulfill({json:results}));await page.goto('/#/dashboard');
 if(width<768)await page.getByRole('button',{name:'Open search'}).click();
 await page.getByRole('combobox',{name:'Search SSDSS'}).fill('synthetic');
 const list=page.getByRole('listbox',{name:'Search results'});await expect(list.getByRole('option')).toHaveCount(4);
 const box=await list.boundingBox();expect(box!.x).toBeGreaterThanOrEqual(0);expect(box!.x+box!.width).toBeLessThanOrEqual(width);
 await page.keyboard.press('Escape');
 if(width<768)await page.getByRole('button',{name:'Close search'}).click();
 await page.getByRole('button',{name:'Shared Workspace',exact:true}).click();
 const menu=page.getByRole('menu',{name:'Shared Workspace options'});await expect(menu).toBeVisible();
 const menuBox=await menu.boundingBox();expect(menuBox!.x).toBeGreaterThanOrEqual(0);expect(menuBox!.x+menuBox!.width).toBeLessThanOrEqual(width);
 await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBeLessThanOrEqual(1);
});

test('mobile search and workspace remain visible in a short viewport',async({page})=>{
 await page.setViewportSize({width:320,height:320});
 await page.route('**/api/search?**',route=>route.fulfill({json:results}));
 await page.goto('/#/dashboard');await page.getByRole('button',{name:'Open search'}).click();
 await page.getByRole('combobox',{name:'Search SSDSS'}).fill('synthetic');
 const list=page.getByRole('listbox',{name:'Search results'});await expect(list.getByRole('option')).toHaveCount(4);
 const searchBox=await list.boundingBox();expect(searchBox!.y+searchBox!.height).toBeLessThanOrEqual(320);
 await page.getByRole('button',{name:'Close search'}).click();
 await page.getByRole('button',{name:'Shared Workspace',exact:true}).click();
 const menu=page.getByRole('menu',{name:'Shared Workspace options'});await expect(menu).toBeVisible();
 const menuBox=await menu.boundingBox();expect(menuBox!.y).toBeGreaterThanOrEqual(0);expect(menuBox!.y+menuBox!.height).toBeLessThanOrEqual(320);
});
