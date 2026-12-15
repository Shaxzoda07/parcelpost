import secrets
import string
from datetime import timedelta
from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from notifications.models import TrackingRequest
from notifications.services import send_telegram_message
from .models import Parcel, ParcelEvent
from .serializers import ParcelSerializer


def make_tracking_code():
    alphabet = string.ascii_uppercase + string.digits
    for _ in range(10):
        code = "PT" + "".join(secrets.choice(alphabet) for _ in range(8))
        if not Parcel.objects.filter(tracking_code=code).exists():
            return code
    raise RuntimeError("Tracking kod yaratib bo‘lmadi")


def publish_new_parcel(parcel):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    admin_kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("ℹ️ Ma’lumot", callback_data=f"a:detail:{parcel.id}"),
        InlineKeyboardButton("❌ Bekor qilish", callback_data=f"a:cancel:{parcel.id}"),
    ]])
    msg = (f"🆕 MINI APP ORQALI YANGI BUYURTMA!\n\n"
           f"📦 Trek-kod: {parcel.tracking_code}\n👤 Mijoz: {parcel.customer_name}\n"
           f"📞 Telefon: {parcel.customer_phone}\n📍 Manzil: {parcel.destination}\n"
           f"📝 Izoh: {parcel.description}\n🆔 Telegram ID: {parcel.customer_telegram_id}")
    if settings.ADMIN_GROUP_ID:
        send_telegram_message(settings.ADMIN_GROUP_ID, msg, admin_kb)
    if settings.COURIER_GROUP_ID:
        courier_kb = InlineKeyboardMarkup([[InlineKeyboardButton(
            "✅ Qabul qildim", callback_data=f"c:accept:{parcel.id}")]])
        send_telegram_message(settings.COURIER_GROUP_ID,
            "📦 YANGI BUYURTMA!\n\n" + msg + "\n\n🚚 Qabul qilish uchun tugmani bosing.", courier_kb)


class MeView(APIView):
    def get(self, request):
        telegram_id = getattr(request.user, "telegram_id", 0)
        if telegram_id in settings.ADMIN_IDS:
            return Response({"role": "admin"})
        from couriers.models import Courier
        if Courier.objects.filter(telegram_id=telegram_id, is_active=True).exists():
            return Response({"role": "courier"})
        return Response({"role": "user", "first_name": getattr(request.user, "first_name", "")})


class CreateParcelView(APIView):
    def post(self, request):
        name = str(request.data.get("customer_name", "")).strip()
        phone = str(request.data.get("customer_phone", "")).strip()
        address = str(request.data.get("destination", "")).strip()
        description = str(request.data.get("description", "")).strip()
        if not name or not phone or not address or not description:
            return Response({"detail": "Ism, telefon, manzil va posilka ma’lumotini to‘liq kiriting."}, status=400)
        if len(name) > 160 or len(phone) > 32:
            return Response({"detail": "Ism yoki telefon raqami juda uzun."}, status=400)
        with transaction.atomic():
            parcel = Parcel.objects.create(
                tracking_code=make_tracking_code(), customer_telegram_id=request.user.telegram_id,
                customer_name=name, customer_phone=phone, destination=address,
                description=description, status="created")
            ParcelEvent.objects.create(parcel=parcel, status="created", note="Mini App orqali buyurtma yaratildi",
                                       actor_telegram_id=request.user.telegram_id)
        publish_new_parcel(parcel)
        return Response(ParcelSerializer(parcel).data, status=status.HTTP_201_CREATED)


class TrackView(APIView):
    def post(self, request):
        code = str(request.data.get("tracking_code", "")).strip().upper()
        if not code or len(code) > 40:
            return Response({"detail": "Tracking kodni to‘g‘ri kiriting."}, status=400)
        parcel = Parcel.objects.prefetch_related("events").select_related("courier").filter(
            tracking_code__iexact=code, customer_telegram_id=request.user.telegram_id).first()
        if parcel:
            return Response(ParcelSerializer(parcel).data)
        recent = TrackingRequest.objects.filter(telegram_id=request.user.telegram_id,
            tracking_code=code, created_at__gte=timezone.now() - timedelta(minutes=10)).exists()
        if not recent:
            TrackingRequest.objects.create(telegram_id=request.user.telegram_id, tracking_code=code)
            if settings.ADMIN_GROUP_ID:
                send_telegram_message(settings.ADMIN_GROUP_ID,
                    f"🔎 TRACKING SO‘ROVI\nKod: {code}\nTelegram ID: {request.user.telegram_id}\n\nKod mijoz buyurtmalaridan topilmadi.")
        return Response({"detail": "Bu kod sizning buyurtmalaringiz orasida topilmadi. Kodni tekshiring yoki administratorga murojaat qiling."}, status=404)


class HistoryView(APIView):
    def get(self, request):
        qs = Parcel.objects.filter(customer_telegram_id=request.user.telegram_id).select_related("courier").prefetch_related("events").order_by("-created_at")[:30]
        return Response(ParcelSerializer(qs, many=True).data)
