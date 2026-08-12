import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { AuthProvider } from '../components/AuthProvider'
import Login from '../pages/Login'
import { post } from '../api'

vi.mock('../api', () => ({
  post: vi.fn()
}))

const mockedPost = post as unknown as ReturnType<typeof vi.fn>

describe('Login', () => {
  beforeEach(() => {
    mockedPost.mockReset()
    window.localStorage.clear()
  })

  it('renders login fields and signs in on success', async () => {
    mockedPost.mockResolvedValue({ access_token: 'test-token', refresh_token: 'refresh-token' })

    render(
      <AuthProvider>
        <Login />
      </AuthProvider>
    )

    await userEvent.type(screen.getByLabelText(/Email/i), 'user@example.com')
    await userEvent.type(screen.getByLabelText(/Password/i), 'password')
    await userEvent.click(screen.getByRole('button', { name: /login/i }))

    await waitFor(() => {
      expect(screen.getByText(/Login succeeded/i)).toBeInTheDocument()
    })

    expect(mockedPost).toHaveBeenCalledWith('/api/v1/auth/login', {
      email: 'user@example.com',
      password: 'password'
    })
    expect(window.localStorage.getItem('access_token')).toBe('test-token')
    expect(window.localStorage.getItem('refresh_token')).toBe('refresh-token')
  })

  it('shows an error when login fails', async () => {
    mockedPost.mockRejectedValue(new Error('Invalid credentials'))

    render(
      <AuthProvider>
        <Login />
      </AuthProvider>
    )

    await userEvent.type(screen.getByLabelText(/Email/i), 'bad@example.com')
    await userEvent.type(screen.getByLabelText(/Password/i), 'wrong')
    await userEvent.click(screen.getByRole('button', { name: /login/i }))

    await waitFor(() => {
      expect(screen.getByText(/Invalid credentials/i)).toBeInTheDocument()
    })
  })
})
