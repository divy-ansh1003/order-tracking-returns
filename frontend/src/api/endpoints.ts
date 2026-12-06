// One function per backend endpoint the screens use. `token` is the signed-in user's JWT.

import { apiFetch } from './client'
import type {
  AdminMessage,
  AdminOrderDetail,
  CourierResult,
  Message,
  OrderDetail,
  OrderSummary,
  Page,
  PublicTracking,
  Quote,
  Refund,
  RefundMethod,
  ReturnDetail,
  ReturnLine,
  ReturnOptions,
  ReturnReason,
  ReturnSummary,
  Shipment,
  StoreCredit,
} from './types'

const post = (body: unknown): RequestInit => ({ method: 'POST', body: JSON.stringify(body) })

// ---- sign-in
export type OtpSent = { phone_masked: string; expires_in: number; demo_code: string | null }
export type CustomerToken = {
  access_token: string
  expires_in: number
  customer: { id: number; name: string | null; phone_masked: string }
}

export const requestOtp = (phone: string) => apiFetch<OtpSent>('/auth/otp/request', post({ phone }))
export const verifyOtp = (phone: string, code: string) =>
  apiFetch<CustomerToken>('/auth/otp/verify', post({ phone, code }))
export const adminLogin = (email: string, password: string) =>
  apiFetch<{ access_token: string; expires_in: number }>('/admin/auth/login', post({ email, password }))

// ---- customer
export const myOrders = (token: string) => apiFetch<OrderSummary[]>('/me/orders', {}, token)
export const myOrder = (token: string, n: string) => apiFetch<OrderDetail>(`/me/orders/${n}`, {}, token)
export const returnOptions = (token: string, n: string) =>
  apiFetch<ReturnOptions>(`/me/orders/${n}/return-options`, {}, token)
export const quoteReturn = (token: string, n: string, reason: ReturnReason, items: ReturnLine[]) =>
  apiFetch<Quote>(`/me/orders/${n}/returns/quote`, post({ reason, items }), token)
export const createReturn = (
  token: string,
  n: string,
  body: { reason: ReturnReason; refund_method: RefundMethod; items: ReturnLine[] },
  idempotencyKey: string,
) =>
  apiFetch<ReturnDetail>(
    `/me/orders/${n}/returns`,
    { ...post(body), headers: { 'Idempotency-Key': idempotencyKey } },
    token,
  )
export const myReturn = (token: string, rma: string) => apiFetch<ReturnDetail>(`/me/returns/${rma}`, {}, token)
export const cancelReturn = (token: string, rma: string) =>
  apiFetch<ReturnDetail>(`/me/returns/${rma}/cancel`, { method: 'POST' }, token)
export const myMessages = (token: string) => apiFetch<Message[]>('/me/notifications', {}, token)
export const myStoreCredit = (token: string) => apiFetch<StoreCredit>('/me/store-credit', {}, token)
export const publicTracking = (awb: string) => apiFetch<PublicTracking>(`/track/${awb}`)

// ---- admin
export const adminOrders = (token: string, status = '', search = '') => {
  const query = new URLSearchParams({ page_size: '50' })
  if (status) query.set('status', status)
  if (search) query.set('search', search)
  return apiFetch<Page<OrderSummary>>(`/admin/orders?${query}`, {}, token)
}
export const adminOrder = (token: string, n: string) =>
  apiFetch<AdminOrderDetail>(`/admin/orders/${n}`, {}, token)
export const createTestOrder = (
  token: string,
  body: { customer_phone: string; payment_method: string; items: { sku: string; quantity: number }[] },
) => apiFetch<AdminOrderDetail>('/admin/orders', post(body), token)
export const packShipment = (token: string, n: string, items: ReturnLine[]) =>
  apiFetch<Shipment>(`/admin/orders/${n}/shipments`, post({ items }), token)
export const simulateEvent = (token: string, awb: string, code?: string, note?: string) =>
  apiFetch<CourierResult>(`/admin/shipments/${awb}/simulate`, post({ code: code ?? null, note: note ?? null }), token)
export const adminReturns = (token: string, status = '') =>
  apiFetch<ReturnSummary[]>(`/admin/returns${status ? `?status=${status}` : ''}`, {}, token)
export const adminReturn = (token: string, rma: string) =>
  apiFetch<ReturnDetail>(`/admin/returns/${rma}`, {}, token)
export const receiveReturn = (token: string, rma: string, accept: boolean, reason?: string) =>
  apiFetch<ReturnDetail>(`/admin/returns/${rma}/receive`, post({ accept, reason: reason ?? null }), token)
export const adminRefunds = (token: string, status = '') =>
  apiFetch<Refund[]>(`/admin/refunds${status ? `?status=${status}` : ''}`, {}, token)
export const retryRefund = (token: string, id: number) =>
  apiFetch<Refund>(`/admin/refunds/${id}/retry`, { method: 'POST' }, token)
export const messageLog = (token: string) => apiFetch<AdminMessage[]>('/admin/notifications', {}, token)
