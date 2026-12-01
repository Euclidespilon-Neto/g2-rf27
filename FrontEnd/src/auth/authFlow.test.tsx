import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'

import App from '../App'
import { AuthProvider } from './AuthProvider'
import { AUTH_SESSION_KEY, createSession, storeSession } from './session'
import { Login } from '../pages/Login/Login'

const { redirectTo } = vi.hoisted(() => ({ redirectTo: vi.fn() }))
vi.mock('../routing/navigation', () => ({ redirectTo }))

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

async function fillLogin(email = 'admin@cultureos.com', password = '123456') {
  const user = userEvent.setup()
  await user.type(screen.getByRole('textbox', { name: 'E-mail' }), email)
  await user.type(screen.getByLabelText('Senha'), password)
  return user
}

beforeEach(() => {
  vi.resetAllMocks()
  window.history.replaceState(null, '', '/login')
  window.sessionStorage.clear()
  window.localStorage.clear()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('login', () => {
  it('exibe o formulário e impede a chamada com campos vazios', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    renderLogin()

    expect(screen.getByRole('textbox', { name: 'E-mail' })).toBeInTheDocument()
    expect(screen.getByLabelText('Senha')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(screen.getByRole('alert')).toHaveTextContent('Preencha e-mail e senha')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('valida o formato do e-mail e a senha obrigatória sem acessar a API', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    renderLogin()

    fireEvent.change(screen.getByRole('textbox', { name: 'E-mail' }), {
      target: { value: 'email-invalido' },
    })
    await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))
    expect(screen.getByRole('alert')).toHaveTextContent('senha')

    fireEvent.change(screen.getByLabelText('Senha'), { target: { value: '123456' } })
    await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))
    expect(screen.getByRole('alert')).toHaveTextContent('e-mail válido')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('mostra loading, envia as credenciais, salva o token e encaminha à Home', async () => {
    let completeRequest!: (response: Response) => void
    const fetchMock = vi.fn<typeof fetch>(() => new Promise<Response>((resolve) => {
      completeRequest = resolve
    }))
    vi.stubGlobal('fetch', fetchMock)
    renderLogin()
    const user = await fillLogin()

    await user.click(screen.getByRole('button', { name: 'Entrar' }))
    expect(screen.getByRole('button', { name: 'Entrando...' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Entrando...' })).toHaveAttribute('aria-busy', 'true')
    expect(screen.getByLabelText('E-mail')).toBeDisabled()
    expect(screen.getByLabelText('Senha')).toBeDisabled()
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(fetchMock.mock.calls[0][0]).toBe('http://localhost:8000/api/v1/auth/login/json')
    expect(fetchMock.mock.calls[0][1]).toMatchObject({
      method: 'POST',
      body: JSON.stringify({ email: 'admin@cultureos.com', password: '123456' }),
    })

    completeRequest(jsonResponse({ access_token: tokenWithExpiration(), token_type: 'bearer' }))
    await waitFor(() => expect(redirectTo).toHaveBeenCalledWith('/'))
    expect(JSON.parse(window.sessionStorage.getItem(AUTH_SESSION_KEY) ?? '{}'))
      .toMatchObject({ tokenType: 'bearer' })
  })

  it('recusa credenciais inválidas sem expor a resposta técnica', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ detail: 'Usuário interno 42 não localizado' }, 401))
    vi.stubGlobal('fetch', fetchMock)
    renderLogin()
    const user = await fillLogin()
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('E-mail ou senha incorretos.')
    expect(screen.getByRole('textbox', { name: 'E-mail' })).toBeInTheDocument()
    expect(screen.queryByText(/Usuário interno 42/)).not.toBeInTheDocument()
    expect(window.sessionStorage.getItem(AUTH_SESSION_KEY)).toBeNull()
    expect(redirectTo).not.toHaveBeenCalled()
  })

  it('avisa quando o login foi bloqueado por excesso de tentativas', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ detail: 'Muitas tentativas' }, 429)))
    renderLogin()
    const user = await fillLogin()
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Muitas tentativas de login. Aguarde alguns minutos e tente novamente.',
    )
    expect(window.sessionStorage.getItem(AUTH_SESSION_KEY)).toBeNull()
    expect(redirectTo).not.toHaveBeenCalled()
  })

  it('trata falha de rede e permite uma nova tentativa', async () => {
    const fetchMock = vi.fn().mockRejectedValue(new TypeError('Network Error: host privado'))
    vi.stubGlobal('fetch', fetchMock)
    renderLogin()
    const user = await fillLogin()
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível conectar ao servidor')
    expect(screen.getByRole('button', { name: 'Entrar' })).toBeEnabled()
    expect(screen.queryByText(/host privado/)).not.toBeInTheDocument()
    expect(redirectTo).not.toHaveBeenCalled()
  })

  it('não mostra detalhes de erros 5xx e de respostas inesperadas', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(jsonResponse({ detail: 'Traceback interno do servidor' }, 500))
      .mockResolvedValueOnce(new Response('resposta inválida', { status: 200 }))
    vi.stubGlobal('fetch', fetchMock)
    renderLogin()
    const user = await fillLogin()

    await user.click(screen.getByRole('button', { name: 'Entrar' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível conectar ao servidor')
    expect(screen.queryByText(/Traceback/)).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Entrar' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Ocorreu um erro inesperado')
    expect(redirectTo).not.toHaveBeenCalled()
  })

  it('rejeita uma resposta de sucesso sem token', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ access_token: '' })))
    renderLogin()
    const user = await fillLogin()
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Ocorreu um erro inesperado')
    expect(window.sessionStorage.getItem(AUTH_SESSION_KEY)).toBeNull()
    expect(redirectTo).not.toHaveBeenCalled()
  })
})

