import {test,expect} from './fixtures';

const png=Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/YuoAAAAASUVORK5CYII=','base64');
const original={id:'00000000-0000-4000-8000-000000000001',username:'test-admin',display_name:'Test Administrator',role:'administrator',active:true,must_change:false,updated_at:'2026-11-19T00:00:00Z',photo_version:null as string|null};

test.beforeEach(async({page})=>{
 let user={...original},photo:Buffer|null=null,signed=true,version=0;
 await page.route('**/api/projects',route=>route.fulfill({json:[]}));
 await page.route('**/api/auth/users',route=>route.fulfill({json:{users:[]}}));
 await page.route('**/api/auth/session',route=>route.fulfill({json:{user:signed?user:null,csrf_token:signed?'a'.repeat(64):null,setup_required:false}}));
 await page.route('**/api/auth/login',route=>{signed=true;return route.fulfill({json:{user,csrf_token:'a'.repeat(64),setup_required:false}});});
 await page.route('**/api/auth/logout',route=>{signed=false;return route.fulfill({status:204});});
 await page.route('**/api/profile**',route=>{
  const request=route.request(),path=new URL(request.url()).pathname;
  if(path==='/api/profile/photo'){
   if(request.method()==='GET')return photo?route.fulfill({contentType:'image/png',body:photo}):route.fulfill({status:404});
   if(request.method()==='DELETE'){photo=null;user={...user,photo_version:null};return route.fulfill({json:user});}
   photo=request.postDataBuffer();user={...user,photo_version:String(++version)};return route.fulfill({json:user});
  }
  if(request.method()==='PUT'){const body=request.postDataJSON();user={...user,display_name:body.display_name.trim(),updated_at:'2026-11-20T00:00:00Z'};}
  return route.fulfill({json:user});
 });
});

test('profile loading reports a missing endpoint and retries successfully',async({page})=>{
 let unavailable=true;
 await page.route('**/api/profile',route=>unavailable
  ?route.fulfill({status:404,json:{detail:'Not Found'}})
  :route.fulfill({json:original}));
 await page.goto('/#/profile');
 await expect(page.getByRole('alert')).toContainText('Profile information could not be loaded: Not Found');
 await expect(page.getByRole('heading',{name:'Personal Information'})).toHaveCount(0);
 unavailable=false;
 await page.getByRole('button',{name:'Try again'}).click();
 await expect(page.getByRole('heading',{name:'Personal Information'})).toBeVisible();
 await expect(page.getByRole('alert')).toHaveCount(0);
});

