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

export type CategoryNode = {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  size_system?: string;
  children: CategoryNode[];
};

export type SizeGroup = {
  system: string;
  label: string;
  sizes: string[];
};

export type CategoryListResponse = {
  items: CategoryNode[];
};

export type CatalogFilters = {
  sizes: string[];
  size_groups: SizeGroup[];
  colors: string[];
  min_price_paise: number;
  max_price_paise: number;
  category: string | null;
};

export type ProductListItem = {
  id: string;
  name: string;
  slug: string;
  brand: string;
  category_slug: string;
  primary_image_url: string | null;
  min_price_paise: number;
  compare_at_price_paise: number | null;
  regular_price_paise: number;
  discounted_price_paise: number | null;
  in_stock: boolean;
  is_featured: boolean;
  is_new_arrival: boolean;
};

export type ProductListResponse = {
  items: ProductListItem[];
  page: number;
  page_size: number;
  total: number;
};

export type ProductImage = {
  id: string;
  url: string;
  alt_text: string;
  sort_order: number;
  is_primary: boolean;
  color: string | null;
  view_kind: string;
};

export type ProductVariant = {
  id: string;
  sku: string;
  color: string | null;
  color_hex: string | null;
  size: string | null;
  price_paise: number;
  compare_at_price_paise: number | null;
  regular_price_paise: number;
  discounted_price_paise: number | null;
  stock_quantity: number;
  in_stock: boolean;
};

export type ProductDetail = {
  id: string;
  name: string;
  slug: string;
  description: string;
  brand: string;
  status: string;
  style: string | null;
  is_featured: boolean;
  is_new_arrival: boolean;
  category: CategoryNode;
  images: ProductImage[];
  variants: ProductVariant[];
  min_price_paise: number;
  compare_at_price_paise: number | null;
  in_stock: boolean;
};

export type ProductQuery = {
  q?: string;
  category?: string;
  size?: string;
  size_system?: string;
  color?: string;
  min_price_paise?: number;
  max_price_paise?: number;
  in_stock?: boolean;
  featured?: boolean;
  new_arrival?: boolean;
  sort?: string;
  page?: number;
  page_size?: number;
};
