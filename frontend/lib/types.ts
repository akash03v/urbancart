export type HealthResponse = {
  status: string;
};

export type ReadyResponse = {
  status: string;
  database: string;
};

export type ApiErrorBody = {
  error: {
    code: string;
    message: string;
    details: Array<{ field?: string; issue?: string }>;
  };
};
