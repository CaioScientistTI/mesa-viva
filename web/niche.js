/* Conceptual coordinates only: no spatial measurement or ODE coupling. */
(function () {
  "use strict";
  const cells = [
    ["QSC","MuSC em quiescência","Quiescent MuSC","#60e3c8",[-1.8,-.4,1.0]],
    ["ASC","MuSC ativada","Activated MuSC","#a5e77b",[.3,-.65,1.2]],
    ["FAP_stem","FAP progenitora","Progenitor FAP","#e7b7ee",[1.7,.9,.4]],
    ["FAP_remod","FAP de remodelamento","Remodeling FAP","#c78fe6",[-1.6,1.15,-.35]],
    ["EC","Célula endotelial","Endothelial cell","#74bdff",[1.9,-1.15,-.3]],
    ["M","Monócito (M)","Monocyte (M)","#ffc281",[-.4,1.25,1.1]],
    ["M1","Macrófago M1","M1 macrophage","#ff827d",[.9,1.15,-.9]],
    ["M2","Macrófago M2","M2 macrophage","#f9d36c",[-2.1,.05,-.9]],
    ["Mc","Miócito em diferenciação (Mc)","Differentiating myocyte (Mc)","#b3c0ff",[2.1,.1,-1.1]],
    ["N","Neutrófilo","Neutrophil","#dedbd0",[.2,-1.2,-.5]],
  ];
  function days(rows) { return [...new Set(rows.map(r => r.day))].sort((a,b)=>a-b); }
  function observed(rows, day, state) { return rows.find(r => r.day===day && r.state===state) || null; }
  function project([x,y,z], yaw, pitch, w,h) {
    const xx=x*Math.cos(yaw)-z*Math.sin(yaw), zz=x*Math.sin(yaw)+z*Math.cos(yaw);
    const yy=y*Math.cos(pitch)-zz*Math.sin(pitch), depth=y*Math.sin(pitch)+zz*Math.cos(pitch);
    const scale=Math.min(w/7.4,h/4.8);
    return [w/2+xx*scale,h/2+yy*scale,depth];
  }
  if(typeof module!=="undefined" && module.exports) module.exports={days,observed,project,cells};
  if(typeof document==="undefined") return;
  const $=id=>document.getElementById(id), canvas=$("niche-canvas");
  let yaw=.42,pitch=.42, lang="pt", rows=[], data=null, drag=null, frame=0;
  const t=(pt,en)=>lang==="pt"?pt:en;
  const ctx=canvas.getContext("2d");
  function draw() {
    if(!ctx || !canvas.clientWidth || !canvas.clientHeight) return;
    const w=canvas.clientWidth,h=canvas.clientHeight,dpr=Math.min(devicePixelRatio||1,2);
    canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);
    ctx.clearRect(0,0,w,h);
    const p=xyz=>project(xyz,yaw,pitch,w,h);
    const unit=Math.min(w/7.4,h/4.8);
    const objects=[];
    // Three idealized fibers, drawn as depth-sorted 3D segments.
    for(const [y,z] of [[-.45,-.65],[.45,.45],[.7,-.8]]) {
      for(let j=0;j<12;j++) {
        const a=p([-2.7+j*.45,y,z]),b=p([-2.7+(j+1)*.45,y,z]);
        objects.push({depth:(a[2]+b[2])/2,paint(){
          ctx.lineCap="round";ctx.lineWidth=unit*.50;ctx.strokeStyle="#8b4056";
          ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke();
          ctx.lineWidth=unit*.32;ctx.strokeStyle=j%2===0?"#bd667a":"#af5b70";
          ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke();
        }});
      }
    }
    for(const cell of cells) {
      const [x,y,z]=p(cell[4]),selected=$("niche-pop").value===cell[0],r=unit*.18;
      objects.push({depth:z,paint(){
        if(selected){ctx.strokeStyle="#f4fff8";ctx.lineWidth=2;ctx.beginPath();ctx.arc(x,y,r+6,0,2*Math.PI);ctx.stroke();}
        const g=ctx.createRadialGradient(x-r*.30,y-r*.40,1,x,y,r);g.addColorStop(0,"#ffffff");g.addColorStop(.45,cell[3]);g.addColorStop(1,"#283344");
        ctx.fillStyle=g;ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fill();
      }});
    }
    objects.sort((a,b)=>a.depth-b.depth).forEach(o=>o.paint());
    const cell=cells.find(c=>c[0]===$("niche-pop").value);
    if(cell){const [x,y]=p(cell[4]);ctx.font="bold 13px system-ui";ctx.textAlign="center";const label=cell[lang==="pt"?1:2];const tw=ctx.measureText(label).width;
      const tx=Math.max(tw/2+10,Math.min(w-tw/2-10,x));const ty=Math.max(25,y-unit*.35);
      ctx.fillStyle="#0a1623";ctx.fillRect(tx-tw/2-7,ty-17,tw+14,24);ctx.fillStyle=cell[3];ctx.fillText(label,tx,ty);}
  }
  function schedule(){cancelAnimationFrame(frame);frame=requestAnimationFrame(draw);}
  function fillPop(){const old=$("niche-pop").value||"QSC";$("niche-pop").replaceChildren(...cells.map(c=>new Option(c[lang==="pt"?1:2],c[0])));$("niche-pop").value=old;}
  function fillDays(){rows=data?.observed_summary?.[$("niche-cohort").value]||[];const old=Number($("niche-day").value);$("niche-day").replaceChildren(...days(rows).map(d=>new Option(String(d),String(d))));if(days(rows).includes(old))$("niche-day").value=String(old);}
  function metric(label,value){const p=document.createElement("p"),b=document.createElement("strong");b.textContent=value;p.append(label,b);return p;}
  function update(){
    const record=observed(rows,Number($("niche-day").value),$("niche-pop").value),box=$("niche-observation");
    const fmt=new Intl.NumberFormat(lang==="pt"?"pt-BR":"en",{maximumFractionDigits:3});
    box.replaceChildren();
    if(!record){box.textContent=t("Observação indisponível para esta combinação.","No observation available for this selection.");}
    else{
      box.append(metric(t("Proporção média entre as réplicas¹","Mean proportion across replicates¹"),fmt.format(record.prop_mean*100)+"%"),
        metric(t("Células capturadas e classificadas","Captured and classified cells"),fmt.format(record.count_total)),
        metric(t("Réplicas no resumo","Replicates in summary"),fmt.format(record.n_replicates)));
    }
    const source=$("niche-source"),isMc=$("niche-cohort").value==="mckellar_10";
    source.href=isMc?"https://doi.org/10.1038/s42003-021-02810-x":"https://doi.org/10.1016/j.celrep.2020.02.067";
    source.textContent=isMc?"McKellar et al. (2021)":"De Micheli et al. (2020)";
    schedule();
  }
  function translate(){
    const labels={
      "niche-title":["Nicho muscular em 3D","3D muscle niche"],
      "niche-description":["Explore as populações celulares e consulte as observações incorporadas à Mesa Viva.","Explore cell populations and observations embedded in Mesa Viva."],
      "niche-notice":["Representação didática: posição, escala, forma e quantidade de símbolos são ilustrativas. Não é uma reconstrução espacial, nem um resultado de simulação.","Educational representation: positions, scale, shape and symbol counts are illustrative. Not a spatial reconstruction or simulation result."],
      "niche-camera-note":["Arraste para girar ou use os botões. A seleção destaca um símbolo, não sua abundância.","Drag to rotate or use the buttons. Selection highlights a symbol, not its abundance."],
      "niche-reset":["Restaurar câmera","Reset camera"],"niche-pop-label":["População celular","Cell population"],"niche-cohort-label":["Coorte incorporada","Embedded cohort"],"niche-day-label":["Dia após lesão","Day after injury"],
      "niche-data-note":["¹ Proporção média calculada na exportação original; não representa abundância absoluta no tecido. Importações de outras abas não alteram este painel.","¹ Mean proportion from the original export; not absolute tissue abundance. Imports in other tabs do not change this panel."],
      "niche-experiment":["Explorar hipótese saturável de MuSC","Explore the saturable MuSC hypothesis"]
    };
    for(const [id,pair] of Object.entries(labels))$(id).textContent=pair[lang==="pt"?0:1];
    const aria={"niche-left":["Girar à esquerda","Rotate left"],"niche-right":["Girar à direita","Rotate right"],"niche-up":["Inclinar acima","Tilt up"],"niche-down":["Inclinar abaixo","Tilt down"],"niche-canvas":["Esquema conceitual tridimensional de fibras musculares e células; controles de rotação abaixo","Conceptual three-dimensional diagram of muscle fibers and cells; camera controls below"]};
    for(const [id,pair] of Object.entries(aria))$(id).setAttribute("aria-label",pair[lang==="pt"?0:1]);
    $("niche-lang").textContent=lang==="pt"?"EN":"PT-BR";fillPop();update();
  }
  function rotate(dx,dy){yaw+=dx;pitch=Math.max(-1.3,Math.min(1.3,pitch+dy));schedule();}
  $("niche-left").onclick=()=>rotate(-.24,0);$("niche-right").onclick=()=>rotate(.24,0);$("niche-up").onclick=()=>rotate(0,-.2);$("niche-down").onclick=()=>rotate(0,.2);
  $("niche-reset").onclick=()=>{yaw=.42;pitch=.42;schedule();};
  canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);};
  canvas.onpointermove=e=>{if(drag){rotate((e.clientX-drag[0])*.009,(e.clientY-drag[1])*.009);drag=[e.clientX,e.clientY];}};
  canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=()=>{drag=null;};
  canvas.onkeydown=e=>{const moves={ArrowLeft:[-.24,0],ArrowRight:[.24,0],ArrowUp:[0,-.2],ArrowDown:[0,.2]};if(moves[e.key]){e.preventDefault();rotate(...moves[e.key]);}};
  $("niche-lang").onclick=()=>{lang=lang==="pt"?"en":"pt";translate();};
  $("niche-pop").onchange=update;$("niche-day").onchange=update;$("niche-cohort").onchange=()=>{fillDays();update();};
  $("niche-experiment").onclick=()=>$("btn-tab-saturable").click();
  $("btn-tab-niche").addEventListener("click",schedule);
  if(typeof ResizeObserver!=="undefined")new ResizeObserver(schedule).observe(canvas);
  else window.addEventListener("resize",schedule);
  try{data=JSON.parse($("mesa-viva-data").textContent);}catch(e){data=null;}
  fillPop();fillDays();translate();
})();
