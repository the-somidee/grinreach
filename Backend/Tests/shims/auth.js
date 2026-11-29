// Test copy of the website's worker/auth.js (same behaviour: asks Supabase who a token belongs to, then checks ADMIN_EMAILS).
import { SUPABASE_URL, SUPABASE_KEY } from '../src/lib/supabaseConfig.js'

const emails = value => String(value || '').split(',').map(e => e.trim().toLowerCase()).filter(Boolean)

export async function getUser(request) {
  const token = /^Bearer\s+(\S+)$/i.exec(request.headers.get('authorization') || '')?.[1]
  if (!token) return null
  try {
    const res = await fetch(`${SUPABASE_URL}/auth/v1/user`, { headers: { apikey: SUPABASE_KEY, Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(5000) })
    if (!res.ok) return null
    const user = await res.json()
    return user?.email ? { email: String(user.email).toLowerCase() } : null
  } catch {
    return null
  }
}
export const isAdmin = (user, env) => !!user && emails(env.ADMIN_EMAILS).includes(user.email)
export const json = (data, status = 200) => Response.json(data, { status, headers: { 'cache-control': 'no-store' } })
