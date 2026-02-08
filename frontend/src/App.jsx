import React from 'react'
import QueryPanel from './components/QueryPanel'
import ResultView from './components/ResultView'


export default function App(){
const [result,setResult] = React.useState(null)
return (
<div className="p-6 bg-slate-50 min-h-screen">
<h1 className="text-2xl font-bold mb-4">COREP Assistant — Prototype</h1>
<div className="grid grid-cols-3 gap-6">
<div className="col-span-1">
<QueryPanel onResult={setResult} />
</div>
<div className="col-span-2">
<ResultView result={result} />
</div>
</div>
</div>
)
}