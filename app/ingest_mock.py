
# Exemplo de como inserir um pedido mock para testar os cálculos sem chamar a API.
from sqlalchemy.orm import Session
from .db import SessionLocal
from .models import Shop, Order, OrderItem, TaxBase
from .services import compute_order_profit, attach_costs_to_order

def seed():
    session: Session = SessionLocal()
    try:
        shop = session.query(Shop).filter_by(shop_id="0000").first()
        if not shop:
            shop = Shop(name="Loja Demo", region="BR", shop_id="0000", tax_rate_percent=8.0, tax_base=TaxBase.LIQUIDO_APOS_TAXAS)
            session.add(shop)
            session.commit()

        order = Order(shop_id=shop.id, order_sn="TEST123", status="COMPLETED",
                      total_amount=59.90, shopee_fees=9.00, shipping_fee=0.00,
                      platform_discount=0.00, seller_discount=0.00,
                      other_costs=2.50)
        session.add(order)
        session.commit()

        item = OrderItem(order_id=order.id, shop_id=shop.id, item_id="ITEM001", sku="", item_name="Chaleira Elétrica", quantity=1, price=59.90)
        session.add(item)
        session.commit()

        attach_costs_to_order(session, order)  # custo 0 se não houver ProductCost
        compute_order_profit(order, shop)
        session.commit()
    finally:
        session.close()

if __name__ == "__main__":
    seed()
    print("Pedido mock inserido.")
