
# Shopee Profit App (Python + Streamlit + SQLite)

Calcula o **lucro líquido por pedido** integrando com a **Shopee OpenAPI**.  
Você cadastra o **custo por produto**, deixa o **imposto editável** (por loja) e o app calcula:
**Venda - taxas da Shopee - custos - imposto**.

## Funcionalidades
- Conectar lojas (múltiplas) via Shopee Partner API (OAuth).
- Sincronizar pedidos e itens.
- Cadastrar/editar custo por SKU/Item.
- Definir imposto por loja (alíquota % e base: bruto ou líquido após taxas).
- Relatórios: lucro por pedido, por dia/mês, por produto.
- Exportar CSV.

> ⚠️ Dica: Rode **local** e use seu `partner_id`, `partner_key`, `redirect_url` e `shop_id` reais.

## Requisitos
- Python 3.10+
- Conta Shopee Developer (Partner API, App tipo **Public** ou **Private**, conforme seu caso).

## Instalação
```bash
# 1) Crie e ative um venv
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 2) Instale dependências
pip install -r requirements.txt

# 3) Configure variáveis no .env (crie a partir do exemplo)
cp .env.example .env
# edite .env com seus dados da Shopee (partner_id, partner_key, redirect_url)

# 4) Inicialize o banco
python -m app.db_init

# 5) Rode o painel (Streamlit)
streamlit run app/dashboard.py
```

## Fluxo de Autenticação
1. No painel (aba **Conexão**), clique em **"Gerar URL de autorização"** para sua loja.
2. Abra o link, autorize e copie o **code** de retorno (ou configure sua `redirect_url` para capturar automaticamente).
3. Cole o `code` no painel para **trocar por access_token/refresh_token** (salvos no SQLite).

## Onde editar custos e impostos?
- Aba **Produtos**: cadastre/edite **custo por item/sku**.
- Aba **Config Loja**: defina **alíquota de imposto** (ex: 8, 12, 15%) e **base** (BRUTO ou LÍQUIDO_APÓS_TAXAS).
- Aba **Relatórios**: veja lucro por pedido e por período.

## Configuração da URL de Redirecionamento
A aplicação usa por padrão a URL de redirecionamento `http://localhost:8501/callback`. Para usar em produção:

1. Ao hospedar no GitHub Pages, configure sua URL de redirecionamento como:
   ```
   REDIRECT_URL=https://seu-usuario.github.io/shopee-profit-app/callback
   ```

2. Certifique-se de registrar exatamente a mesma URL no painel de desenvolvedor da Shopee.

3. A URL de redirecionamento DEVE começar com `https://` para ser aceita pela API da Shopee.

## Observações importantes
- A assinatura Shopee exige **HMAC SHA256** com `partner_key`.
- Endpoints variam por **region** (`BR` no seu caso) e **base_url**.
- Este app traz exemplos para **v1** (auth) e **v2** (public data). Ajuste conforme sua necessidade.
- Use `shop_id`/`merchant_id` corretos. Alguns endpoints usam `merchant_id` + `shop_id`.
- Este projeto inclui **exemplos** e **mock** para facilitar o início. Ajuste para produção.

## Licença
MIT
