// Clean addresses for grinreach.thesomidee.com. The pages themselves live in public/grinreach/ and are also
// reachable under thesomidee.com/grinreach/, so nothing already shared stops working.
//   /                   Get started (two doors)        -> public/grinreach/start/
//   /home               GrinReach as a platform         -> public/grinreach/home/
//   /hackathonoverview  the hackathon dashboard         -> public/grinreach/
//   /register           business sign-up form           -> public/grinreach/register/
//   /admin              operations desk (sign-in)       -> public/grinreach/admin/
//   /favicon.ico, /favicon.svg, /apple-touch-icon.png  the GrinReach icons (not the main site's)
export const HOST = 'grinreach.thesomidee.com'
const PAGES = { '/': '/grinreach/start/', '/home': '/grinreach/home/', '/hackathonoverview': '/grinreach/', '/register': '/grinreach/register/', '/admin': '/grinreach/admin/', '/favicon.ico': '/grinreach/favicon.ico', '/favicon.svg': '/grinreach/favicon.svg', '/apple-touch-icon.png': '/grinreach/apple-touch-icon.png' }

export const isGrinHost = url => url.hostname === HOST

export async function serve(request, env) {
  if (request.method !== 'GET' && request.method !== 'HEAD') return new Response('Method not allowed', { status: 405 })
  const url = new URL(request.url)
  const path = url.pathname.replace(/\/+$/, '') || '/'
  const target = PAGES[path]
  if (!target) {
    return new Response('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Not found | GrinReach</title><body style="font:18px system-ui;background:#0a0a09;color:#f6f4ea;display:grid;place-items:center;min-height:100vh;margin:0;text-align:center"><p>That page is not here.<br><a style="color:#ffd21f" href="/">Back to GrinReach</a></p>', { status: 404, headers: { 'content-type': 'text/html; charset=utf-8', 'x-robots-tag': 'noindex' } })
  }
  const next = new URL(target, url)
  next.search = url.search
  return env.ASSETS.fetch(new Request(next, request))
}
