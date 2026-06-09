import { create } from "zustand";
import { apiClient } from "../shared/api/client";
import { authApi } from "../shared/api/auth";
import type { Message, ChatPreview, User, LoginCredentials, RegisterCredentials, Source, StreamStep } from "./types";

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
  messageId?: string;
  messageType?: string;
  content?: string;
  createdAt?: string;
  reaction?: string;
}

interface ApiMessagesResponse {
  messages?: ApiMessageItem[];
}

interface ApiCreateDialogResponse {
  dialogId: string;
}

interface StreamChunk {
  chunk?: string;
  status?: string;
  event?: {
    thinking?: {
      content?: string;
    };
    textChunk?: {
      content?: string;
    };
    toolStart?: {
      toolName?: string;
    };
    toolEnd?: {
      toolName?: string;
      success?: boolean;
    };
    error?: {
      message?: string;
      code?: string;
    };
    completion?: {
      fullText?: string;
      metadata?: {
        sourceUrls?: string[];
      };
    };
    followUpSuggestions?: {
      suggestions?: string[];
    };
  };
  completeMessage?: {
    messageId: string;
    id?: string;
    messageType: string;
    content?: string;
    sourceUrls?: string[];
    sources?: Source[];
  };
}

const sourceUrlsToSources = (urls: string[] = []): Source[] =>
  urls.map((url) => {
    let label = url;
    try {
      label = new URL(url).hostname;
    } catch {
      // Keep the raw URL when it is not parseable by the browser URL API.
    }
    return { label, url };
  });

const getChatTitleFromMessage = (content: string) =>
  content.slice(0, 30) + (content.length > 30 ? "..." : "");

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

  followUpSuggestions: string[];
  pendingInput: string;

  loadChats: () => Promise<void>;
  selectChat: (chatId: string) => Promise<void>;
  createChat: () => Promise<void>;
  goHome: () => void;
  deleteChat: (chatId: string) => Promise<void>;
  sendMessage: (content: string) => Promise<void>;
  setMessageReaction: (messageId: string, reaction: "like" | "dislike" | null) => Promise<void>;
  setPendingInput: (text: string) => void;
  clearPendingInput: () => void;
  clearFollowUpSuggestions: () => void;

  // Auth methods
  login: (credentials: LoginCredentials) => Promise<void>;
  register: (credentials: RegisterCredentials) => Promise<void>;
  logout: () => void;
  checkAuth: () => Promise<void>;
}

