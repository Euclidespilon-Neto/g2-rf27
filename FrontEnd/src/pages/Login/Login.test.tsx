import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { AuthProvider } from '../../auth/AuthProvider'
import { AUTH_SESSION_KEY } from '../../auth/session'
import { Login } from './Login'

const { redirectTo } = vi.hoisted(() => ({ redirectTo: vi.fn() }))
vi.mock('../../routing/navigation', () => ({ redirectTo }))

function tokenWithExpiration(secondsFromNow = 3600) {
  const payload = btoa(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + secondsFromNow }))
  return `header.${payload}.signature`
}

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

function renderLogin() {
  return render(<AuthProvider><Login /></AuthProvider>)
}

beforeEach(() => {
  vi.resetAllMocks()
  window.sessionStorage.clear()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('tela de login', () => {
  it('apresenta a proposta de valor do CultureOS', () => {
    renderLogin()

    const about = screen.getByRole('complementary', { name: 'Sobre o CultureOS' })
    expect(about).toHaveTextContent('Gestão de pessoas, performance e cultura em um só lugar.')
    const items = screen.getByRole('list', { name: 'Recursos do CultureOS' })
    expect(items.querySelectorAll('li')).toHaveLength(3)
    expect(items).toHaveTextContent('Metas e OKRs')
    expect(items).toHaveTextContent('Avaliações 360°')
    expect(items).toHaveTextContent('Gestão de desempenho')
  })

  it('mostra o título, o contexto, o link de recuperação e o rodapé completo do projeto', () => {
    renderLogin()

    const main = screen.getByRole('main')
    expect(screen.getByRole('heading', { name: 'Entrar na sua conta' })).toBeInTheDocument()
    expect(main).toHaveTextContent('Acesse o CultureOS para gerenciar pessoas, metas e resultados da sua equipe.')
    expect(screen.getByRole('link', { name: 'Esqueceu sua senha?' }))
      .toHaveAttribute('href', '/esqueci-senha')

    const footer = screen.getByRole('contentinfo')
    expect(footer).toHaveTextContent('CultureOS · Pessoas, cultura e evolução')
    expect(footer).toHaveTextContent('Projeto da disciplina de Desenvolvimento de Sistemas')
    expect(footer).toHaveTextContent('Ulbra Palmas · 2026/2')
    expect(footer).toHaveTextContent('Desenvolvido pela BitStudioLabs')
    expect(footer).toHaveTextContent(`© ${new Date().getFullYear()} Culture OS`)
    expect(screen.getByRole('link', { name: 'Repositório do Culture OS no GitHub' }))
      .toHaveAttribute('href', 'https://github.com/BitStudioLabs/culture-os')
  })

  it('alterna a visibilidade da senha', async () => {
    renderLogin()
    const user = userEvent.setup()
    const password = screen.getByLabelText('Senha')

    expect(password).toHaveAttribute('type', 'password')
    await user.click(screen.getByRole('button', { name: 'Mostrar senha' }))
    expect(password).toHaveAttribute('type', 'text')
    await user.click(screen.getByRole('button', { name: 'Ocultar senha' }))
    expect(password).toHaveAttribute('type', 'password')
  })

  it('exige e-mail quando apenas a senha é informada e marca campos inválidos', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    renderLogin()
    const user = userEvent.setup()

    await user.type(screen.getByRole('textbox', { name: 'E-mail' }), '   ')
    await user.type(screen.getByLabelText('Senha'), '123456')
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(screen.getByRole('alert')).toHaveTextContent('Preencha e-mail para entrar.')
    expect(screen.getByRole('textbox', { name: 'E-mail' })).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByRole('textbox', { name: 'E-mail' })).toHaveAttribute('aria-describedby', 'login-error')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('exige senha quando apenas o e-mail válido é informado', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    renderLogin()
    const user = userEvent.setup()

    await user.type(screen.getByRole('textbox', { name: 'E-mail' }), 'pessoa@exemplo.cultureos.com')
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(screen.getByRole('alert')).toHaveTextContent('Preencha senha para entrar.')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('recusa e-mail malformado sem chamar a API', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    renderLogin()

    fireEvent.change(screen.getByRole('textbox', { name: 'E-mail' }), {
      target: { value: 'sem-arroba' },
    })
    fireEvent.change(screen.getByLabelText('Senha'), { target: { value: '123456' } })
    await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(screen.getByRole('alert')).toHaveTextContent('Informe um endereço de e-mail válido.')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('trata resposta 403 como credenciais incorretas sem expor detalhe interno', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse({ detail: 'Conta bloqueada internamente' }, 403)),
    )
    renderLogin()
    const user = userEvent.setup()

    await user.type(screen.getByRole('textbox', { name: 'E-mail' }), 'pessoa@exemplo.cultureos.com')
    await user.type(screen.getByLabelText('Senha'), 'senha-errada')
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('E-mail ou senha incorretos.')
    expect(screen.queryByText(/bloqueada internamente/)).not.toBeInTheDocument()
    expect(window.sessionStorage.getItem(AUTH_SESSION_KEY)).toBeNull()
    expect(redirectTo).not.toHaveBeenCalled()
  })

  it('trata erro 422 da API com mensagem genérica amigável', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse({ detail: 'Validation error payload' }, 422)),
    )
    renderLogin()
    const user = userEvent.setup()

    await user.type(screen.getByRole('textbox', { name: 'E-mail' }), 'pessoa@exemplo.cultureos.com')
    await user.type(screen.getByLabelText('Senha'), '123456')
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Ocorreu um erro inesperado. Tente novamente.')
    expect(redirectTo).not.toHaveBeenCalled()
  })

  it('limpa espaços extras do e-mail, permite envio via Enter e limpa erro após nova tentativa bem-sucedida', async () => {
    const fetchMock = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(jsonResponse({ detail: 'Invalid credentials' }, 401))
      .mockResolvedValueOnce(jsonResponse({ access_token: tokenWithExpiration(), token_type: 'bearer' }))
    vi.stubGlobal('fetch', fetchMock)
    renderLogin()
    const user = userEvent.setup()

    await user.type(screen.getByRole('textbox', { name: 'E-mail' }), '  admin@exemplo.cultureos.com  ')
    await user.type(screen.getByLabelText('Senha'), 'errada{Enter}')

    expect(await screen.findByRole('alert')).toHaveTextContent('E-mail ou senha incorretos.')

    await user.clear(screen.getByLabelText('Senha'))
    await user.type(screen.getByLabelText('Senha'), 'certa123{Enter}')

    await waitFor(() => expect(redirectTo).toHaveBeenCalledWith('/'))
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(fetchMock.mock.calls[1][1]).toMatchObject({
      method: 'POST',
      body: JSON.stringify({ email: 'admin@exemplo.cultureos.com', password: 'certa123' }),
    })
  })

  it('desabilita o botão de exibir senha durante o envio para evitar interação concorrente', async () => {
    let finish!: (response: Response) => void
    vi.stubGlobal('fetch', vi.fn<typeof fetch>(() => new Promise<Response>((resolve) => {
      finish = resolve
    })))
    renderLogin()
    const user = userEvent.setup()

    await user.type(screen.getByRole('textbox', { name: 'E-mail' }), 'admin@exemplo.cultureos.com')
    await user.type(screen.getByLabelText('Senha'), '123456')
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(screen.getByRole('button', { name: 'Mostrar senha' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Entrando...' })).toBeDisabled()

    finish(jsonResponse({ access_token: tokenWithExpiration(), token_type: 'bearer' }))
    await waitFor(() => expect(redirectTo).toHaveBeenCalledWith('/'))
  })
})
