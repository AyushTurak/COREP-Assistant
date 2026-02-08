import React from 'react'


export default function ResultView({result}){
if(!result) return <div className="p-4 bg-white rounded shadow">No result yet</div>
const {llm_out, retrieved, flags} = result
return (
<div className="bg-white p-4 rounded shadow">
<h2 className="font-semibold">Result</h2>
<pre className="my-2 p-2 bg-slate-100 rounded">{JSON.stringify(llm_out,null,2)}</pre>
<h3 className="mt-3 font-semibold">Retrieved paragraphs</h3>
<ul className="list-disc pl-6">
{retrieved.map(r=> <li key={r.meta?.paragraph_id}>{r.meta?.paragraph_id} (score: {r.score.toFixed(3)})</li>)}
</ul>
<h3 className="mt-3 font-semibold">Validation flags</h3>
<ul className="pl-6">
{flags.map((f,i)=> <li key={i}>{f.level}: {f.code} — {f.message}</li>)}
</ul>
</div>
)
}