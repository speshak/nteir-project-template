/**
 * Error thrown by the API client for non-2xx responses.
 * Carries the HTTP status code alongside the message.
 */
export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number
  ) {
    super(message);
    this.name = "ApiError";
  }
}
