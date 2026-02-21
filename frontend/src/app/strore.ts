import { create } from "zustand";
import { apiClient } from "../shared/api/client";
import type { Message, ChatPreview } from "./types";

interface ApiDialogItem {
  dialogId: string;
}

interface ApiDialogsResponse {
  dialogs?: ApiDialogItem[];
}

interface ApiMessageItem {
  id?: string;
  messageType?: string;
  content?: string;
  createdAt?: string;
}

interface ApiMessagesResponse {
  messages?: ApiMessageItem[];
}

interface ApiCreateDialogResponse {
  dialogId: string;
}

interface StreamChunk {
  chunk?: string;
  completeMessage?: {
    messageId: string;
    messageType: string;
  };
}

interface ChatState {
  chats: ChatPreview[];
  currentChatId: string | null;
  messages: Message[];
  isLoadingChats: boolean;
  isLoadingMessages: boolean;
  isSending: boolean;

  loadChats: () => Promise<void>;
  selectChat: (chatId: string) => Promise<void>;
  createChat: () => Promise<void>;
  deleteChat: (chatId: string) => Promise<void>;
  sendMessage: (content: string) => Promise<void>;
}

export const useChatStore = create<ChatState>((set, get) => ({
  chats: [],
  currentChatId: null,
  messages: [],
  isLoadingChats: false,
  isLoadingMessages: false,
  isSending: false,

  loadChats: async () => {
    set({ isLoadingChats: true });
    try {
      const data = await apiClient.get<ApiDialogsResponse>(
        "/v1/chat/dialogs?page_size=20",
      );

      const initialChats: ChatPreview[] = (data.dialogs || []).map((chat) => ({
        dialogId: chat.dialogId,
        title: "Загрузка...",
      }));

      set({ chats: initialChats, isLoadingChats: false });

      initialChats.forEach(async (chat) => {
        try {
          const msgsData = await apiClient.get<ApiMessagesResponse>(
            `/v1/chat/dialogs/${chat.dialogId}/messages?page_size=2`,
          );

          const userMessage = msgsData.messages?.find(
            (msg) => msg.messageType === "MESSAGE_TYPE_USER",
          );

          if (userMessage && userMessage.content) {
            const content = userMessage.content;
            const newTitle =
              content.slice(0, 30) + (content.length > 30 ? "..." : "");

            set((state) => ({
              chats: state.chats.map((c) =>
                c.dialogId === chat.dialogId ? { ...c, title: newTitle } : c,
              ),
            }));
          } else {
            set((state) => ({
              chats: state.chats.map((c) =>
                c.dialogId === chat.dialogId ? { ...c, title: "Новый чат" } : c,
              ),
            }));
          }
        } catch (err) {
          console.error(`Failed to fetch title for chat ${chat.dialogId}`, err);
        }
      });
    } catch (error) {
      console.error("Failed to load chats:", error);
      set({ isLoadingChats: false });
    }
  },

  selectChat: async (chatId) => {
    set({ currentChatId: chatId, messages: [], isLoadingMessages: true });

    try {
      const data = await apiClient.get<ApiMessagesResponse>(
        `/v1/chat/dialogs/${chatId}/messages?page_size=50`,
      );

      const normalizedMessages: Message[] = (data.messages || []).map(
        (msg) => ({
          id: msg.id || Math.random().toString(),
          role: msg.messageType === "MESSAGE_TYPE_USER" ? "user" : "bot",
          content: msg.content || "",
          timestamp: msg.createdAt
            ? new Date(msg.createdAt).getTime()
            : Date.now(),
        }),
      );

      normalizedMessages.sort((a, b) => a.timestamp - b.timestamp);

      set({ messages: normalizedMessages });
    } catch (error) {
      console.error("Failed to load messages:", error);
    } finally {
      set({ isLoadingMessages: false });
    }
  },

  createChat: async () => {
    try {
      const newChatData = await apiClient.post<ApiCreateDialogResponse>(
        "/v1/chat/dialogs",
        {},
      );

      const newChat: ChatPreview = {
        dialogId: newChatData.dialogId,
        title: "Новый чат",
      };

      set((state) => ({
        chats: [newChat, ...state.chats],
        currentChatId: newChat.dialogId,
        messages: [],
      }));
    } catch (error) {
      console.error("Failed to create chat:", error);
    }
  },

  deleteChat: async (chatId) => {
    const previousChats = get().chats;
    const previousId = get().currentChatId;

    set((state) => ({
      chats: state.chats.filter((c) => c.dialogId !== chatId),
      currentChatId:
        state.currentChatId === chatId ? null : state.currentChatId,
    }));

    try {
      await apiClient.delete(`/v1/chat/dialogs/${chatId}`);
    } catch (error) {
      console.error("Failed to delete chat:", error);
      set({ chats: previousChats, currentChatId: previousId });
    }
  },

  sendMessage: async (content) => {
    const { currentChatId } = get();
    if (!currentChatId) return;

    const userMsg: Message = {
      id: Date.now().toString(),
      role: "user",
      content,
      timestamp: Date.now(),
    };

    const initialBotId = "temp-bot-" + Date.now();

    const botMsg: Message = {
      id: initialBotId,
      role: "bot",
      content: "",
      timestamp: Date.now() + 1,
      isStreaming: true,
    };

    set((state) => ({
      messages: [...state.messages, userMsg, botMsg],
      isSending: true,
    }));

    let activeBotId = initialBotId;

    try {
      const stream = apiClient.streamChat(
        `/v1/chat/dialogs/${currentChatId}/messages`,
        {
          content,
          message_type: "MESSAGE_TYPE_USER",
        },
      );

      for await (const chunk of stream as AsyncIterable<StreamChunk>) {
        if (chunk.chunk && chunk.chunk.length > 0) {
          set((state) => {
            const currentMessages = [...state.messages];
            const targetMsgIndex = currentMessages.findIndex(
              (m) => m.id === activeBotId,
            );

            if (targetMsgIndex === -1) return state;

            const targetMsg = { ...currentMessages[targetMsgIndex] };

            targetMsg.content = (targetMsg.content || "") + chunk.chunk;

            currentMessages[targetMsgIndex] = targetMsg;
            return { messages: currentMessages };
          });
        }

        if (
          chunk.completeMessage &&
          chunk.completeMessage.messageType === "MESSAGE_TYPE_ASSISTANT"
        ) {
          set((state) => {
            const currentMessages = [...state.messages];
            const targetMsgIndex = currentMessages.findIndex(
              (m) => m.id === activeBotId,
            );

            if (targetMsgIndex === -1) return state;

            const targetMsg = { ...currentMessages[targetMsgIndex] };
            targetMsg.id = chunk.completeMessage!.messageId;

            targetMsg.isStreaming = false;

            currentMessages[targetMsgIndex] = targetMsg;
            return { messages: currentMessages };
          });

          activeBotId = chunk.completeMessage.messageId;
        }
      }
    } catch (error) {
      console.error("Stream error:", error);
      set((state) => ({
        messages: state.messages.map((m) =>
          m.id === activeBotId
            ? {
                ...m,
                isStreaming: false,
                isError: true,
                content: m.content || "Ошибка отправки",
              }
            : m,
        ),
        isSending: false,
      }));
    } finally {
      set({ isSending: false });
    }
  },
}));
