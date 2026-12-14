const f = document.getElementById("f"), list = document.getElementById("list"),
  more = document.getElementById("more"), count = document.getElementById("count");
let page = 1;
const LABEL = {internship:"Internship",fresher:"Fresher",entry_level:"Entry level",graduate:"Graduate",other:"Other",
  remote:"Remote",hybrid:"Hybrid",onsite:"On-site",not_specified:"Mode not specified"};
function el(tag, text, cls){const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e}
function card(j){
  const d=el("div",null,"job"), l=el("div");
  l.append(el("h2",j.title), el("div",`${j.company} · ${j.location_raw||"Location not specified"}`,"meta"),
    el("div",`${LABEL[j.job_type]} · ${LABEL[j.work_mode]} · Eligibility: ${j.remote_eligibility==="unknown"?"not specified":j.remote_eligibility}`,"meta"));
  const a=el("a","Apply"); a.href=j.apply_url; a.rel="noopener noreferrer"; a.target="_blank";
  d.append(l,a); return d;
}
async function load(reset){
  if(reset){page=1;list.replaceChildren(el("p","Loading..."))}
  try{
    const qs=new URLSearchParams(new FormData(f)); qs.set("page",page);
    for(const [k,v] of [...qs]) if(!v) qs.delete(k);
    const r=await fetch("/api/jobs?"+qs); if(!r.ok) throw 0; const d=await r.json();
    if(reset) list.replaceChildren();
    d.jobs.forEach(j=>list.append(card(j)));
    count.textContent=`${d.total} opportunities`;
    if(!d.jobs.length&&reset) list.append(el("p","No jobs match. Try fewer filters."));
    more.hidden=page*d.size>=d.total;
  }catch{list.replaceChildren(el("p","Could not load jobs. Please try again."))}
}
f.addEventListener("submit",e=>{e.preventDefault();load(true)});
more.addEventListener("click",()=>{page++;load(false)});
load(true);
