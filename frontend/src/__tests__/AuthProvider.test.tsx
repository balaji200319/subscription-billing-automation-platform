import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { post } from '../api'
import { AuthProvider, useAuth } from '../components/AuthProvider'

vi.mock('../api', () => ({
  post: vi.fn()
}))

const mockedPost = post as unknown as ReturnType<typeof vi.fn>

function AuthConsumer() {
  const auth = useAuth()
  return (
    <div>
      <div>signedIn: {String(auth.signedIn)}</div>
      <div>userId: {auth.userId}</div>
      <button onClick={auth.signOut}>Sign out</button>
    </div>
  )
}

describe('AuthProvider', () => {
  beforeEach(() => {
    mockedPost.mockReset()
    window.localStorage.clear()
  })

  it('reads tokens from localStorage and exposes signOut', async () => {
    window.localStorage.setItem('access_token', 'dummy.header.payload')
    window.localStorage.setItem('refresh_token', 'refresh-token')
    mockedPost.mockResolvedValue({})

    render(
      <AuthProvider>
        <AuthConsumer />
      </AuthProvider>
    )

    await waitFor(() => expect(screen.getByText(/signedIn: true/i)).toBeInTheDocument())
    expect(screen.getByText(/userId:/i)).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /sign out/i }))
    await waitFor(() => expect(screen.getByText(/signedIn: false/i)).toBeInTheDocument())
    expect(window.localStorage.getItem('access_token')).toBeNull()
    expect(window.localStorage.getItem('refresh_token')).toBeNull()
    expect(mockedPost).toHaveBeenCalledWith('/api/v1/auth/logout', { refresh_token: 'refresh-token' })
  })
})
