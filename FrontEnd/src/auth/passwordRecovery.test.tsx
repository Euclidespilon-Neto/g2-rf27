import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import App from '../App'
import { AuthProvider } from './AuthProvider'

function response(payload: unknown, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

beforeEach(() => {
  window.sessionStorage.clear()
  vi.resetAllMocks()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('recuperação de senha', () => {
  it('abre o formulário a partir do login', () => {
    window.history.replaceState(null, '', '/login')
    render(<AuthProvider><App /></AuthProvider>)

    expect(screen.getByRole('link', { name: 'Esqueci minha senha' }))
      .toHaveAttribute('href', '/esqueci-senha')
  })

  it('pede o link e exibe a mesma confirmação genérica da API', async () => {
    window.history.replaceState(null, '', '/esqueci-senha')
    const fetchMock = vi.fn().mockResolvedValue(response({ message: 'ok' }))
    vi.stubGlobal('fetch', fetchMock)
    render(<AuthProvider><App /></AuthProvider>)

    const user = userEvent.setup()
    await user.type(screen.getByRole('textbox', { name: 'E-mail' }), 'gabriela@example.com')
    await user.click(screen.getByRole('button', { name: 'Enviar link' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Se o e-mail estiver cadastrado')
    expect(fetchMock).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/auth/password-reset/request',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ email: 'gabriela@example.com' }),
      }),
    )
  })

  it('redefine a senha com o token do link e remove o token do endereço', async () => {
    window.history.replaceState(null, '', '/redefinir-senha?token=token-de-teste')
    const fetchMock = vi.fn().mockResolvedValue(response({ message: 'ok' }))
    vi.stubGlobal('fetch', fetchMock)
    render(<AuthProvider><App /></AuthProvider>)

    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Nova senha'), 'nova-senha-123')
    await user.type(screen.getByLabelText('Confirme a nova senha'), 'nova-senha-123')
    await user.click(screen.getByRole('button', { name: 'Alterar senha' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Senha alterada')
    expect(fetchMock).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/auth/password-reset/confirm',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          token: 'token-de-teste', password: 'nova-senha-123',
          confirm_password: 'nova-senha-123',
        }),
      }),
    )
    expect(window.location.search).toBe('')
  })

  it('mostra link vencido sem exibir detalhes internos', async () => {
    window.history.replaceState(null, '', '/redefinir-senha?token=token-de-teste')
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({ detail: 'registro interno 123' }, 400)))
    render(<AuthProvider><App /></AuthProvider>)

    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Nova senha'), 'nova-senha-123')
    await user.type(screen.getByLabelText('Confirme a nova senha'), 'nova-senha-123')
    await user.click(screen.getByRole('button', { name: 'Alterar senha' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('link é inválido ou venceu')
    expect(screen.queryByText(/registro interno/)).not.toBeInTheDocument()
  })
})