export const useChatStore = create<ChatState>((set, get) => ({
  chats: [],
  currentChatId: null,
  messages: [],
  isLoadingChats: false,
  isLoadingMessages: false,
  isSending: false,
  followUpSuggestions: [],
  pendingInput: "",

  setPendingInput: (text) => set({ pendingInput: text }),
  clearPendingInput: () => set({ pendingInput: "" }),
  clearFollowUpSuggestions: () => set({ followUpSuggestions: [] }),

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
            const newTitle = getChatTitleFromMessage(userMessage.content);
            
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
          id: msg.messageId || Math.random().toString(),
          role: msg.messageType === "MESSAGE_TYPE_USER" ? "user" : "bot",
          content: msg.content || "",
          timestamp: msg.createdAt
            ? new Date(msg.createdAt).getTime()
            : Date.now(),
          reaction:
            msg.reaction === "like" || msg.reaction === "dislike"
              ? msg.reaction
              : null,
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
  goHome: () => {
    set({ currentChatId: null, messages: [] });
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
    const { currentChatId, isSending } = get();
    if (!currentChatId || isSending) return;

    set({ followUpSuggestions: [], pendingInput: "" });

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
      steps: [],
      sources: [],
    };

    set((state) => ({
      messages: [...state.messages, userMsg, botMsg],
      isSending: true,
      chats: state.chats.map((chat) =>
        chat.dialogId === currentChatId &&
        (!chat.title || chat.title === "Новый чат")
          ? { ...chat, title: getChatTitleFromMessage(content) }
          : chat,
      ),
    }));

    let activeBotId = initialBotId;

    let pendingContent = "";
    let lastFlushedContent = "";

    const flushContent = () => {
      if (pendingContent !== lastFlushedContent) {
        const snapshot = pendingContent;
        lastFlushedContent = snapshot;
        set((state) => {
          const currentMessages = [...state.messages];
          const targetMsgIndex = currentMessages.findIndex(
            (m) => m.id === activeBotId,
          );
          if (targetMsgIndex === -1) return state;
          const targetMsg = { ...currentMessages[targetMsgIndex] };
          targetMsg.content = snapshot;
          currentMessages[targetMsgIndex] = targetMsg;
          return { messages: currentMessages };
        });
      }
    };

    const flushInterval = setInterval(flushContent, 40);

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
        const event = chunk.event;
        const status: string | undefined =
          chunk.status ||
          (event?.thinking ? "Анализ запроса" : undefined) ||
          (event?.toolStart?.toolName != null ? String(event.toolStart.toolName) : undefined) ||
          (event?.toolEnd?.toolName != null
            ? `${String(event.toolEnd.toolName)}: ${event.toolEnd.success === false ? "ошибка" : "готово"}`
            : undefined);
        const textChunk = chunk.chunk || event?.textChunk?.content;
        const completionSources = event?.completion?.metadata?.sourceUrls;

        // Новый шаг агента — помечаем предыдущий done, добавляем активный
        if (status) {
          set((state) => {
            const currentMessages = [...state.messages];
            const idx = currentMessages.findIndex((m) => m.id === activeBotId);
            if (idx === -1) return state;
            const msg = { ...currentMessages[idx] };
            const currentSteps = msg.steps || [];
            const lastStep = currentSteps[currentSteps.length - 1];
            if (lastStep && !lastStep.done && lastStep.text === status) return state;
            const prevSteps: StreamStep[] = (msg.steps || []).map((s) =>
              !s.done ? { ...s, done: true } : s
            );
            msg.steps = [...prevSteps, { text: status, done: false }];
            currentMessages[idx] = msg;
            return { messages: currentMessages };
          });
        }

        // Если в чанке есть текст — накапливаем в буфере, флаш происходит по интервалу
        if (textChunk && textChunk.length > 0) {
          pendingContent += textChunk;
        }

        if (event?.completion) {
          set((state) => {
            const currentMessages = [...state.messages];
            const targetMsgIndex = currentMessages.findIndex(
              (m) => m.id === activeBotId,
            );

            if (targetMsgIndex === -1) return state;

            const targetMsg = { ...currentMessages[targetMsgIndex] };
            if (!targetMsg.content && event.completion?.fullText) {
              targetMsg.content = event.completion.fullText;
            }
            targetMsg.sources = sourceUrlsToSources(completionSources);
            targetMsg.steps = (targetMsg.steps || []).map((s) => ({ ...s, done: true }));

            currentMessages[targetMsgIndex] = targetMsg;
            return { messages: currentMessages };
          });
        }

        if (event?.followUpSuggestions?.suggestions?.length) {
          set({ followUpSuggestions: event.followUpSuggestions.suggestions });
        }

        if (event?.error) {
          const isModerated = event.error.code === "INPUT_BLOCKED";
          set((state) => ({
            messages: state.messages.map((m) =>
              m.id === activeBotId
                ? {
                    ...m,
                    isStreaming: false,
                    isError: true,
                    content: isModerated
                      ? (event.error?.message || "Запрос заблокирован модерацией")
                      : (m.content || event.error?.message || "Ошибка отправки"),
                  }
                : m,
            ),
          }));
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
            targetMsg.id = chunk.completeMessage!.messageId || chunk.completeMessage!.id || targetMsg.id;
            targetMsg.content = chunk.completeMessage!.content || targetMsg.content;
            targetMsg.isStreaming = false;
            targetMsg.steps = (targetMsg.steps || []).map((s) => ({ ...s, done: true }));
            targetMsg.sources =
              chunk.completeMessage!.sources ??
              sourceUrlsToSources(chunk.completeMessage!.sourceUrls);

            currentMessages[targetMsgIndex] = targetMsg;
            return { messages: currentMessages };
          });

          activeBotId = chunk.completeMessage.messageId || chunk.completeMessage.id || activeBotId; // Обновляем ID для поиска в следующих итерациях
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
      }));
    } finally {
      clearInterval(flushInterval);
      flushContent();
      set({ isSending: false });
    }
  },

  setMessageReaction: async (messageId, reaction) => {
    const { currentChatId, messages } = get();
    if (!currentChatId) return;

    const previousMessages = messages;
    set({
      messages: messages.map((m) =>
        m.id === messageId ? { ...m, reaction } : m
      ),
    });

    try {
      await apiClient.put(
        `/v1/chat/dialogs/${currentChatId}/messages/${messageId}/feedback`,
        { reaction: reaction ?? "" }
      );
    } catch (err) {
      console.error("Failed to set message reaction:", err);
      set({ messages: previousMessages });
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

      // Сохраняем токен и имя пользователя в localStorage
      localStorage.setItem("auth_token", response.token);
      localStorage.setItem("auth_username", credentials.username);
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

      // Сохраняем токен и имя пользователя в localStorage
      localStorage.setItem("auth_token", response.token);
      localStorage.setItem("auth_username", credentials.username);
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
    localStorage.removeItem("auth_token");
    localStorage.removeItem("auth_username");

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
  checkAuth: async () => {
    const token = localStorage.getItem("auth_token");
    const currentState = get();

    if (currentState.isAuthenticated && currentState.user) {
      set({ isLoadingAuth: false });
      return;
    }

    if (!token) {
      set({ isAuthenticated: false, isLoadingAuth: false });
      return;
    }

    const savedUsername = localStorage.getItem("auth_username") || "Пользователь";
    set({
      isAuthenticated: true,
      user: { username: savedUsername },
      isLoadingAuth: false,
    });

    try {
      await apiClient.get("/v1/chat/dialogs?page_size=1");
    } catch {
      localStorage.removeItem("auth_token");
      localStorage.removeItem("auth_username");
      set({ isAuthenticated: false, user: null, isLoadingAuth: false });
    }
  },
}));
