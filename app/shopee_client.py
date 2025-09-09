
import time, hmac, hashlib, requests, os
from typing import Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

class ShopeeClient:
    def __init__(self, partner_id: int, partner_key: str, redirect_url: str, region: str = "BR"):
        self.partner_id = int(partner_id)
        self.partner_key = partner_key.encode()
        self.redirect_url = redirect_url
        self.region = region.upper()
        self.base_url = "https://partner.shopeemobile.com"
        self.api_path = "/api/v2"

    def _sign(self, path: str, timestamp: int, body: Optional[str] = None, access_token: Optional[str] = None, shop_id: Optional[str] = None, merchant_id: Optional[str] = None) -> str:
        # signature string varies with presence of access_token + shop_id / merchant_id
        base = f"{self.partner_id}{path}{timestamp}"
        if access_token and (shop_id or merchant_id):
            if shop_id:
                base = f"{self.partner_id}{path}{timestamp}{access_token}{shop_id}"
            else:
                base = f"{self.partner_id}{path}{timestamp}{access_token}{merchant_id}"
        return hmac.new(self.partner_key, base.encode(), hashlib.sha256).hexdigest()

    def gen_auth_url(self, shop_id: Optional[str] = None, merchant_id: Optional[str] = None) -> str:
        ts = int(time.time())
        path = f"{self.api_path}/auth/partner"
        sign = self._sign(path, ts)
        params = {
            "partner_id": self.partner_id,
            "timestamp": ts,
            "sign": sign,
            "redirect": self.redirect_url,
        }
        if shop_id:
            params["shop_id"] = shop_id
        if merchant_id:
            params["merchant_id"] = merchant_id
        return f"{self.base_url}{path}?"+ "&".join([f"{k}={v}" for k,v in params.items()])

    def get_token(self, code: str, shop_id: Optional[str] = None, merchant_id: Optional[str] = None) -> Dict[str, Any]:
        ts = int(time.time())
        path = f"{self.api_path}/auth/token/get"
        sign = self._sign(path, ts)
        url = f"{self.base_url}{path}?partner_id={self.partner_id}&timestamp={ts}&sign={sign}"
        payload = {
            "code": code,
            "shop_id": int(shop_id) if shop_id else None,
            "merchant_id": int(merchant_id) if merchant_id else None,
            "partner_id": self.partner_id,
        }
        r = requests.post(url, json=payload, timeout=30)
        r.raise_for_status()
        return r.json()

    def refresh_token(self, refresh_token: str, shop_id: Optional[str] = None, merchant_id: Optional[str] = None) -> Dict[str, Any]:
        ts = int(time.time())
        path = f"{self.api_path}/auth/access_token/get"
        sign = self._sign(path, ts)
        url = f"{self.base_url}{path}?partner_id={self.partner_id}&timestamp={ts}&sign={sign}"
        payload = {
            "refresh_token": refresh_token,
            "partner_id": self.partner_id,
            "shop_id": int(shop_id) if shop_id else None,
            "merchant_id": int(merchant_id) if merchant_id else None,
        }
        r = requests.post(url, json=payload, timeout=30)
        r.raise_for_status()
        return r.json()

    def get_order_list(self, access_token: str, shop_id: str, time_from: int, time_to: int, page_size: int = 50) -> Dict[str, Any]:
        ts = int(time.time())
        path = f"{self.api_path}/order/get_order_list"
        sign = self._sign(path, ts, access_token=access_token, shop_id=shop_id)
        url = f"{self.base_url}{path}"
        params = {
            "partner_id": self.partner_id,
            "timestamp": ts,
            "sign": sign,
            "access_token": access_token,
            "shop_id": int(shop_id),
            "time_range_field": "create_time",
            "time_from": time_from,
            "time_to": time_to,
            "page_size": page_size,
        }
        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        return r.json()

    def get_order_detail(self, access_token: str, shop_id: str, order_sn_list: str) -> Dict[str, Any]:
        ts = int(time.time())
        path = f"{self.api_path}/order/get_order_detail"
        sign = self._sign(path, ts, access_token=access_token, shop_id=shop_id)
        url = f"{self.base_url}{path}"
        params = {
            "partner_id": self.partner_id,
            "timestamp": ts,
            "sign": sign,
            "access_token": access_token,
            "shop_id": int(shop_id),
            "order_sn_list": order_sn_list,
            "response_optional_fields": "order_status,item_list,price_info,account_info,escrow_amount"
        }
        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        return r.json()
