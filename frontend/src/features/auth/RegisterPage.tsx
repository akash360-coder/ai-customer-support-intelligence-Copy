import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Headphones, LoaderCircle } from "lucide-react";
import { authApi } from "../../services/client";
import { getApiError } from "../../services/api";

export function RegisterPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: "", email: "", password: "", confirmation: "" });
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    if (form.full_name.trim().length < 2) return setError("Enter your full name.");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) return setError("Enter a valid email address.");
    if (form.password.length < 12) return setError("Password must contain at least 12 characters.");
    if (form.password !== form.confirmation) return setError("Passwords do not match.");
    setSubmitting(true);
    try {
      await authApi.register({ full_name: form.full_name, email: form.email, password: form.password });
      setSuccess("Account created. Redirecting to sign in...");
      window.setTimeout(() => navigate("/login"), 900);
    } catch (caught) {
      setError(getApiError(caught, "Registration failed."));
    } finally {
      setSubmitting(false);
    }
  };

  const update = (field: keyof typeof form, value: string) => setForm((current) => ({ ...current, [field]: value }));

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 px-5 py-10">
      <form onSubmit={submit} className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-7 shadow-sm" noValidate>
        <div className="mb-6 flex items-center gap-3"><div className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-950 text-white"><Headphones size={19} /></div><span className="font-semibold">SupportDesk</span></div>
        <h1 className="text-2xl font-semibold text-slate-950">Create customer account</h1>
        <p className="mt-2 text-sm text-slate-500">Customer accounts can create and track permitted tickets.</p>
        {error && <div className="mt-5 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">{error}</div>}
        {success && <div className="mt-5 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700" role="status">{success}</div>}
        {[
          ["full_name", "Full name", "text"],
          ["email", "Email", "email"],
          ["password", "Password", "password"],
          ["confirmation", "Confirm password", "password"],
        ].map(([field, label, type]) => (
          <label key={field} className="mt-4 block text-sm font-medium text-slate-700">{label}
            <input type={type} value={form[field as keyof typeof form]} onChange={(event) => update(field as keyof typeof form, event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3.5 py-3 text-sm outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100" autoComplete={field === "email" ? "email" : "new-password"} />
          </label>
        ))}
        <button disabled={submitting} className="mt-6 flex w-full items-center justify-center gap-2 rounded-lg bg-slate-950 px-4 py-3 text-sm font-semibold text-white disabled:opacity-60">
          {submitting && <LoaderCircle className="animate-spin" size={17} />} Create account
        </button>
        <p className="mt-5 text-center text-sm text-slate-500">Already registered? <Link className="font-semibold text-blue-700" to="/login">Sign in</Link></p>
      </form>
    </main>
  );
}
