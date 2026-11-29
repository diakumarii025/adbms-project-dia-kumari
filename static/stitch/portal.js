const el = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
const csrf = document.querySelector('meta[name="csrf-token"]').content;
const dialog = el("service-notice");
function notify(message) {
  dialog.querySelector("p").textContent = message;
  if (!dialog.open) dialog.showModal();
}
async function post(path, data, signal) {
  const response = await fetch(path, {
    method: "POST", headers: {"Content-Type":"application/json","X-CSRF-Token":csrf},
    body:JSON.stringify(data), signal
  });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || "The request could not be completed.");
  return payload;
}
for (const a of document.querySelectorAll("header nav a")) {
  if (a.pathname===location.pathname && !a.hash) a.setAttribute("aria-current","page");
}
document.addEventListener("click", async event => {
  const target = event.target.closest("[data-notice],[data-contrast],[data-logout]");
  if (!target) return;
  event.preventDefault();
  if (target.hasAttribute("data-notice")) notify(target.dataset.notice);
  if (target.hasAttribute("data-contrast")) {
    const active=document.documentElement.classList.toggle("enhanced-contrast");
    localStorage.setItem("civicContrast",String(active));target.setAttribute("aria-pressed",String(active));
  }
  if (target.hasAttribute("data-logout")) {
    try { await post("/api/logout",{});location.assign("/"); } catch(error) {notify(error.message);}
  }
});
if(localStorage.getItem("civicContrast")==="true")document.documentElement.classList.add("enhanced-contrast");

