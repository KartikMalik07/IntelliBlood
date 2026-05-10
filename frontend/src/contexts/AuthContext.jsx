/**
 * src/contexts/AuthContext.jsx
 * Global auth state + axios interceptor.
 */
import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import axios from 'axios'

const AuthContext = createContext(null)

const USER_KEY  = 'ib_user'
const TOKEN_KEY = 'ib_token'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem(USER_KEY)) } catch { return null }
  })

  // Attach token to every axios request; auto-logout on 401
  useEffect(() => {
    const req = axios.interceptors.request.use(cfg => {
      const token = localStorage.getItem(TOKEN_KEY)
      if (token) cfg.headers.Authorization = `Bearer ${token}`
      return cfg
    })
    const res = axios.interceptors.response.use(
      r => r,
      err => {
        if (err.response?.status === 401) logout()
        return Promise.reject(err)
      }
    )
    return () => {
      axios.interceptors.request.eject(req)
      axios.interceptors.response.eject(res)
    }
  }, [])

  const login = useCallback((userData, token) => {
    localStorage.setItem(USER_KEY,  JSON.stringify(userData))
    localStorage.setItem(TOKEN_KEY, token)
    setUser(userData)
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem(USER_KEY)
    localStorage.removeItem(TOKEN_KEY)
    setUser(null)
  }, [])

  return (
    <AuthContext.Provider value={{
      user,
      login,
      logout,
      isAdmin: user?.role === 'admin',
      isAuthenticated: !!user,
    }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
