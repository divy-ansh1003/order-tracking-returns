// AD-1: admin sign-in.
// TODO (B-17, B-24): call POST /api/v1/admin/auth/login and keep the JWT in memory.
export function AdminLoginPage() {
  return (
    <section className="mx-auto max-w-md">
      <h1 className="text-2xl font-semibold">Admin sign in</h1>
      <form className="mt-6 space-y-4 rounded-lg border border-slate-200 bg-white p-5">
        <label className="block">
          <span className="text-sm font-medium">Email</span>
          <input type="email" required className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2" />
        </label>
        <label className="block">
          <span className="text-sm font-medium">Password</span>
          <input type="password" required className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2" />
        </label>
        <button type="submit" disabled className="w-full rounded-md bg-slate-400 px-4 py-2 font-medium text-white">
          Sign in (coming in Sprint 3)
        </button>
      </form>
    </section>
  )
}
