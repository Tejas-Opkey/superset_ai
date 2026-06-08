/**
 * Licensed to the Apache Software Foundation (ASF) under one
 * or more contributor license agreements.  See the NOTICE file
 * distributed with this work for additional information
 * regarding copyright ownership.  The ASF licenses this file
 * to you under the Apache License, Version 2.0 (the
 * "License"); you may not use this file except in compliance
 * with the License.  You may obtain a copy of the License at
 *
 *   http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing,
 * software distributed under the License is distributed on an
 * "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
 * KIND, either express or implied.  See the License for the
 * specific language governing permissions and limitations
 * under the License.
 */
import React, {
  useState,
  useRef,
  useEffect,
  useCallback,
  useMemo,
} from 'react';
import {
  RobotOutlined,
  CloseOutlined,
  MinusOutlined,
  SendOutlined,
} from '@ant-design/icons';
import { v4 as uuidv4 } from 'uuid';
import { useChatBot, type ChatHistoryMessage, SendMessageFn } from './useChatBot';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: number;
}

const MAX_HISTORY_MESSAGES = 20;

interface ChatBotProps {
  sendMessage?: SendMessageFn;
}

export type { ChatBotProps };

const PRIMARY = '#4f6ef7';
const MUTED_BG = '#f3f4f6';
const MUTED_FG = '#6b7280';
const BORDER_COLOR = '#e5e7eb';
const CARD_BG = '#ffffff';
const FOREGROUND = '#111827';

const STORAGE_KEY = 'bistudio-ai-chat-history';

const ASSISTANT_TITLE = 'BIStudio Assistant';
const ASSISTANT_GREETING =
  "Hello! I'm your BIStudio assistant. How can I help you today?";

const styles: Record<string, React.CSSProperties> = {
  fab: {
    position: 'fixed',
    bottom: 24,
    right: 24,
    zIndex: 1000,
    width: 56,
    height: 56,
    borderRadius: '50%',
    border: 'none',
    cursor: 'pointer',
    background: PRIMARY,
    color: '#fff',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    boxShadow: '0 4px 16px rgba(79,110,247,0.4)',
  },

  backdrop: {
    position: 'fixed',
    inset: 0,
    background: 'rgba(0,0,0,0.35)',
    zIndex: 998,
  },

  chatWindow: {
    position: 'fixed',
    bottom: 24,
    right: 24,
    width: 400,
    height: 600,
    background: CARD_BG,
    borderRadius: 16,
    overflow: 'hidden',
    border: `1px solid ${BORDER_COLOR}`,
    boxShadow: '0 20px 60px rgba(0,0,0,0.18)',
    display: 'flex',
    flexDirection: 'column',
    zIndex: 999,
  } as React.CSSProperties,

  header: {
    background: PRIMARY,
    padding: '12px 16px',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    color: '#fff',
  } as React.CSSProperties,

  headerLeft: {
    display: 'flex',
    alignItems: 'center',
    gap: 12,
  } as React.CSSProperties,

  avatar: {
    width: 36,
    height: 36,
    borderRadius: '50%',
    background: 'rgba(255,255,255,0.2)',
    display: 'flex',
    justifyContent: 'center',
    alignItems: 'center',
  } as React.CSSProperties,

  headerButtons: {
    display: 'flex',
    gap: 4,
  } as React.CSSProperties,

  iconButton: {
    border: 'none',
    background: 'transparent',
    color: '#fff',
    cursor: 'pointer',
    width: 32,
    height: 32,
    borderRadius: '50%',
    padding: 0,
  } as React.CSSProperties,

  messages: {
    flex: 1,
    overflowY: 'auto',
    padding: 16,
    display: 'flex',
    flexDirection: 'column',
    gap: 12,
  } as React.CSSProperties,

  inputArea: {
    borderTop: `1px solid ${BORDER_COLOR}`,
    padding: 16,
  },

  inputRow: {
    display: 'flex',
    gap: 8,
    alignItems: 'flex-end',
  } as React.CSSProperties,

  textarea: {
    flex: 1,
    resize: 'none',
    minHeight: 44,
    maxHeight: 140,
    borderRadius: 12,
    border: `1px solid ${BORDER_COLOR}`,
    padding: '10px 14px',
    fontSize: 13,
    outline: 'none',
    fontFamily: 'inherit',
    overflowY: 'auto',
  } as React.CSSProperties,
};

