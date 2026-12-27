import { useAuth } from "@/auth/AuthContext";
import { ApiError } from "./errors";

type GetTokenFn = () => Promise<string>;

export interface ApiClient {
  get<T>(path: string): Promise<T>;
  post<T>(path: string, body: unknown): Promise<T>;
  postForm<T>(path: string, body: FormData): Promise<T>;
  put<T>(path: string, body: unknown): Promise<T>;
  patch<T>(path: string, body: unknown): Promise<T>;
  delete(path: string): Promise<void>;
}

export function createApiClient(getToken: GetTokenFn): ApiClient {
  const BASE = "/api";

  async function request<T>(
    method: string,
    path: string,
    body?: unknown,
    isFormData = false
  ): Promise<T> {
    const token = await getToken();
    const headers: HeadersInit = {
      Authorization: `Bearer ${token}`,
    };
    if (!isFormData) {
      headers["Content-Type"] = "application/json";
    }
    const res = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body:
        body !== undefined ? (isFormData ? (body as FormData) : JSON.stringify(body)) : undefined,
    });
    if (!res.ok) {
      let message = `HTTP ${res.status}`;
      try {
        const data = (await res.json()) as { error?: string };
        if (data.error) message = data.error;
      } catch {
        // ignore JSON parse errors
      }
      throw new ApiError(message, res.status);
    }
    if (res.status === 204) return undefined as T;
    return res.json() as Promise<T>;
  }

  return {
    get: <T>(path: string) => request<T>("GET", path),
    post: <T>(path: string, body: unknown) => request<T>("POST", path, body),
    postForm: <T>(path: string, body: FormData) => request<T>("POST", path, body, true),
    put: <T>(path: string, body: unknown) => request<T>("PUT", path, body),
    patch: <T>(path: string, body: unknown) => request<T>("PATCH", path, body),
    delete: (path: string) => request<void>("DELETE", path),
  };
}

export function useApiClient(): ApiClient {
  const { getToken } = useAuth();
  return createApiClient(getToken);
}
