
import os, time
import pandas as pd
import streamlit as st
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from dotenv import load_dotenv
from .db import SessionLocal
from .models import Shop, ProductCost, Order, OrderItem, TaxBase
from .services import compute_order_profit, attach_costs_to_order
from .shopee_client import ShopeeClient

load_dotenv()

st.set_page_config(page_title="Shopee Profit App", layout="wide")
st.title("💰 Shopee Profit App")

tab_conn, tab_products, tab_orders, tab_report = st.tabs(["Conexão", "Produtos (custos)", "Pedidos", "Relatórios"])

def get_client():
    return ShopeeClient(
        partner_id=os.getenv("PARTNER_ID", "0"),
        partner_key=os.getenv("PARTNER_KEY", ""),
        redirect_url=os.getenv("REDIRECT_URL", "http://localhost:8501/callback"),
        region=os.getenv("REGION", "BR"),
    )

def get_session() -> Session:
    return SessionLocal()

with tab_conn:
    st.subheader("Credenciais & Lojas")
    with st.form("add_shop"):
        name = st.text_input("Nome da loja", "Minha Loja")
        region = st.text_input("Região", os.getenv("REGION", "BR"))
        shop_id = st.text_input("shop_id", os.getenv("SHOP_ID", ""))
        merchant_id = st.text_input("merchant_id (opcional)", os.getenv("MERCHANT_ID", ""))
        tax_rate = st.number_input("Imposto (%)", value=8.0, min_value=0.0, max_value=60.0, step=0.5)
        tax_base = st.selectbox("Base do imposto", [TaxBase.BRUTO, TaxBase.LIQUIDO_APOS_TAXAS])
        submitted = st.form_submit_button("Salvar loja")
        if submitted:
            s = get_session()
            try:
                existing = s.query(Shop).filter_by(shop_id=shop_id).first()
                if not existing:
                    existing = Shop(name=name, region=region, shop_id=shop_id)
                    s.add(existing)
                    s.commit()
                existing.name = name
                existing.region = region
                existing.tax_rate_percent = float(tax_rate)
                existing.tax_base = tax_base
                s.commit()
                st.success("Loja salva!")
            finally:
                s.close()

    st.markdown("---")
    st.caption("Autenticação Shopee")
    client = get_client()
    col1, col2 = st.columns(2)
    with col1:
        shop_id_for_auth = st.text_input("shop_id para autorização", "")
        if st.button("Gerar URL de autorização"):
            if not shop_id_for_auth:
                st.warning("Informe o shop_id.")
            else:
                url = client.gen_auth_url(shop_id=shop_id_for_auth)
                st.code(url, language="text")
    with col2:
        st.write("Trocar code por token")
        with st.form("oauth_code"):
            shop_id_token = st.text_input("shop_id", "")
            code = st.text_input("code (retornado pela Shopee)", "")
            submitted2 = st.form_submit_button("Obter access_token")
            if submitted2:
                try:
                    data = client.get_token(code=code, shop_id=shop_id_token)
                    s = get_session()
                    shop = s.query(Shop).filter_by(shop_id=shop_id_token).first()
                    if not shop:
                        st.error("Cadastre a loja primeiro acima.")
                    else:
                        shop.access_token = data.get("access_token")
                        shop.refresh_token = data.get("refresh_token")
                        # token_expire_at pode ser calculado usando now + expires_in
                        s.commit()
                        st.success("Token salvo!")
                except Exception as e:
                    st.error(f"Erro ao trocar code: {e}")

with tab_products:
    st.subheader("Custos por Produto (SKU)")
    s = get_session()
    try:
        shops = s.query(Shop).all()
        shop_options = {f"{sh.name} ({sh.shop_id})": sh.id for sh in shops}
        if not shop_options:
            st.info("Cadastre uma loja na aba Conexão.")
        else:
            choice = st.selectbox("Loja", list(shop_options.keys()))
            shop_id_int = shop_options[choice]

            with st.form("add_cost"):
                item_id = st.text_input("item_id (Shopee)")
                sku = st.text_input("SKU (opcional)", "")
                cost = st.number_input("Custo (R$)", value=0.0, min_value=0.0, step=0.01)
                submitted = st.form_submit_button("Salvar custo")
                if submitted:
                    pc = s.query(ProductCost).filter_by(shop_id=shop_id_int, item_id=item_id, sku=sku).first()
                    if not pc:
                        pc = ProductCost(shop_id=shop_id_int, item_id=item_id, sku=sku, cost=cost)
                        s.add(pc)
                    else:
                        pc.cost = float(cost)
                    s.commit()
                    st.success("Custo salvo!")

            costs = s.query(ProductCost).filter_by(shop_id=shop_id_int).all()
            df = pd.DataFrame([{"item_id": c.item_id, "sku": c.sku, "custo": c.cost} for c in costs])
            st.dataframe(df if not df.empty else pd.DataFrame(columns=["item_id","sku","custo"]))
    finally:
        s.close()