function createMessage(
  role: 'user' | 'assistant',
  content: string,
): Message {
  return {
    id: uuidv4(),
    role,
    content,
    timestamp: Date.now(),
  };
}

export default function ChatBot({
  sendMessage: customSendMessage,
}: ChatBotProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [isMinimized, setIsMinimized] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isMobile, setIsMobile] = useState(false);
  const [inputValue, setInputValue] = useState('');

  const [messages, setMessages] = useState<Message[]>(() => {
    if (typeof window === 'undefined') {
      return [
        createMessage(
          'assistant',
          ASSISTANT_GREETING,
        ),
      ];
    }

    try {
      const saved = localStorage.getItem(STORAGE_KEY);

      if (saved) {
        return JSON.parse(saved);
      }
    } catch (err) {
      console.error(err);
    }

    return [
      createMessage(
        'assistant',
        ASSISTANT_GREETING,
      ),
    ];
  });

  const { sendMessage } = useChatBot({
    sendMessage: customSendMessage,
  });

  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
  }, [messages]);

  useEffect(() => {
    const media = window.matchMedia('(max-width: 767px)');

    const update = () => {
      setIsMobile(media.matches);
    };

    update();

    media.addEventListener('change', update);

    return () => {
      media.removeEventListener('change', update);
    };
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: 'smooth',
    });
  }, [messages, isLoading]);

  useEffect(() => {
    let timer: NodeJS.Timeout | null = null;

    if (isOpen && !isMinimized) {
      timer = window.setTimeout(() => {
        textareaRef.current?.focus();
      }, 100) as unknown as NodeJS.Timeout;
    }

    return () => {
      if (timer) {
        clearTimeout(timer);
      }
    };
  }, [isOpen, isMinimized]);

  const chatWindowStyle = useMemo(() => {
    if (!isMobile) return styles.chatWindow;

    return {
      ...styles.chatWindow,
      width: '100%',
      height: '85vh',
      right: 0,
      bottom: 0,
      borderRadius: '16px 16px 0 0',
    } as React.CSSProperties;
  }, [isMobile]);

  const autoResize = useCallback(
    (el: HTMLTextAreaElement) => {
      el.style.height = 'auto';
      el.style.height = `${Math.min(el.scrollHeight, 140)}px`;
    },
    [],
  );

  const handleInput = useCallback(
    (e: React.ChangeEvent<HTMLTextAreaElement>) => {
      setInputValue(e.target.value);
      autoResize(e.target);
    },
    [autoResize],
  );

  const handleSend = useCallback(async () => {
    const text = inputValue.trim();

    if (!text || isLoading) return;

    const userMessage = createMessage('user', text);

    setMessages((prev) => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);

    if (textareaRef.current) {
      textareaRef.current.style.height = '44px';
    }

    try {
      const history: ChatHistoryMessage[] = messages
        .slice(-MAX_HISTORY_MESSAGES)
        .map(m => ({ role: m.role, content: m.content }));

      const response = await sendMessage(text, history);

      setMessages((prev) => [
        ...prev,
        createMessage('assistant', response),
      ]);
    } catch (error) {
      console.error('Chatbot Error:', error);

      setMessages((prev) => [
        ...prev,
        createMessage(
          'assistant',
          'Sorry, something went wrong. Please try again.',
        ),
      ]);
    } finally {
      setIsLoading(false);
    }
  }, [inputValue, isLoading, sendMessage, messages]);

  const handleKeyDown = (
    e: React.KeyboardEvent<HTMLTextAreaElement>,
  ) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <>
      {(!isOpen || isMinimized) && (
        <button
          style={styles.fab as React.CSSProperties}
          onClick={() => {
            setIsOpen(true);
            setIsMinimized(false);
          }}
          aria-label="Open AI Assistant"
          type="button"
        >
          <RobotOutlined style={{ fontSize: 24 }} />
        </button>
      )}

      {isOpen && !isMinimized && (
        <>
          {isMobile && (
            <div
              style={styles.backdrop as React.CSSProperties}
              onClick={() => setIsOpen(false)}
              role="button"
              tabIndex={0}
            />
          )}

          <div style={chatWindowStyle}>
            <div style={styles.header as React.CSSProperties}>
              <div style={styles.headerLeft as React.CSSProperties}>
                <div style={styles.avatar as React.CSSProperties}>
                  <RobotOutlined />
                </div>

                <div>
                  <div
                    style={{
                      fontWeight: 600,
                      fontSize: 14,
                    }}
                  >
                    {ASSISTANT_TITLE}
                  </div>

                  <div
                    style={{
                      fontSize: 11,
                      opacity: 0.8,
                    }}
                  >
                    AI-powered analytics help
                  </div>
                </div>
              </div>

              <div style={styles.headerButtons as React.CSSProperties}>
                <button
                  style={styles.iconButton as React.CSSProperties}
                  onClick={() => setIsMinimized(true)}
                  type="button"
                  aria-label="Minimize chat"
                >
                  <MinusOutlined />
                </button>

                <button
                  style={styles.iconButton as React.CSSProperties}
                  onClick={() => setIsOpen(false)}
                  type="button"
                  aria-label="Close chat"
                >
                  <CloseOutlined />
                </button>
              </div>
            </div>

            <div style={styles.messages as React.CSSProperties}>
              {messages.map((msg) => (
                <div
                  key={msg.id}
                  style={{
                    display: 'flex',
                    justifyContent:
                      msg.role === 'user'
                        ? 'flex-end'
                        : 'flex-start',
                  }}
                >
                  <div
                    style={{
                      maxWidth: '85%',
                      padding: '10px 14px',
                      borderRadius: 16,
                      whiteSpace: 'pre-wrap',
                      wordBreak: 'break-word',
                      fontSize: 13,
                      lineHeight: 1.6,
                      background:
                        msg.role === 'user'
                          ? PRIMARY
                          : MUTED_BG,
                      color:
                        msg.role === 'user'
                          ? '#fff'
                          : FOREGROUND,
                    }}
                  >
                    {msg.content}
                  </div>
                </div>
              ))}

              {isLoading && (
                <div
                  style={{
                    background: MUTED_BG,
                    borderRadius: 16,
                    padding: 12,
                    width: 60,
                  }}
                >
                  Thinking...
                </div>
              )}

              <div ref={bottomRef} />
            </div>

            <div style={styles.inputArea as React.CSSProperties}>
              <div style={styles.inputRow as React.CSSProperties}>
                <textarea
                  ref={textareaRef}
                  value={inputValue}
                  onChange={handleInput}
                  onKeyDown={handleKeyDown}
                  placeholder="Ask about dashboards, charts, SQL, datasets..."
                  style={styles.textarea as React.CSSProperties}
                  rows={1}
                />

                <button
                  onClick={handleSend}
                  disabled={!inputValue.trim() || isLoading}
                  style={{
                    width: 44,
                    height: 44,
                    border: 'none',
                    borderRadius: 12,
                    cursor: 'pointer',
                    background: PRIMARY,
                    color: '#fff',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    padding: 0,
                  }}
                  type="button"
                  aria-label="Send message"
                >
                  <SendOutlined />
                </button>
              </div>

              <div
                style={{
                  textAlign: 'center',
                  marginTop: 6,
                  fontSize: 11,
                  color: MUTED_FG,
                }}
              >
                Enter to send · Shift+Enter for new line
              </div>
            </div>
          </div>
        </>
      )}
    </>
  );
}
