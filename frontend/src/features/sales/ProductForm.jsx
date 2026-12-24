import { useState } from "react";
import { request } from "../../session";

export default function ProductForm({products,onChange}) {
  const [id,setId]=useState(""),[busy,setBusy]=useState(false),[status,setStatus]=useState("");
  const product=products.find(p=>String(p.id)===id);
  async function save(e) {
    e.preventDefault();setStatus("");setBusy(true);
    const data=Object.fromEntries(new FormData(e.currentTarget));
    if(!data.unit_cost)data.unit_cost=null;
    try {
      await request("/workspace/products"+(id?"/"+id:""),{method:id?"PATCH":"POST",body:JSON.stringify(data)});
      setStatus("Product saved.");onChange();
    }catch(err){setStatus(err.message);}finally{setBusy(false);}
  }
  return <details className="sg-panel"><summary>Manage product catalog</summary><div className="sg-fields"><label>Catalog item
    <select value={id} onChange={e=>{setId(e.target.value);setStatus("");}}><option value="">New product</option>{products.map(p=><option key={p.id} value={p.id}>{p.sku} · {p.name}</option>)}</select></label></div>
    <form className="sg-fields" key={id} onSubmit={save}>
      {!id&&[["sku","SKU",80],["name","Product name",160],["category","Category",100]].map(([key,label,max])=><label key={key}>{label}<input name={key} maxLength={max} required/></label>)}
      <label>List price (INR)<input type="number" step=".01" min="0" name="unit_price" defaultValue={product?.unit_price??""} required/></label>
      <label>Unit cost (INR, optional)<input type="number" step=".01" min="0" name="unit_cost" defaultValue={product?.unit_cost??""}/></label>
      <button className="button secondary" disabled={busy}>Save product</button></form>{status&&<p role="status">{status}</p>}</details>;
}
