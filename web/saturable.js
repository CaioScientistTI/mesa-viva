/* UI only: all scientific outputs and both curves come from the Python API. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const controls = ["signal", "k", "amax"];
  const defaults = [70, .5, 100];
  const bounds = [[0, 100], [.05, 2], [10, 250]];
  const saved = [];
  let lang = "pt", result = null, online = false, fresh = false, timer, sequence = 0, pending;
  const en = {
    lab:"Hypothesis workbench", title:"Satellite cell activation", subtitle:"Explore how stimulus and sensitivity alter a mathematical response.",
    warning:"Uncalibrated mathematical hypothesis · Illustrative parameters · Arbitrary units, not percent of activated cells. No observations or experimental uncertainty. Independent of the 12-state ODE.",
    parameters:"Parameters", signal:"Stimulus intensity (%)", k:"Sensitivity · K", amax:"Theoretical limit · Amax (a.u.)",
    formulaNote:"K is the theoretical half-response stimulus. The stimulus interval is normalized from 0 to 1.",
    reset:"Restore reference", reconnect:"Reconnect", results:"Calculated response", current:"Current scenario", reference:"Fixed reference",
    difference:"Difference", unit:"arbitrary units", curveTable:"Numerical curve values", suggestions:"New investigations", repro:"Record and replay",
    hashLabel:"Configuration SHA-256 (not an experimental data hash)", cliLabel:"Equivalent command", save:"Save scenario", export:"Export JSON",
    copy:"Copy command", import:"Replay JSON"
  };
  const pt = {};
  document.querySelectorAll("[data-mv]").forEach(el => { pt[el.dataset.mv] = el.textContent; });
  const tr = (p,e) => lang === "pt" ? p : e;
  const fmt = x => Number(x).toLocaleString(lang === "pt" ? "pt-BR" : "en-US", {maximumFractionDigits: 4});
  function status(message) {
    $("mv-status").textContent = message;
    $("mv-status").dataset.online = String(online);
    ["mv-save","mv-export","mv-copy"].forEach(id => {$(id).disabled = !fresh;});
    $("mv-stale").textContent = fresh ? "" : tr("Resultado anterior ou referência; não corresponde necessariamente aos controles atuais.", "Previous result or reference; may not match current controls.");
  }
  function inputs() {
    return controls.map((key,i) => {
      const raw = $("mv-"+key+"-number").value;
      const val = Number(raw);
      if (!raw.trim() || !Number.isFinite(val) || val < bounds[i][0] || val > bounds[i][1])
        throw Error(tr("Valor fora do intervalo: ", "Value out of range: ") + key);
      return val;
    });
  }
  function setInputs(values) {
    controls.forEach((key,i) => {
      $("mv-"+key+"-number").value = String(values[i]);
      $("mv-"+key).value = String(values[i]);
    });
  }
  function chart() {
    if (!result) return;
    const canvas = $("mv-chart"), w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(w*dpr); canvas.height = Math.round(h*dpr);
    const ctx = canvas.getContext("2d");
    ctx.scale(dpr,dpr);
    const a = result.experiment.curve, b = result.reference_curve;
    const max = Math.max(...a.map(p=>p.response),...b.map(p=>p.response),1);
    const L=56, R=w-16,T=20,B=h-36;
    const x = n => L+n*(R-L), y = n => B-n/max*(B-T);
    ctx.font="11px system-ui";ctx.fillStyle="#adc1d0";ctx.strokeStyle="#304756";
    for(let i=0;i<=4;i++){let q=i/4;ctx.beginPath();ctx.moveTo(L,y(max*q));ctx.lineTo(R,y(max*q));ctx.stroke();ctx.textAlign="right";ctx.fillText(fmt(max*q),L-6,y(max*q)+4);ctx.textAlign="center";ctx.fillText(Math.round(100*q)+"%",x(q),B+17);}
    ctx.textAlign="left";ctx.fillText(tr("Resposta (u.a.)","Response (a.u.)"),L,T-7);
    function draw(points,color,dash){ctx.strokeStyle=color;ctx.lineWidth=2.4;ctx.setLineDash(dash);ctx.beginPath();points.forEach((p,i)=>i?ctx.lineTo(x(p.signal),y(p.response)):ctx.moveTo(x(p.signal),y(p.response)));ctx.stroke();ctx.setLineDash([]);}
    draw(b,"#adbdce",[5,4]);draw(a,"#42d6b1",[]);
    ctx.fillStyle="#42d6b1";ctx.beginPath();ctx.arc(x(result.experiment.signal),y(result.experiment.response),5,0,Math.PI*2);ctx.fill();
  }
  function render() {
    if (!result) return;
    const e=result.experiment;
    $("mv-value").textContent=fmt(e.response);$("mv-reference").textContent=fmt(e.reference.response);
    $("mv-delta").textContent=(e.delta_reference>=0?"+":"")+fmt(e.delta_reference);
    $("mv-hash").textContent=e.configuration_sha256;
    $("mv-cli").textContent=result.reproducibility.cli_command;
    $("mv-diagnostics").textContent=tr("Ganho marginal dA/dS: ","Marginal gain dA/dS: ")+fmt(result.derived_diagnostics.marginal_gain_dA_dS)+tr(" · Resposta em S=1: "," · Response at S=1: ")+fmt(result.derived_diagnostics.response_at_s1);
    $("mv-table").replaceChildren();
    e.curve.forEach((p,i)=>{if(i%10===0){const row=document.createElement("tr");[fmt(p.signal*100),fmt(p.response),fmt(result.reference_curve[i].response)].forEach(v=>{const td=document.createElement("td");td.textContent=v;row.append(td);});$("mv-table").append(row);}});
    $("mv-suggestions").replaceChildren();
    result.contextual_suggestions.forEach(s=>{
      const article=document.createElement("article"), q=document.createElement("strong"), p=document.createElement("p");
      q.textContent=s["question_"+lang];p.className="mv-small";p.textContent=tr("Hipótese · Evidência necessária: ","Hypothesis · Evidence required: ")+s["required_evidence_"+lang];
      article.append(q,p);$("mv-suggestions").append(article);
    });
    chart();
  }
  function schedule() {
    clearTimeout(timer); if(pending) pending.abort(); sequence++;
    fresh=false;status(tr("Aguardando cálculo…","Waiting for calculation…"));
    timer=setTimeout(calculate,140);
  }
  async function calculate() {
    clearTimeout(timer); if(pending) pending.abort();
    const token=++sequence;
    let values;
    try {values=inputs();$("mv-error").textContent="";}
    catch(e){fresh=false;$("mv-error").textContent=e.message;status(tr("Parâmetros inválidos","Invalid parameters"));return;}
    fresh=false;status(tr("Calculando no Python…","Computing in Python…"));
    pending=new AbortController();
    const controller=pending;
    const deadline=setTimeout(()=>controller.abort(),8000);
    try{
      const [s,k,a]=values;
      const response=await fetch("/api/saturable/experiment",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({signal:s/100,k,amax:a}),signal:controller.signal});
      const data=await response.json();
      if(!response.ok) throw Error(data.detail || data.error || "API");
      if(token!==sequence)return;
      if(data.experiment?.epistemic_level!=="hypothesis" || data.experiment?.biologically_validated!==false)throw Error("Invalid scientific contract");
      result=data;online=true;fresh=true;render();status(tr("Motor Python conectado","Python engine connected"));
    }catch(e){
      if(token!==sequence)return;
      online=false;fresh=false;$("mv-error").textContent=tr("Não foi possível calcular. Confira o servidor e reconecte.","Unable to calculate. Check the server and reconnect.");
      status(tr("Motor indisponível","Engine unavailable"));
    }finally{clearTimeout(deadline);}
  }
  controls.forEach(key=>{
    const range=$("mv-"+key),num=$("mv-"+key+"-number");
    range.addEventListener("input",()=>{num.value=range.value;schedule();});
    num.addEventListener("input",()=>{if(num.value!=="")range.value=num.value;schedule();});
  });
  $("mv-reset").onclick=()=>{setInputs(defaults);calculate();};
  $("mv-reconnect").onclick=calculate;
  $("mv-save").onclick=()=>{
    if(!fresh)return;
    const e=result.experiment;
    const values=[e.signal*100,e.parameters.k,e.parameters.amax];
    saved.push({values,hash:e.configuration_sha256});
    const button=document.createElement("button");button.className="mv-btn";button.textContent=tr("Cenário ","Scenario ")+saved.length+" · "+fmt(e.response);
    button.onclick=()=>{setInputs(values);calculate();};
    $("mv-history").append(button);
  };
  $("mv-export").onclick=()=>{
    if(!fresh)return;
    const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:"application/json"}));
    const a=document.createElement("a");a.href=url;a.download="mesa-viva-saturavel.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  $("mv-copy").onclick=async()=>{
    if(!fresh)return;
    try{await navigator.clipboard.writeText(result.reproducibility.cli_command);$("mv-feedback").textContent=tr("Comando copiado.","Command copied.");}
    catch{ $("mv-feedback").textContent=tr("Selecione e copie o comando acima.","Select and copy the command above.");}
  };
  $("mv-import").onchange=async event=>{
    try{
      const file=event.target.files[0];if(!file)return;if(file.size>2e6)throw Error("Size");
      const data=JSON.parse(await file.text()),e=data.experiment||data;
      if(e.model_version!=="satellite-saturable/1.0.0" || typeof e.signal!=="number" || typeof e.parameters?.k!=="number" || typeof e.parameters?.amax!=="number")throw Error("Invalid");
      // Imported results are never trusted: recompute from parameters in Python.
      setInputs([e.signal*100,e.parameters.k,e.parameters.amax]);await calculate();
    }catch{$("mv-error").textContent=tr("JSON incompatível.","Incompatible JSON.");}
    finally{event.target.value="";}
  };
  function language(next){
    lang=next;
    document.querySelectorAll("[data-mv]").forEach(el=>{el.textContent=(lang==="pt"?pt:en)[el.dataset.mv]||pt[el.dataset.mv];});
    $("btn-lang-pt").setAttribute("aria-pressed",String(lang==="pt"));$("btn-lang-en").setAttribute("aria-pressed",String(lang==="en"));
    $("tab-saturable").lang=lang==="pt"?"pt-BR":"en";
    $("mv-signal-number").setAttribute("aria-label",tr("Intensidade (%)","Intensity (%)"));
    render();status(online?tr("Motor Python conectado","Python engine connected"):tr("Motor indisponível","Engine unavailable"));
  }
  $("btn-lang-pt").onclick=()=>language("pt");$("btn-lang-en").onclick=()=>{$("btn-tab-saturable").click();language("en");};
  $("btn-tab-saturable").addEventListener("click",()=>{chart();});
  window.addEventListener("resize",chart);
  try{
    const embedded=JSON.parse($("mesa-viva-saturable-reference").textContent);
    if(embedded.experiment){result=embedded;render();}
  }catch{}
  calculate();
})();
