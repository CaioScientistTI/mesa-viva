"use strict";
const assert=require("node:assert/strict");
const {days,observed,project,cells}=require("../web/niche.js");
const {observed_summary:data}=require("../data/processed/mesa_viva_workbench_data.json");
assert.equal(new Set(cells.map(c=>c[0])).size,10);
for(const key of ["mckellar_10","demicheli_all_10","demicheli_non_facs_10"]){
  const rows=data[key];assert.ok(days(rows).length>0);
  for(const d of days(rows))for(const cell of cells){
    const found=observed(rows,d,cell[0]);
    assert.ok(found);
    assert.equal(found.day,d);
    assert.equal(found.state,cell[0]);
    assert.ok(found.prop_mean>=0&&found.prop_mean<=1);
  }
  assert.equal(observed(rows,999,"QSC"),null);
}
const a=project([1,2,3],0,0,600,400), b=project([1,2,3],Math.PI/2,0,600,400);
assert.notEqual(a[0],b[0]);assert.ok(a.every(Number.isFinite)&&b.every(Number.isFinite));
console.log("Nicho: contratos de dados e projeção 3D aprovados.");
