// Run via scripts/modulistica_smoke.py --release4 on the disposable local schema.
const {chromium}=require("playwright");
const fs=require("node:fs");
const assert=require("node:assert/strict");
const {url,cookies}=JSON.parse(fs.readFileSync(0,"utf8"));
const out="test-results/release4";
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch();
 const errors=[];
 let page;
 async function session(cookie){
 const ctx=await browser.newContext({locale:"it-IT",serviceWorkers:"block"});
 if(cookie)await ctx.addCookies([cookie]);
 await ctx.addInitScript(()=>["member","org_admin","super_admin"].forEach(r=>localStorage.setItem("onboarding_tour_"+r,"completed")));
 page=await ctx.newPage();
 page.on("pageerror",e=>errors.push(e.message));
 page.on("response",r=>{if(r.status()>=400&&r.url().includes("/api/")) console.log(r.status(),r.url())});
 page.setDefaultTimeout(7500)
 }
 const btn=name=>page.getByRole("button",{name,exact:true});
 async function check(name){
 for(const [width,height] of [[360,800],[390,844],[768,1024],[1024,768],[1440,900]]){
 await page.setViewportSize({width,height});await page.evaluate(()=>document.fonts.ready);await page.waitForTimeout(150);
 const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
 await page.screenshot({path:out+"/"+name+"-"+width+".png"});
 assert.ok(overflow<=1,name+" "+width+" overflow "+overflow)
 }
 console.log(name, "OK")
 }
 try{
 await session(cookies[0]);
 await page.goto(url+"/org-admin/assistenza");
 await page.getByText("Come iscrivo un nuovo socio?",{exact:true}).click();
 await check("guide");
 await page.getByRole("searchbox",{name:"Cerca nelle guide"}).fill("ricevuta");
 await page.locator("summary").filter({hasText:"Come genero una ricevuta?"}).click();
 await page.locator(".hc-answer a").first().click();
 await page.getByRole("button",{name:/Apri incasso #/}).first().click();
 await page.getByRole("link",{name:"Genera ricevuta"}).click();
 await page.getByText(/Acconto quota/).first().waitFor();
 await check("receipt");
 await btn("Anteprima").click();
 await btn("Conferma e genera").click();
 await btn("Apri archivio").click();
 await btn("Dettagli Ricevuta di pagamento").click();
 await page.getByLabel("Richiedi presa visione").check();
 await btn("Pubblica nell’area socio").click();
 await btn("Revoca pubblicazione").waitFor();
 await check("publication");
 await btn("Notifica al socio").click();
 await btn("Reinvia notifica").waitFor();
 await page.goto(url+"/org-admin/incassi");
 await page.getByRole("button",{name:/Apri incasso #/}).first().click();
 await page.getByRole("link",{name:"PDF già generati (1)"}).click();
 await btn("Dettagli Ricevuta di pagamento").waitFor();
 await session();
 assert.ok((await page.request.post(url+"/api/auth/login",{form:{email:"socio0@example.org",password:"TestPass123!"}})).ok());
 await page.goto(url+"/dashboard/documenti");
 await btn("Conferma presa visione").waitFor();
 await page.getByText(/Ricevute\s+·\s+\d{4}/).waitFor();
 assert.ok(await btn("Conferma presa visione").isDisabled());
 await check("member");
 await btn("Anteprima").click();
 await page.locator(".md-pdf canvas").first().waitFor();
 await page.keyboard.press("Escape");
 await btn("Conferma presa visione").click();
 await page.getByText(/Presa visione confermata/).waitFor();
 await page.goto(url+"/dashboard/prenotazioni");
 await btn("Annulla prenotazione").click();
 await check("booking");
 await btn("Conferma disdetta").click();
 await page.getByText("Prenotazione già annullata.").waitFor();
 await session(cookies[1]);
 await page.goto(url+"/super-admin/assistenza");
 await btn("Modifica articolo").first().click();
 await page.locator(".hc-editor summary").click();
 await check("editor");
 assert.deepEqual(errors,[]);
 }catch(e){if(page){console.log((await page.locator("body").innerText()).slice(-900));await page.screenshot({path:out+"/error.png"})}throw e}
 finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
