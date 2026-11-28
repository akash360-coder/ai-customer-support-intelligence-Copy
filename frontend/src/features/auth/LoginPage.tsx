import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { Headphones, LoaderCircle } from "lucide-react";
import { useAuth } from "../../app/AuthContext";
import { getApiError } from "../../services/api";

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (user) return <Navigate to="/dashboard" replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    if (!email.trim()) return setError("Email is required.");
    if (!password) return setError("Password is required.");
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      navigate((location.state as { from?: Location })?.from?.pathname ?? "/dashboard", {
        replace: true,
      });
    } catch (caught) {
      setError(getApiError(caught, "Login failed."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="grid min-h-screen lg:grid-cols-[1fr_480px]">
      <div className="hidden bg-slate-950 p-12 text-white lg:flex lg:flex-col lg:justify-between">
        <div className="flex items-center gap-3"><Headphones size={24} /><span className="font-semibold">SupportDesk</span></div>
        <div className="max-w-lg">
          <p className="text-sm font-medium text-blue-300">Operations workspace</p>
          <h1 className="mt-4 text-4xl font-semibold leading-tight">Customer support, organized around action.</h1>
          <p className="mt-5 text-slate-300">Manage queues, assignments, and resolution progress from one secure workspace.</p>
        </div>
        <p className="text-xs text-slate-500">AI Customer Support & Ticket Intelligence</p>
      </div>
      <div className="flex items-center justify-center bg-white px-6">
        <form onSubmit={submit} className="w-full max-w-sm" noValidate>
          <div className="mb-8 flex items-center gap-3 lg:hidden"><Headphones size={22} /><span className="font-semibold">SupportDesk</span></div>
          <h2 className="text-2xl font-semibold text-slate-950">Welcome back</h2>
          <p className="mt-2 text-sm text-slate-500">Sign in to your support workspace.</p>
          {error && <div className="mt-5 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">{error}</div>}
          <label className="mt-6 block text-sm font-medium text-slate-700">Email
            <input className="mt-2 w-full rounded-lg border border-slate-300 px-3.5 py-3 text-sm outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100" type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" />
          </label>
          <label className="mt-4 block text-sm font-medium text-slate-700">Password
            <input className="mt-2 w-full rounded-lg border border-slate-300 px-3.5 py-3 text-sm outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100" type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" />
          </label>
          <button disabled={submitting} className="mt-6 flex w-full items-center justify-center gap-2 rounded-lg bg-slate-950 px-4 py-3 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-60">
            {submitting && <LoaderCircle className="animate-spin" size={17} />} Sign in
          </button>
          <p className="mt-5 text-center text-sm text-slate-500">No account? <Link className="font-semibold text-blue-700" to="/register">Create one</Link></p>
        </form>
      </div>
    </main>
  );
}