let homeMode="reg";
function switchSearchTab(mode) {
  homeMode=mode;
  for(const name of ["reg","plate","cnic"]) {
    const b=el("tab-"+name);
    b.classList.toggle("bg-primary",name===mode);b.classList.toggle("text-on-primary",name===mode);
    b.classList.toggle("bg-surface-container",name!==mode);b.setAttribute("aria-selected",String(name===mode));
  }
  const input=el("search-input");input.value="";input.placeholder=mode==="cnic"?"Sign in to search your demo CNIC":"e.g. DEMO-123";
  input.required=mode!=="cnic";el("search-icon").textContent={reg:"directions_car",plate:"local_shipping",cnic:"badge"}[mode];
}
el("search-form")?.addEventListener("submit",e=>{
  e.preventDefault();const reg=encodeURIComponent(el("search-input").value.trim());
  location.assign(homeMode==="cnic"?"/owner/verify":`${homeMode==="plate"?"/plate-status":"/verify"}?reg=${reg}`);
});
function toggleFaq(id){
  const body=el("faq-content-"+id);
  const open=body.classList.toggle("hidden")===false;el("faq-icon-"+id).textContent=open?"expand_less":"expand_more";
}
function fillSample(value){el("regNumberInput").value=value;}
function triggerSearch(){el("vehicleSearchForm").requestSubmit();}
function resetSearchState(){fillSample("");el("regNumberInput").focus();}
function toggleErrorAccordion(){el("errorStateContent").classList.toggle("hidden");}
function simulateDownload(){window.print();}
function triggerSlipDownload(){window.print();}
function quickFill(value){el("plateQuery").value=value;el("vehicleClassSelect").value="";el("trackingForm").requestSubmit();}
function clearCnicInput(){el("cnic-input").value="";el("cnic-input").focus();}
if(el("vehicleSearchForm")){
  const field=el("vehicle-category");
  const two=el("tab-two-wheeler"),four=el("tab-four-wheeler");
  const selected=four.className,unselected=two.className;
  function choose(motorcycle){field.value=motorcycle?"Motorcycle":"road";two.className=motorcycle?selected:unselected;four.className=motorcycle?unselected:selected;}
  choose(params.get("category")==="Motorcycle");
  two.onclick=()=>choose(true);four.onclick=()=>choose(false);
}
function switchPortalTab(name){
  for(const view of ["login","register","admin"]){
    const active=view===name;
    el("view-"+view).classList.toggle("hidden",!active);
    el("tab-"+view).classList.toggle("bg-surface-container-lowest",active);
    el("tab-"+view).classList.toggle("shadow-sm",active);el("tab-"+view).setAttribute("aria-selected",String(active));
  }
}
function togglePasswordVisibility(id,button){const input=el(id);input.type=input.type==="password"?"text":"password";button.querySelector("span").textContent=input.type==="password"?"visibility":"visibility_off";}
function demoAccount(name){el("citizen-id").value=name;el("citizen-pass").value="SindhDemo123!";el("citizen-id").focus();}
let answer;
function generateCaptcha(){const a=2+Math.floor(Math.random()*8),b=1+Math.floor(Math.random()*9);answer=a+b;el("captcha-display").textContent=`${a} + ${b} = ?`;el("captcha-input").value="";}
if(el("view-login")){
  generateCaptcha();switchPortalTab(params.get("next")?.startsWith("/admin")||params.get("role")==="admin"?"admin":"login");
  for(const mode of ["login","admin"]){
    const form=el("view-"+mode).querySelector("form");
    form.addEventListener("submit",async event=>{
      event.preventDefault();const admin=mode==="admin",feedback=form.querySelector(".login-feedback"),button=form.querySelector("button[type=submit]");
      if(admin && Number(el("captcha-input").value)!==answer){feedback.textContent="Check the arithmetic result.";return;}
      button.disabled=true;feedback.textContent="Signing in…";
      try{
        const data=await post("/api/login",{username:el(admin?"officer-id":"citizen-id").value,password:el(admin?"officer-pass":"citizen-pass").value,
          next:params.get("next"),remember:!admin&&form.elements.remember.checked});
        location.assign(data.destination);
      }catch(error){feedback.textContent=error.message;button.disabled=false;}
    });
  }
}
function updateYears(value){el("selected_years_label").textContent=`${value} ${value==="1"?"year":"years"}`;}
let assessment;
function clearEstimate(){
  assessment?.abort();
  for(const id of ["display_total","display_subtotal","val_token","val_advance","val_cess","val_card","val_proftax","val_surcharge"])el(id).textContent="—";
}
async function computeTax(){
  const form=el("taxCalculatorForm");if(!form.reportValidity())return;
  clearEstimate();const controller=assessment=new AbortController();
  try{
    const data=await post("/api/tax/calculate",{category:{car:"Four Wheeler",bike:"Motorcycle",commercial:"Commercial Goods",bus:"Public Transport"}[form.elements.vehicle_type.value],
      engine_cc:el("engine_capacity").value,tax_category:"Annual token tax",years:el("tax_years").value},controller.signal);
    const amount=new Intl.NumberFormat("en-PK").format(data.total);el("display_total").textContent=amount;
    el("display_subtotal").textContent=`PKR ${amount}`;el("val_token").textContent=`PKR ${amount}`;
    for(const id of ["val_advance","val_cess","val_card","val_proftax","val_surcharge"])el(id).textContent="PKR 0";
    el("filer_badge_sub").textContent="Not charged in this demo";
  }catch(error){if(!controller.signal.aborted)notify(error.message);}
}
function resetTaxForm(){el("taxCalculatorForm").reset();updateYears(el("tax_years").value);computeTax();}
function triggerDownload(){window.print();}
function triggerPayOnline(){notify("This estimate is illustrative. No payments are accepted.");}
if(el("taxCalculatorForm")){
  const form=el("taxCalculatorForm");form.addEventListener("input",clearEstimate);
  form.addEventListener("submit",e=>{e.preventDefault();computeTax();});updateYears(el("tax_years").value);computeTax();
}
for(const button of document.querySelectorAll("[data-filter]"))button.onclick=()=>{
  for(const card of document.querySelectorAll("[data-fleet-type]")){
    const bike=card.dataset.fleetType==="Motorcycle";card.hidden=button.dataset.filter!=="all"&&(button.dataset.filter==="motorcycle")!==bike;
  }
};
for (const button of document.querySelectorAll(".design-admin header button")) {
  if (button.textContent.includes("Export")) button.onclick = () => window.print();
  else button.onclick = () => notify("There are no administrative notifications or broadcasts in this academic registry.");
}
for (const button of document.querySelectorAll(".design-login button")) {
  if (["EN", "اردو"].includes(button.textContent.trim())) button.onclick = () => notify("This academic edition is available in English.");
}
if(el("btn-refresh"))el("btn-refresh").onclick=()=>location.reload();
if(el("btn-export-dossier"))el("btn-export-dossier").onclick=()=>window.print();
