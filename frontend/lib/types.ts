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
  google_connected: boolean;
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
  product_count?: number;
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
  average_rating?: number;
  rating_count?: number;
  rating_distribution?: Record<string, number>;
};

export type InventoryMovement = {
  id: string;
  variant_id: string;
  product_id: string;
  product_name: string;
  sku: string;
  size: string | null;
  reason: string;
  quantity_before: number;
  quantity_after: number;
  quantity_delta: number;
  note: string | null;
  admin_name: string | null;
  created_at: string;
};

export type LowStockAlert = {
  variant_id: string;
  product_id: string;
  product_name: string;
  sku: string;
  size: string | null;
  stock_quantity: number;
  product_status: string;
};

export type AdminDashboardSummary = {
  total_products: number;
  active_products: number;
  draft_products: number;
  archived_products: number;
  total_categories: number;
  active_categories: number;
  in_stock_products: number;
  out_of_stock_products: number;
  low_stock_products: number;
  low_stock_threshold: number;
  registered_customers: number;
  verified_customers: number;
  unverified_customers: number;
  published_stock_units: number;
  draft_stock_units: number;
  archived_stock_units: number;
  low_stock_alerts: LowStockAlert[];
  recent_movements: InventoryMovement[];
  order_count: number;
  pending_payment_count: number;
  pending_payment_amount_paise: number;
  paid_order_count: number;
  cancelled_order_count: number;
  paid_revenue_paise: number;
  test_paid_revenue_paise: number;
  test_order_count: number;
};

export type AdminCategory = {
  id: string;
  parent_id: string | null;
  name: string;
  slug: string;
  description: string | null;
  is_active: boolean;
  sort_order: number;
  size_system: string;
  product_count: number;
  child_count: number;
};

export type AdminCategoryListResponse = {
  items: AdminCategory[];
};

export type AdminVariant = {
  id: string;
  sku: string;
  size: string | null;
  color: string | null;
  color_hex: string | null;
  price_paise: number;
  compare_at_price_paise: number | null;
  stock_quantity: number;
  is_active: boolean;
};

export type AdminProductImage = {
  id: string;
  url: string;
  alt_text: string;
  sort_order: number;
  is_primary: boolean;
  color: string | null;
  view_kind: string;
};

export type AdminProductListItem = {
  id: string;
  name: string;
  slug: string;
  brand: string;
  status: string;
  category_id: string;
  category_name: string;
  thumbnail_url: string | null;
  regular_price_paise: number;
  sale_price_paise: number | null;
  total_stock: number;
  is_featured: boolean;
  is_new_arrival: boolean;
  color: string | null;
};

export type AdminProductListResponse = {
  items: AdminProductListItem[];
  page: number;
  page_size: number;
  total: number;
};

export type AdminProductDetail = {
  id: string;
  name: string;
  slug: string;
  description: string;
  brand: string;
  status: string;
  category_id: string;
  category_name: string;
  is_featured: boolean;
  is_new_arrival: boolean;
  style: string | null;
  color: string | null;
  color_hex: string | null;
  regular_price_paise: number;
  sale_price_paise: number | null;
  variants: AdminVariant[];
  images: AdminProductImage[];
};

export type AdminProductWrite = {
  name: string;
  slug: string;
  description: string;
  brand: string;
  category_id: string;
  status: "draft" | "active";
  is_featured: boolean;
  is_new_arrival: boolean;
  style: string | null;
  color: string;
  color_hex: string | null;
  regular_price_paise: number;
  sale_price_paise: number | null;
  variants: Array<{ size: string; sku: string; stock_quantity: number }>;
};

export type InventoryItem = {
  variant_id: string;
  product_id: string;
  product_name: string;
  product_slug: string;
  product_status: string;
  thumbnail_url: string | null;
  sku: string;
  size: string | null;
  color: string | null;
  stock_quantity: number;
  is_active: boolean;
  low_stock: boolean;
  stock_status: string;
};

