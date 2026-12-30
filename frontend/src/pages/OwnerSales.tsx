import { SalesChart } from '../components/SalesChart'

export function OwnerSales() {
  return (
    <div className="narrow">
      <h1>Sales</h1>
      <SalesChart path="/owner/sales" />
    </div>
  )
}
