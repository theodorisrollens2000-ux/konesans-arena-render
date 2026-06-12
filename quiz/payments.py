import uuid

import requests
from django.conf import settings
from django.urls import reverse
from django.utils import timezone


class PaymentGatewayError(Exception):
    pass


class PaymentGatewayNotConfigured(PaymentGatewayError):
    pass


def moncash_is_configured():
    return bool(settings.MONCASH_CLIENT_ID and settings.MONCASH_CLIENT_SECRET)


class MonCashClient:
    def __init__(self):
        if not moncash_is_configured():
            raise PaymentGatewayNotConfigured('MonCash credentials are not configured.')

        environment = settings.MONCASH_ENVIRONMENT.lower()
        if environment == 'production':
            self.api_base = 'https://moncashbutton.digicelgroup.com/Api'
            self.gateway_base = 'https://moncashbutton.digicelgroup.com/Moncash-middleware'
        else:
            self.api_base = 'https://sandbox.moncashbutton.digicelgroup.com/Api'
            self.gateway_base = 'https://sandbox.moncashbutton.digicelgroup.com/Moncash-middleware'

    def _headers(self):
        token = self._access_token()
        return {
            'Authorization': f'Bearer {token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        }

    def _access_token(self):
        response = requests.post(
            f'{self.api_base}/oauth/token',
            auth=(settings.MONCASH_CLIENT_ID, settings.MONCASH_CLIENT_SECRET),
            data={'scope': 'read,write', 'grant_type': 'client_credentials'},
            timeout=20,
        )
        if response.status_code >= 400:
            raise PaymentGatewayError(f'MonCash auth failed: {response.status_code}')
        payload = response.json()
        token = payload.get('access_token')
        if not token:
            raise PaymentGatewayError('MonCash auth response did not include an access token.')
        return token

    def create_payment(self, *, amount, order_id):
        response = requests.post(
            f'{self.api_base}/v1/CreatePayment',
            headers=self._headers(),
            json={'amount': int(amount), 'orderId': order_id},
            timeout=20,
        )
        if response.status_code >= 400:
            raise PaymentGatewayError(f'MonCash create payment failed: {response.status_code}')
        payload = response.json()
        token = payload.get('payment_token', {}).get('token')
        if not token:
            raise PaymentGatewayError('MonCash create payment response did not include a token.')
        return {
            'payload': payload,
            'token': token,
            'checkout_url': f'{self.gateway_base}/Payment/Redirect?token={token}',
        }

    def retrieve_order(self, order_id):
        response = requests.post(
            f'{self.api_base}/v1/RetrieveOrderPayment',
            headers=self._headers(),
            json={'orderId': order_id},
            timeout=20,
        )
        if response.status_code >= 400:
            raise PaymentGatewayError(f'MonCash retrieve order failed: {response.status_code}')
        return response.json()


def start_moncash_checkout(payment, request):
    client = MonCashClient()
    order_id = payment.gateway_order_id or f'KA-{payment.id}-{uuid.uuid4().hex[:10]}'
    payment.gateway_order_id = order_id

    result = client.create_payment(amount=payment.amount, order_id=order_id)
    payment.checkout_url = result['checkout_url']
    payment.gateway_payload = {
        'create_payment': result['payload'],
        'return_url': request.build_absolute_uri(reverse('moncash_return', args=[order_id])),
    }
    payment.save(update_fields=['gateway_order_id', 'checkout_url', 'gateway_payload'])
    return result['checkout_url']


def verify_moncash_payment(payment):
    if not payment.gateway_order_id:
        raise PaymentGatewayError('Payment does not have a MonCash order id.')

    payload = MonCashClient().retrieve_order(payment.gateway_order_id)
    payment.gateway_payload = {**(payment.gateway_payload or {}), 'retrieve_order': payload}

    order = payload.get('payment') or payload.get('order') or payload
    transaction_id = (
        order.get('transaction_id')
        or order.get('transactionId')
        or order.get('reference')
        or order.get('payment_token')
        or ''
    )
    payment.gateway_transaction_id = str(transaction_id)
    payment.status = 'verified'
    payment.verified_at = timezone.now()
    payment.save(update_fields=['gateway_payload', 'gateway_transaction_id', 'status', 'verified_at'])
    return payload
