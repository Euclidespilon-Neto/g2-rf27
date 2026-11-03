import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { NINE_BOX_GRID } from '../api/assessments'
import { createSession, storeSession } from '../auth/session'
import { AssessmentsPage } from './AssessmentsPage'
import { NineBoxPage } from './NineBoxPage'

function token(): string {
  const payload = btoa(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + 3600 }))
  return `header.${payload}.signature`
}

const ALL_PERMISSIONS = [
  'assessments.view', 'assessments.create', 'assessments.update', 'assessments.answer',
  'assessment_questions.create', 'assessment_questions.update', 'nine_box.view', 'potential.create',
]

// Sem grupo, o back dá todas as permissões ao RH e só a de responder aos demais.
function permissionsFor(routes: Record<string, unknown>) {
  const role = (routes['GET /me'] as { user?: { role?: string } } | undefined)?.user?.role
  return role === 'admin' ? ALL_PERMISSIONS : ['assessments.answer']
}

function mockApi(routes: Record<string, unknown>) {
  routes = { 'GET /permissions/me': permissionsFor(routes), ...routes }
  storeSession(createSession({ access_token: token(), token_type: 'bearer' }))
  const fetchMock = vi.fn<typeof fetch>(async (input, init) => {
    const url = String(input).replace('http://localhost:8000/api/v1', '')
    const body = routes[`${init?.method ?? 'GET'} ${url}`]
    return new Response(JSON.stringify(body === undefined ? [] : body), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    })
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

const me = (role: string) => ({
  message: 'ok',
  user: { user_id: 'user-1', email: 'a@b.com', role, sub: 'a@b.com' },
})

const question = {
  id: 'q1',
  title: 'Comunica-se bem?',
  description: null,
  category: null,
  is_active: true,
  is_required: true,
}

afterEach(() => {
  vi.unstubAllGlobals()
  window.sessionStorage.clear()
})

describe('AssessmentsPage', () => {
  it('informa quando não há avaliações pendentes', async () => {
    mockApi({ 'GET /me': me('employee') })
    render(<AssessmentsPage />)

    expect(await screen.findByText('Não existem avaliações pendentes.')).toBeInTheDocument()
    expect(screen.queryByText('Abrir avaliação')).not.toBeInTheDocument()
  })

  it('só libera o envio depois das perguntas obrigatórias', async () => {
    const user = userEvent.setup()
    const fetchMock = mockApi({
      'GET /me': me('employee'),
      'GET /assessment/360/pending': [
        {
          assessment_id: 'a1',
          employee_id: 'e1',
          employee_name: 'Ana Souza',
          feedback_type: 'peer',
          status: 'planning',
        },
      ],
      'GET /surveys/questions': [question],
      'PUT /assessment/360/a1/questions/q1/response': { question_id: 'q1', score_value: 4 },
    })
    render(<AssessmentsPage />)

    await user.click(await screen.findByRole('button', { name: 'Responder' }))
    const send = await screen.findByRole('button', { name: 'Enviar avaliação' })
    expect(send).toBeDisabled()

    await user.click(screen.getByRole('radio', { name: '4' }))

    await waitFor(() => expect(send).toBeEnabled())
    expect(
      fetchMock.mock.calls.some(([, init]) => init?.method === 'PUT'),
    ).toBe(true)
  })

  it('oculta a média de um único par e mostra o painel do RH', async () => {
    mockApi({
      'GET /me': me('admin'),
      'GET /assessment/360/': [
        {
          id: 'a1',
          employee_id: 'user-1',
          status: 'completed',
          score: 80,
          created_at: '2026-10-30T10:00:00',
        },
      ],
      'GET /assessment/360/a1/results': {
        assessment_id: 'a1',
        status: 'completed',
        score: 80,
        perspectives: [
          { perspective: 'manager', responses_count: 1, average_score: 90 },
          { perspective: 'peer', responses_count: 1, average_score: null },
        ],
      },
    })
    render(<AssessmentsPage />)

    expect(await screen.findByText('Oculta para preservar o anonimato')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Abrir avaliação' })).toBeInTheDocument()
  })
})

describe('AssessmentForm', () => {
  it('desfaz a marcação quando a resposta não é salva', async () => {
    const user = userEvent.setup()
    mockApi({
      'GET /me': me('employee'),
      'GET /assessment/360/pending': [
        {
          assessment_id: 'a1',
          employee_id: 'e1',
          employee_name: 'Ana Souza',
          feedback_type: 'peer',
          status: 'planning',
        },
      ],
      'GET /surveys/questions': [question],
    })
    render(<AssessmentsPage />)
    await user.click(await screen.findByRole('button', { name: 'Responder' }))
    const radio = await screen.findByRole('radio', { name: '4' })

    const original = vi.mocked(fetch).getMockImplementation()
    vi.mocked(fetch).mockImplementation(async (input, init) =>
      init?.method === 'PUT'
        ? new Response(JSON.stringify({ detail: 'Falhou' }), { status: 500 })
        : original!(input, init),
    )
    await user.click(radio)

    expect(await screen.findByRole('alert')).toHaveTextContent('Falhou')
    expect(radio).not.toBeChecked()
  })
})

describe('NineBoxPage', () => {
  it('posiciona cada colaborador no quadrante e lista o que falta', async () => {
    mockApi({
      'GET /me': me('admin'),
      'GET /people/': [
        { id: 'e1', full_name: 'Ana Souza' },
        { id: 'e2', full_name: 'Bruno Lima' },
      ],
      'GET /performance/nine-box': [
        {
          employee_id: 'e1',
          okr_score: 85,
          behavioral_score: 82.5,
          absence_penalty: 5,
          performance_x: 79,
          potential_y: 91.67,
          quadrant: 'Estrela',
          missing: [],
        },
        {
          employee_id: 'e2',
          okr_score: null,
          behavioral_score: null,
          absence_penalty: 0,
          performance_x: null,
          potential_y: null,
          quadrant: null,
          missing: ['potencial'],
        },
      ],
    })
    render(<NineBoxPage />)

    const star = (await screen.findByText('Estrela')).closest('div') as HTMLElement
    expect(within(star).getByText('Ana Souza')).toBeInTheDocument()
    expect(screen.getByText('Falta: avaliação de potencial')).toBeInTheDocument()
    expect(NINE_BOX_GRID.flat()).toHaveLength(9)
  })
})
