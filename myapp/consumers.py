# consumers.py
import json
import base64
from django.core.files.base import ContentFile
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import User
from asgiref.sync import sync_to_async
from .models import Message

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add("chat_group", self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("chat_group", self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        user = await sync_to_async(User.objects.get)(username=self.scope["user"].username)
        message_text = data.get("message", "").strip()
        image_data = data.get("image")

        msg = Message(user=user)
        if image_data:
            format, imgstr = image_data.split(";base64,")
            ext = format.split("/")[-1]
            file_name = f"chat_{user.id}_{msg.timestamp}.{ext}"
            msg.image.save(file_name, ContentFile(base64.b64decode(imgstr)), save=True)
        elif message_text:
            msg.text = message_text
            await sync_to_async(msg.save)()

        await self.channel_layer.group_send("chat_group", {
            "type": "chat_message",
            "message": msg.text,
            "image": msg.image.url if msg.image else None,
            "username": user.username,
            "is_admin": user.is_staff,
            "timestamp": str(msg.timestamp.strftime("%Y-%m-%d %H:%M:%S"))
        })

    async def chat_message(self, event):
        await self.send(text_data=json.dumps(event))