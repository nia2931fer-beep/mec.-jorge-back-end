import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { API_URL } from '@/shared/services/api';
import { fetchSession, login, logout } from './authService';

const STORAGE_KEY = 'mj:user';
const AuthContext = createContext(null);

/**
 * Lê o usuário salvo no navegador (se houver), para manter o login ao recarregar.
 * @returns {object|null}
 */
function readStoredUser() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY));
  } catch {
    return null;
  }
}

/**
 * Provedor de autenticação: guarda quem está logado e expõe signIn/signOut
 * para todo o app. Deve envolver as rotas (veja main.jsx).
 * SEGURANÇA: aqui guardamos só dados de exibição (nome/e-mail). O token de
 * sessão real deve ficar em cookie httpOnly definido pelo back-end.
 */
export function AuthProvider({ children }) {
  const [user, setUser] = useState(readStoredUser);

  // Ao abrir o site, confere com a API se o cookie de sessão ainda vale.
  //  - 401: a sessão venceu → limpa o usuário salvo (e a tela volta a pedir login)
  //  - API fora do ar: mantém o que está salvo (não desloga por causa de uma queda)
  useEffect(() => {
    if (!API_URL || !readStoredUser()) return undefined;
    let cancelado = false;
    fetchSession().then((atual) => {
      if (cancelado || atual === undefined) return;
      if (atual === null) {
        setUser(null);
        try { localStorage.removeItem(STORAGE_KEY); } catch { /* ignora */ }
      } else {
        setUser(atual);
        try { localStorage.setItem(STORAGE_KEY, JSON.stringify(atual)); } catch { /* ignora */ }
      }
    });
    return () => { cancelado = true; };
  }, []);

  // Faz login na API e guarda o usuário retornado
  const signIn = useCallback(async (credentials) => {
    const data = await login(credentials);
    const loggedUser = data?.user ?? { email: credentials.email };
    setUser(loggedUser);
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(loggedUser)); } catch { /* ignora */ }
    return loggedUser;
  }, []);

  // Encerra a sessão: avisa a API (apaga o cookie) e limpa o usuário local
  const signOut = useCallback(() => {
    logout();
    setUser(null);
    try { localStorage.removeItem(STORAGE_KEY); } catch { /* ignora */ }
  }, []);

  // Atualiza o usuário guardado na tela depois de editar "Minha conta" (o nome do topo muda na hora)
  const updateUser = useCallback((updated) => {
    setUser(updated);
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(updated)); } catch { /* ignora */ }
  }, []);

  const value = useMemo(
    () => ({ user, isAuthenticated: !!user, signIn, signOut, updateUser }),
    [user, signIn, signOut, updateUser],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

/**
 * Hook para acessar a sessão em qualquer componente:
 * const { user, isAuthenticated, signIn, signOut, updateUser } = useAuth();
 */
export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth deve ser usado dentro de <AuthProvider>.');
  return context;
}
