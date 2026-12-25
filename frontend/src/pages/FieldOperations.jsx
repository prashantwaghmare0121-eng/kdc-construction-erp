import { useEffect, useState } from 'react';
import { CheckCircle2, FileText, IndianRupee } from 'lucide-react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function FieldOperations() {
  const { user } = useAuth();
  const [sites, setSites] = useState([]);
  const [dprs, setDprs] = useState([]);
  const [expenses, setExpenses] = useState([]);

  const [siteId, setSiteId] = useState('');
  const [workCompleted, setWorkCompleted] = useState('');
  const [workPlanned, setWorkPlanned] = useState('');
  const [workforceCount, setWorkforceCount] = useState('15');

  const [expCategory, setExpCategory] = useState('unloading');
  const [expAmount, setExpAmount] = useState('');
  const [expDesc, setExpDesc] = useState('');

  const today = new Date().toISOString().slice(0, 10);
  const canApproveExpense = ['super_admin', 'management', 'project_manager', 'accounts'].includes(
    user?.role?.name
  );

  const loadData = async () => {
    const [siteRes, dprRes, expRes] = await Promise.all([
      api.get('/api/v1/sites'),
      api.get('/api/v1/operations/dpr'),
      api.get('/api/v1/operations/expenses'),
    ]);
    setSites(siteRes.data);
    setDprs(dprRes.data);
    setExpenses(expRes.data);
    if (siteRes.data.length && !siteId) setSiteId(siteRes.data[0].id);
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleDprSubmit = async (e) => {
    e.preventDefault();
    await api.post('/api/v1/operations/dpr', {
      site_id: Number(siteId),
      report_date: today,
      work_completed: workCompleted,
      work_planned: workPlanned,
      workforce_count: Number(workforceCount),
    });
    setWorkCompleted('');
    setWorkPlanned('');
    loadData();
  };

  const handleExpenseSubmit = async (e) => {
    e.preventDefault();
    await api.post('/api/v1/operations/expenses', {
      site_id: Number(siteId),
      category: expCategory,
      amount: expAmount,
      expense_date: today,
      description: expDesc,
    });
    setExpAmount('');
    setExpDesc('');
    loadData();
  };

  const handleApproveExpense = async (id) => {
    await api.post(`/api/v1/operations/expenses/${id}/review`, {
      status: 'approved',
      comments: 'Approved via KDC Portal',
    });
    loadData();
  };

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Field Operations (DPR & Site Expenses)</h2>
        <p className="text-sm text-slate-500">Daily site progress logs and petty cash expense approvals</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Submit DPR Card */}
        <form onSubmit={handleDprSubmit} className="bg-white p-6 rounded-2xl border border-slate-200 space-y-4 shadow-xs">
          <div className="flex items-center gap-2 text-slate-800 font-semibold">
            <FileText className="w-5 h-5 text-amber-500" />
            <h3>Submit Daily Progress Report ({today})</h3>
          </div>
          <select value={siteId} onChange={(e) => setSiteId(e.target.value)} className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
            {sites.map((s) => (
              <option key={s.id} value={s.id}>{s.name} ({s.site_code})</option>
            ))}
          </select>
          <textarea
            required
            rows={2}
            placeholder="Work completed today..."
            value={workCompleted}
            onChange={(e) => setWorkCompleted(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
          <div className="grid grid-cols-2 gap-3">
            <input
              placeholder="Work planned tomorrow"
              value={workPlanned}
              onChange={(e) => setWorkPlanned(e.target.value)}
              className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
            <input
              type="number"
              min="0"
              placeholder="Workers Present"
              value={workforceCount}
              onChange={(e) => setWorkforceCount(e.target.value)}
              className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <button type="submit" className="w-full bg-slate-900 text-white font-semibold py-2 rounded-xl text-sm cursor-pointer">
            Submit DPR
          </button>
        </form>

        {/* Submit Site Expense Card */}
        <form onSubmit={handleExpenseSubmit} className="bg-white p-6 rounded-2xl border border-slate-200 space-y-4 shadow-xs">
          <div className="flex items-center gap-2 text-slate-800 font-semibold">
            <IndianRupee className="w-5 h-5 text-emerald-600" />
            <h3>Record Site Expense</h3>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <select value={expCategory} onChange={(e) => setExpCategory(e.target.value)} className="border border-slate-300 rounded-lg px-3 py-2 text-sm">
              <option value="unloading">Loading / Unloading</option>
              <option value="transport">Local Transport</option>
              <option value="fuel">Diesel / Fuel</option>
              <option value="equipment_rental">Equipment Rental</option>
              <option value="petty_cash">Other Site Expense</option>
            </select>
            <input
              type="number"
              step="0.01"
              required
              placeholder="Amount (₹)"
              value={expAmount}
              onChange={(e) => setExpAmount(e.target.value)}
              className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <input
            required
            placeholder="Expense description & bill details..."
            value={expDesc}
            onChange={(e) => setExpDesc(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
          <button type="submit" className="w-full bg-amber-500 hover:bg-amber-600 text-slate-900 font-semibold py-2 rounded-xl text-sm cursor-pointer">
            Submit Expense for Approval
          </button>
        </form>
      </div>

      {/* Recent Site Expenses Table */}
      <div className="bg-white rounded-2xl border border-slate-200 overflow-x-auto shadow-xs">
        <div className="px-5 py-4 border-b border-slate-200 font-semibold text-slate-800">Recent Site Expenses</div>
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs uppercase text-slate-600">
            <tr>
              <th className="px-5 py-3">Date</th>
              <th className="px-5 py-3">Site</th>
              <th className="px-5 py-3">Category</th>
              <th className="px-5 py-3">Description</th>
              <th className="px-5 py-3">Amount</th>
              <th className="px-5 py-3">Status</th>
              {canApproveExpense && <th className="px-5 py-3">Action</th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {expenses.map((exp) => (
              <tr key={exp.id}>
                <td className="px-5 py-3">{exp.expense_date}</td>
                <td className="px-5 py-3">Site #{exp.site_id}</td>
                <td className="px-5 py-3 capitalize">{exp.category.replace('_', ' ')}</td>
                <td className="px-5 py-3">{exp.description}</td>
                <td className="px-5 py-3 font-mono font-semibold">₹{Number(exp.amount).toLocaleString('en-IN')}</td>
                <td className="px-5 py-3 capitalize">{exp.approval_status}</td>
                {canApproveExpense && (
                  <td className="px-5 py-3">
                    {exp.approval_status === 'pending' && (
                      <button
                        onClick={() => handleApproveExpense(exp.id)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 bg-emerald-600 text-white text-xs font-semibold rounded-lg cursor-pointer"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                      </button>
                    )}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