describe('acesso à Home', () => {
  it('alterna o modo escuro e guarda a preferência', async () => {
    storeSession(createSession({ access_token: tokenWithExpiration() }))
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({
      message: 'Acesso autorizado',
      user: { user_id: 'user_123', email: 'admin@cultureos.com' },
    })))
    window.history.replaceState(null, '', '/')
    render(<AuthProvider><App /></AuthProvider>)

    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Ativar modo escuro' }))
    expect(document.documentElement).toHaveAttribute('data-theme', 'dark')
    expect(window.localStorage.getItem('culture-os-theme')).toBe('dark')
    await user.click(screen.getByRole('button', { name: 'Ativar modo claro' }))
    expect(document.documentElement).toHaveAttribute('data-theme', 'light')
  })

  it('bloqueia visitante sem sessão e o encaminha ao Login', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    window.history.replaceState(null, '', '/home')
    render(<AuthProvider><App /></AuthProvider>)

    expect(screen.getByRole('heading', { name: 'Entrar na sua conta' })).toBeInTheDocument()
    await waitFor(() => expect(redirectTo).toHaveBeenCalledWith('/login'))
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('permite a Home após confirmar a sessão e envia o token à API', async () => {
    const token = tokenWithExpiration()
    storeSession(createSession({ access_token: token, token_type: 'bearer' }))
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(jsonResponse({
      message: 'Acesso autorizado',
      user: { user_id: 'user_123', email: 'admin@cultureos.com' },
    }))
    vi.stubGlobal('fetch', fetchMock)
    window.history.replaceState(null, '', '/home')
    render(<AuthProvider><App /></AuthProvider>)

    expect(await screen.findByText('Cultura forte. Pessoas no centro.')).toBeInTheDocument()
    expect(fetchMock.mock.calls[0][0]).toBe('http://localhost:8000/api/v1/me')
    expect(new Headers(fetchMock.mock.calls[0][1]?.headers).get('Authorization'))
      .toBe(`bearer ${token}`)
  })

  it('descarta sessão expirada antes de consultar a API', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    storeSession(createSession({ access_token: tokenWithExpiration() }))
    const session = JSON.parse(window.sessionStorage.getItem(AUTH_SESSION_KEY) ?? '{}')
    session.expiresAt = Date.now() - 1000
    window.sessionStorage.setItem(AUTH_SESSION_KEY, JSON.stringify(session))
    window.history.replaceState(null, '', '/home')
    render(<AuthProvider><App /></AuthProvider>)

    await waitFor(() => expect(redirectTo).toHaveBeenCalledWith('/login'))
    expect(window.sessionStorage.getItem(AUTH_SESSION_KEY)).toBeNull()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('encerra sessão rejeitada pela API e retorna ao Login', async () => {
    storeSession(createSession({ access_token: tokenWithExpiration() }))
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ detail: 'Token inválido' }, 401)))
    window.history.replaceState(null, '', '/home')
    render(<AuthProvider><App /></AuthProvider>)

    await waitFor(() => expect(window.sessionStorage.getItem(AUTH_SESSION_KEY)).toBeNull())
    await waitFor(() => expect(redirectTo).toHaveBeenCalledWith('/login'))
    expect(screen.getByRole('heading', { name: 'Entrar na sua conta' })).toBeInTheDocument()
  })
})
