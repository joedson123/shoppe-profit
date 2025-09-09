
from sqlalchemy.orm import declarative_base, relationship, Mapped, mapped_column
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, Text, UniqueConstraint, Enum, Boolean
import enum
from datetime import datetime

Base = declarative_base()

class TaxBase(str, enum.Enum):
    BRUTO = "BRUTO"
    LIQUIDO_APOS_TAXAS = "LIQUIDO_APOS_TAXAS"

class Shop(Base):
    __tablename__ = "shops"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), default="Minha Loja")
    region: Mapped[str] = mapped_column(String(8), default="BR")
    shop_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    merchant_id: Mapped[str] = mapped_column(String(32), nullable=True)
    access_token: Mapped[str] = mapped_column(Text, nullable=True)
    refresh_token: Mapped[str] = mapped_column(Text, nullable=True)
    token_expire_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    tax_rate_percent: Mapped[float] = mapped_column(Float, default=0.0)  # ex: 8.0
    tax_base: Mapped[TaxBase] = mapped_column(Enum(TaxBase), default=TaxBase.BRUTO)

class ProductCost(Base):
    __tablename__ = "product_costs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shop_id: Mapped[int] = mapped_column(Integer, ForeignKey("shops.id", ondelete="CASCADE"))
    item_id: Mapped[str] = mapped_column(String(40), index=True)  # Shopee item_id
    sku: Mapped[str] = mapped_column(String(80), default="")
    cost: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("shop_id", "item_id", "sku", name="uq_cost_shop_item_sku"),)

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shop_id: Mapped[int] = mapped_column(Integer, ForeignKey("shops.id", ondelete="CASCADE"))

    order_sn: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(40), default="")
    buyer_username: Mapped[str] = mapped_column(String(80), default="")
    create_time: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    total_amount: Mapped[float] = mapped_column(Float, default=0.0)       # bruto (itens - descontos + frete?)
    shopee_fees: Mapped[float] = mapped_column(Float, default=0.0)        # taxas diversas cobradas pela Shopee
    shipping_fee: Mapped[float] = mapped_column(Float, default=0.0)       # frete pago pelo comprador (se aplicável)
    platform_discount: Mapped[float] = mapped_column(Float, default=0.0)  # descontos plataforma
    seller_discount: Mapped[float] = mapped_column(Float, default=0.0)    # descontos do vendedor

    items_cost_total: Mapped[float] = mapped_column(Float, default=0.0)   # custo somado dos itens (do nosso cadastro)
    other_costs: Mapped[float] = mapped_column(Float, default=0.0)        # papel, fita, gasolina etc. (editável)

    tax_value: Mapped[float] = mapped_column(Float, default=0.0)
    net_profit: Mapped[float] = mapped_column(Float, default=0.0)

class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(Integer, ForeignKey("orders.id", ondelete="CASCADE"))
    shop_id: Mapped[int] = mapped_column(Integer, ForeignKey("shops.id", ondelete="CASCADE"))
    item_id: Mapped[str] = mapped_column(String(40), index=True)
    sku: Mapped[str] = mapped_column(String(80), default="")
    item_name: Mapped[str] = mapped_column(String(200), default="")
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    price: Mapped[float] = mapped_column(Float, default=0.0)  # preço por unidade (bruto do item)

