// src/app/types.ts

export interface Message {
  id: string;
  role: "user" | "bot";
  content: string;
  timestamp: number;
  isStreaming?: boolean;
  isError?: boolean;
}

export interface ChatPreview {
  dialogId: string;
  title: string;
  createdAt?: string;
}

export interface ChatResponse {
  dialogs: ChatPreview[];
  next_page_token?: string;
}