export type InventoryListResponse = {
  items: InventoryItem[];
  page: number;
  page_size: number;
  total: number;
  low_stock_threshold: number;
};

export type InventorySummary = {
  total_variants: number;
  in_stock_variants: number;
  low_stock_variants: number;
  out_of_stock_variants: number;
  published_stock_units: number;
  draft_stock_units: number;
  archived_stock_units: number;
  low_stock_threshold: number;
};

export type InventoryMovementListResponse = {
  items: InventoryMovement[];
  page: number;
  page_size: number;
  total: number;
};

export type AdminCustomer = {
  id: string;
  email: string;
  full_name: string;
  email_verified: boolean;
  is_active: boolean;
  created_at: string;
  has_password: boolean;
  auth_providers: string[];
  phone?: string | null;
  updated_at?: string;
};

export type AdminCustomerListResponse = {
  items: AdminCustomer[];
  page: number;
  page_size: number;
  total: number;
  registered_customers: number;
  verified_customers: number;
};

export type CartLine = {
  id: string;
  variant_id: string;
  product_id: string;
  product_name: string;
  product_slug: string;
  variant_label: string;
  sku: string;
  size: string | null;
  unit_price_paise: number;
  quantity: number;
  line_total_paise: number;
  stock_quantity: number;
  image_url: string | null;
  available: boolean;
};

export type AppliedCoupon = {
  code: string;
  discount_paise: number;
  description: string | null;
};

export type CartResponse = {
  items: CartLine[];
  item_count: number;
  subtotal_paise: number;
  discount_paise: number;
  total_paise: number;
  coupon: AppliedCoupon | null;
  coupon_error: string | null;
  checkout_available: boolean;
};

export type WishlistVariantOption = {
  id: string;
  size: string | null;
  sku: string;
  stock_quantity: number;
  in_stock: boolean;
  price_paise: number;
};

export type WishlistProduct = {
  product_id: string;
  name: string;
  slug: string;
  brand: string;
  image_url: string | null;
  min_price_paise: number;
  regular_price_paise: number;
  discounted_price_paise: number | null;
  in_stock: boolean;
  variants: WishlistVariantOption[];
};

export type WishlistResponse = {
  items: WishlistProduct[];
  item_count: number;
  product_ids: string[];
};

export type CouponPreview = {
  code: string;
  discount_paise: number;
  subtotal_paise: number;
  total_paise: number;
  description: string | null;
};

