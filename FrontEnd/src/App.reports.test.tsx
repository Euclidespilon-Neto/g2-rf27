import { render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'

import App from './App'
import { AuthProvider } from './auth/AuthProvider'
import { createSession, storeSession } from './auth/session'

vi.mock('./routing/navigation', () => ({ redirectTo: vi.fn() }))

function jsonResponse(payload: unknown): Response {
  return new Response(JSON.stringify(payload), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
}

function tokenWithExpiration() {
  const payload = btoa(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + 3600 }))
  return `header.${payload}.signature`
}

beforeEach(() => {
  window.sessionStorage.clear()
  window.localStorage.clear()
  storeSession(createSession({ access_token: tokenWithExpiration(), token_type: 'bearer' }))
  vi.stubGlobal('fetch', vi.fn<typeof fetch>((input) => {
    const url = String(input)
    if (url.endsWith('/me')) {
      return Promise.resolve(jsonResponse({
        message: 'Acesso autorizado',
        user: { user_id: 'helena', email: 'helena.prado@exemplo.cultureos.com', role: 'hr' },
      }))
    }
    if (url.includes('/permissions/me')) {
      return Promise.resolve(jsonResponse(['goals.export']))
    }
    return Promise.resolve(jsonResponse([]))
  }))
  window.history.replaceState(null, '', '/relatorios')
})

afterEach(() => {
  vi.unstubAllGlobals()
})

it('abre a tela de Relatórios na rota /relatorios', async () => {
  render(<AuthProvider><App /></AuthProvider>)

  expect(await screen.findByRole('heading', { level: 1, name: 'Relatórios' })).toBeInTheDocument()
})
