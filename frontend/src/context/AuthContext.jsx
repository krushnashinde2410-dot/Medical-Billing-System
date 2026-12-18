import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { api, getToken, setToken, getCurrentUserFromStorage, setCurrentUserInStorage } from '../api';

const AuthContext = createContext();

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getCurrentUserFromStorage() || null);
  const [token, setAuthToken] = useState(() => getToken() || '');
  const [isAuthenticated, setIsAuthenticated] = useState(() => Boolean(getToken() && getCurrentUserFromStorage()));
  const [effectivePermissions, setEffectivePermissions] = useState({});
  const [billingOpeningPolicy, setBillingOpeningPolicy] = useState(null);
  // Do not block the first render on a network round-trip. Cached sessions render immediately;
  // users without a session see the login form immediately.
  const [loading, setLoading] = useState(false);

  const refreshBillingOpeningPolicy = useCallback(async () => {
    try {
      const res = await api.getBillingOpeningConfig();
      if (res?.success && res.policy) {
        setBillingOpeningPolicy(res.policy);
        return res.policy;
      }
    } catch (err) {
      console.warn('Failed to load billing opening policy:', err.message);
    }
    return null;
  }, []);

  // Validate a stored session in the background. Never auto-login with a hardcoded admin password.
  const validateSession = useCallback(async () => {
    const existingToken = getToken();
    if (!existingToken) {
      setLoading(false);
      return;
    }

    try {
      const res = await api.getMyEffectivePermissions();
      if (!res.success || !res.user) {
        throw new Error('Session validation failed');
      }

      setUser(res.user);
      setCurrentUserInStorage(res.user);
      setIsAuthenticated(true);
      setEffectivePermissions(res.effectivePermissions || {});
      if (res.billingOpening) {
        setBillingOpeningPolicy(res.billingOpening);
      } else {
        // This is secondary configuration; it must not delay the application shell.
        refreshBillingOpeningPolicy();
      }
    } catch {
      setToken('');
      setCurrentUserInStorage(null);
      setAuthToken('');
      setUser(null);
      setIsAuthenticated(false);
      setEffectivePermissions({});
      setBillingOpeningPolicy(null);
    } finally {
      setLoading(false);
    }
  }, [refreshBillingOpeningPolicy]);

  useEffect(() => {
    validateSession();
  }, [validateSession]);

  /**
   * Main Login Integration Contract Interface
   * Called by an external login module to supply an authenticated session.
   */
  const setSession = (sessionPayload) => {
    if (!sessionPayload || !sessionPayload.token) {
      console.error('Invalid session payload supplied to setSession');
      return false;
    }

    const authToken = sessionPayload.token;
    const userData = sessionPayload.user || sessionPayload.session || {};

    setToken(authToken);
    setAuthToken(authToken);
    setUser(userData);
    setCurrentUserInStorage(userData);
    setIsAuthenticated(true);

    if (sessionPayload.session?.assignedPermissions) {
      setEffectivePermissions(sessionPayload.session.assignedPermissions);
      if (sessionPayload.session?.billingOpening) {
        setBillingOpeningPolicy(sessionPayload.session.billingOpening);
      } else {
        refreshBillingOpeningPolicy();
      }
    } else {
      validateSession();
    }
    return true;
  };

  const login = async (username, password) => {
    const res = await api.login(username, password);
    if (res.success && res.token) {
      setToken(res.token);
      setAuthToken(res.token);
      const userData = res.user || res.session || {};
      setUser(userData);
      setCurrentUserInStorage(userData);
      setIsAuthenticated(true);
      if (res.session?.assignedPermissions) {
        setEffectivePermissions(res.session.assignedPermissions);
        if (res.session?.billingOpening) {
          setBillingOpeningPolicy(res.session.billingOpening);
        } else {
          await refreshBillingOpeningPolicy();
        }
      } else {
        try {
          const permRes = await api.getMyEffectivePermissions();
          if (permRes.success) {
            setEffectivePermissions(permRes.effectivePermissions || {});
            if (permRes.billingOpening) {
              setBillingOpeningPolicy(permRes.billingOpening);
            }
          }
        } catch {}
      }
      return userData;
    }
    throw new Error(res.error || res.detail || 'Login failed');
  };

  const clearSession = () => {
    setToken('');
    setCurrentUserInStorage(null);
    setAuthToken('');
    setUser(null);
    setIsAuthenticated(false);
    setEffectivePermissions({});
    setBillingOpeningPolicy(null);
  };

  const logout = () => {
    clearSession();
  };

  const refreshSession = async () => {
    await validateSession();
  };

  useEffect(() => {
    window.AarogyamSession = {
      setSession,
      clearSession,
      login,
      logout,
      getSession: () => ({ user, token, isAuthenticated, effectivePermissions }),
      refreshSession
    };
    return () => {
      delete window.AarogyamSession;
    };
  }, [user, token, isAuthenticated, effectivePermissions]);

  const getCurrentUser = () => user;
  const getUserRole = () => (user?.role || '').toUpperCase().trim() || null;
  const isUserAuthenticated = () => Boolean(isAuthenticated && user);

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: isUserAuthenticated(),
        effectivePermissions,
        billingOpeningPolicy,
        loading,
        login,
        logout,
        setSession,
        clearSession,
        refreshSession,
        refreshBillingOpeningPolicy,
        getCurrentUser,
        getUserRole,
        isUserAuthenticated
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