test('both account menus support keyboard, outside clicks and profile actions',async({page})=>{
 await page.goto('/#/dashboard');
 const header=page.getByRole('button',{name:'Account menu',exact:true}),sidebar=page.getByRole('button',{name:'Sidebar account menu'}),menu=page.getByRole('menu',{name:'Account options'});
 await header.click();await expect(menu).toBeVisible();await expect(menu).toContainText('Test Administrator');await expect(menu).toContainText('Administrator');
 await expect(menu.getByRole('menuitem',{name:'My Profile'})).toBeFocused();
 await page.keyboard.press('ArrowDown');await expect(menu.getByRole('menuitem',{name:'Change Profile Photo'})).toBeFocused();
 await page.keyboard.press('End');await expect(menu.getByRole('menuitem',{name:'Sign Out'})).toBeFocused();
 await page.keyboard.press('Escape');await expect(menu).toHaveCount(0);await expect(header).toBeFocused();
 await sidebar.click();await expect(menu).toContainText('Test Administrator');await header.click();await expect(page.getByRole('menu')).toHaveCount(1);await expect(header).toHaveAttribute('aria-expanded','true');
 await page.getByRole('heading',{name:'Dashboard',exact:true}).click();await expect(menu).toHaveCount(0);
 await header.click();await header.click();await expect(menu).toHaveCount(0);
 await sidebar.click();await menu.getByRole('menuitem',{name:'Account Settings'}).click();await expect(page).toHaveURL(/#\/profile\/security$/);
 await expect(page.getByRole('heading',{name:'Account Security'})).toBeFocused();
 await header.click();await menu.getByRole('menuitem',{name:'Change Profile Photo'}).click();await expect(page.getByRole('heading',{name:'Profile Photograph'})).toBeFocused();
 await header.click();await menu.getByRole('menuitem',{name:'My Profile'}).click();await expect(page.getByRole('heading',{name:'My Profile'})).toBeVisible();
 await expect(page.getByRole('navigation',{name:'Breadcrumb'})).toContainText('My Profile');
 await expect(page.getByRole('navigation',{name:'Main navigation'}).locator('[aria-current="page"]')).toHaveCount(0);
});

test('photo preview, save, replace, refresh, sign-in and remove stay synchronized',async({page})=>{
 await page.goto('/#/profile');
 const input=page.getByLabel('Select profile photograph'),profile=page.locator('.profile-page');
 await expect(profile.getByText('TE',{exact:true})).toBeVisible();
 await input.setInputFiles({name:'invalid.svg',mimeType:'image/svg+xml',buffer:Buffer.from('<svg/>')});
 await expect(page.getByRole('alert')).toContainText('Select a JPG, PNG or WebP');
 await input.setInputFiles({name:'large.png',mimeType:'image/png',buffer:Buffer.alloc(2*1024*1024+1)});
 await expect(page.getByRole('alert')).toContainText('must not exceed 2 MB');
 await input.setInputFiles({name:'synthetic.png',mimeType:'image/png',buffer:png});
 await expect(profile.getByText('Preview: synthetic.png')).toBeVisible();
 await page.getByRole('button',{name:'Cancel Photo'}).click();await expect(profile.getByText('TE',{exact:true})).toBeVisible();
 await input.setInputFiles({name:'synthetic.png',mimeType:'image/png',buffer:png});
 await page.getByRole('button',{name:'Save Photo'}).click();await expect(page.getByRole('status')).toContainText('photograph saved');
 await expect(page.locator('.account-control-header img')).toBeVisible();await expect(page.locator('.account-control-sidebar img')).toBeVisible();await expect(profile.locator('img')).toBeVisible();
 await page.getByRole('button',{name:'Account menu',exact:true}).click();await expect(page.getByRole('menu').locator('img')).toBeVisible();await page.keyboard.press('Escape');
 await input.setInputFiles({name:'replacement.png',mimeType:'image/png',buffer:png});await page.getByRole('button',{name:'Save Photo'}).click();
 await expect(page.locator('.account-control-header img')).toHaveAttribute('src',/v=2$/);
 await page.reload();await expect(page.locator('.account-control-header img')).toHaveAttribute('src',/v=2$/);
 await page.getByRole('button',{name:'Account menu',exact:true}).click();await page.getByRole('menuitem',{name:'Sign Out'}).click();await expect(page.getByRole('heading',{name:'Sign in'})).toBeVisible();
 await page.getByLabel('Username',{exact:true}).fill('test-admin');await page.getByLabel('Password',{exact:true}).fill(crypto.randomUUID());await page.getByRole('button',{name:'Sign in',exact:true}).click();
 await expect(page.locator('.account-control-header img')).toHaveAttribute('src',/v=2$/);
 await page.getByRole('button',{name:'Remove Photo'}).click();await expect(page.getByRole('status')).toContainText('photograph removed');
 await expect(page.locator('.account-control-header img')).toHaveCount(0);await expect(page.locator('.account-control-sidebar img')).toHaveCount(0);await expect(profile.locator('img')).toHaveCount(0);
});

test('profile name updates account controls and protects read-only fields',async({page})=>{
 await page.goto('/#/profile');
 for(const name of ['Username','Account role','Account status'])await expect(page.getByLabel(new RegExp(name))).toHaveAttribute('readonly','');
 const displayName=page.getByLabel('Display name',{exact:true});
 await displayName.fill('Unsaved name');await page.getByRole('button',{name:'Cancel',exact:true}).click();await expect(displayName).toHaveValue('Test Administrator');
 await displayName.fill('Synthetic Updated');await page.getByRole('button',{name:'Save Changes'}).click();await expect(page.getByRole('status')).toHaveText('Profile updated successfully.');
 await expect(page.getByRole('button',{name:'Account menu',exact:true})).toContainText('Synthetic Updated');
 await expect(page.getByRole('button',{name:'Sidebar account menu'})).toContainText('Synthetic Updated');
 await page.reload();await expect(displayName).toHaveValue('Synthetic Updated');
 await page.getByRole('button',{name:'Change Password'}).click();await expect(page.getByLabel('Current password')).toBeVisible();
});

for(const width of [1440,1024,768,375,320])test(`account menus and profile fit ${width}px`,async({page})=>{
 await page.setViewportSize({width,height:700});await page.goto('/#/profile');
 const header=page.getByRole('button',{name:'Account menu',exact:true}),menu=page.getByRole('menu',{name:'Account options'});
 await header.click();await expect(menu).toBeVisible();
 const box=await menu.boundingBox();expect(box!.x).toBeGreaterThanOrEqual(0);expect(box!.x+box!.width).toBeLessThanOrEqual(width);expect(box!.y+box!.height).toBeLessThanOrEqual(700);
 await page.keyboard.press('Escape');
 if(width>700){
  await page.getByRole('button',{name:'Collapse sidebar'}).click();
  const sidebar=page.getByRole('button',{name:'Sidebar account menu'});
  await page.getByRole('navigation',{name:'Main navigation'}).getByRole('button',{name:'User Accounts'}).focus();await page.keyboard.press('Tab');await expect(sidebar).toBeFocused();
  await expect(page.locator('#sidebar-account-tooltip')).toBeVisible();
  await sidebar.click();await expect(menu).toBeVisible();const side=await menu.boundingBox();expect(side!.x+side!.width).toBeLessThanOrEqual(width);expect(side!.y).toBeGreaterThanOrEqual(0);expect(side!.y+side!.height).toBeLessThanOrEqual(700);
 }
 await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBeLessThanOrEqual(1);
});
