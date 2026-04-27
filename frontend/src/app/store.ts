import { create } from "zustand";
import { apiClient } from "../shared/api/client";
import { authApi } from "../shared/api/auth";
import type { Message, ChatPreview, User, LoginCredentials, RegisterCredentials } from "./types";

/**
 * Структуры описывают ответы, которые мы ожидаем от backend 
 */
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

/**
 * Структура состояния хранилища
 */
interface ChatState {
  chats: ChatPreview[];         // список всех чатов
  currentChatId: string | null; // активный чат
  messages: Message[];          // сообщение в текущем чате
  isLoadingChats: boolean;      // спинер загрузки чатов
  isLoadingMessages: boolean;   // спинер загрузки чата
  isSending: boolean;           // блокировка отправки при стриминге

  // Auth state
  isAuthenticated: boolean;     // авторизован ли пользователь
  user: User | null;            // данные текущего пользователя
  isLoadingAuth: boolean;       // спинер загрузки авторизации

  loadChats: () => Promise<void>;
  selectChat: (chatId: string) => Promise<void>;
  createChat: () => Promise<void>;
  deleteChat: (chatId: string) => Promise<void>;
  sendMessage: (content: string) => Promise<void>;

  // Auth methods
  login: (credentials: LoginCredentials) => Promise<void>;
  register: (credentials: RegisterCredentials) => Promise<void>;
  logout: () => void;
  checkAuth: () => void;        // проверка токена при загрузке
}

