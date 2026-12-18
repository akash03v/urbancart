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

export type User = {
  id: string;
  email: string;
  full_name: string;
  phone: string | null;
  role: "customer" | "admin";
  email_verified: boolean;
  has_password: boolean;
};

export type AuthResponse = {
  user: User;
  expires_in: number;
};

export type CsrfResponse = {
  csrf_token: string;
};

export type AuthProvidersResponse = {
  google: boolean;
  email_delivery: boolean;
};

export type MessageResponse = {
  message: string;
};
