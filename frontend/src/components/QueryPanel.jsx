import React from "react";
import axios from "axios";
import { Calculator, RotateCcw, Loader2 } from "lucide-react";

export default function QueryPanelSimple({ onResult }) {
  const [query, setQuery] = React.useState("Calculate CET1 and total own funds");
  const [institution, setInstitution] = React.useState("Bank A");
  const [ordinaryShares, setOrdinaryShares] = React.useState("120000000");
  const [retainedEarnings, setRetainedEarnings] = React.useState("30000000");

  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState("");
  const [result, setResult] = React.useState(null);

  const resetSample = () => {
    setQuery("Calculate CET1 and total own funds");
    setInstitution("Bank A");
    setOrdinaryShares("120000000");
    setRetainedEarnings("30000000");
    setError("");
    setResult(null);
  };

  const run = async () => {
    setError("");
    setResult(null);

    if (!query.trim()) return setError("Please enter a query.");
    if (!ordinaryShares.trim() || isNaN(Number(ordinaryShares))) return setError("Enter a valid number for Ordinary shares.");
    if (!retainedEarnings.trim() || isNaN(Number(retainedEarnings))) return setError("Enter a valid number for Retained earnings.");

    const scenario = {
      institution_name: institution || undefined,
      ordinary_shares: Number(ordinaryShares),
      retained_earnings: Number(retainedEarnings),
    };

    setLoading(true);
    try {
      const resp = await axios.post("/query", { query, scenario });
      setResult(resp.data);
      setError("");
      if (typeof onResult === "function") onResult(resp.data);
    } catch (err) {
      if (err.response) {
        setError(`Server ${err.response.status}: ${err.response.data?.error || 'unexpected error'}`);
      } else {
        setError("No response from server. Is the backend running? (Check proxy/CORS)");
      }
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
      run();
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-6">
      <div className="bg-white rounded-xl shadow-lg border border-gray-200 overflow-hidden">
        <div className="bg-gradient-to-r from-blue-600 to-blue-700 px-6 py-5 flex items-center gap-3">
          <Calculator className="w-7 h-7 text-white" />
          <h2 className="text-2xl font-bold text-white tracking-tight">COREP Assistant</h2>
        </div>

        <div className="p-6 space-y-6">
          <div className="space-y-2">
            <label className="block text-sm font-semibold text-gray-700">Query</label>
            <textarea
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={handleKeyPress}
              rows={3}
              placeholder="Ask a question about capital adequacy calculations..."
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all resize-none text-gray-900 placeholder-gray-400"
            />
            <p className="text-xs text-gray-500">Press Cmd/Ctrl + Enter to run</p>
          </div>

          <div className="space-y-2">
            <label className="block text-sm font-semibold text-gray-700">Institution Name</label>
            <input
              value={institution}
              onChange={(e) => setInstitution(e.target.value)}
              placeholder="e.g., Bank A"
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all text-gray-900 placeholder-gray-400"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="block text-sm font-semibold text-gray-700">Ordinary Shares</label>
              <input
                value={ordinaryShares}
                onChange={(e) => setOrdinaryShares(e.target.value)}
                inputMode="numeric"
                placeholder="0"
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all text-gray-900 placeholder-gray-400"
              />
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-semibold text-gray-700">Retained Earnings</label>
              <input
                value={retainedEarnings}
                onChange={(e) => setRetainedEarnings(e.target.value)}
                inputMode="numeric"
                placeholder="0"
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all text-gray-900 placeholder-gray-400"
              />
            </div>
          </div>

          <div className="flex gap-3">
            <button
              onClick={run}
              disabled={loading}
              className="flex items-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 disabled:cursor-not-allowed text-white font-semibold rounded-lg shadow-md hover:shadow-lg transition-all duration-200"
            >
              {loading ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Running...
                </>
              ) : (
                <>
                  <Calculator className="w-5 h-5" />
                  Run Query
                </>
              )}
            </button>
            <button
              onClick={resetSample}
              className="flex items-center gap-2 px-6 py-3 bg-gray-100 hover:bg-gray-200 text-gray-700 font-semibold rounded-lg transition-all duration-200"
            >
              <RotateCcw className="w-5 h-5" />
              Reset
            </button>
          </div>

          {error && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-sm font-medium text-red-800">{error}</p>
            </div>
          )}

          <div className="bg-gray-50 rounded-lg p-5 border border-gray-200">
            <h3 className="text-sm font-bold text-gray-700 mb-3">Input Scenario</h3>
            <pre className="bg-white p-4 rounded-md border border-gray-200 text-xs text-gray-800 overflow-x-auto font-mono">
              {JSON.stringify({
                institution_name: institution || undefined,
                ordinary_shares: Number(ordinaryShares || 0),
                retained_earnings: Number(retainedEarnings || 0),
              }, null, 2)}
            </pre>
          </div>

          {result !== null && (
            <div className="bg-gradient-to-br from-green-50 to-emerald-50 rounded-lg p-5 border border-green-200 shadow-sm">
              <h3 className="text-sm font-bold text-green-800 mb-3">Response</h3>
              <pre className="bg-white p-4 rounded-md border border-green-200 text-xs text-gray-800 overflow-x-auto font-mono whitespace-pre-wrap">
                {JSON.stringify(result, null, 2)}
              </pre>
            </div>
          )}

          <div className="bg-blue-50 border-l-4 border-blue-400 p-4 rounded-r-lg">
            <p className="text-xs text-blue-800">
              <span className="font-semibold">Dev tip:</span> Add <code className="bg-blue-100 px-2 py-0.5 rounded text-blue-900">"proxy": "http://localhost:8000"</code> to package.json to avoid CORS during development.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
