import { useState, useEffect, useCallback } from 'react';

/**
 * Custom hook for fetching data from the API with loading and error states.
 */
export function useApi(fetchFn, deps = [], autoFetch = true) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(autoFetch);
  const [error, setError] = useState(null);

  const execute = useCallback(async (...args) => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchFn(...args);
      setData(result);
      return result;
    } catch (err) {
      setError(err.message);
      return null;
    } finally {
      setLoading(false);
    }
  }, deps);

  useEffect(() => {
    if (autoFetch) execute();
  }, [execute, autoFetch]);

  return { data, loading, error, execute, setData };
}

/**
 * Hook that polls an API endpoint at a specified interval.
 */
export function usePolling(fetchFn, intervalMs = 5000, deps = []) {
  const { data, loading, error, execute } = useApi(fetchFn, deps, true);

  useEffect(() => {
    const timer = setInterval(execute, intervalMs);
    return () => clearInterval(timer);
  }, [execute, intervalMs]);

  return { data, loading, error, refresh: execute };
}
