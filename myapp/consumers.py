import json
import base64
import os
from django.core.files.base import ContentFile
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import User
from asgiref.sync import sync_to_async
from .models import Message

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        """Adds user to WebSocket group on connection."""
        await self.channel_layer.group_add("chat_group", self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        """Removes user from WebSocket group on disconnection."""
        await self.channel_layer.group_discard("chat_group", self.channel_name)

    async def receive(self, text_data):
        """Handles received messages from WebSocket."""
        data = json.loads(text_data)
        message = data.get("message", "").strip()
        image_data = data.get("image", None)  # ✅ Check if an image is sent
        username = self.scope["user"].username

        user = await sync_to_async(User.objects.get)(username=username)
        msg = Message(user=user)

        if image_data:
            # ✅ Decode base64 image and save
            format, imgstr = image_data.split(";base64,")
            ext = format.split("/")[-1]
            img_name = f"chat_{user.id}_{msg.timestamp}.{ext}"
            msg.image.save(img_name, ContentFile(base64.b64decode(imgstr)), save=True)
        elif message:
            msg.text = message
            await sync_to_async(msg.save)()

        await self.channel_layer.group_send(
            "chat_group",
            {
                "type": "chat_message",
                "message": msg.text,
                "image": msg.image.url if msg.image else None,  # ✅ Send image URL
                "username": username,
                "is_admin": user.is_staff,
                "timestamp": str(msg.timestamp.strftime("%Y-%m-%d %H:%M:%S")),
            },
        )

    async def chat_message(self, event):
        """Sends message to WebSocket clients."""
        await self.send(text_data=json.dumps(event))
