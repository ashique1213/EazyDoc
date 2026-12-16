type LogLevel = "debug" | "info" | "warn" | "error";

interface LogContext {
  [key: string]: unknown;
}

function serializeError(err: unknown): Record<string, unknown> {
  if (err instanceof Error) {
    return { name: err.name, message: err.message };
  }
  if (typeof err === "object" && err !== null) {
    const anyErr = err as {
      message?: string;
      response?: { status?: number; headers?: Record<string, string> };
    };
    return {
      message: anyErr.message ?? "Unexpected error",
      status: anyErr.response?.status,
      requestId: anyErr.response?.headers?.["x-request-id"],
    };
  }
  return { message: String(err) };
}

function formatPrefix(level: LogLevel, scope?: string): string {
  const ts = new Date().toISOString();
  return scope ? `[${ts}] [${level.toUpperCase()}] [${scope}]` : `[${ts}] [${level.toUpperCase()}]`;
}

export const logger = {
  debug(message: string, context?: LogContext, scope?: string) {
    if (import.meta.env.PROD) return;
    console.debug(formatPrefix("debug", scope), message, context ?? "");
  },

  info(message: string, context?: LogContext, scope?: string) {
    if (import.meta.env.PROD) return;
    console.info(formatPrefix("info", scope), message, context ?? "");
  },

  warn(message: string, context?: LogContext, scope?: string) {
    console.warn(formatPrefix("warn", scope), message, context ?? "");
  },

  error(message: string, error?: unknown, context?: LogContext, scope?: string) {
    const payload = {
      ...(context ?? {}),
      ...(error !== undefined ? { error: serializeError(error) } : {}),
    };
    console.error(formatPrefix("error", scope), message, payload);
  },
};
