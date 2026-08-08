import { reactive } from 'vue'

const TOKEN_KEY = 'auth_token'
const USER_KEY = 'auth_user'

type AuthUser = {
  id: number
  username: string
  created_at?: string | null
} | null

function readLocalToken() {
  return localStorage.getItem(TOKEN_KEY) || ''
}

function readLocalUser(): AuthUser {
  const raw = localStorage.getItem(USER_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw)
  } catch {
    return null
  }
}

export const authState = reactive({
  token: readLocalToken(),
  user: readLocalUser() as AuthUser,
})

export function setAuth(token: string, user: NonNullable<AuthUser>) {
  authState.token = token
  authState.user = user
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function clearAuth() {
  authState.token = ''
  authState.user = null
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export function isLoggedIn() {
  return !!authState.token
}
