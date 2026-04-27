#!/bin/bash

echo "Testing HTTP/JSON transcoding on deployed service..."

echo "1. Creating a new dialog..."
curl -X POST http://158.160.195.18/v1/chat/dialogs \
  -H "Content-Type: application/json" \
  -d '{}'

echo -e "\n"

echo "2. Listing dialogs..."
curl -X GET http://158.160.195.18/v1/chat/dialogs \
  -H "Content-Type: application/json"

echo -e "\n"

echo "3. Creating a dialog for message testing..."
CREATE_RESPONSE=$(curl -s -X POST http://158.160.195.18/v1/chat/dialogs \
  -H "Content-Type: application/json" \
  -d '{}')

echo "Create response: $CREATE_RESPONSE"

DIALOG_ID=$(echo $CREATE_RESPONSE | grep -o '"dialogId":"[^"]*"' | cut -d'"' -f4)

if [ ! -z "$DIALOG_ID" ]; then
  echo "4. Sending a message to dialog $DIALOG_ID..."
  curl -X POST http://158.160.195.18/v1/chat/dialogs/$DIALOG_ID/messages \
    -H "Content-Type: application/json" \
    -d '{"content": "Hello, world!", "message_type": "MESSAGE_TYPE_USER"}'
else
  echo "Failed to extract dialog_id from response"
fi

sleep 5s

echo -e "\n"

if [ ! -z "$DIALOG_ID" ]; then
  echo "5. Listing messages for dialog $DIALOG_ID..."
  curl -X GET http://158.160.195.18/v1/chat/dialogs/$DIALOG_ID/messages \
    -H "Content-Type: application/json"
fi

echo -e "\n"

if [ ! -z "$DIALOG_ID" ]; then
  echo "6. Deleting dialog $DIALOG_ID..."
  curl -X DELETE http://158.160.195.18/v1/chat/dialogs/$DIALOG_ID \
    -H "Content-Type: application/json"
fi

echo -e "\nTest completed."