export const useChatStore = create<ChatState>((set, get) => ({
  chats: [],
  currentChatId: null,
  messages: [],
  isLoadingChats: false,
  isLoadingMessages: false,
  isSending: false,

  // Auth state
  isAuthenticated: false,
  user: null,
  isLoadingAuth: true,

  /**
   * Загрузка списка чатов
   * Сначала получаем ID диалогов, затем для каждого из них 
   * получаем заголовок в виде первого сообщения.
   */
  loadChats: async () => {
    set({ isLoadingChats: true });
    try {
      const data = await apiClient.get<ApiDialogsResponse>(
        "/v1/chat/dialogs?page_size=20",
      );
      
      // Создаём пустые чаты
      const initialChats: ChatPreview[] = (data.dialogs || []).map((chat) => ({
        dialogId: chat.dialogId,
        title: "Загрузка...",
      }));

      set({ chats: initialChats, isLoadingChats: false });

      // Запрашиваем заголовки для каждого чата
      initialChats.forEach(async (chat) => {
        try {
          const msgsData = await apiClient.get<ApiMessagesResponse>(
            `/v1/chat/dialogs/${chat.dialogId}/messages?page_size=2`,
          );
          
          // Ищем первое сообщение пользователя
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

  /**
   * Выбор чата и загрузка истории сообщений
   * @param chatId - ID чата
   */
  selectChat: async (chatId) => {
    set({ currentChatId: chatId, messages: [], isLoadingMessages: true });

    try {
      const data = await apiClient.get<ApiMessagesResponse>(
        `/v1/chat/dialogs/${chatId}/messages?page_size=50`,
      );
      // Сериализуем ответ от сервера в Message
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
      
      // Сортируем от старых к новым
      normalizedMessages.sort((a, b) => a.timestamp - b.timestamp);

      set({ messages: normalizedMessages });
    } catch (error) {
      console.error("Failed to load messages:", error);
    } finally {
      set({ isLoadingMessages: false });
    }
  },

  /**
   * Создание нового пустого чата
   */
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

      // Добавление чата в начала списка и установку его текущим
      set((state) => ({
        chats: [newChat, ...state.chats],
        currentChatId: newChat.dialogId,
        messages: [],
      }));
    } catch (error) {
      console.error("Failed to create chat:", error);
    }
  },

  /**
   * Удаление чата с использованием "Оптимистического обновления".
   * Сначала удаляем из интерфейса, потом пробуем удалить на сервере.
   * @param chatId - ID чата
   */
  deleteChat: async (chatId) => {
    // делаем snapshot
    const previousChats = get().chats;
    const previousId = get().currentChatId;

    // удаляем чат, для быстрого отклика
    set((state) => ({
      chats: state.chats.filter((c) => c.dialogId !== chatId),
      currentChatId:
        state.currentChatId === chatId ? null : state.currentChatId,
    }));

    /**
     * Пробуем удалить на сервере, иначе делаем Rollback
     */
    try {
      await apiClient.delete(`/v1/chat/dialogs/${chatId}`);
    } catch (error) {
      console.error("Failed to delete chat:", error);
      set({ chats: previousChats, currentChatId: previousId });
    }
  },

  /**
   * Отправка сообщения и обработка потокового ответа
   */
  sendMessage: async (content) => {
    const { currentChatId } = get();
    if (!currentChatId) return;

    // Создаём сообщение
    const userMsg: Message = {
      id: Date.now().toString(),
      role: "user",
      content,
      timestamp: Date.now(),
    };

    // Создаём пустое сообщение, которое будет дописано из потокового ответа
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
      // Инициализируем стриминг
      const stream = apiClient.streamChat(
        `/v1/chat/dialogs/${currentChatId}/messages`,
        {
          content,
          message_type: "MESSAGE_TYPE_USER",
        },
      );

      // Читаем поток
      for await (const chunk of stream as AsyncIterable<StreamChunk>) {
        // Если в чанке есть текст дописываем его в наше пустое сообщение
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

        // Если пришёл объект финализации прекращаем стриминг и сохраняем реальный ID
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
            targetMsg.id = chunk.completeMessage!.messageId; // Меняем временный ID на постоянный

            targetMsg.isStreaming = false;

            currentMessages[targetMsgIndex] = targetMsg;
            return { messages: currentMessages };
          });

          activeBotId = chunk.completeMessage.messageId; // Обновляем ID для поиска в следующих итерациях
        }
      }
    } catch (error) {
      console.error("Stream error:", error);
      // При ошибке помечаем сообщение как ошибочное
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

  // ==================== Auth Methods ====================

  /**
   * Вход пользователя
   */
  login: async (credentials) => {
    console.log('[AUTH] Login attempt:', { username: credentials.username, password: '***' });
    set({ isLoadingAuth: true });
    try {
      const response = await authApi.login(credentials);
      console.log('[AUTH] Login response:', response);

      // Сохраняем токен в localStorage
      localStorage.setItem("auth_token", response.token);
      console.log('[AUTH] Token saved to localStorage');

      // Сохраняем данные пользователя
      set({
        isAuthenticated: true,
        user: { username: credentials.username },
        isLoadingAuth: false,
      });
      console.log('[AUTH] Login successful, state updated');
    } catch (error) {
      console.error('[AUTH] Login failed:', error);
      set({ isLoadingAuth: false });
      throw error;
    }
  },

  /**
   * Регистрация пользователя
   */
  register: async (credentials) => {
    console.log('[AUTH] Register attempt:', { username: credentials.username, password: '***' });
    set({ isLoadingAuth: true });
    try {
      const response = await authApi.register(credentials);
      console.log('[AUTH] Register response:', response);

      // Сохраняем токен в localStorage
      localStorage.setItem("auth_token", response.token);
      console.log('[AUTH] Token saved to localStorage');

      // Сохраняем данные пользователя
      set({
        isAuthenticated: true,
        user: { username: credentials.username },
        isLoadingAuth: false,
      });
      console.log('[AUTH] Register successful, state updated');
    } catch (error) {
      console.error('[AUTH] Register failed:', error);
      set({ isLoadingAuth: false });
      throw error;
    }
  },

  /**
   * Выход пользователя
   */
  logout: () => {
    // Удаляем токен
    localStorage.removeItem("auth_token");
    
    // Сбрасываем состояние
    set({
      isAuthenticated: false,
      user: null,
      currentChatId: null,
      chats: [],
      messages: [],
    });
  },

  /**
   * Проверка токена при загрузке приложения
   */
  checkAuth: () => {
    const token = localStorage.getItem("auth_token");
    const currentState = get();
    
    // Если уже авторизован, не делаем ничего
    if (currentState.isAuthenticated && currentState.user) {
      set({ isLoadingAuth: false });
      return;
    }
    
    if (token) {
      // Токен есть - считаем пользователя авторизованным
      // Здесь можно добавить валидацию токена через API
      set({ 
        isAuthenticated: true, 
        user: { username: "User" }, // TODO: получить из токена или API
        isLoadingAuth: false 
      });
    } else {
      set({ isAuthenticated: false, isLoadingAuth: false });
    }
  },
}));
