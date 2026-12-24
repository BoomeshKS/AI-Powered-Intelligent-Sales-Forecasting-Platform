import { useState } from "react";
import { Processing } from "../../components/ui";
import { request } from "../../session";
import { money } from "../../components/charts/RevenueChart";

const columns=["reference","sold_on","sku","product","category","rep","quantity","unit_price","unit_cost","discount","currency"];

export function ImportSales({onChange}) {
  const [file,setFile]=useState(null),[headers,setHeaders]=useState([]),[mapping,setMapping]=useState({});
  const [preview,setPreview]=useState(null),[message,setMessage]=useState(""),[busy,setBusy]=useState(false);
  async function selectFile(e) {
    const next=e.target.files[0];setFile(null);setPreview(null);setMessage("");setHeaders([]);setMapping({});
    if(!next) return;
    try {
      if(next.size>4*1024*1024) throw Error("Choose a file under 4 MiB.");
      const first=(await next.text()).replace(/^\uFEFF/,"").split(/\r?\n/)[0];
      const names=first.match(/("(?:[^"]|"")*"|[^,]+)(?=,|$)/g)?.map(s=>s.replace(/^"|"$/g,"").replaceAll('""','"'))||[];
      setHeaders(names);setFile(next);
      setMapping(Object.fromEntries(columns.map(c=>[c,names.find(h=>h.toLowerCase()===c)||""])));
    }catch(err){setMessage(err.message);}
  }
  async function upload(commit) {
    setBusy(true);setMessage("");
    const form=new FormData();form.append("file",file);form.append("mapping",JSON.stringify(mapping));
    try {
      const data=await request("/workspace/import?commit="+commit,{method:"POST",body:form});
      if(commit){setMessage(`Imported ${data.imported} transaction${data.imported===1?"":"s"} in batch ${data.batch_id}.`);setPreview(null);setFile(null);onChange();}
      else setPreview(data);
    }catch(err){setMessage(err.message);}finally{setBusy(false);}
  }
  return <section className="sg-panel"><div className="sg-split"><div><h2>Import sales</h2><p>Preview and validate up to 10,000 INR transaction lines per file.</p></div><div className="sg-actions"><a href="/templates/sales.csv" download>CSV template</a><a href="/templates/demo-history.csv" download>Demo history</a></div></div>
    <label className="sg-file">Historical sales CSV<input type="file" accept=".csv,text/csv" onChange={selectFile} disabled={busy}/></label>
    {file&&<details><summary>Map CSV columns</summary><div className="sg-fields">{columns.map(c=><label key={c}>{c}<select value={mapping[c]} onChange={e=>{setPreview(null);setMapping({...mapping,[c]:e.target.value});}}><option value="">Select a column</option>{headers.map(h=><option key={h}>{h}</option>)}</select></label>)}</div></details>}
    {busy&&<Processing>Checking sales data…</Processing>}
    {file&&<button className="button secondary" disabled={busy} onClick={()=>upload(false)}>Preview import</button>}
    {preview&&<div aria-live="polite"><p>{preview.rows} valid lines · {preview.error_count} errors</p>
      {preview.errors.map((x,i)=><p key={i} className="sg-error">Row {x.row} · {x.reason}</p>)}
      {preview.preview.map(x=><small className="sg-preview" key={x.reference}>{x.reference} · {x.product} · {x.quantity} × {money(x.unit_price)}</small>)}
      <button className="button primary" disabled={busy||!!preview.error_count} onClick={()=>upload(true)}>Import validated rows</button></div>}
    {message&&<p role="status">{message}</p>}</section>;
}

export function SalesForm({kind,leads,products,onChange}) {
  const [busy,setBusy]=useState(false),[message,setMessage]=useState("");
  const isDeal=kind==="deal";
  async function submit(e) {
    e.preventDefault();const form=e.currentTarget;
    const values=Object.fromEntries(new FormData(form));
    setBusy(true);setMessage("");
    try {
      await request("/workspace/"+(isDeal?"deals":"targets"),{method:"POST",body:JSON.stringify(values)});
      form.reset();setMessage(isDeal?"Deal created.":"Revenue target saved.");onChange();
    }catch(err){setMessage(err.message);}finally{setBusy(false);}
  }
  return <details className="sg-panel"><summary>{isDeal?"Create a deal":"Set a revenue target"}</summary>
    <form className="sg-fields" onSubmit={submit}>
      {isDeal&&<><label>Deal name<input name="title" required maxLength={160}/></label>
      <label>Lead<select name="lead_id" required><option value="">Choose lead</option>{leads.map(l=><option key={l.lead_id} value={l.lead_id}>{l.company_name}</option>)}</select></label>
      <label>Product<select name="product_id" required><option value="">Choose product</option>{products.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label></>}
      <label>Sales representative<input name="rep" required maxLength={100}/></label>
      {(isDeal?[["Quantity","quantity","number"],["Unit price (INR)","unit_price","number"],["Discount (INR)","discount","number"],["Win probability (0–1)","win_probability","number"],["Expected close","expected_close","date"]]:
          [["Period start","start","date"],["Period end","end","date"],["Revenue target (INR)","amount","number"]]).map(([label,name,type])=>
        <label key={name}>{label}<input required name={name} type={type} min={type==="number"?(name==="quantity"?1:0):undefined} max={name==="win_probability"?1:undefined} step={type==="number"&&name!=="quantity"?".01":undefined} defaultValue={name==="quantity"?1:name==="discount"?0:undefined}/></label>)}
      <button className="button primary" disabled={busy}>Save {isDeal?"deal":"target"}</button>
    </form>{message&&<p role="status">{message}</p>}</details>;
}