export type AdminCoupon = {
  id: string;
  code: string;
  description: string | null;
  discount_type: "percent" | "fixed_paise";
  percent_off: number | null;
  amount_off_paise: number | null;
  max_discount_paise: number | null;
  min_order_paise: number;
  starts_at: string;
  ends_at: string;
  usage_limit: number | null;
  per_user_limit: number;
  times_used: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type AdminCouponListResponse = {
  items: AdminCoupon[];
  page: number;
  page_size: number;
  total: number;
};

export type AdminCouponWrite = {
  code: string;
  description: string | null;
  discount_type: "percent" | "fixed_paise";
  percent_off: number | null;
  amount_off_paise: number | null;
  max_discount_paise: number | null;
  min_order_paise: number;
  starts_at: string;
  ends_at: string;
  usage_limit: number | null;
  per_user_limit: number;
  is_active: boolean;
};

export type Address = {
  id: string;
  label: "home" | "work" | "other";
  recipient_name: string;
  phone: string;
  line1: string;
  line2: string | null;
  landmark: string | null;
  city: string;
  state: string;
  postal_code: string;
  country: string;
  is_default: boolean;
  created_at: string;
  updated_at: string;
};

export type AddressWrite = {
  label: "home" | "work" | "other";
  recipient_name: string;
  phone: string;
  line1: string;
  line2?: string | null;
  landmark?: string | null;
  city: string;
  state: string;
  postal_code: string;
  country?: string;
  is_default?: boolean;
};

export type AddressListResponse = {
  items: Address[];
};

export type CheckoutPreviewItem = {
  variant_id: string;
  product_name: string;
  product_slug: string;
  variant_label: string;
  size: string | null;
  sku: string;
  image_url: string | null;
  unit_price_paise: number;
  quantity: number;
  line_total_paise: number;
  available: boolean;
  stock_quantity: number;
};

export type StorefrontSettings = {
  shipping_fee_paise: number;
  free_shipping_threshold_paise: number;
  returns_enabled: boolean;
  return_window_days: number;
};

export type CheckoutPreview = {
  items: CheckoutPreviewItem[];
  item_count: number;
  subtotal_paise: number;
  discount_paise: number;
  shipping_paise: number;
  total_paise: number;
  coupon_code: string | null;
  coupon_error: string | null;
  shipping_fee_paise: number;
  free_shipping_threshold_paise: number;
  reservation_minutes: number;
  addresses: Address[];
  payment_ready: boolean;
  razorpay_ready: boolean;
  dev_payment_available: boolean;
  issues: string[];
};

export type ShippingAddressSnapshot = {
  recipient_name: string;
  phone: string;
  line1: string;
  line2: string | null;
  landmark: string | null;
  city: string;
  state: string;
  postal_code: string;
  country: string;
};

export type OrderItem = {
  id: string;
  product_id?: string | null;
  variant_id?: string | null;
  product_name: string;
  product_slug: string;
  variant_label: string;
  size: string | null;
  sku: string;
  image_url: string | null;
  unit_price_paise: number;
  quantity: number;
  line_total_paise: number;
};

export type OrderEvent = {
  id: string;
  from_status: string | null;
  to_status: string;
  note: string | null;
  created_at: string;
};

export type OrderPayment = {
  provider: string;
  status: string;
  amount_paise: number;
  amount_refunded_paise: number;
  currency: string;
  is_test: boolean;
  method: string | null;
  razorpay_order_id: string | null;
  razorpay_payment_id: string | null;
  razorpay_key_id: string | null;
  failure_reason: string | null;
  captured_at: string | null;
};

export type OrderRefund = {
  id: string;
  amount_paise: number;
  status: string;
  razorpay_refund_id: string | null;
  reason: string | null;
  display_status: string;
  created_at: string;
};

export type PaymentAuditEvent = {
  id: string;
  action: string;
  amount_paise: number | null;
  note: string | null;
  created_at: string;
};

export type PaymentStartResponse = {
  order_number: string;
  razorpay_order_id: string;
  razorpay_key_id: string;
  amount_paise: number;
  currency: string;
  name: string;
  description: string;
  prefill_name: string;
  prefill_email: string;
  prefill_contact: string;
  is_test: boolean;
  reservation_expires_at: string | null;
};

export type OrderSummary = {
  id: string;
  order_number: string;
  status: string;
  payment_status: string;
  fulfillment_status: string;
  total_paise: number;
  item_count: number;
  is_test: boolean;
  payment_method: string;
  created_at: string;
  placed_at: string | null;
  preview_image_url: string | null;
  preview_name: string | null;
  razorpay_payment_id: string | null;
};

export type OrderListResponse = {
  items: OrderSummary[];
  page: number;
  page_size: number;
  total: number;
};

export type OrderDetail = {
  id: string;
  order_number: string;
  status: string;
  payment_status: string;
  fulfillment_status: string;
  subtotal_paise: number;
  discount_paise: number;
  shipping_paise: number;
  total_paise: number;
  coupon_code: string | null;
  notes: string | null;
  courier_name: string | null;
  tracking_number: string | null;
  is_test: boolean;
  payment_method: string;
  payment_due_on_delivery: boolean;
  can_collect_cod: boolean;
  can_cancel: boolean;
  reservation_expires_at: string | null;
  placed_at: string | null;
  cancelled_at: string | null;
  cancellation_reason: string | null;
  cancellation_comments: string | null;
  cancel_refund_required: boolean;
  cancel_refund_amount_paise: number;
  refund_status: string;
  created_at: string;
  shipping_address: ShippingAddressSnapshot;
  items: OrderItem[];
  events: OrderEvent[];
  payment: OrderPayment;
  refunds: OrderRefund[];
  payment_audit: PaymentAuditEvent[];
  customer_name: string | null;
  customer_email: string | null;
  dev_payment_available: boolean;
  razorpay_ready: boolean;
  can_pay: boolean;
  can_retry_payment: boolean;
  refundable_amount_paise: number;
  review_eligibility?: ReviewEligibility[];
  return_eligibility?: ReturnEligibility | null;
  can_download_receipt?: boolean;
};

export type AdminOrderListItem = {
  id: string;
  order_number: string;
  customer_name: string;
  customer_email: string;
  status: string;
  payment_status: string;
  fulfillment_status: string;
  total_paise: number;
  is_test: boolean;
  payment_method: string;
  created_at: string;
  razorpay_payment_id: string | null;
};

export type AdminOrderListResponse = {
  items: AdminOrderListItem[];
  page: number;
  page_size: number;
  total: number;
};

export type StoreSettings = {
  shipping_fee_paise: number;
  free_shipping_threshold_paise: number;
  reservation_minutes: number;
  low_stock_threshold: number;
  returns_enabled?: boolean;
  return_window_days?: number;
};

export type Review = {
  id: string;
  product_id: string;
  product_slug: string;
  product_name: string;
  order_id: string;
  rating: number;
  title: string | null;
  body: string;
  author_name: string;
  verified_purchase: boolean;
  is_visible: boolean;
  created_at: string;
  updated_at: string;
  mine: boolean;
};

export type ReviewListResponse = {
  items: Review[];
  page: number;
  page_size: number;
  total: number;
  average_rating: number;
  rating_count: number;
  distribution: Record<string, number>;
};

export type ReviewEligibility = {
  product_id: string;
  product_slug: string;
  order_id: string;
  can_review: boolean;
  existing_review_id: string | null;
};

export type ReturnItem = {
  order_item_id: string;
  product_name: string;
  variant_label: string;
  quantity: number;
  refund_paise: number;
};

export type ReturnRequest = {
  id: string;
  order_number: string;
  status: string;
  reason: string;
  comments: string | null;
  admin_note: string | null;
  refund_amount_paise: number;
  payment_method: string;
  inventory_restored: boolean;
  created_at: string;
  updated_at: string;
  items: ReturnItem[];
  audit: Array<{ action: string; note: string | null; created_at: string }>;
  customer_name?: string | null;
  customer_email?: string | null;
};

export type ReturnListResponse = {
  items: ReturnRequest[];
  page: number;
  page_size: number;
  total: number;
};

export type ReturnEligibility = {
  returns_enabled: boolean;
  return_window_days: number;
  can_request_return: boolean;
  items: Array<{ order_item_id: string; returnable_quantity: number }>;
};

export type AnalyticsSummary = {
  start: string;
  end: string;
  granularity: string;
  total_orders: number;
  paid_revenue_paise: number;
  cancelled_orders: number;
  refunded_paise: number;
  customers: number;
  low_stock_products: number;
  test_revenue_paise: number;
  uncollected_cod_paise: number;
  series: Array<{
    period: string;
    order_count: number;
    paid_revenue_paise: number;
    test_revenue_paise: number;
    refunded_paise: number;
    uncollected_cod_paise: number;
  }>;
  best_sellers: Array<{ product_id: string | null; product_name: string; quantity: number; revenue_paise: number }>;
  categories: Array<{ category_name: string; quantity: number; revenue_paise: number }>;
  generated_at: string;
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