with tab_orders:
    st.subheader("Pedidos")
    s = get_session()
    try:
        shops = s.query(Shop).all()
        shop_map = {f"{sh.name} ({sh.shop_id})": sh for sh in shops}
        if not shop_map:
            st.info("Cadastre uma loja na aba Conexão.")
        else:
            chosen = st.selectbox("Loja", list(shop_map.keys()))
            shop = shop_map[chosen]

            st.caption("Sincronizar (exemplo: últimos 7 dias)")
            days = st.slider("Dias", 1, 30, 7)
            if st.button("Buscar pedidos (lista) – precisa token"):
                if not shop.access_token:
                    st.error("Loja sem access_token.")
                else:
                    import time
                    now = int(time.time())
                    data = get_client().get_order_list(shop.access_token, shop.shop_id, now - days*86400, now)
                    st.json(data)

            st.markdown("### Pedidos no banco")
            qs = s.query(Order).filter(Order.shop_id == shop.id).order_by(Order.id.desc()).limit(200).all()
            df = pd.DataFrame([{
                "order_sn": o.order_sn,
                "total": o.total_amount,
                "taxa_shopee": o.shopee_fees,
                "custo_itens": o.items_cost_total,
                "outros": o.other_costs,
                "imposto": o.tax_value,
                "lucro_liquido": o.net_profit,
                "status": o.status,
            } for o in qs])
            st.dataframe(df if not df.empty else pd.DataFrame(columns=["order_sn","total","taxa_shopee","custo_itens","outros","imposto","lucro_liquido","status"]))

            st.caption("Ações")
            order_sn_edit = st.text_input("order_sn para editar custos/outros e recalcular")
            other_costs = st.number_input("Outros custos desse pedido (papel, fita, gasolina etc.)", min_value=0.0, step=0.50, value=0.0)
            if st.button("Recalcular pedido"):
                od = s.query(Order).filter_by(shop_id=shop.id, order_sn=order_sn_edit).first()
                if not od:
                    st.error("Pedido não encontrado.")
                else:
                    od.other_costs = float(other_costs)
                    attach_costs_to_order(s, od)
                    compute_order_profit(od, shop)
                    s.commit()
                    st.success("Recalculado! Atualize a tabela acima.")
    finally:
        s.close()

with tab_report:
    st.subheader("Relatórios")
    s = get_session()
    try:
        shops = s.query(Shop).all()
        shop_map = {f"{sh.name} ({sh.shop_id})": sh for sh in shops}
        if not shop_map:
            st.info("Cadastre uma loja na aba Conexão.")
        else:
            chosen = st.selectbox("Loja", list(shop_map.keys()), key="report_shop")
            shop = shop_map[chosen]

            st.caption("Resumo por período (com base nos pedidos já no banco)")
            col1, col2 = st.columns(2)
            with col1:
                min_id = st.number_input("ID inicial (para filtrar)", min_value=0, value=0, step=1)
            with col2:
                max_rows = st.number_input("Máx. linhas", min_value=10, value=200, step=10)

            qs = s.query(Order).filter(Order.shop_id == shop.id)
            if min_id > 0:
                qs = qs.filter(Order.id >= int(min_id))
            qs = qs.order_by(Order.id.desc()).limit(int(max_rows)).all()
            df = pd.DataFrame([{
                "order_sn": o.order_sn,
                "total": o.total_amount,
                "taxa_shopee": o.shopee_fees,
                "custo_itens": o.items_cost_total,
                "outros": o.other_costs,
                "imposto": o.tax_value,
                "lucro_liquido": o.net_profit,
            } for o in qs])

            st.dataframe(df if not df.empty else pd.DataFrame(columns=["order_sn","total","taxa_shopee","custo_itens","outros","imposto","lucro_liquido"]))

            if not df.empty:
                st.metric("Total Bruto", f"R$ {df['total'].sum():,.2f}".replace(",", "X").replace(".", ",").replace("X","."))
                st.metric("Taxas Shopee", f"R$ {df['taxa_shopee'].sum():,.2f}".replace(",", "X").replace(".", ",").replace("X","."))
                st.metric("Custo Itens", f"R$ {df['custo_itens'].sum():,.2f}".replace(",", "X").replace(".", ",").replace("X","."))
                st.metric("Imposto", f"R$ {df['imposto'].sum():,.2f}".replace(",", "X").replace(".", ",").replace("X","."))
                st.metric("Lucro Líquido", f"R$ {df['lucro_liquido'].sum():,.2f}".replace(",", "X").replace(".", ",").replace("X","."))

            st.download_button("Exportar CSV", data=df.to_csv(index=False).encode("utf-8"), file_name="relatorio_lucro.csv", mime="text/csv")
    finally:
        s.close()
