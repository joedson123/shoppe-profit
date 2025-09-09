
from .models import Shop, Order, OrderItem, ProductCost, TaxBase
from sqlalchemy.orm import Session

def compute_tax(base_value: float, tax_rate_percent: float) -> float:
    return round(base_value * (tax_rate_percent/100.0), 2)

def compute_order_profit(order: Order, shop: Shop) -> None:
    # base do imposto
    if shop.tax_base == TaxBase.BRUTO:
        base = max(order.total_amount, 0.0)
    else:
        base = max(order.total_amount - order.shopee_fees, 0.0)
    tax_value = compute_tax(base, shop.tax_rate_percent)

    net = (order.total_amount
           - order.shopee_fees
           - order.items_cost_total
           - order.other_costs
           - tax_value)
    order.tax_value = round(tax_value, 2)
    order.net_profit = round(net, 2)

def attach_costs_to_order(session: Session, order: Order) -> None:
    # soma custo dos itens a partir de ProductCost
    items = session.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    total_cost = 0.0
    for it in items:
        pc = (session.query(ProductCost)
              .filter(ProductCost.shop_id == it.shop_id,
                      ProductCost.item_id == it.item_id,
                      ProductCost.sku == it.sku)
              .first())
        unit_cost = pc.cost if pc else 0.0
        total_cost += unit_cost * it.quantity
    order.items_cost_total = round(total_cost, 2)
