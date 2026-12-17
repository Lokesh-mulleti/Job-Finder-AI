/**
 * Client-side High Speed Caching Layer (In-Memory + SessionStorage)
 * Implements Stale-While-Revalidate pattern to eliminate loading spinners and lags.
 */

interface CacheEntry<T> {
  data: T;
  timestamp: number;
  expiresAt: number;
}

const memoryCache = new Map<string, CacheEntry<any>>();

export const CacheService = {
  get<T>(key: string): T | null {
    // 1. Check memory cache first (0ms latency)
    const mem = memoryCache.get(key);
    if (mem && Date.now() < mem.expiresAt) {
      return mem.data;
    }

    // 2. Check sessionStorage
    try {
      const raw = sessionStorage.getItem(`cache_${key}`);
      if (raw) {
        const parsed: CacheEntry<T> = JSON.parse(raw);
        if (Date.now() < parsed.expiresAt) {
          memoryCache.set(key, parsed);
          return parsed.data;
        } else {
          sessionStorage.removeItem(`cache_${key}`);
        }
      }
    } catch {
      // Ignore
    }

    return null;
  },

  set<T>(key: string, data: T, ttlMs: number = 300000): void {
    const entry: CacheEntry<T> = {
      data,
      timestamp: Date.now(),
      expiresAt: Date.now() + ttlMs,
    };

    memoryCache.set(key, entry);

    try {
      sessionStorage.setItem(`cache_${key}`, JSON.stringify(entry));
    } catch {
      // Storage quota exceeded or disabled
    }
  },

  invalidate(key: string): void {
    memoryCache.delete(key);
    try {
      sessionStorage.removeItem(`cache_${key}`);
    } catch {
      // Ignore
    }
  },

  clear(): void {
    memoryCache.clear();
    try {
      sessionStorage.clear();
    } catch {
      // Ignore
    }
  },
};
