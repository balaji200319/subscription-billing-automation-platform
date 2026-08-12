import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import CustomersList from '../pages/CustomersList'
import { ToastProvider } from '../components/Toast'
import { get, post } from '../api'

vi.mock('../api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  del: vi.fn(),
  download: vi.fn(),
}))

const mockedGet = get as unknown as ReturnType<typeof vi.fn>
const mockedPost = post as unknown as ReturnType<typeof vi.fn>

describe('CustomersList', () => {
  beforeEach(() => {
    mockedGet.mockReset()
    mockedPost.mockReset()
  })

  it('loads customer list and shows exporter button disabled until selection', async () => {
    mockedGet.mockResolvedValue({ items: [{ id: 'cust-1', name: 'Acme', email: 'acme@example.com', country: 'US' }], total: 1 })

    render(
      <ToastProvider>
        <CustomersList />
      </ToastProvider>
    )

    await waitFor(() => expect(screen.getByText('Acme')).toBeInTheDocument())
    expect(screen.getByText(/0 selected/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /export selected/i })).toBeDisabled()
  })

  it('filters archived toggle and reloads data', async () => {
    mockedGet.mockResolvedValue({ items: [], total: 0 })

    render(
      <ToastProvider>
        <CustomersList />
      </ToastProvider>
    )

    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    await userEvent.click(screen.getByLabelText(/Show archived/i))
    await waitFor(() => expect(mockedGet).toHaveBeenCalledTimes(2))
  })
})
