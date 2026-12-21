import {test,expect,type Page} from '@playwright/test';
import {readFile} from 'node:fs/promises';

async function signIn(page:Page){
 await page.goto('/#/');
 await page.getByLabel('Username',{exact:true}).fill('browser-admin');
 await page.getByLabel('Password',{exact:true}).fill(process.env.SDSS_BROWSER_TEST_PASSWORD!);
 await page.getByRole('button',{name:'Sign in',exact:true}).click();
 await page.getByRole('button',{name:'Account menu',exact:true}).click();
 await expect(page.getByRole('menuitem',{name:'Sign Out',exact:true})).toBeVisible();
 await page.keyboard.press('Escape');
}

test.describe.configure({mode:'serial'});
let projectPath='',manualReportURL='',ahpReportURL='';
function reportApi(url:string){const parts=new URL(url).hash.slice(1).split('/');return `/api/projects/${parts[2]}/decisions/${parts[4]}/report`;}

test('real browser journey: setup, evidence, price eligibility, matrix, scenario, decision and PDF',async({page})=>{
 await signIn(page);const request=page.context().request;
 const isolation=await request.get('/api/test-isolation');expect(await isolation.json()).toEqual({schema:process.env.SDSS_BROWSER_TEST_SCHEMA,ai_mode:'synthetic-provider-fixture',ai_calls:0});
 const empty=await request.get('/api/projects');expect(await empty.json()).toEqual([]);
 const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));
 await page.goto('/#/new');
 await page.getByLabel('Project Name').fill('Browser Journey — Synthetic');
 await page.getByLabel('Purchasing Category').selectOption('IT & Hardware');
 await page.getByLabel('Currency').selectOption('RUB');
 await page.getByLabel('Project Description').fill('Synthetic real-browser journey in isolated cloud storage.');
 await page.locator('form').getByRole('button',{name:'Create Project',exact:true}).click();
 await expect(page).toHaveURL(/#\/projects\/[0-9a-f-]+$/);
 await expect(page.getByRole('heading',{name:'Purchasing Project Details',exact:true})).toBeVisible();
 await expect(page.getByLabel('Project Name')).toBeDisabled();
 await page.reload();await expect(page.getByLabel('Project Name')).toHaveValue('Browser Journey — Synthetic');
 projectPath=new URL(page.url()).hash.slice(1);
 console.log('Saved project reopened from isolated cloud storage.');
 await page.getByRole('button',{name:'Continue to Add Suppliers',exact:false}).click();
 for(const name of ['Browser Supplier A','Browser Supplier B','Browser Supplier C']){
  await page.getByRole('button',{name:'+ Add Supplier',exact:true}).first().click();
  const dialog=page.getByRole('dialog');await dialog.getByLabel('Supplier Name').fill(name);
  await dialog.getByRole('button',{name:'Add Supplier',exact:true}).click();await expect(dialog).not.toBeVisible();
 }
 await page.getByRole('button',{name:'Continue to Criteria & Weights',exact:false}).click();
 await page.getByLabel('Enforce a maximum acceptable total price').check();
 await page.getByLabel('Maximum Total Price').fill('110');
 await page.getByRole('button',{name:'+ Add Mandatory Check',exact:true}).click();
 await page.getByLabel('Check Name',{exact:true}).fill('Synthetic document');
 await page.getByLabel('Pass Requirement').fill('Reviewer accepts the synthetic demonstration document.');
 await page.getByRole('button',{name:'Save Criteria',exact:true}).click();
 await expect(page.getByRole('status')).toContainText('saved');
 console.log('Three suppliers and mandatory criteria saved through the UI.');
 await page.getByRole('button',{name:'Continue to Manual Weighting',exact:false}).click();
 await page.getByRole('button',{name:'Distribute Equally',exact:true}).click();
 await page.getByLabel('I have reviewed these weights and approve their use for evaluation.').check();
 await page.getByRole('button',{name:'Approve Weights',exact:true}).click();
 await expect(page.getByText('Manual weights approved and saved.',{exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Continue to Eligibility Review',exact:false}).click();
 await expect(page.getByRole('button',{name:'Continue to Evaluation Matrix',exact:false})).toBeDisabled();
 for(const [suffix,price] of [['A','100'],['B','120'],['C','110']]){
  await page.getByRole('button',{name:`Review Browser Supplier ${suffix}`,exact:true}).click();
  const dialog=page.getByRole('dialog');
  await dialog.getByLabel('Link upload to requirement').selectOption({label:'Synthetic document'});
  await dialog.locator('input[type=file]').setInputFiles({name:`synthetic-${suffix}.txt`,mimeType:'text/plain',buffer:Buffer.from('Synthetic demonstration document only. Not a real certificate.\n')});
  await dialog.getByRole('button',{name:'Upload Document',exact:true}).click();
  await expect(dialog.getByRole('button',{name:`Download synthetic-${suffix}.txt`,exact:true})).toBeVisible();
  await dialog.getByLabel('Determination for Synthetic document').selectOption('passed');
  await dialog.getByLabel('Review notes for Synthetic document').fill('Reviewed uploaded synthetic demonstration text and accepted it.');
  await dialog.getByLabel('Supplier total price (RUB)').fill(price);
  await dialog.getByRole('button',{name:'Save Review',exact:true}).click();await expect(dialog).not.toBeVisible();
 }
 await expect(page.locator('tbody tr').filter({hasText:'Browser Supplier B'}).locator('.chip')).toHaveText('ineligible');
 await expect(page.locator('tbody tr').filter({hasText:'Browser Supplier C'}).locator('.chip')).toHaveText('eligible');
 console.log('Evidence uploaded; below/above/exact price eligibility verified.');
 await page.getByRole('button',{name:'Continue to Evaluation Matrix',exact:false}).click();
 await expect(page.getByRole('cell',{name:'Browser Supplier B',exact:true})).toHaveCount(0);
 for(const [name,values] of [['Browser Supplier A',['100','90','5','5','24']],['Browser Supplier C',['110','85','7','4','18']]] as const){
  for(const [i,criterion] of ['Price / Total Purchasing Cost','Product or Service Quality','Delivery Time','Supplier Reliability','Warranty'].entries())await page.getByLabel(`${name}: ${criterion}`,{exact:true}).fill(values[i]);
 }
 await page.getByRole('button',{name:'Save Matrix Draft',exact:true}).click();await expect(page.getByRole('status')).toContainText('Matrix saved');
 await page.getByRole('button',{name:'Calculate Rankings',exact:true}).click();
 await expect(page.locator('tbody tr')).toHaveCount(2);await expect(page.locator('tbody tr').first()).toContainText('Browser Supplier A');
 console.log('Eligible matrix saved and TOPSIS ranking calculated through the UI.');
 await page.getByRole('button',{name:'Run Sensitivity Analysis',exact:true}).click();
 for(const [name,value] of [['Price / Total Purchasing Cost','90'],['Product or Service Quality','3'],['Delivery Time','3'],['Supplier Reliability','2'],['Warranty','2']])await page.getByLabel(`${name} scenario weight`,{exact:true}).fill(value);
 await page.getByRole('button',{name:'Run Simulation',exact:true}).click();
 await page.getByLabel('Scenario name',{exact:true}).fill('Browser cost emphasis');
 await page.getByLabel('Scenario notes',{exact:true}).fill('Synthetic selected weight test; no automatic award.');
 await page.getByRole('button',{name:'Save Scenario',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Browser cost emphasis',exact:true})).toBeVisible();
 await page.reload();await expect(page.getByRole('heading',{name:'Browser cost emphasis',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Back to Rankings',exact:false}).click();
 await page.getByRole('button',{name:'Continue to Final Decision',exact:false}).click();
 await page.getByLabel('Decision reason',{exact:true}).fill('Synthetic approval: A ranked highest; B exceeded the maximum price.');
 await page.getByLabel('I have reviewed the ranking and confirm this purchasing decision.').check();
 await page.getByRole('button',{name:'Confirm Decision',exact:true}).click();
 await expect(page.getByText('Recommended supplier approved — version 1',{exact:true})).toBeVisible();
 await page.getByRole('button',{name:'View Decision Report',exact:true}).click();
 await expect(page.getByText('Selected supplier: Browser Supplier A',{exact:true})).toBeVisible();
 manualReportURL=page.url();
 await expect(page.getByText('Mandatory maximum price: 110',{exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'Download saved evidence: synthetic-A.txt',exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'Download saved evidence: synthetic-C.txt',exact:true})).toBeVisible();
 await expect(page.getByText('Scenario: Browser cost emphasis',{exact:false})).toBeVisible();
 const evidenceDownload=page.waitForEvent('download');await page.getByRole('button',{name:'Download saved evidence: synthetic-C.txt',exact:true}).click();
 const evidence=await evidenceDownload;expect(evidence.suggestedFilename()).toBe('synthetic-C.txt');
 await evidence.saveAs('test-results/live-evidence.txt');expect(await readFile('test-results/live-evidence.txt','utf-8')).toBe('Synthetic demonstration document only. Not a real certificate.\n');
 const download=page.waitForEvent('download');await page.getByRole('button',{name:'Download PDF',exact:true}).click();
 await (await download).saveAs('test-results/live-report.pdf');
 expect((await readFile('test-results/live-report.pdf')).subarray(0,5).toString()).toBe('%PDF-');
 await page.reload();await expect(page.getByText('Scenario: Browser cost emphasis',{exact:false})).toBeVisible();
 await page.screenshot({path:'test-results/live-report.png',fullPage:true});
 await page.getByRole('navigation',{name:'Main navigation'}).getByRole('button',{name:'Dashboard',exact:true}).click();
 await expect(page.getByRole('button',{name:'All projects 1',exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'Approved 1',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Saved Report',exact:true}).click();
 await expect(page.getByText('Selected supplier: Browser Supplier A',{exact:true})).toBeVisible();
 expect(errors).toEqual([]);
});

async function recalculateAndRevise(page:any,version:number,reason:string){
 await page.getByRole('button',{name:'Continue to Eligibility Review',exact:false}).click();
 await page.getByRole('button',{name:'Continue to Evaluation Matrix',exact:false}).click();
 await expect(page.getByRole('button',{name:'Calculate Rankings',exact:true})).toBeDisabled();
 await page.getByRole('button',{name:'Recover Previous Values',exact:true}).click();
 await expect(page.getByLabel('Browser Supplier A: Price / Total Purchasing Cost',{exact:true})).toHaveValue('100');
 await page.getByRole('button',{name:'Save Matrix Draft',exact:true}).click();
 await expect(page.getByText('Matrix saved. All required values are provided.',{exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Calculate Rankings',exact:true}).click();
 await expect(page.locator('tbody tr').first()).toContainText('Browser Supplier A');
 await page.getByRole('button',{name:'Continue to Final Decision',exact:false}).click();
 await page.getByRole('button',{name:'Create a decision revision',exact:true}).click();
 await page.getByLabel('Revision reason',{exact:true}).fill(reason);
 await page.getByLabel('Decision reason',{exact:true}).fill('Synthetic browser verification of the approved weighting method.');
 await page.getByLabel('I have reviewed the ranking and confirm this purchasing decision.').check();
 await page.getByRole('button',{name:'Confirm Decision',exact:true}).click();
 await expect(page.getByText(`Recommended supplier approved — version ${version}`,{exact:true})).toBeVisible();
 await page.getByRole('button',{name:'View Decision Report',exact:true}).click();
 await expect(page.getByText('Selected supplier: Browser Supplier A',{exact:true})).toBeVisible();
}

async function pdf(page:any,path:string){
 const download=page.waitForEvent('download');await page.getByRole('button',{name:'Download PDF',exact:true}).click();
 await (await download).saveAs(path);expect((await readFile(path)).subarray(0,5).toString()).toBe('%PDF-');
}

test('real AHP journey: inconsistent comparisons blocked, approval, recovery, revised decision and PDF',async({page})=>{
 await signIn(page);const request=page.context().request;
 const manualBefore=await (await request.get(reportApi(manualReportURL))).json();
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('/#'+projectPath+'/weights/manual');
 await page.getByRole('button',{name:'Use AHP Pairwise Weighting',exact:true}).click();
 const comparisons=page.getByRole('region',{name:'AHP comparisons table'}).first().locator('select');
 await expect(comparisons).toHaveCount(10);
 for(const select of await comparisons.all())await select.selectOption('1');
 await page.getByLabel('Price / Total Purchasing Cost compared with Product or Service Quality',{exact:true}).selectOption('9');
 await page.getByLabel('Price / Total Purchasing Cost compared with Delivery Time',{exact:true}).selectOption('1/9');
 await page.getByLabel('Product or Service Quality compared with Delivery Time',{exact:true}).selectOption('9');
 await page.getByRole('button',{name:'Calculate AHP Weights',exact:true}).click();
 await expect(page.getByText('Above 0.10.',{exact:false})).toBeVisible();
 await expect(page.getByRole('button',{name:'Approve AHP Weights',exact:true})).toBeDisabled();
 const criteria=['Price / Total Purchasing Cost','Product or Service Quality','Delivery Time','Supplier Reliability','Warranty'];
 const importance=[4,2,2,1,1];
 for(let i=0;i<criteria.length;i++)for(let j=i+1;j<criteria.length;j++)await page.getByLabel(`${criteria[i]} compared with ${criteria[j]}`,{exact:true}).selectOption(String(importance[i]/importance[j]));
 await page.getByRole('button',{name:'Calculate AHP Weights',exact:true}).click();
 await expect(page.getByText('Within the 0.10 limit.',{exact:false})).toBeVisible();
 await page.getByLabel('I reviewed the comparisons and weights and approve their use.').check();
 await page.getByRole('button',{name:'Approve AHP Weights',exact:true}).click();
 await expect(page.getByText('AHP weights are approved.',{exact:true})).toBeVisible();
 await page.reload();await expect(page.getByText('AHP weights are approved.',{exact:true})).toBeVisible();
 console.log('AHP inconsistent judgments blocked; consistent weights approved and reopened.');
 await recalculateAndRevise(page,2,'Approved AHP comparisons and recalculated.');
 await expect(page.getByText('AHP pairwise weighting (approved)',{exact:true})).toBeVisible();
 await expect(page.getByText('AHP consistency: CR 0.000000',{exact:false})).toBeVisible();
 ahpReportURL=page.url();await pdf(page,'test-results/live-ahp-report.pdf');
 await page.reload();await expect(page.getByText('AHP pairwise weighting (approved)',{exact:true})).toBeVisible();
 expect(await (await request.get(reportApi(manualReportURL))).json()).toEqual(manualBefore);
 await page.screenshot({path:'test-results/live-ahp-report.png',fullPage:true});
 expect(errors).toEqual([]);
 console.log('AHP decision version 2 and PDF saved; manual report preserved.');
});

test('real AI workflow with synthetic provider: consent, outage retry, adjustment, approval and PDF provenance',async({page})=>{
 await signIn(page);const request=page.context().request;
 const api='/api'+projectPath;
 const ahpBefore=await (await request.get(reportApi(ahpReportURL))).json();
 const manualBefore=await (await request.get(reportApi(manualReportURL))).json();
 const activeBefore=await (await request.get(api+'/weights/manual')).json();
 const rankingBefore=await (await request.get(api+'/rankings')).json();
 expect(activeBefore.method).toBe('ahp');expect(rankingBefore.stale).toBe(false);
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('/#'+projectPath+'/weights/ahp');
 await page.getByRole('button',{name:'Use AI Weight Suggestions',exact:true}).click();
 await page.getByLabel('Purchasing priorities',{exact:true}).fill('Synthetic priorities: favor price while retaining quality and delivery.');
 await expect(page.getByRole('button',{name:'Request AI Suggestion',exact:true})).toBeDisabled();
 expect((await (await request.get('/api/test-isolation')).json()).ai_calls).toBe(0);
 await page.getByLabel('I agree to send the listed context and my priority notes to Cloudflare for a suggestion.').check();
 await page.getByRole('button',{name:'Request AI Suggestion',exact:true}).click();
 await expect(page.getByRole('alert')).toContainText('Synthetic provider outage');
 await expect(page.getByLabel('Purchasing priorities',{exact:true})).toHaveValue('Synthetic priorities: favor price while retaining quality and delivery.');
 await page.getByRole('button',{name:'Request AI Suggestion',exact:true}).click();
 await expect(page.getByLabel('AI weight for Price / Total Purchasing Cost',{exact:true})).toHaveValue('40.00');
 expect((await (await request.get('/api/test-isolation')).json()).ai_calls).toBe(2);
 const activeAfter=await (await request.get(api+'/weights/manual')).json();
 expect(activeAfter.method).toBe('ahp');expect(activeAfter.weights).toEqual(activeBefore.weights);
 expect(await (await request.get(api+'/rankings')).json()).toEqual(rankingBefore);
 await page.getByLabel('AI weight for Price / Total Purchasing Cost',{exact:true}).fill('45');
 await page.getByLabel('I reviewed the AI explanations and these weights and approve their use.').check();
 await expect(page.getByText('Total Weight: 105.00%',{exact:false})).toBeVisible();
 await expect(page.getByRole('button',{name:'Approve AI Weights',exact:true})).toBeDisabled();
 await page.getByLabel('AI weight for Product or Service Quality',{exact:true}).fill('25');
 await page.getByLabel('AI review notes',{exact:true}).fill('Human reviewer adjusted the synthetic suggestion after review.');
 await page.getByLabel('I reviewed the AI explanations and these weights and approve their use.').check();
 await page.getByRole('button',{name:'Approve AI Weights',exact:true}).click();
 await expect(page.getByText('AI-assisted weights are approved.',{exact:true})).toBeVisible();
 await page.reload();await expect(page.getByLabel('AI weight for Price / Total Purchasing Cost',{exact:true})).toHaveValue('45.00');
 await expect(page.getByText('AI-assisted weights are approved.',{exact:true})).toBeVisible();
 console.log('AI consent, provider failure/retry and human-adjusted approval persisted without changing weights during generation.');
 await recalculateAndRevise(page,3,'Approved reviewed synthetic AI weights and recalculated.');
 await expect(page.getByText('AI-assisted weighting (approved)',{exact:true})).toBeVisible();
 await expect(page.getByText('synthetic-browser-fixture',{exact:false})).toBeVisible();
 await expect(page.getByText('Original AI weight: 40.00% · Approved weight: 45.00%',{exact:true})).toBeVisible();
 await pdf(page,'test-results/live-ai-report.pdf');
 await page.reload();await expect(page.getByText('AI-assisted weighting (approved)',{exact:true})).toBeVisible();
 expect(await (await request.get(reportApi(ahpReportURL))).json()).toEqual(ahpBefore);
 expect(await (await request.get(reportApi(manualReportURL))).json()).toEqual(manualBefore);
 await page.getByRole('navigation',{name:'Main navigation'}).getByRole('button',{name:'Dashboard',exact:true}).click();
 await expect(page.getByRole('button',{name:'Approved 1',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Saved Report',exact:true}).click();
 await expect(page.getByText('AI-assisted weighting (approved)',{exact:true})).toBeVisible();
 await page.screenshot({path:'test-results/live-ai-report.png',fullPage:true});
 expect(errors).toEqual([]);
 console.log('AI decision version 3 and PDF preserved original/applied weights; earlier reports unchanged.');
});


test('real account roles: mandatory password changes, server denial and signed approval',async({page})=>{
 await signIn(page);
 const request=page.context().request;
 const originalReport=await (await request.get(reportApi(manualReportURL))).json();
 await page.getByRole('button',{name:'User Accounts',exact:true}).click();
 for(const role of ['officer','approver']){
  await page.getByLabel('New username',{exact:true}).fill('browser-'+role);
  await page.getByLabel('New display name',{exact:true}).fill('Browser '+role);
  await page.getByLabel('New account role',{exact:true}).selectOption(role);
  await page.getByLabel('Initial password',{exact:true}).fill(process.env.SDSS_BROWSER_TEST_PASSWORD!);
  await page.getByLabel('Confirm initial password',{exact:true}).fill(process.env.SDSS_BROWSER_TEST_PASSWORD!);
  await page.getByRole('button',{name:'Create Account',exact:true}).click();
  await expect(page.getByRole('cell',{name:'browser-'+role,exact:true})).toBeVisible();
 }
 await page.screenshot({path:'test-results/live-accounts.png',fullPage:true});
 const replacement=process.env.SDSS_BROWSER_TEST_PASSWORD!+' revised';
 for(const role of ['officer','approver']){
  await page.getByRole('button',{name:'Account menu',exact:true}).click();
  await page.getByRole('menuitem',{name:'Sign Out',exact:true}).click();
  await page.getByLabel('Username',{exact:true}).fill('browser-'+role);
  await page.getByLabel('Password',{exact:true}).fill(process.env.SDSS_BROWSER_TEST_PASSWORD!);
  await page.getByRole('button',{name:'Sign in',exact:true}).click();
  await expect(page.getByText('Replace your initial password before continuing.',{exact:true})).toBeVisible();
  await page.getByLabel('Current password',{exact:true}).fill(process.env.SDSS_BROWSER_TEST_PASSWORD!);
  await page.getByLabel('New password',{exact:true}).fill(replacement);
  await page.getByLabel('Confirm new password',{exact:true}).fill(replacement);
  await page.getByRole('button',{name:'Change Password',exact:true}).click();
  await page.getByRole('button',{name:'Account menu',exact:true}).click();
 await expect(page.getByRole('menuitem',{name:'Sign Out',exact:true})).toBeVisible();
 await page.keyboard.press('Escape');
  const session=await (await request.get('/api/auth/session')).json();
  const headers={'Origin':'http://127.0.0.1:5174','X-CSRF-Token':session.csrf_token};
  expect((await request.get('/api/auth/users')).status()).toBe(403);
  await page.goto('/#'+projectPath+'/decision');
  await expect(page.getByRole('heading',{name:/Recommended supplier approved/})).toBeVisible();
  if(role==='officer'){
   await expect(page.getByRole('button',{name:'Create a decision revision',exact:true})).toHaveCount(0);
   expect((await request.post('/api'+projectPath+'/decisions',{headers,data:{}})).status()).toBe(403);
  }else{
   expect((await request.post('/api/projects',{headers,data:{}})).status()).toBe(403);
   await page.getByRole('navigation',{name:'Review project'}).getByRole('button',{name:'Matrix',exact:true}).click();
   await expect(page.getByLabel('Browser Supplier A: Price / Total Purchasing Cost',{exact:true})).toBeDisabled();
   await page.getByRole('navigation',{name:'Review project'}).getByRole('button',{name:'Final Decision',exact:true}).click();
   await page.getByRole('button',{name:'Create a decision revision',exact:true}).click();
   await page.getByLabel('Revision reason',{exact:true}).fill('Verified approval by the Approver role.');
   await page.getByLabel('I have reviewed the ranking and confirm this purchasing decision.').check();
   await page.getByRole('button',{name:'Confirm Decision',exact:true}).click();
   await expect(page.getByRole('heading',{name:`Recommended supplier approved — version ${process.env.SDSS_BROWSER_AUTH_ONLY?'2':'4'}`,exact:true})).toBeVisible();
   await expect(page.locator('dt').filter({hasText:/^Confirmed by$/}).locator('+ dd')).toHaveText('Browser approver (browser-approver)');
   await page.getByRole('button',{name:'View Decision Report',exact:true}).click();
   await pdf(page,'test-results/live-approver-report.pdf');
   expect(await (await request.get(reportApi(manualReportURL))).json()).toEqual(originalReport);
   await page.screenshot({path:'test-results/live-approver-report.png',fullPage:true});
  }
 }
 console.log('Account creation, required password changes, role denials and attributed Approver decision verified.');
});

test('real workspace directories: supplier copies, reusable draft template and saved reports',async({page})=>{
 await signIn(page);const request=page.context().request;
 const original=await (await request.get(reportApi(manualReportURL))).json();
 const sourceId=projectPath.split('/')[2];
 await page.goto('/#/new');
 await page.getByLabel('Project Name').fill('Browser Template Target');
 await page.getByLabel('Currency').selectOption('RUB');
 await page.locator('form').getByRole('button',{name:'Create Project',exact:true}).click();
 await expect(page).toHaveURL(/#\/projects\/[0-9a-f-]+$/);
 const targetPath=new URL(page.url()).hash.slice(1),targetId=targetPath.split('/')[2];
 const nav=page.getByRole('navigation',{name:'Main navigation'});
 await nav.getByRole('button',{name:'Suppliers',exact:true}).click();
 for(const suffix of ['A','C']){
  await page.getByLabel('Filter suppliers by project',{exact:true}).selectOption(sourceId);
  await page.getByLabel('Search suppliers',{exact:true}).fill('Browser Supplier '+suffix);
  await page.getByRole('button',{name:'Copy to Project',exact:true}).click();
  const dialog=page.getByRole('dialog');
  await dialog.getByLabel('Destination project',{exact:true}).selectOption(targetId);
  await dialog.getByRole('button',{name:'Save Supplier Entry',exact:true}).click();
  await expect(dialog).not.toBeVisible();
  await expect(page.getByRole('button',{name:'Refresh this page',exact:true})).toBeEnabled();
 }
 const targetSuppliers=await (await request.get('/api'+targetPath+'/suppliers')).json();
 expect(targetSuppliers).toHaveLength(2);
 for(const supplier of targetSuppliers){expect(await (await request.get('/api'+targetPath+'/suppliers/'+supplier.id+'/evidence')).json()).toMatchObject({files:[]});}
 await nav.getByRole('button',{name:'Criteria & Weighting',exact:true}).click();
 await page.getByLabel('Source project',{exact:true}).selectOption(sourceId);
 await page.getByLabel('New template name',{exact:true}).fill('Browser reusable setup');
 await page.getByLabel('New template notes',{exact:true}).fill('Synthetic reusable setup; fresh approval required.');
 await page.getByLabel("Include the source project's currently approved weight values").check();
 await page.getByRole('button',{name:'Save Reusable Template',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Browser reusable setup',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Preview and Apply',exact:true}).click();
 const preview=page.getByRole('dialog');
 await preview.getByLabel('Target project',{exact:true}).selectOption(targetId);
 await preview.getByRole('button',{name:'Load Application Preview',exact:true}).click();
 await expect(preview.getByRole('button',{name:'Apply as Draft',exact:true})).toBeDisabled();
 await preview.getByLabel("I reviewed this preview and want to replace this project's criteria and draft weights.").check();
 await page.screenshot({path:'test-results/live-template-preview.png',fullPage:true});
 await preview.getByRole('button',{name:'Apply as Draft',exact:true}).click();
 await expect(preview).not.toBeVisible();
 await page.getByRole('button',{name:'Open draft weights',exact:true}).click();
 const weights=await (await request.get('/api'+targetPath+'/weights/manual')).json();
 expect(weights.approved).toBe(false);expect(weights.method).toBe('manual');
 await nav.getByRole('button',{name:'Evaluations',exact:true}).click();
 await expect(page.getByRole('region',{name:'Workspace evaluations table'})).toContainText('Browser Template Target');
 await page.screenshot({path:'test-results/live-workspace-evaluations.png',fullPage:true});
 await nav.getByRole('button',{name:'Reports',exact:true}).click();
 await expect(page.getByRole('region',{name:'Workspace reports table'}).getByRole('row')).toHaveCount(2);
 await page.getByLabel('Latest saved version per project').uncheck();
 await expect(page.getByRole('region',{name:'Workspace reports table'}).getByRole('row')).toHaveCount(5);
 await page.getByLabel('Latest saved version per project').check();
 const download=page.waitForEvent('download');
 await page.getByRole('button',{name:'Download PDF',exact:true}).click();
 await (await download).saveAs('test-results/live-workspace-report.pdf');
 await page.getByRole('button',{name:'Open Saved Report',exact:true}).click();
 await expect(page.locator('.report-summary-row').filter({hasText:'Confirmed by Browser approver (browser-approver)'})).toBeVisible();
 expect(await (await request.get(reportApi(manualReportURL))).json()).toEqual(original);
 console.log('Workspace supplier copies and draft template applied through real UI; old report unchanged.');
});
