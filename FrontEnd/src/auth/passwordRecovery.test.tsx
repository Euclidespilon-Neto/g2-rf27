import { fireEvent, render, screen } from '@testing-library/react'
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

    expect(screen.getByRole('link', { name: 'Esqueceu sua senha?' }))
      .toHaveAttribute('href', '/esqueci-senha')
  })

  it('impede o envio do pedido com e-mail vazio ou inválido', async () => {
    window.history.replaceState(null, '', '/esqueci-senha')
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    render(<AuthProvider><App /></AuthProvider>)

    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Enviar link' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Informe um endereço de e-mail válido.')

    fireEvent.change(screen.getByRole('textbox', { name: 'E-mail' }), {
      target: { value: 'invalido' },
    })
    await user.click(screen.getByRole('button', { name: 'Enviar link' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Informe um endereço de e-mail válido.')
    expect(fetchMock).not.toHaveBeenCalled()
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
    expect(screen.getByRole('link', { name: 'Voltar para o login' })).toHaveAttribute('href', '/login')
    expect(fetchMock).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/auth/password-reset/request',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ email: 'gabriela@example.com' }),
      }),
    )
  })

  it('mostra erro amigável quando o pedido de recuperação falha na API', async () => {
    window.history.replaceState(null, '', '/esqueci-senha')
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    render(<AuthProvider><App /></AuthProvider>)

    const user = userEvent.setup()
    await user.type(screen.getByRole('textbox', { name: 'E-mail' }), 'gabriela@example.com')
    await user.click(screen.getByRole('button', { name: 'Enviar link' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível enviar o pedido')
    expect(screen.getByRole('button', { name: 'Enviar link' })).toBeEnabled()
  })

  it('bloqueia a redefinição quando a URL não traz token', () => {
    window.history.replaceState(null, '', '/redefinir-senha')
    render(<AuthProvider><App /></AuthProvider>)

    expect(screen.getByRole('alert')).toHaveTextContent('Este link é inválido.')
    expect(screen.getByRole('link', { name: 'Pedir outro link' })).toHaveAttribute('href', '/esqueci-senha')
  })

  it('valida tamanho mínimo, limite de 72 bytes e confirmação da nova senha', async () => {
    window.history.replaceState(null, '', '/redefinir-senha?token=token-de-teste')
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    render(<AuthProvider><App /></AuthProvider>)

    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Nova senha'), '12345')
    await user.type(screen.getByLabelText('Confirme a nova senha'), '12345')
    await user.click(screen.getByRole('button', { name: 'Alterar senha' }))
    expect(screen.getByRole('alert')).toHaveTextContent('pelo menos 6 caracteres e no máximo 72 bytes')

    fireEvent.change(screen.getByLabelText('Nova senha'), { target: { value: 'a'.repeat(73) } })
    fireEvent.change(screen.getByLabelText('Confirme a nova senha'), { target: { value: 'a'.repeat(73) } })
    await user.click(screen.getByRole('button', { name: 'Alterar senha' }))
    expect(screen.getByRole('alert')).toHaveTextContent('pelo menos 6 caracteres e no máximo 72 bytes')

    fireEvent.change(screen.getByLabelText('Nova senha'), { target: { value: 'nova-senha-123' } })
    fireEvent.change(screen.getByLabelText('Confirme a nova senha'), { target: { value: 'outra-senha-123' } })
    await user.click(screen.getByRole('button', { name: 'Alterar senha' }))
    expect(screen.getByRole('alert')).toHaveTextContent('As senhas não conferem.')
    expect(fetchMock).not.toHaveBeenCalled()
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
    expect(screen.getByRole('link', { name: 'Ir para o login' })).toHaveAttribute('href', '/login')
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

  it('mostra erro genérico quando a confirmação de senha falha por indisponibilidade', async () => {
    window.history.replaceState(null, '', '/redefinir-senha?token=token-de-teste')
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({ detail: 'stack trace' }, 500)))
    render(<AuthProvider><App /></AuthProvider>)

    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Nova senha'), 'nova-senha-123')
    await user.type(screen.getByLabelText('Confirme a nova senha'), 'nova-senha-123')
    await user.click(screen.getByRole('button', { name: 'Alterar senha' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível alterar a senha')
    expect(screen.queryByText(/stack trace/)).not.toBeInTheDocument()
  })
})
