// The shapes the backend returns (see Swagger at http://localhost:8000/docs).
// Money is always integer paise.

export type TrackingEvent = { code: string; city: string | null; note: string | null; at: string }

export type Shipment = {
  awb: string
  purpose: 'ORDER' | 'RETURN_PICKUP' | 'REPLACEMENT'
  status: string
  courier: string
  attempts: number
  promised_date: string | null
  delivered_at: string | null
  items: { order_item_id: number; quantity: number }[]
  events: TrackingEvent[]
}

export type OrderSummary = {
  order_number: string
  status: string
  placed_at: string
  payment_method: string
  total_paise: number
  item_count: number
}

export type OrderItem = {
  order_item_id: number
  product_name: string
  variant: string
  sku: string
  quantity: number
  unit_price_paise: number
  returnable: boolean
  packed_quantity: number
}

export type ReturnSummary = {
  rma_number: string
  order_number: string
  status: string
  estimated_refund_paise: number
  created_at: string
}

export type OrderDetail = {
  order_number: string
  status: string
  placed_at: string
  payment_method: string
  totals: {
    subtotal_paise: number
    discount_paise: number
    tax_paise: number
    shipping_paise: number
    total_paise: number
  }
  items: OrderItem[]
  shipments: Shipment[]
  returns: ReturnSummary[]
}

export type AdminOrderDetail = OrderDetail & {
  customer_name: string | null
  customer_phone_masked: string
  city: string | null
}

export type Page<T> = { items: T[]; page: number; page_size: number; total: number }

export type ReturnReason = 'SIZE_ISSUE' | 'CHANGED_MIND' | 'DAMAGED' | 'WRONG_ITEM' | 'DEFECTIVE'
export type RefundMethod = 'ORIGINAL' | 'STORE_CREDIT'

export type ReturnOptions = {
  order_number: string
  items: {
    order_item_id: number
    product_name: string
    variant: string
    quantity: number
    unit_price_paise: number
    returnable_quantity: number
    return_by: string | null
    reason_unavailable: string | null
  }[]
  reasons: { code: ReturnReason; label: string; seller_fault: boolean }[]
  refund_methods: RefundMethod[]
}

export type ReturnLine = { order_item_id: number; quantity: number }

export type Quote = {
  lines: {
    order_item_id: number
    item_amount_paise: number
    discount_share_paise: number
    tax_share_paise: number
    shipping_share_paise: number
    refund_paise: number
  }[]
  return_fee_paise: number
  total_paise: number
}

export type ReturnDetail = {
  rma_number: string
  order_number: string
  status: string
  reason: string
  reason_label: string
  refund_method: RefundMethod | null
  estimated_refund_paise: number
  refund_status: string | null
  items: {
    order_item_id: number
    product_name: string
    variant: string
    quantity: number
    refund_paise: number
  }[]
  pickup: Shipment | null
  timeline: { status: string; at: string; note: string | null }[]
  created_at: string
  can_cancel: boolean
}

export type Message = {
  id: number
  template: string
  text: string
  channel: string
  status: string
  created_at: string
  sent_at: string | null
}

export type AdminMessage = Message & { customer_id: number; attempts: number }

export type StoreCredit = {
  balance_paise: number
  entries: { amount_paise: number; reason: string; created_at: string }[]
}

export type Refund = {
  id: number
  order_id: number
  return_id: number | null
  method: RefundMethod
  amount_paise: number
  status: string
  attempts: number
  gateway_ref: string | null
  updated_at: string
}

export type CourierResult = {
  received: boolean
  applied: boolean
  duplicate: boolean
  shipment_status: string
}

export type PublicTracking = {
  awb: string
  status: string
  courier: string
  promised_date: string | null
  delivered_at: string | null
  events: TrackingEvent[]
}
