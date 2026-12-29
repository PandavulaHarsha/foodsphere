import { rupees } from '../types'

type Props = { item_total_paise: number; delivery_fee_paise: number; tax_paise: number; total_paise: number; discount_paise?: number; coupon_code?: string }

export function Bill(bill: Props) {
  return (
    <div className="bill">
      <p className="row">
        <span>Item total</span>
        <span>{rupees(bill.item_total_paise)}</span>
      </p>
      <p className="row">
        <span>Delivery fee</span>
        <span>{bill.delivery_fee_paise === 0 ? 'Free' : rupees(bill.delivery_fee_paise)}</span>
      </p>
      <p className="row">
        <span>Tax (5%)</span>
        <span>{rupees(bill.tax_paise)}</span>
      </p>
      {!!bill.discount_paise && (
        <p className="row ok">
          <span>Coupon {bill.coupon_code}</span>
          <span>−{rupees(bill.discount_paise)}</span>
        </p>
      )}
      <p className="row total">
        <span>To pay</span>
        <strong>{rupees(bill.total_paise)}</strong>
      </p>
    </div>
  )
}
