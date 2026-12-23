// Run only through backend/run_ai_journey.py. Sends synthetic priorities to Cloudflare.
import {chromium,expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';
import {mkdir,writeFile,readFile} from 'node:fs/promises';

const base='http://127.0.0.1:5176';
const secret=process.env.SDSS_BROWSER_TEST_PASSWORD;
if(!secret)throw Error('Use the isolated live AI runner.');
const scenarios=[
  'Price is the most important criterion. Quality and reliability are moderately important, while delivery time and warranty have lower priority.',
  'Product quality and supplier reliability are the highest priorities. Price is important but must not compromise quality.',
  'Delivery time is the most important criterion because the goods are urgently required. Reliability is the second priority, while price and warranty are less important.'
];
const folder='test-results/live-ai';
const model='@cf/meta/llama-3.3-70b-instruct-fp8-fast';
const ids=['price','quality','reliability','delivery','warranty'];
const browser=await chromium.launch(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{channel:'chrome'});
let step='sign in';
try{
  const page=await browser.newPage({baseURL:base,viewport:{width:1440,height:1000}});
  const button=name=>page.getByRole('button',{name,exact:true});
  page.on('dialog',dialog=>dialog.type()==='confirm'?dialog.accept():dialog.dismiss());
  await page.goto('/#/subscription');
  await page.getByLabel('Username',{exact:true}).fill('demo-business');
  await page.getByLabel('Password',{exact:true}).fill(secret);
  await button('Sign in').click();
  await expect(page.getByText(/Cloudflare Workers AI/).first()).toBeVisible();
  const session=await (await page.request.get('/api/auth/session')).json();
  expect(session.user.owner).toBe(true);
  async function api(method,path,data){
    const r=await page.request.fetch(path,{method,data,headers:{Origin:base,'X-CSRF-Token':session.csrf_token}});
    if(!r.ok())throw Error('Unexpected API status '+r.status());
    return r.json();
  }
  const get=path=>api('GET',path);
  const post=(path,data)=>api('POST',path,data);
  const put=(path,data)=>api('PUT',path,data);
  const capture=async name=>page.screenshot({path:folder+'/'+name+'.png',fullPage:true});
  await mkdir(folder,{recursive:true});
  const filename=folder+'/results.json';
  const projectName='Synthetic laptop purchase';
  const resume=process.argv.includes('--resume');
  const id=resume?(await get('/api/projects')).find(p=>p.name===projectName).id:randomUUID();
  const path='/api/projects/'+id;
  const ai=path+'/weights/ai';
  const ui='/#/projects/'+id;
  const weight=name=>page.getByLabel('AI weight for '+name,{exact:false});
  if(!resume){
    step='synthetic project';
    await post('/api/projects',{id,name:projectName,category:'Office laptops',currency:'USD'});
    for(const name of ['North Sample','West Sample','East Sample'])await post(path+'/suppliers',{id:randomUUID(),name});
    const {configuration}=await get(path+'/criteria');
    await put(path+'/criteria',{...configuration,expected_revision:0});
    await put(path+'/weights/manual',{weights:Object.fromEntries(ids.map(k=>[k,'20'])),approved:true,criteria_revision:1,expected_revision:0});
    const active=await get(path+'/weights/manual');
    expect(active.approved).toBe(true);
    await page.goto(ui+'/weights/ai');
    const results=[];
    for(const [i,priorities] of scenarios.entries()){
      step='scenario '+(i+1);
      await page.getByLabel('Purchasing priorities').fill(priorities);
      await page.getByLabel('I agree to send',{exact:false}).check();
      const pending=page.waitForResponse(r=>r.url().endsWith(ai+'/suggest'),{timeout:60000});
      await button('Request AI Suggestion').click();
      const response=await pending;
      console.log(step,'HTTP',response.status());
      if(response.status()!==200){
        if(response.status()===503)console.log('Provider message:',(await response.json()).detail);
        throw Error('Suggestion unavailable');
      }
      const state=await response.json();
      const s=state.suggestion;
      expect(state.simulation).toBe(false);
      expect(state.approved).toBe(false);
      expect(s.provider).toBe('Cloudflare Workers AI');
      expect(s.model).toBe(model);
      expect(s.priorities).toBe(priorities);
      expect(Object.keys(s.weights).sort()).toEqual([...ids].sort());
      expect(Object.keys(s.importance_points).sort()).toEqual([...ids].sort());
      const values=ids.map(k=>Number(s.weights[k]));
      for(const k of ids){
        expect(s.weights[k]).toMatch(/^\d+\.\d{2}$/);
        expect(s.rationales[k].trim().length).toBeGreaterThan(10);
      }
      expect(values.reduce((sum,w)=>sum+Math.round(w*100),0)).toBe(10000);
      results.push({priorities,provider:s.provider,model:s.model,generated_at:s.generated_at,points:s.importance_points,weights:s.weights,rationales:s.rationales,summary:s.summary});
      console.log(step,JSON.stringify(s.weights));
      await writeFile(filename,JSON.stringify({results},null,2));
      await expect(page.getByText('Suggestion saved as an unapproved draft.',{exact:false})).toBeVisible();
      await expect(page.getByText('Cloudflare Workers AI · '+model,{exact:true}).first()).toBeVisible();
      await capture('scenario-'+(i+1));
      await page.reload();
      await expect(page.getByLabel('Purchasing priorities')).toHaveValue(priorities);
      expect(await get(path+'/weights/manual')).toEqual(active);
    }
    const [a,b,c]=results.map(s=>Object.fromEntries(ids.map(k=>[k,Number(s.weights[k])])));
    expect(a.price>Math.max(a.quality,a.reliability)&&Math.min(a.quality,a.reliability)>Math.max(a.delivery,a.warranty)).toBe(true);
    expect(Math.min(b.quality,b.reliability)>Math.max(b.price,b.warranty,b.delivery)).toBe(true);
    expect(c.delivery>c.reliability&&c.reliability>Math.max(c.price,c.warranty,c.quality)).toBe(true);
    step='edit and persist';
    await weight('Delivery').fill(String(c.delivery-1));
    await weight('Warranty').fill(String(c.warranty+1));
    await button('Save Draft').click();
    await expect(page.getByText('AI weight draft saved.')).toBeVisible();
    const draft=await get(ai);
    expect(draft.approved).toBe(false);
    expect(await get(path+'/weights/manual')).toEqual(active);
    await writeFile(filename,JSON.stringify({results,edited:draft.weights},null,2));
    console.log('Three distinct distributions, explanations, draft saves and original approval verified.');
  }else{
    step='restart and approval';
    const evidence=JSON.parse(await readFile(filename));
    expect((await get(ai)).weights).toEqual(evidence.edited);
    expect((await get(path+'/weights/manual')).approved).toBe(true);
    await page.goto(ui+'/weights/ai');
    await page.getByLabel('I reviewed the AI explanations',{exact:false}).check();
    await button('Approve AI Weights').click();
    await expect(page.getByText('AI-assisted weights approved and saved.',{exact:false})).toBeVisible();
    const approved=await get(ai);
    expect(approved.approved).toBe(true);
    await capture('approved');
    step='TOPSIS';
    const matrix=await get(path+'/matrix');
    const values=[[875,95,5,3,36],[790,84,4,8,24],[830,91,4,4,12]];
    const entries=Object.fromEntries(matrix.suppliers.map((s,i)=>[s.id,Object.fromEntries(ids.map((k,j)=>[k,String(values[i][j])]))]));
    const saved=await put(path+'/matrix',{entries,context:matrix.context,expected_revision:0});
    const ranking=await post(path+'/rankings',{context:matrix.context,matrix_revision:saved.revision});
    expect(ranking.snapshot.weights).toEqual(evidence.edited);
    expect(ranking.snapshot.result.rows).toHaveLength(3);
    step='ranking explanation';
    await page.goto(ui+'/rankings');
    const pending=page.waitForResponse(r=>r.url().endsWith('/rankings/recommendation'),{timeout:50000});
    await button('Generate AI Recommendation').click();
    const response=await pending;
    console.log('Ranking explanation HTTP',response.status());
    if(response.status()===503)console.log('Provider message:',(await response.json()).detail);
    expect(response.status()).toBe(200);
    const explanation=await response.json();
    expect(explanation.model).toBe(model);
    expect(explanation.ranking_id).toBe(ranking.id);
    await expect(page.getByText('Key Reasons for Recommendation')).toBeVisible();
    await capture('ranking');
    expect(await get(path+'/rankings')).toEqual(ranking);
    step='retain approved AI weights';
    await page.goto(ui+'/weights/ai');
    await weight('Delivery').fill('10');
    await button('Save Draft').click();
    await expect(page.getByText('AI weight draft saved.')).toBeVisible();
    expect((await get(ai)).weight_revision).toBe(approved.weight_revision);
    expect(await get(path+'/rankings')).toEqual(ranking);
    await writeFile(filename,JSON.stringify({...evidence,rankingWeights:ranking.snapshot.weights,reasons:explanation.key_reasons},null,2));
    console.log('PASS restart, approval, TOPSIS, Cloudflare explanation and unchanged approved ranking after draft edit.');
  }
}catch(e){
  console.error('Live check failed at',step,e.name,e.stack?.split('\n').find(line=>line.includes('ai-journey.mjs:')));
  process.exitCode=1;
}finally{await browser.close()}
